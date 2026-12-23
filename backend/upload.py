"""
upload.py
Service untuk memproses upload Excel GForm → state terstruktur.

⚠️ Modul ini TIDAK menyimpan master data (PRODI, BIDANG, SKILL, PENCAPAIAN).
Master data disediakan oleh main.py dan diteruskan sebagai parameter.

⚠️ Normalisasi skill/pencapaian/prodi/bidang didelegasikan ke normalizer.py:
- Alias manual + fuzzy match + auto-insert (approved).
- Tidak ada konsep "pending".
- Tidak ada prodi/bidang hardcode; semua dari data Excel.

Tanggung jawab modul ini:
- split_multi_value()      : pecah sel multi-value jadi list[str]
- expand_umbrella_skill()  : pecah skill payung seperti 'Microsoft Office (Excel, Word, Dll)'
- parse_waktu()            : "0.1" → 0 (bulan, dibulatkan)
- normalize_status()       : "sebagian" → "sebagian sesuai"
- derive_skill_gap()       : turunkan skill_gap dari data (inferred gap)
- ingest_excel()           : entry point — bytes → (responden, summary)
- ingest_multiple_excel()  : entry point multi-file dengan deteksi duplikat

Efek samping:
- skill_state, pencapaian_state, prodi_state, bidang_state, alias_map
  MUTABLE — normalizer menambah entitas baru & alias baru ke dalamnya.
"""

from __future__ import annotations

import hashlib
import io
import re
from collections import Counter, defaultdict

import pandas as pd

import normalizer


# =========================================================
# KONSTANTA EKSPANSI SKILL PAYUNG
# =========================================================

_FILLER_TOKENS = {
    "dll", "dll.", "dkk", "dkk.", "dsb", "dsb.",
    "dst", "dst.", "etc", "etc.", "lainnya", "lain-lain",
}

_OFFICE_UMBRELLA_NAMES = {
    "microsoft office",
    "ms office",
    "ms. office",
    "office",
    "office 365",
    "microsoft 365",
    "microsoft office suite",
}

_OFFICE_DEFAULT_EXPANSION = [
    "Microsoft Word",
    "Microsoft Excel",
    "Microsoft PowerPoint",
]


# =========================================================
# UTIL: SPLIT, EXPAND, PARSE, NORMALIZE STATUS
# =========================================================

def split_multi_value(raw) -> list[str]:
    """
    Pecah sel multi-value jadi list bersih.
    Delimiter: , ; \n | dan ' dan '
    Melindungi koma / delimiter / 'dan' di dalam kurung: 'Python (NumPy, Pandas)'
    '/' TIDAK di-split (bagian istilah: UI/UX, CI/CD).
    """
    if raw is None:
        return []
    if isinstance(raw, float) and pd.isna(raw):
        return []
    text = str(raw).strip()
    if not text or normalizer.is_placeholder(text):
        return []

    protected: list[str] = []

    def _protect(m: re.Match) -> str:
        protected.append(m.group(0))
        return f"__PROTECTED_{len(protected) - 1}__"

    # Lindungi isi kurung DULU sebelum ganti delimiter atau " dan "
    text = re.sub(r"\([^)]*\)", _protect, text)

    text = text.replace("\n", ",").replace(";", ",").replace("|", ",")
    text = re.sub(r"\s+dan\s+", ",", text, flags=re.IGNORECASE)

    parts = [p.strip() for p in text.split(",")]

    restored = [
        re.sub(r"__PROTECTED_(\d+)__", lambda m: protected[int(m.group(1))], p).strip()
        for p in parts
    ]
    return [p for p in restored if p and not normalizer.is_placeholder(p)]


def expand_umbrella_skill(name: str) -> list[str]:
    """
    Pecah skill payung seperti 'Microsoft Office (Excel, Word, Dll)'
    menjadi skill individual. Parenthetical lain (mis. 'IMK (Interaksi ...)'
    atau 'Python (NumPy, Pandas)') tetap dibiarkan utuh.
    """
    m = re.fullmatch(r"\s*([^()]+?)\s*\(([^)]+)\)\.?\s*", name)
    if m:
        base = normalizer.normalize_for_lookup(m.group(1))
        if base in _OFFICE_UMBRELLA_NAMES:
            items = [
                x.strip()
                for x in re.split(r"[,;/]|\s+(?:dan|&)\s+", m.group(2), flags=re.IGNORECASE)
                if x.strip()
                and not normalizer.is_placeholder(x)
                and x.strip().lower() not in _FILLER_TOKENS
            ]
            return items if items else list(_OFFICE_DEFAULT_EXPANSION)
        return [name]

    if normalizer.normalize_for_lookup(name) in _OFFICE_UMBRELLA_NAMES:
        return list(_OFFICE_DEFAULT_EXPANSION)

    return [name]


