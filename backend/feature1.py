"""
feature1.py
Service agregasi untuk fitur "Peta Kompetensi Dunia Kerja".

Modul ini TIDAK menyimpan state sendiri dan TIDAK merender apa pun.
Semua fungsi menerima state (responden, skill, pencapaian, prodi, bidang)
dari main.py, lalu mengembalikan struktur dict yang siap dikirim via SSE
atau dibaca endpoint REST fallback.

Schema responden (denormalized, tanpa responden_id):
{
    "angkatan": int,
    "prodi_id": int,
    "bidang_id": int,
    "waktu_kerja_pertama_bulan": int,
    "status_kesesuaian": "sesuai" | "sebagian sesuai" | "tidak sesuai",
    "saran_mahasiswa": str,
    "skill_dibutuhkan_hard": [skill_id, ...],
    "skill_dibutuhkan_soft": [skill_id, ...],
    "pencapaian_sertifikasi": [pencapaian_id, ...],
    "pencapaian_kompetisi":   [pencapaian_id, ...],
    "pencapaian_proyek":      [pencapaian_id, ...],
}
"""

import re
from collections import Counter, defaultdict


# =========================================================
# KONSTANTA KLASIFIKASI KESESUAIAN
# =========================================================

_EXCLUDED_BIDANG_EXACT = {
    "",
    "-",
    "belum bekerja",
    "tidak bekerja",
    "tidak ada",
    "none",
    "n/a",
    "na",
    "tidak diketahui",
    "fresh graduate",
    "unemployed",
}

_EXCLUDED_BIDANG_PATTERNS = (
    "belum bekerja",
    "belum kerja",
    "tidak bekerja",
    "mencari kerja",
    "mencari pekerjaan",
    "belum dapat kerja",
    "belum mendapat kerja",
    "belum mendapatkan pekerjaan",
    "melanjutkan studi",
    "studi lanjut",
)

_VALID_STATUS = {"sesuai", "sebagian sesuai", "tidak sesuai"}


# =========================================================
# HELPER INTERNAL
# =========================================================

def _skill_map(skill_state: list[dict]) -> dict[int, dict]:
    return {s["skill_id"]: s for s in skill_state}


def _pencapaian_map(pencapaian_state: list[dict]) -> dict[int, dict]:
    return {p["pencapaian_id"]: p for p in pencapaian_state}


def _prodi_map(prodi_state: list[dict]) -> dict[int, str]:
    return {p["prodi_id"]: p["nama_prodi"] for p in prodi_state}


def _bidang_map(bidang_state: list[dict]) -> dict[int, str]:
    return {b["bidang_id"]: b["nama_bidang"] for b in bidang_state}


def _norm(value) -> str:
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value).strip().lower())


def _is_excluded_bidang(bidang: str) -> bool:
    label = _norm(bidang)
    if label in _EXCLUDED_BIDANG_EXACT:
        return True
    return any(p in label for p in _EXCLUDED_BIDANG_PATTERNS)

# =========================================================
# AGREGASI PER BIDANG
# =========================================================

def top_hard_skills_per_bidang(
    responden: list[dict],
    skill_state: list[dict],
    bidang_state: list[dict],
    top_n: int = 5,
) -> dict[str, list[dict]]:
    """Top N hard skill yang dibutuhkan, per bidang pekerjaan."""
    skill_map = _skill_map(skill_state)
    result: dict[str, list[dict]] = {}

    for b in bidang_state:
        if _is_excluded_bidang(b.get("nama_bidang", "")):
            continue
        counter: Counter[str] = Counter()
        for r in responden:
            if r["bidang_id"] != b["bidang_id"]:
                continue
            for sid in r.get("skill_dibutuhkan_hard", []):
                s = skill_map.get(sid)
                if s and s["jenis_skill"] == "hard":
                    counter[s["nama_skill"]] += 1
        result[b["nama_bidang"]] = [
            {"skill": nama, "jumlah": jml} for nama, jml in counter.most_common(top_n)
        ]

    return result


def top_soft_skills_per_bidang(
    responden: list[dict],
    skill_state: list[dict],
    bidang_state: list[dict],
    top_n: int = 5,
) -> dict[str, list[dict]]:
    """Top N soft skill yang dibutuhkan, per bidang pekerjaan."""
    skill_map = _skill_map(skill_state)
    result: dict[str, list[dict]] = {}

    for b in bidang_state:
        if _is_excluded_bidang(b.get("nama_bidang", "")):
            continue
        counter: Counter[str] = Counter()
        for r in responden:
            if r["bidang_id"] != b["bidang_id"]:
                continue
            for sid in r.get("skill_dibutuhkan_soft", []):
                s = skill_map.get(sid)
                if s and s["jenis_skill"] == "soft":
                    counter[s["nama_skill"]] += 1
        result[b["nama_bidang"]] = [
            {"skill": nama, "jumlah": jml} for nama, jml in counter.most_common(top_n)
        ]

    return result