def parse_waktu(raw) -> int:
    """'0.1' → 0 ; '3' → 3 ; '4 bulan' → 4 ; kosong → 0."""
    if raw is None:
        return 0
    if isinstance(raw, float) and pd.isna(raw):
        return 0
    text = str(raw).strip().lower()
    if not text or normalizer.is_placeholder(text):
        return 0
    m = re.search(r"-?\d+(?:[.,]\d+)?", text)
    if not m:
        return 0
    try:
        return int(round(float(m.group(0).replace(",", "."))))
    except ValueError:
        return 0


def normalize_status(raw) -> str:
    """'sebagian' / 'sebagian sesuai' / 'sesuai' / 'tidak sesuai' → enum."""
    if raw is None:
        return "tidak sesuai"
    text = normalizer.normalize_for_lookup(raw)
    if normalizer.is_placeholder(text):
        return "tidak sesuai"
    if "tidak" in text:
        return "tidak sesuai"
    if "sebagian" in text or "cukup" in text or "partial" in text:
        return "sebagian sesuai"
    if "sesuai" in text or "match" in text:
        return "sesuai"
    return "tidak sesuai"


# =========================================================
# DERIVE SKILL GAP (untuk feature2)
# =========================================================

_EXCLUDED_BIDANG_NAMES = {
    "belum bekerja",
    "tidak bekerja",
    "mencari kerja",
    "unemployed",
    "job seeker",
    "not working",
    "not employed",
}


def _get_excluded_bidang_ids(bidang_state: list[dict] | None) -> set[int]:
    if not bidang_state:
        return set()
    return {
        b["bidang_id"]
        for b in bidang_state
        if normalizer.normalize_for_lookup(b.get("nama_bidang") or "")
        in _EXCLUDED_BIDANG_NAMES
    }


def derive_skill_gap(
    responden: list[dict],
    threshold: float = 0.5,
    min_responden: int = 5,
    bidang_state: list[dict] | None = None,
) -> None:
    """
    Hitung skill_gap per responden (in-place).

    gap_R = skill_dominan_bidang(R) − skill_yang_disebut_R

    - skill_dominan_bidang: skill yang disebut ≥ threshold responden
      di bidang yang sama.
    - Bidang dengan < min_responden di-skip (gap = []) agar tidak bias.
    - Bidang yang dikecualikan ('Belum Bekerja' / 'Unemployed' / 'Job Seeker')
      di-skip (tidak masuk skill_dominan dan skill_gap = []).
    """
    excluded_ids = _get_excluded_bidang_ids(bidang_state)
    bidang_freq: dict[int, Counter] = defaultdict(Counter)
    bidang_count: Counter = Counter()

    for r in responden:
        bid = r["bidang_id"]
        if bid in excluded_ids:
            continue
        bidang_count[bid] += 1
        disebut = set(r.get("skill_dibutuhkan_hard", [])) | set(r.get("skill_dibutuhkan_soft", []))
        for sid in disebut:
            bidang_freq[bid][sid] += 1

    skill_dominan: dict[int, set[int]] = {}
    for bid, freq in bidang_freq.items():
        n = bidang_count[bid]
        if n < min_responden:
            skill_dominan[bid] = set()
        else:
            skill_dominan[bid] = {sid for sid, f in freq.items() if f / n >= threshold}

    for r in responden:
        bid = r["bidang_id"]
        if bid in excluded_ids:
            r["skill_gap"] = []
            continue
        disebut = set(r.get("skill_dibutuhkan_hard", [])) | set(r.get("skill_dibutuhkan_soft", []))
        r["skill_gap"] = sorted(skill_dominan.get(bid, set()) - disebut)

# =========================================================
# INGESTION
# =========================================================

COLUMN_ALIASES = {
    "angkatan":    ["angkatan", "alumni dari angkatan", "tahun angkatan", "tahun lulus"],
    "prodi":       ["program studi", "prodi", "program studi apa"],
    "bidang":      ["bidang pekerjaan", "pekerjaan", "bidang"],
    "waktu":       ["waktu tunggu", "berapa bulan", "bulan waktu tunggu"],
    "hard_skill":  ["hard skill", "hard skill apa saja"],
    "soft_skill":  ["soft skill", "soft skill apa saja"],
    "sertifikasi": ["sertifikasi"],
    "kompetisi":   ["kompetisi", "lomba"],
    "proyek":      ["proyek", "project"],
    "status":      ["sesuai", "kesesuaian"],
    "saran":       ["saran"],
}


def _pick(row: dict, keys: list[str]):
    norm = {normalizer.normalize_for_lookup(str(k)): v for k, v in row.items()}
    for k in keys:
        kn = normalizer.normalize_for_lookup(k)
        for rk, rv in norm.items():
            if kn in rk:
                return rv
    return None


def ingest_row(
    row: dict,
    skill_state: list[dict],
    pencapaian_state: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    alias_map: dict[str, str],
    resolutions_log: list[dict],
) -> dict:
    """
    Konversi 1 baris GForm → record responden denormalized.

    resolutions_log: list eksternal untuk audit (diisi hasil resolve_*).
    """
    # --- prodi ---
    prodi_res = normalizer.resolve_prodi(
        _pick(row, COLUMN_ALIASES["prodi"]), prodi_state, alias_map
    )
    resolutions_log.append(prodi_res)
    if prodi_res["prodi_id"] is None:
        raise ValueError("Prodi kosong / tidak valid")

    # --- bidang ---
    bidang_res = normalizer.resolve_bidang(
        _pick(row, COLUMN_ALIASES["bidang"]), bidang_state, alias_map
    )
    resolutions_log.append(bidang_res)
    if bidang_res["bidang_id"] is None:
        raise ValueError("Bidang kosong / tidak valid")

    # --- hard skill ---
    hard_ids: list[int] = []
    for raw_item in split_multi_value(_pick(row, COLUMN_ALIASES["hard_skill"])):
        res = normalizer.resolve_skill(raw_item, "hard", skill_state, alias_map)
        resolutions_log.append(res)
        if res["skill_id"] and res["skill_id"] not in hard_ids:
            hard_ids.append(res["skill_id"])

    # --- soft skill ---
    soft_ids: list[int] = []
    for name in split_multi_value(_pick(row, COLUMN_ALIASES["soft_skill"])):
        res = normalizer.resolve_skill(name, "soft", skill_state, alias_map)
        resolutions_log.append(res)
        if res["skill_id"] and res["skill_id"] not in soft_ids:
            soft_ids.append(res["skill_id"])

    # --- pencapaian ---
    def _resolve_pencapaian_list(raw, jenis):
        ids: list[int] = []
        for name in split_multi_value(raw):
            res = normalizer.resolve_pencapaian(name, jenis, pencapaian_state, alias_map)
            resolutions_log.append(res)
            if res["pencapaian_id"] and res["pencapaian_id"] not in ids:
                ids.append(res["pencapaian_id"])
        return ids

    sert_ids = _resolve_pencapaian_list(_pick(row, COLUMN_ALIASES["sertifikasi"]), "sertifikasi")
    komp_ids = _resolve_pencapaian_list(_pick(row, COLUMN_ALIASES["kompetisi"]), "kompetisi")
    proy_ids = _resolve_pencapaian_list(_pick(row, COLUMN_ALIASES["proyek"]), "proyek")

    return {
        "angkatan": int(_pick(row, COLUMN_ALIASES["angkatan"]) or 0),
        "prodi_id": prodi_res["prodi_id"],
        "bidang_id": bidang_res["bidang_id"],
        "waktu_kerja_pertama_bulan": parse_waktu(_pick(row, COLUMN_ALIASES["waktu"])),
        "status_kesesuaian": normalize_status(_pick(row, COLUMN_ALIASES["status"])),
        "saran_mahasiswa": str(_pick(row, COLUMN_ALIASES["saran"]) or "").strip(),
        "skill_dibutuhkan_hard": hard_ids,
        "skill_dibutuhkan_soft": soft_ids,
        "skill_gap": [],
        "pencapaian_sertifikasi": sert_ids,
        "pencapaian_kompetisi": komp_ids,
        "pencapaian_proyek": proy_ids,
    }