def sertifikasi_per_bidang(
    responden: list[dict],
    pencapaian_state: list[dict],
    bidang_state: list[dict],
    top_n: int = 3,
) -> dict[str, list[dict]]:
    """Top N sertifikasi paling sering dimiliki alumni, per bidang."""
    p_map = _pencapaian_map(pencapaian_state)
    result: dict[str, list[dict]] = {}

    for b in bidang_state:
        if _is_excluded_bidang(b.get("nama_bidang", "")):
            continue
        counter: Counter[str] = Counter()
        for r in responden:
            if r["bidang_id"] != b["bidang_id"]:
                continue
            for pid in r.get("pencapaian_sertifikasi", []):
                p = p_map.get(pid)
                if p and p["jenis"] == "sertifikasi":
                    counter[p["nama_pencapaian"]] += 1
        result[b["nama_bidang"]] = [
            {"sertifikasi": nama, "jumlah": jml} for nama, jml in counter.most_common(top_n)
        ]

    return result


def matriks_prodi_bidang(
    responden: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
) -> dict[str, dict[str, int]]:
    """Matriks jumlah alumni: Prodi (baris) × Bidang (kolom)."""
    prodi_map = _prodi_map(prodi_state)
    bidang_map = _bidang_map(bidang_state)

    matrix: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in responden:
        nama_prodi = prodi_map.get(r["prodi_id"], "Tidak diketahui")
        nama_bidang = bidang_map.get(r["bidang_id"], "Tidak diketahui")
        matrix[nama_prodi][nama_bidang] += 1

    return {p: dict(row) for p, row in matrix.items()}


def kesesuaian_dari_matrix(
    matrix: dict[str, dict[str, int]],
    responden: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    partial_mode: str = "neutral",  # "neutral" | "strict" | "inclusive"
) -> dict[str, int]:
    """
    Klasifikasi otomatis tiap sel (Prodi, Bidang) dari matrix via cell_consensus.
    "Belum Bekerja" tetap tampil di matrix, namun dikecualikan dari perhitungan ini.
    Menggunakan total `observed` per sel agar seluruh responden dalam sel yang
    sudah dinilai tetap terhitung penuh (bobot 0.5 hanya untuk menentukan True/False).

    Return strictly: {"true": int, "false": int}.
    """
    if partial_mode not in ("neutral", "strict", "inclusive"):
        raise ValueError(f"partial_mode tidak dikenal: {partial_mode}")

    clean_matrix: dict[str, dict[str, int]] = {}
    for prodi, bidang_counts in matrix.items():
        if _norm(prodi) in ("", "tidak diketahui"):
            continue
        filtered = {
            bidang: count
            for bidang, count in bidang_counts.items()
            if count > 0
            and _norm(bidang) not in ("", "tidak diketahui")
            and not _is_excluded_bidang(bidang)
        }
        if filtered:
            clean_matrix[prodi] = filtered

    prodi_map = _prodi_map(prodi_state)
    bidang_map = _bidang_map(bidang_state)
    cell_statuses: dict[tuple[str, str], list[str]] = defaultdict(list)

    for r in responden:
        prodi = prodi_map.get(r.get("prodi_id"))
        bidang = bidang_map.get(r.get("bidang_id"))
        if (
            not prodi
            or not bidang
            or _norm(prodi) in ("", "tidak diketahui")
            or _is_excluded_bidang(bidang)
        ):
            continue
        status = _norm(r.get("status_kesesuaian"))
        if status in _VALID_STATUS:
            cell_statuses[(prodi, bidang)].append(status)

    true_count = 0
    false_count = 0

    for prodi, row in clean_matrix.items():
        for bidang, observed in row.items():
            statuses = cell_statuses.get((prodi, bidang), [])
            if not statuses:
                continue

            sesuai = sum(1 for s in statuses if s == "sesuai")
            sebagian = sum(1 for s in statuses if s == "sebagian sesuai")
            tidak = sum(1 for s in statuses if s == "tidak sesuai")

            if partial_mode == "neutral":
                is_true = sesuai > tidak
            elif partial_mode == "strict":
                is_true = sesuai > (sebagian + tidak)
            else:  # "inclusive"
                is_true = (sesuai + sebagian) > tidak

            if is_true:
                true_count += observed
            else:
                false_count += observed

    return {"true": true_count, "false": false_count}


# =========================================================
# ENTRY POINT UNTUK SSE / REST
# =========================================================

def get_all(
    responden: list[dict],
    skill_state: list[dict],
    pencapaian_state: list[dict],
    prodi_state: list[dict],
    bidang_state: list[dict],
    top_n: int = 5,
) -> dict:
    """
    Payload feature1 untuk SSE `init` / `feature1-update` dan REST fallback.

    ⚠️ `meta` TIDAK diisi di sini — diisi oleh main.py (meta_block).
    """
    matrix = matriks_prodi_bidang(responden, prodi_state, bidang_state)
    return {
        "hard":       top_hard_skills_per_bidang(responden, skill_state, bidang_state, top_n),
        "soft":       top_soft_skills_per_bidang(responden, skill_state, bidang_state, top_n),
        "sert":       sertifikasi_per_bidang(responden, pencapaian_state, bidang_state, 3),
        "matrix":     matrix,
        "kesesuaian": kesesuaian_dari_matrix(
            matrix,
            responden,
            prodi_state,
            bidang_state,
            partial_mode="neutral",
        ),
    }