def ingest_sheet(
    rows: list[dict],
    skill_state: list[dict],
    pencapaian_state: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    alias_map: dict[str, str],
) -> tuple[list[dict], dict]:
    """
    Proses semua baris. Return (responden_list, summary).

    Efek samping:
    - skill_state, pencapaian_state, prodi_state, bidang_state, alias_map
      MUTABLE (ditambah entitas/alias baru).
    """
    responden: list[dict] = []
    resolutions_log: list[dict] = []
    skipped = 0
    errors: list[str] = []

    for i, row in enumerate(rows, start=1):
        try:
            rec = ingest_row(
                row, skill_state, pencapaian_state, prodi_state, bidang_state,
                alias_map, resolutions_log,
            )
            responden.append(rec)
        except Exception as e:
            skipped += 1
            msg = f"baris {i}: {e}"
            errors.append(msg)
            print(f"[ingest] dilewati — {msg}")

    # turunkan skill gap setelah semua baris masuk
    derive_skill_gap(
        responden,
        threshold=0.5,
        min_responden=5,
        bidang_state=bidang_state,
    )

    # laporan normalisasi
    report = normalizer.build_normalization_report(resolutions_log)

    summary = {
        "jumlah_baris": len(rows),
        "jumlah_diproses": len(responden),
        "jumlah_dilewati": skipped,
        "errors": errors[:20],                       # batasi 20 untuk ringkas
        "skill_gap_dihitung": sum(1 for r in responden if r.get("skill_gap")),
        "normalisasi": {
            "total_resolusi": report["total"],
            "baru": report["baru"],
            "alias": report["alias"],
            "exact": report["exact"],
            "fuzzy": report["fuzzy"],
            "kosong": report["kosong"],
            "detail_baru": report["detail_baru"][:20],
            "detail_fuzzy": report["detail_fuzzy"][:20],
        },
        "total_skill_master": len(skill_state),
        "total_pencapaian_master": len(pencapaian_state),
        "total_prodi_master": len(prodi_state),
        "total_bidang_master": len(bidang_state),
        "total_alias": len(alias_map),
    }
    return responden, summary


def ingest_excel(
    file_bytes: bytes,
    skill_state: list[dict],
    pencapaian_state: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    alias_map: dict[str, str],
) -> tuple[list[dict], dict]:
    """Entry point: bytes Excel → (responden, summary)."""
    df = pd.read_excel(io.BytesIO(file_bytes))
    rows = df.to_dict(orient="records")
    return ingest_sheet(rows, skill_state, pencapaian_state, prodi_state, bidang_state, alias_map)


def _file_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def _normalize_for_dedup(val: str) -> str:
    return re.sub(r"\s+", " ", str(val or "")).strip().lower()


def _record_fingerprint(rec: dict) -> tuple:
    """Canonical fingerprint dari record responden yang sudah dinormalisasi."""
    return (
        rec["angkatan"],
        rec["prodi_id"],
        rec["bidang_id"],
        rec["waktu_kerja_pertama_bulan"],
        rec["status_kesesuaian"],
        _normalize_for_dedup(rec["saran_mahasiswa"]),
        tuple(sorted(rec["skill_dibutuhkan_hard"])),
        tuple(sorted(rec["skill_dibutuhkan_soft"])),
        tuple(sorted(rec["pencapaian_sertifikasi"])),
        tuple(sorted(rec["pencapaian_kompetisi"])),
        tuple(sorted(rec["pencapaian_proyek"])),
    )


def ingest_multiple_excel(
    files: list[tuple[str, bytes]],
    skill_state: list[dict],
    pencapaian_state: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    alias_map: dict[str, str],
    deduplicate_within_file: bool = False,
) -> tuple[list[dict], dict]:
    """Entry point multi-file: list[(filename, bytes)] → (responden, summary)."""
    if not files:
        raise ValueError("Tidak ada file yang dikirim.")

    # 1. Deteksi file duplikat persis (SHA-256) sebelum parsing
    seen_hashes: dict[str, str] = {}
    unique_files: list[tuple[int, str, bytes]] = []
    file_entries: list[dict] = []
    duplicate_files: list[dict] = []

    for idx, (filename, file_bytes) in enumerate(files):
        digest = _file_hash(file_bytes)
        if digest in seen_hashes:
            origin = seen_hashes[digest]
            duplicate_files.append({
                "filename": filename,
                "duplikat_dari": origin,
                "alasan": "Isi file identik (SHA-256 sama).",
            })
            file_entries.append({
                "type": "duplicate_file",
                "detail": {
                    "filename": filename,
                    "status": "duplikat_file",
                    "duplikat_dari": origin,
                    "jumlah_baris": 0,
                    "jumlah_diproses": 0,
                    "jumlah_duplikat": 0,
                    "jumlah_dilewati": 0,
                },
            })
            print(f"[ingest] file duplikat dilewati — {filename} (sama dengan {origin})")
            continue

        seen_hashes[digest] = filename
        unique_files.append((idx, filename, file_bytes))
        file_entries.append({
            "type": "unique_file",
            "index": idx,
        })

    # 2. Parse semua file unik dulu agar file corrupt gagal sebelum mutasi master
    parsed_files: dict[int, tuple[str, list[dict]]] = {}
    for idx, filename, file_bytes in unique_files:
        try:
            df = pd.read_excel(io.BytesIO(file_bytes))
        except Exception as e:
            raise ValueError(f"Gagal membaca file '{filename}': {e}") from e
        parsed_files[idx] = (filename, df.to_dict(orient="records"))

    # 3. Normalisasi & deteksi baris duplikat
    responden: list[dict] = []
    resolutions_log: list[dict] = []
    skipped = 0
    duplicate_rows = 0
    total_rows = 0
    errors: list[str] = []
    duplicates_detail: list[str] = []
    detail_file: list[dict] = []
    seen_fingerprints: dict[tuple, tuple[str, int]] = {}

    for entry in file_entries:
        if entry["type"] == "duplicate_file":
            detail_file.append(entry["detail"])
            continue

        filename, rows = parsed_files[entry["index"]]
        total_rows += len(rows)
        file_diproses = 0
        file_duplikat = 0
        file_dilewati = 0
        current_file_fingerprints: dict[tuple, tuple[str, int]] = {}
        matched_sources: set[str] = set()

        for i, row in enumerate(rows, start=1):
            row_resolutions: list[dict] = []
            try:
                rec = ingest_row(
                    row, skill_state, pencapaian_state, prodi_state, bidang_state,
                    alias_map, row_resolutions,
                )
            except Exception as e:
                skipped += 1
                file_dilewati += 1
                msg = f"{filename} baris {i}: {e}"
                errors.append(msg)
                print(f"[ingest] dilewati — {msg}")
                continue

            fp = _record_fingerprint(rec)
            if fp in seen_fingerprints:
                orig_file, orig_row = seen_fingerprints[fp]
                duplicate_rows += 1
                file_duplikat += 1
                matched_sources.add(orig_file)
                msg = f"{filename} baris {i}: duplikat dari {orig_file} baris {orig_row}"
                duplicates_detail.append(msg)
                print(f"[ingest] duplikat dilewati — {msg}")
                continue

            if deduplicate_within_file:
                seen_fingerprints[fp] = (filename, i)
            else:
                current_file_fingerprints.setdefault(fp, (filename, i))

            responden.append(rec)
            resolutions_log.extend(row_resolutions)
            file_diproses += 1

        if not deduplicate_within_file:
            for fp, origin in current_file_fingerprints.items():
                seen_fingerprints.setdefault(fp, origin)

        if len(rows) > 0 and file_diproses == 0 and file_duplikat == len(rows):
            status = "duplikat_konten"
        elif file_duplikat > 0:
            status = "sebagian_duplikat"
        else:
            status = "ok"

        detail_file.append({
            "filename": filename,
            "status": status,
            "duplikat_dari": ", ".join(sorted(matched_sources)) if matched_sources else None,
            "jumlah_baris": len(rows),
            "jumlah_diproses": file_diproses,
            "jumlah_duplikat": file_duplikat,
            "jumlah_dilewati": file_dilewati,
        })

    # Hitung skill_gap sekali pada data gabungan yang sudah bersih dari duplikat
    derive_skill_gap(
        responden,
        threshold=0.5,
        min_responden=5,
        bidang_state=bidang_state,
    )

    report = normalizer.build_normalization_report(resolutions_log)

    summary = {
        "ada_duplikat": bool(duplicate_files or duplicate_rows > 0),
        "jumlah_file": len(files),
        "jumlah_file_duplikat": len(duplicate_files),
        "file_duplikat": duplicate_files,
        "jumlah_baris": total_rows,
        "jumlah_diproses": len(responden),
        "jumlah_duplikat": duplicate_rows,
        "duplikat_detail": duplicates_detail[:20],
        "jumlah_dilewati": skipped,
        "errors": errors[:20],
        "detail_file": detail_file,
        "skill_gap_dihitung": sum(1 for r in responden if r.get("skill_gap")),
        "normalisasi": {
            "total_resolusi": report["total"],
            "baru": report["baru"],
            "alias": report["alias"],
            "exact": report["exact"],
            "fuzzy": report["fuzzy"],
            "kosong": report["kosong"],
            "detail_baru": report["detail_baru"][:20],
            "detail_fuzzy": report["detail_fuzzy"][:20],
        },
        "total_skill_master": len(skill_state),
        "total_pencapaian_master": len(pencapaian_state),
        "total_prodi_master": len(prodi_state),
        "total_bidang_master": len(bidang_state),
        "total_alias": len(alias_map),
    }
    return responden, summary