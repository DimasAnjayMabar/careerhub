"""
normalizer.py
Algoritma normalisasi plug-and-play untuk skill, pencapaian, prodi, bidang.

Filosofi:
- TIDAK ADA konsep "pending". Semua entitas baru otomatis jadi master (approved).
- Normalisasi berlapis:
    1. Case & whitespace (lowercase, trim, collapse space)
    2. Override skill / Alias manual kategori-aman (teamwork → kerja tim, py → python, si → sistem informasi, ...)
    3. Kanonisasi ID → EN via map_to_english() (untuk skill, prodi, bidang)
    4. Pencocokan ekuivalen legacy ID → EN (tanpa fuzzy, tanpa partial) → cegah duplikat / fuzzy terbalik
    5. Fuzzy match ke master (ratio ≥ 0.9) → merge otomatis
    6. Fallback stemmer colloquial whitelisted (ngelobbyin → negosiasi, ngelead → kepemimpinan, ...)
    7. Tidak match → buat entitas BARU (approved, display name EN dirapikan) + tambah ke master + alias
- Semua otomatis, tanpa review manual.

Modul ini TIDAK menyimpan state. State (master & alias_map) disediakan oleh
main.py / upload.py dan diteruskan sebagai parameter. Setiap resolve_*
mengembalikan dict berisi hasil + metadata agar mudah diaudit.

Konstanta & mapping string dipusatkan di mapper.py (zero logic).
Addon terjemahan ID → EN (offline rule/colloquial + opsi online_mapper.py yang OFF
secara default) ditambahkan di bagian bawah tanpa mengubah signature maupun
return format fungsi yang sudah ada.

Dependensi: hanya stdlib (difflib, re) + pandas (untuk cek NaN).
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Any, Optional

import pandas as pd

from mapper import (
    BIDANG_ID_TO_EN,
    COLLOQUIAL_NASAL_RESTORE,
    COLLOQUIAL_PREFIXES,
    COLLOQUIAL_ROOT_TO_ALIAS,
    COLLOQUIAL_ROOT_TO_EN,
    COLLOQUIAL_SKIP_TOKENS,
    COLLOQUIAL_SUFFIXES,
    DEFAULT_ALIAS,
    FUZZY_BLACKLIST,
    HARD_SKILL_ID_TO_EN,
    ID_HEAD_SWAP_WORDS,
    ID_PREFIXES,
    ID_ROOT_TO_EN,
    ID_SKIP_LEAD_WORDS,
    ID_SUFFIXES,
    ID_TRAILING_MODIFIERS,
    IGNORED_UMBRELLA_SKILLS as _IGNORED_UMBRELLA_SKILLS,
    KEEP_PARENTHETICAL_SKILLS as _KEEP_PARENTHETICAL_SKILLS,
    LOWER_WORDS as _LOWER_WORDS,
    NOISE_PHRASES as _NOISE_PHRASES,
    PHRASE_ID_TO_EN,
    PLACEHOLDER_EMPTY,
    PRODI_ID_TO_EN,
    PROTECTED_ARTIFACT_PATTERN,
    SKILL_ALIAS_OVERRIDE as _SKILL_ALIAS_OVERRIDE,
    SOFT_SKILL_ID_TO_EN,
    SPECIAL_CASES as _SPECIAL_CASES,
    WORD_ID_TO_EN,
)


# =========================================================
# KONSTANTA
# =========================================================

# Threshold fuzzy match: hanya merge kalau SANGAT mirip.
FUZZY_THRESHOLD = 0.9

# Panjang minimum untuk fuzzy match (hindari "C" vs "C++" merge).
FUZZY_MIN_LEN = 4

# Token artifact sisa parsing & frasa non-skill.
_PROTECTED_ARTIFACT_RE = re.compile(PROTECTED_ARTIFACT_PATTERN, re.IGNORECASE)

# Precomputed structures for addon ID -> EN & colloquial stemming (offline-first).
_HYPHEN_AFFIX_RE = re.compile(r"^(nge|ng|ny|di)-([a-z0-9]+)$|^([a-z0-9]+)-(in|nya)$")
_PAREN_SPLIT_RE = re.compile(r"^(.+?)\s*\(([^()]+)\)$")

_CATEGORY_MAPS: dict[str, dict[str, str]] = {
    "hard": HARD_SKILL_ID_TO_EN,
    "soft": SOFT_SKILL_ID_TO_EN,
    "bidang": BIDANG_ID_TO_EN,
    "prodi": PRODI_ID_TO_EN,
}

_ALL_EXACT_EN_MAPS: tuple[dict[str, str], ...] = (
    HARD_SKILL_ID_TO_EN,
    SOFT_SKILL_ID_TO_EN,
    BIDANG_ID_TO_EN,
    PRODI_ID_TO_EN,
    PHRASE_ID_TO_EN,
)

_PHRASE_SORTED: list[tuple[str, str]] = sorted(
    PHRASE_ID_TO_EN.items(), key=lambda kv: len(kv[0]), reverse=True
)

# Kata yang tidak boleh di-stem secara formal karena makna leksikalnya berbeda
# (contoh: "teratur" != "ter-" + "atur"/"management").
_FORMAL_STEM_SKIP: frozenset[str] = frozenset({
    "teratur",
})

# Kata dasar / peran berdiri sendiri yang sudah tercantum di ID_ROOT_TO_EN mapper.py
# (mencegah "pengawas" ter-stem jadi "supervision" atau "perancang" jadi "design",
# serta mengaktifkan kata tanpa imbuhan seperti "kontraktor", "arsitek", "guru").
_STANDALONE_ID_ROOTS: frozenset[str] = frozenset({
    "arsitek",
    "berwirausaha",
    "dosen",
    "guru",
    "interior",
    "kontraktor",
    "lapangan",
    "material",
    "mekanik",
    "pengawas",
    "pengusaha",
    "perancang",
    "staff",
    "teknisi",
    "wiraswasta",
})

# Konjungsi / preposisi yang melarang pembalikan urutan kata (head-noun swap).
_NO_SWAP_TOKENS: frozenset[str] = frozenset({
    "dan", "atau", "&", "/", "di", "ke", "dari", "untuk", "dengan",
    "pada", "dalam", "sebagai", "tentang", "serta", "yang",
    "and", "or", "in", "on", "to", "for", "with", "of", "at", "by", "as",
})


# =========================================================
# UTIL: NORMALISASI DASAR & TAMPILAN
# =========================================================

def normalize_for_lookup(name) -> str:
    """lowercase, trim, collapse whitespace."""
    if name is None:
        return ""
    if isinstance(name, float) and pd.isna(name):
        return ""
    s = str(name).strip().lower()
    s = re.sub(r"\s+", " ", s)
    return s


def _canon_set(mapping: dict[str, str]) -> frozenset[str]:
    out: set[str] = set()
    for k, v in mapping.items():
        nk = normalize_for_lookup(k)
        nv = normalize_for_lookup(v)
        if nk:
            out.add(nk)
        if nv:
            out.add(nv)
    return frozenset(out)


# Himpunan kanonik per kategori untuk mencegah kontaminasi lintas kategori pada alias_map datar.
_BIDANG_CANON: frozenset[str] = _canon_set(BIDANG_ID_TO_EN)
_PRODI_CANON: frozenset[str] = _canon_set(PRODI_ID_TO_EN)
_HARD_CANON: frozenset[str] = _canon_set(HARD_SKILL_ID_TO_EN)
_SOFT_CANON: frozenset[str] = _canon_set(SOFT_SKILL_ID_TO_EN)
_SKILL_CANON: frozenset[str] = _HARD_CANON | _SOFT_CANON


def _strip_parenthetical(text: str) -> str:
    """Hapus isi dalam kurung, mis. 'microsoft office (excel, word, dll)' → 'microsoft office'."""
    stripped = re.sub(r"\s*\([^)]*\)", "", text)
    return re.sub(r"\s+", " ", stripped).strip()


def _format_atom(atom: str, *, allow_lower: bool) -> str:
    if not atom:
        return atom

    lower = atom.lower()
    if lower in _SPECIAL_CASES:
        return _SPECIAL_CASES[lower]

    if allow_lower and lower in _LOWER_WORDS:
        return lower

    # Pertahankan mixed-case yang disengaja (mis. FastAPI, HubSpot)
    if not atom.islower() and not atom.isupper():
        return atom

    # Kapitalkan huruf alfabet pertama (aman untuk apostrof seperti master's → Master's)
    chars = list(lower)
    for i, ch in enumerate(chars):
        if ch.isalpha():
            chars[i] = ch.upper()
            break
    return "".join(chars)


def _format_token(token: str, *, is_first: bool) -> str:
    m = re.match(r'^([(\[{"“‘]*)(.*?)([)\]}"”’.,;:!?]*)$', token)
    lead, core, trail = m.groups() if m else ("", token, "")
    if not core:
        return token

    lower_core = core.lower()
    if lower_core in _SPECIAL_CASES:
        return f"{lead}{_SPECIAL_CASES[lower_core]}{trail}"

    slash_parts = re.split(r"(/)", core)
    out: list[str] = []
    for s_part in slash_parts:
        if s_part == "/":
            out.append(s_part)
            continue
        if s_part.lower() in _SPECIAL_CASES:
            out.append(_SPECIAL_CASES[s_part.lower()])
            continue

        hyphen_parts = re.split(r"(-)", s_part)
        # Hanya lowercase preposisi jika berdiri sendiri (hindari "brevet a/B" atau "on-Page")
        allow_lower = (not is_first) and len(slash_parts) == 1 and len(hyphen_parts) == 1
        for h_part in hyphen_parts:
            if h_part == "-":
                out.append(h_part)
            else:
                out.append(_format_atom(h_part, allow_lower=allow_lower))

    return f"{lead}{''.join(out)}{trail}"


def normalize_display_name(name) -> str:
    """Rapikan kapitalisasi nama master data untuk tampilan UI."""
    if name is None:
        return ""
    if isinstance(name, float) and pd.isna(name):
        return ""
    cleaned = re.sub(r"\s+", " ", str(name)).strip()
    if not cleaned:
        return ""
    tokens = cleaned.split(" ")
    return " ".join(_format_token(tok, is_first=(i == 0)) for i, tok in enumerate(tokens))


def is_placeholder(name) -> bool:
    """Cek apakah teks termasuk placeholder kosong."""
    return normalize_for_lookup(name) in PLACEHOLDER_EMPTY


def is_corrupted_token(name) -> bool:
    """True jika mengandung sisa token internal seperti __Protected_0__."""
    return bool(_PROTECTED_ARTIFACT_RE.search(normalize_for_lookup(name)))


def is_noise_skill(name, max_words: int = 6) -> bool:
    """True jika teks skill berupa artifact, kalimat keluhan, payung Office, atau terlalu panjang."""
    key = normalize_for_lookup(name)
    if key in PLACEHOLDER_EMPTY or is_corrupted_token(key):
        return True
    if any(phrase in key for phrase in _NOISE_PHRASES):
        return True
    base = (_strip_parenthetical(key) or key).rstrip(".,;:!?").strip()
    if base in _IGNORED_UMBRELLA_SKILLS:
        return True
    return len(base.split()) > max_words


# =========================================================
# UTIL: FUZZY MATCH
# =========================================================

def _ratio(a: str, b: str) -> float:
    """SequenceMatcher ratio (0..1)."""
    return SequenceMatcher(None, a, b).ratio()


def _is_blacklisted(a: str, b: str) -> bool:
    """Cek apakah pasangan (a, b) ada di blacklist fuzzy."""
    pair = tuple(sorted((a.lower(), b.lower())))
    return pair in FUZZY_BLACKLIST


def fuzzy_match(
    key: str,
    candidates: list[str],
    threshold: float = FUZZY_THRESHOLD,
) -> tuple[Optional[str], float]:
    """
    Cari kandidat paling mirip dengan `key` (keduanya sudah lowercase).

    Return: (best_candidate, best_ratio). best_candidate = None jika tidak
    ada yang lolos threshold / blacklist.
    """
    if len(key) < FUZZY_MIN_LEN:
        return None, 0.0

    best: Optional[str] = None
    best_ratio = 0.0

    for c in candidates:
        if len(c) < FUZZY_MIN_LEN:
            continue
        if _is_blacklisted(key, c):
            continue
        r = _ratio(key, c)
        if r > best_ratio:
            best_ratio = r
            best = c

    if best is not None and best_ratio >= threshold:
        return best, best_ratio
    return None, best_ratio


# =========================================================
# HELPER INTERNAL: FILTER ALIAS, KANONISASI EN, & RESOLVE GENERIK
# =========================================================

def _is_alias_allowed_for_category(key: str, target: str, category: str) -> bool:
    """
    Cegah alias_map datar (yang dibagi lintas prodi/bidang/skill/pencapaian)
    membelokkan entitas ke target milik kategori lain.
    """
    k = normalize_for_lookup(key)
    t = normalize_for_lookup(target)
    if not t:
        return False

    if category == "pencapaian":
        # Contoh: kompetisi "UI/UX" jangan jadi "UI/UX & Product Design".
        if k in _SKILL_ALIAS_OVERRIDE:
            return False
        if t == k:
            return True
        # Izinkan alias pencapaian murni ("hackathon" -> "hackathon nasional",
        # "excel expert" -> "microsoft excel expert", dll.), tolak target bidang/prodi/skill.
        if t in (_BIDANG_CANON | _PRODI_CANON | _SKILL_CANON):
            return False
        return True

    if category in ("hard", "soft"):
        # Contoh: hard skill "Finance" jangan jadi "Finance & Accounting",
        # "Manajemen" jangan jadi "Business Management", "Data Science" jangan jadi "Data & Analytics".
        if t in (_BIDANG_CANON | _PRODI_CANON) and t not in _SKILL_CANON:
            return False
        return True

    if category == "bidang":
        # Contoh: bidang "Kreatif" jangan jadi "Problem Solving" (trait soft skill).
        if t in _SOFT_CANON and t not in _BIDANG_CANON:
            return False
        return True

    if category == "prodi":
        if t in _SOFT_CANON and t not in _PRODI_CANON:
            return False
        if t in _BIDANG_CANON and t not in _PRODI_CANON and t not in _HARD_CANON:
            return False
        return True

    return True


def _resolve_to_en_name(text: str, category: str) -> str:
    """Petakan string mentah/kanonik Indonesia ke nama tampilan bahasa Inggris."""
    en = map_to_english(text, category=category)["en"]
    return normalize_display_name(en) if en else normalize_display_name(text)


def _resolve_alias_and_en(
    raw_text: str,
    category: str,
    alias_map: dict[str, str],
    *,
    max_hops: int = 4,
) -> tuple[Optional[str], str, str, Optional[str]]:
    """
    Selesaikan rantai alias (kategori-aman & anti-cycle) + kanonisasi EN.

    Juga memeriksa alias milik source key hasil exact/fuzzy cat_map
    (contoh: "teiliti" -> fuzzy "teliti" -> alias "berpikir kritis" -> "Critical Thinking")
    dan mendukung multi-hop post-translation alias chaining.

    Return: (alias_target_terakhir, en_display, en_key, matched_source_key)
    """
    raw_key = normalize_for_lookup(raw_text)
    visited: set[str] = {raw_key}
    current_source = raw_text
    current_key = raw_key
    alias_target: Optional[str] = None
    matched_source_key: Optional[str] = None

    for _ in range(max_hops):
        # 1. Alias langsung untuk current_key (harus lolos filter kategori)
        direct_alias = alias_map.get(current_key)
        if direct_alias and _is_alias_allowed_for_category(current_key, direct_alias, category):
            next_key = normalize_for_lookup(direct_alias)
            if next_key and next_key not in visited:
                visited.add(next_key)
                alias_target = direct_alias
                current_source = direct_alias
                current_key = next_key
                continue

        # 2. Translasi ke EN (menyimpan matched_key dari exact/fuzzy cat_map)
        detail = _map_to_english_internal(current_source, category=category)
        en_display = (
            normalize_display_name(detail["en"])
            if detail["en"]
            else normalize_display_name(current_source)
        )
        en_key = normalize_for_lookup(en_display)
        mkey = detail.get("matched_key")
        if matched_source_key is None and mkey:
            matched_source_key = mkey

        # 2a. Jika exact/fuzzy cat_map mengenai source key yang memiliki alias kategori-valid
        #     (menutup celah "teliti" vs "teiliti" -> keduanya jadi "Critical Thinking").
        if mkey and mkey != current_key and mkey not in visited:
            mk_alias = alias_map.get(mkey)
            if mk_alias and _is_alias_allowed_for_category(mkey, mk_alias, category):
                visited.add(mkey)
                next_key = normalize_for_lookup(mk_alias)
                if next_key and next_key not in visited:
                    visited.add(next_key)
                    alias_target = mk_alias
                    current_source = mk_alias
                    current_key = next_key
                    continue

        # 2b. Cek ulang alias setelah terjemahan EN
        #     (contoh: "ilmu data" -> "data science" -> "data & analytics",
        #              "excel lanjutan" -> "advanced excel" -> "excel").
        if en_key and en_key != current_key and en_key not in visited:
            post_alias = alias_map.get(en_key)
            if post_alias and _is_alias_allowed_for_category(en_key, post_alias, category):
                visited.add(en_key)
                next_key = normalize_for_lookup(post_alias)
                if next_key and next_key not in visited:
                    visited.add(next_key)
                    alias_target = post_alias
                    current_source = post_alias
                    current_key = next_key
                    continue

        return alias_target, en_display, en_key, matched_source_key

    detail = _map_to_english_internal(current_source, category=category)
    en_display = (
        normalize_display_name(detail["en"])
        if detail["en"]
        else normalize_display_name(current_source)
    )
    en_key = normalize_for_lookup(en_display)
    return alias_target, en_display, en_key, matched_source_key


def _find_legacy_en_match(
    state: list[dict],
    name_key: str,
    target_en_key: str,
    category: str,
    alias_map: dict[str, str],
    *,
    jenis: Optional[str] = None,
    jenis_key: Optional[str] = None,
) -> Optional[dict]:
    """
    Cari entitas legacy berbahasa Indonesia/campuran yang terjemahan EN ketatnya
    (tanpa fuzzy, tanpa partial) sama persis dengan `target_en_key`.
    Contoh: "ERP Sistem" -> rule("ERP System", untranslated=[]) == "erp system".
    Mencegah fuzzy match terbalik (EN -> ID) sekaligus menghindari ID duplikat.
    """
    if not target_en_key:
        return None
    for item in state:
        if jenis is not None and jenis_key and item.get(jenis_key) != jenis:
            continue
        cur_name = item.get(name_key) or ""
        cur_key = normalize_for_lookup(cur_name)
        if not cur_key or cur_key == target_en_key:
            continue

        # Jangan salah gabung bila entitas lama punya alias non-identitas ke target lain
        # (mis. "teliti" -> "berpikir kritis" jangan di-upgrade ke "Attention to Detail").
        cur_alias = alias_map.get(cur_key)
        if (
            cur_alias
            and _is_alias_allowed_for_category(cur_key, cur_alias, category)
            and normalize_for_lookup(cur_alias) != cur_key
        ):
            continue

        detail = _map_to_english_internal(
            cur_name,
            category=category,
            use_fuzzy=False,
            allow_partial=False,
        )
        if detail["method"] in ("exact", "rule") and not detail["untranslated_tokens"]:
            if normalize_for_lookup(detail["en"]) == target_en_key:
                return item
    return None


def _upgrade_legacy_item(item: dict, name_key: str, new_display: str) -> None:
    """Perbarui nama tampil entitas legacy ID -> EN tanpa mengubah ID dan tetap simpan riwayat."""
    old_name = item.get(name_key)
    if old_name and old_name != new_display:
        origins = item.get("dibuat_dari")
        if isinstance(origins, list) and old_name not in origins:
            origins.append(old_name)
        item[name_key] = new_display


def _resolve_generic(
    raw_name,
    state: list[dict],
    name_key: str,
    id_key: str,
    alias_map: dict[str, str],
    *,
    use_fuzzy: bool = True,
    extra_fields: Optional[dict] = None,
    translate_category: Optional[str] = None,
) -> dict:
    """
    Resolver generik untuk entitas dengan pola {id_key, name_key, ...}.

    Return dict seragam:
    {
        "<id_key>": int | None,
        "<name_key>": str | None,
        "is_new": bool,
        "match_method": "alias" | "exact" | "fuzzy" | "new" | "empty",
        "raw": str,
        "fuzzy_ratio": float | None,
    }
    """
    def _empty():
        return {
            id_key: None, name_key: None, "is_new": False,
            "match_method": "empty", "raw": str(raw_name), "fuzzy_ratio": None,
        }

    if is_placeholder(raw_name) or is_corrupted_token(raw_name):
        return _empty()

    raw_str = str(raw_name).strip()
    key = normalize_for_lookup(raw_str)

    # --- Lapis 1: rantai alias kategori-aman + kanonisasi EN ---
    if translate_category:
        alias_target, en_display, en_key, _ = _resolve_alias_and_en(
            raw_str, translate_category, alias_map
        )
        exact_key = en_key if en_key else key
        display_name = en_display if en_display else normalize_display_name(alias_target or raw_str)
    else:
        alias_target = None
        current_key = key
        visited = {key}
        for _ in range(4):
            cand = alias_map.get(current_key)
            if not cand:
                break
            nk = normalize_for_lookup(cand)
            if not nk or nk in visited:
                break
            visited.add(nk)
            alias_target = cand
            current_key = nk
        exact_key = normalize_for_lookup(alias_target) if alias_target else key
        display_name = normalize_display_name(alias_target or raw_str)

    if alias_target:
        for item in state:
            if normalize_for_lookup(item[name_key]) == exact_key:
                alias_map.setdefault(key, item[name_key])
                return {
                    id_key: item[id_key], name_key: item[name_key],
                    "is_new": False, "match_method": "alias",
                    "raw": raw_str, "fuzzy_ratio": None,
                }

    # --- Lapis 2: exact literal (selalu pakai exact_key / hasil alias_target) ---
    for item in state:
        if normalize_for_lookup(item[name_key]) == exact_key:
            alias_map.setdefault(key, item[name_key])
            method = "exact" if exact_key == key else "alias"
            return {
                id_key: item[id_key], name_key: item[name_key],
                "is_new": False, "match_method": method,
                "raw": raw_str, "fuzzy_ratio": None,
            }

    # --- Lapis 2b: cocokkan entitas legacy ID yang translasi EN ketatnya sama ---
    if translate_category:
        legacy_item = _find_legacy_en_match(
            state, name_key, exact_key, translate_category, alias_map
        )
        if legacy_item is not None:
            _upgrade_legacy_item(legacy_item, name_key, display_name)
            alias_map.setdefault(key, legacy_item[name_key])
            return {
                id_key: legacy_item[id_key], name_key: legacy_item[name_key],
                "is_new": False, "match_method": "alias",
                "raw": raw_str, "fuzzy_ratio": None,
            }

    # --- Lapis 3: fuzzy ---
    if use_fuzzy:
        candidates_by_key: dict[str, dict] = {
            normalize_for_lookup(item[name_key]): item for item in state
        }
        best_key, ratio = fuzzy_match(exact_key, list(candidates_by_key.keys()))
        if best_key is not None:
            item = candidates_by_key[best_key]
            alias_map.setdefault(key, item[name_key])
            return {
                id_key: item[id_key], name_key: item[name_key],
                "is_new": False, "match_method": "fuzzy",
                "raw": raw_str, "fuzzy_ratio": round(ratio, 3),
            }

    # --- Lapis 4: baru (pakai hasil kanonik EN bila translate_category aktif) ---
    new_id = max([item[id_key] for item in state] + [0]) + 1
    new_item = {
        id_key: new_id,
        name_key: display_name,
        "status": "approved",
        "dibuat_dari": [raw_str],
    }
    if extra_fields:
        new_item.update(extra_fields)
    state.append(new_item)
    alias_map.setdefault(key, display_name)
    if alias_target:
        alias_map.setdefault(normalize_for_lookup(alias_target), display_name)

    return {
        id_key: new_id, name_key: display_name,
        "is_new": True, "match_method": "new",
        "raw": raw_str, "fuzzy_ratio": None,
    }


# =========================================================
# RESOLVE: SKILL
# =========================================================

def resolve_skill(
    raw_name,
    jenis: str,
    skill_state: list[dict],
    alias_map: dict[str, str],
) -> dict:
    """
    Resolve 1 nama skill → skill_id. Auto-insert jika baru.

    Catatan: `jenis` ("hard"/"soft") diperlakukan sebagai bagian dari identitas.
    Skill dengan nama sama tapi jenis beda → dianggap beda entitas.
    """
    if is_noise_skill(raw_name):
        return {
            "skill_id": None, "nama_skill": None, "is_new": False,
            "match_method": "empty", "raw": str(raw_name), "fuzzy_ratio": None,
        }

    raw_str = str(raw_name).strip()
    key = normalize_for_lookup(raw_str)
    base_key = _strip_parenthetical(key)
    has_paren = bool(base_key and base_key != key)
    if key in _KEEP_PARENTHETICAL_SKILLS:
        has_paren = False
        base_key = key

    def _match_in_state(predicate):
        for s in skill_state:
            if predicate(s):
                return s
        return None

    # --- Lapis 1: override skill dulu, lalu rantai alias kategori-aman (full key → base_key) ---
    is_override = False
    override_target = _SKILL_ALIAS_OVERRIDE.get(key)
    if not override_target and has_paren:
        override_target = _SKILL_ALIAS_OVERRIDE.get(base_key)

    if override_target:
        is_override = True
        alias_target: Optional[str] = override_target
        target_display = _resolve_to_en_name(override_target, jenis)
        target_key = normalize_for_lookup(target_display)
        full_en_key = target_key
        base_en_key = target_key

        s = _match_in_state(
            lambda x: normalize_for_lookup(x["nama_skill"]) == target_key
            and x["jenis_skill"] == jenis
        )
        if s:
            return {
                "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                "is_new": False, "match_method": "alias",
                "raw": raw_str, "fuzzy_ratio": None,
            }
    else:
        full_alias, full_en_display, full_en_key, _ = _resolve_alias_and_en(
            raw_str, jenis, alias_map
        )
        base_alias: Optional[str] = None
        base_en_key = full_en_key
        base_en_display = full_en_display
        if has_paren:
            base_alias, base_en_display, base_en_key, _ = _resolve_alias_and_en(
                base_key, jenis, alias_map
            )

        if full_alias:
            alias_target = full_alias
            target_display = full_en_display
            target_key = full_en_key
            full_en_key = target_key
            base_en_key = target_key
        elif has_paren and base_alias:
            alias_target = base_alias
            target_display = base_en_display
            target_key = base_en_key
            full_en_key = target_key
            base_en_key = target_key
        else:
            alias_target = None
            target_display = full_en_display
            target_key = full_en_key

        if alias_target:
            s = _match_in_state(
                lambda x: normalize_for_lookup(x["nama_skill"]) == target_key
                and x["jenis_skill"] == jenis
            )
            if s:
                alias_map.setdefault(key, s["nama_skill"])
                return {
                    "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                    "is_new": False, "match_method": "alias",
                    "raw": raw_str, "fuzzy_ratio": None,
                }

    # --- Lapis 2 & 3: exact, legacy ID→EN, fuzzy, & colloquial (dilewati jika override) ---
    if not is_override:
        match_key = base_key if has_paren else key
        exact_candidates = (
            (target_key,)
            if alias_target
            else ((full_en_key, base_en_key) if has_paren else (full_en_key,))
        )

        # --- Lapis 2: exact literal ---
        for candidate_key in exact_candidates:
            s = _match_in_state(
                lambda x: normalize_for_lookup(x["nama_skill"]) == candidate_key
                and x["jenis_skill"] == jenis
            )
            if s:
                alias_map.setdefault(key, s["nama_skill"])
                method = "exact" if candidate_key == key else "alias"
                return {
                    "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                    "is_new": False, "match_method": method,
                    "raw": raw_str, "fuzzy_ratio": None,
                }

        # --- Lapis 2b: cocokkan entitas legacy ID yang translasi EN ketatnya sama ---
        for candidate_key in exact_candidates:
            legacy_s = _find_legacy_en_match(
                skill_state, "nama_skill", candidate_key, jenis, alias_map,
                jenis=jenis, jenis_key="jenis_skill",
            )
            if legacy_s is not None:
                _upgrade_legacy_item(legacy_s, "nama_skill", target_display if candidate_key == target_key else normalize_display_name(candidate_key))
                alias_map.setdefault(key, legacy_s["nama_skill"])
                return {
                    "skill_id": legacy_s["skill_id"], "nama_skill": legacy_s["nama_skill"],
                    "is_new": False, "match_method": "alias",
                    "raw": raw_str, "fuzzy_ratio": None,
                }

        # --- Lapis 3: fuzzy (hanya dalam jenis yang sama; pakai target_key bila alias_target aktif) ---
        fuzzy_query = target_key if alias_target else base_en_key
        candidates = {
            normalize_for_lookup(x["nama_skill"]): x
            for x in skill_state if x["jenis_skill"] == jenis
        }
        best_key, ratio = fuzzy_match(fuzzy_query, list(candidates.keys()))
        if best_key is not None:
            s = candidates[best_key]
            alias_map.setdefault(key, s["nama_skill"])
            return {
                "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                "is_new": False, "match_method": "fuzzy",
                "raw": raw_str, "fuzzy_ratio": round(ratio, 3),
            }

        # --- Addon Lapis 3b: fallback stemmer colloquial whitelisted (hanya bila alias belum ada) ---
        if not alias_target:
            colloq_target = _stem_colloquial_to_alias(match_key)
            if colloq_target and _is_alias_allowed_for_category(match_key, colloq_target, jenis):
                alias_target = colloq_target
                _, target_display, target_key, _ = _resolve_alias_and_en(
                    colloq_target, jenis, alias_map
                )
                s = _match_in_state(
                    lambda x: normalize_for_lookup(x["nama_skill"]) == target_key
                    and x["jenis_skill"] == jenis
                )
                if s:
                    alias_map.setdefault(key, s["nama_skill"])
                    return {
                        "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                        "is_new": False, "match_method": "alias",
                        "raw": raw_str, "fuzzy_ratio": None,
                    }

    # --- Lapis 4: baru (pakai target_display hasil alias_target / kanonisasi EN) ---
    new_id = max([s["skill_id"] for s in skill_state] + [0]) + 1
    new_skill = {
        "skill_id": new_id,
        "nama_skill": target_display,
        "jenis_skill": jenis,
        "status": "approved",
        "dibuat_dari": [raw_str],
    }
    skill_state.append(new_skill)
    if not is_override:
        alias_map.setdefault(key, target_display)
        if alias_target:
            alias_map.setdefault(normalize_for_lookup(alias_target), target_display)

    return {
        "skill_id": new_id, "nama_skill": target_display,
        "is_new": True, "match_method": "new",
        "raw": raw_str, "fuzzy_ratio": None,
    }


# =========================================================
# RESOLVE: PENCAPAIAN
# =========================================================

def resolve_pencapaian(
    raw_name,
    jenis: str,
    pencapaian_state: list[dict],
    alias_map: dict[str, str],
) -> dict:
    """
    Resolve 1 nama pencapaian → pencapaian_id. Auto-insert jika baru.

    TIDAK pakai fuzzy match — pencapaian (sertifikasi/kompetisi/proyek)
    biasanya unik (mis. "Hackathon 2023" vs "Hackathon 2024" jangan di-merge).
    """
    if is_placeholder(raw_name) or is_corrupted_token(raw_name):
        return {
            "pencapaian_id": None, "nama_pencapaian": None, "is_new": False,
            "match_method": "empty", "raw": str(raw_name),
        }

    raw_str = str(raw_name).strip()
    key = normalize_for_lookup(raw_str)

    # --- alias (kategori-aman & anti-cycle) ---
    alias_target: Optional[str] = None
    current_key = key
    visited = {key}
    for _ in range(4):
        cand = alias_map.get(current_key)
        if not cand or not _is_alias_allowed_for_category(current_key, cand, "pencapaian"):
            break
        nk = normalize_for_lookup(cand)
        if not nk or nk in visited:
            break
        visited.add(nk)
        alias_target = cand
        current_key = nk

    if alias_target:
        target_key = normalize_for_lookup(alias_target)
        for p in pencapaian_state:
            if normalize_for_lookup(p["nama_pencapaian"]) == target_key and p["jenis"] == jenis:
                return {
                    "pencapaian_id": p["pencapaian_id"], "nama_pencapaian": p["nama_pencapaian"],
                    "is_new": False, "match_method": "alias", "raw": raw_str,
                }

    # --- exact ---
    exact_key = normalize_for_lookup(alias_target) if alias_target else key
    for p in pencapaian_state:
        if normalize_for_lookup(p["nama_pencapaian"]) == exact_key and p["jenis"] == jenis:
            if key not in _SKILL_ALIAS_OVERRIDE and _is_alias_allowed_for_category(key, p["nama_pencapaian"], "pencapaian"):
                alias_map.setdefault(key, p["nama_pencapaian"])
            method = "exact" if exact_key == key else "alias"
            return {
                "pencapaian_id": p["pencapaian_id"], "nama_pencapaian": p["nama_pencapaian"],
                "is_new": False, "match_method": method, "raw": raw_str,
            }

    # --- baru (pakai alias_target bila valid supaya cold-start konsisten) ---
    canonical_raw = alias_target if alias_target else raw_str
    display_name = normalize_display_name(canonical_raw)
    new_id = max([p["pencapaian_id"] for p in pencapaian_state] + [0]) + 1
    new_p = {
        "pencapaian_id": new_id,
        "nama_pencapaian": display_name,
        "jenis": jenis,
        "status": "approved",
        "dibuat_dari": [raw_str],
    }
    pencapaian_state.append(new_p)
    if key not in _SKILL_ALIAS_OVERRIDE and _is_alias_allowed_for_category(key, display_name, "pencapaian"):
        alias_map.setdefault(key, display_name)
    if alias_target:
        ak = normalize_for_lookup(alias_target)
        if ak not in _SKILL_ALIAS_OVERRIDE and _is_alias_allowed_for_category(ak, display_name, "pencapaian"):
            alias_map.setdefault(ak, display_name)

    return {
        "pencapaian_id": new_id, "nama_pencapaian": display_name,
        "is_new": True, "match_method": "new", "raw": raw_str,
    }


# =========================================================
# RESOLVE: PRODI
# =========================================================

def resolve_prodi(
    raw_name,
    prodi_state: list[dict],
    alias_map: dict[str, str],
) -> dict:
    """Resolve 1 nama prodi → prodi_id. Auto-insert jika baru (kanonik EN)."""
    return _resolve_generic(
        raw_name,
        prodi_state,
        name_key="nama_prodi",
        id_key="prodi_id",
        alias_map=alias_map,
        use_fuzzy=True,
        translate_category="prodi",
    )


# =========================================================
# RESOLVE: BIDANG
# =========================================================

def resolve_bidang(
    raw_name,
    bidang_state: list[dict],
    alias_map: dict[str, str],
) -> dict:
    """Resolve 1 nama bidang pekerjaan → bidang_id. Auto-insert jika baru (kanonik EN)."""
    return _resolve_generic(
        raw_name,
        bidang_state,
        name_key="nama_bidang",
        id_key="bidang_id",
        alias_map=alias_map,
        use_fuzzy=True,
        translate_category="bidang",
    )


# =========================================================
# AUDIT: LAPORAN NORMALISASI
# =========================================================

def build_normalization_report(resolutions: list[dict]) -> dict:
    """
    Rangkum hasil resolve untuk dilaporkan ke summary / log.

    Parameter: list hasil resolve_* (skill/pencapaian/prodi/bidang).
    Return:
    {
        "total": int,
        "baru": int,
        "alias": int,
        "exact": int,
        "fuzzy": int,
        "kosong": int,
        "detail_fuzzy": [{raw, name, ratio}, ...],
        "detail_baru": [{raw, name}, ...],
    }
    """
    report = {
        "total": 0, "baru": 0, "alias": 0, "exact": 0, "fuzzy": 0, "kosong": 0,
        "detail_fuzzy": [], "detail_baru": [],
    }
    for r in resolutions:
        report["total"] += 1
        m = r.get("match_method")
        if m == "new":
            report["baru"] += 1
            name = (
                r.get("nama_skill")
                or r.get("nama_pencapaian")
                or r.get("nama_prodi")
                or r.get("nama_bidang")
            )
            report["detail_baru"].append({"raw": r.get("raw"), "name": name})
        elif m == "alias":
            report["alias"] += 1
        elif m == "exact":
            report["exact"] += 1
        elif m == "fuzzy":
            report["fuzzy"] += 1
            name = (
                r.get("nama_skill")
                or r.get("nama_pencapaian")
                or r.get("nama_prodi")
                or r.get("nama_bidang")
            )
            report["detail_fuzzy"].append({
                "raw": r.get("raw"), "name": name, "ratio": r.get("fuzzy_ratio"),
            })
        elif m == "empty":
            report["kosong"] += 1
    return report


# =========================================================
# ADDON: COLLOQUIAL & FORMAL INDONESIAN STEMMING (WHITELISTED)
# =========================================================

def _is_known_exact_token(tok: str) -> bool:
    if tok in _SPECIAL_CASES or tok in WORD_ID_TO_EN:
        return True
    return any(tok in d for d in _ALL_EXACT_EN_MAPS)


def _colloquial_stem_candidates(token: str) -> list[str]:
    """
    Generate kandidat stem aman untuk kata informal Indonesia / code-switching
    (contoh: ngelobby → lobby, ngodingin → koding, nyusun → susun, presentasiin → presentasi).
    Caller WAJIB mencocokkan stem terhadap whitelist ketat di mapper.py.
    """
    tok = token.strip().lower()
    if (
        len(tok) < 4
        or tok in COLLOQUIAL_SKIP_TOKENS
        or tok in _FORMAL_STEM_SKIP
        or tok in _STANDALONE_ID_ROOTS
    ):
        return []

    m_hyph = _HYPHEN_AFFIX_RE.match(tok)
    if m_hyph:
        tok = "".join(g for g in m_hyph.groups() if g)

    candidates: list[str] = []
    seen: set[str] = set()

    def _add(cand: str) -> None:
        if len(cand) >= 3 and cand not in seen and cand != tok:
            seen.add(cand)
            candidates.append(cand)

    bases = [tok]
    for suf in COLLOQUIAL_SUFFIXES:
        if tok.endswith(suf) and len(tok) - len(suf) >= 3:
            stripped = tok[: -len(suf)]
            _add(stripped)
            bases.append(stripped)

    for base in bases:
        for pref in COLLOQUIAL_PREFIXES:
            if not base.startswith(pref):
                continue
            rem = base[len(pref):]
            if len(rem) < 3:
                continue
            if pref in ("n", "m") and base.endswith(("tion", "sion", "ment", "ness", "able", "ible", "ing")):
                continue
            for restore in COLLOQUIAL_NASAL_RESTORE.get(pref, ("",)):
                _add(f"{restore}{rem}")

    return candidates


def _stem_colloquial_to_en(token: str) -> Optional[str]:
    """Terjemahkan kata informal ID/EN via whitelist COLLOQUIAL_ROOT_TO_EN / ID_ROOT_TO_EN."""
    tok = token.strip().lower()
    if _is_known_exact_token(tok) or tok in _FORMAL_STEM_SKIP or tok in _STANDALONE_ID_ROOTS:
        return None
    for cand in _colloquial_stem_candidates(tok):
        if cand in COLLOQUIAL_ROOT_TO_EN:
            return COLLOQUIAL_ROOT_TO_EN[cand]
        if cand in ID_ROOT_TO_EN:
            return ID_ROOT_TO_EN[cand]
    return None


def _stem_colloquial_to_alias(token: str) -> Optional[str]:
    """Petakan kata informal yang belum terdaftar ke alias kanonik Indonesia."""
    low = normalize_for_lookup(token)
    if (
        not low
        or " " in low
        or low in COLLOQUIAL_SKIP_TOKENS
        or low in _FORMAL_STEM_SKIP
        or low in _STANDALONE_ID_ROOTS
    ):
        return None
    if _is_known_exact_token(low):
        return None
    for cand in _colloquial_stem_candidates(low):
        if cand in COLLOQUIAL_ROOT_TO_ALIAS:
            return COLLOQUIAL_ROOT_TO_ALIAS[cand]
    return None


def _stem_indonesian_to_en(token: str) -> Optional[str]:
    """Stemmer formal awalan/akhiran Indonesia yang dicek ketat ke ID_ROOT_TO_EN."""
    tok = token.strip().lower()
    if tok in _STANDALONE_ID_ROOTS and tok in ID_ROOT_TO_EN:
        return ID_ROOT_TO_EN[tok]
    if (
        len(tok) < 5
        or tok in COLLOQUIAL_SKIP_TOKENS
        or tok in _FORMAL_STEM_SKIP
        or _is_known_exact_token(tok)
    ):
        return None

    bases = [tok]
    for suf in ID_SUFFIXES:
        if tok.endswith(suf) and len(tok) - len(suf) >= 4:
            base = tok[: -len(suf)]
            if base in ID_ROOT_TO_EN:
                return ID_ROOT_TO_EN[base]
            bases.append(base)

    for base in bases:
        for pref in ID_PREFIXES:
            if not base.startswith(pref):
                continue
            rem = base[len(pref):]
            if len(rem) < 3:
                continue
            candidates = [rem]
            if pref in ("meng", "peng"):
                candidates.append("k" + rem)
            elif pref in ("meny", "peny"):
                candidates.extend(("s" + rem, "c" + rem))
            elif pref in ("men", "pen"):
                candidates.append("t" + rem)
            elif pref in ("mem", "pem"):
                candidates.append("p" + rem)
            for cand in candidates:
                if cand in ID_ROOT_TO_EN:
                    return ID_ROOT_TO_EN[cand]
    return None


# =========================================================
# ADDON: LIGHTWEIGHT ID -> EN TRANSLATION (OFFLINE-FIRST)
# =========================================================

def _translate_single_token(token: str, cat_map: dict[str, str]) -> tuple[str, bool]:
    """
    Terjemahkan 1 token di dalam frasa multi-kata.
    WORD_ID_TO_EN dicek sebelum cat_map agar "Analisis Pajak" menjadi "Tax Analysis"
    (bukan "Taxation Analysis").
    """
    low = token.lower()
    if low in _SPECIAL_CASES:
        return _SPECIAL_CASES[low], True
    if low in WORD_ID_TO_EN:
        return WORD_ID_TO_EN[low], True
    if low in cat_map:
        val = cat_map[low]
        # Hindari ekspansi rekursif / merusak frasa Inggris (mis. "detail" -> "attention to detail")
        if " " not in val or not re.search(r"\b" + re.escape(low) + r"\b", val, re.IGNORECASE):
            return val, True
    for d in _ALL_EXACT_EN_MAPS:
        if d is cat_map:
            continue
        if low in d:
            val = d[low]
            if " " not in val or not re.search(r"\b" + re.escape(low) + r"\b", val, re.IGNORECASE):
                return val, True

    if low in _STANDALONE_ID_ROOTS and low in ID_ROOT_TO_EN:
        return ID_ROOT_TO_EN[low], True

    formal = _stem_indonesian_to_en(low)
    if formal is not None:
        return formal, True

    colloq = _stem_colloquial_to_en(low)
    if colloq is not None:
        return colloq, True

    return token, False


def _translate_chunk_rule_based(chunk: str, cat_map: dict[str, str]) -> tuple[str, bool, list[str]]:
    """Terjemahkan frasa via substitusi frasa, lookup kata/stem, dan head-noun swap 2–3 token."""
    working = normalize_for_lookup(chunk)
    if not working:
        return "", False, []

    if working in PHRASE_ID_TO_EN:
        return PHRASE_ID_TO_EN[working], True, []

    replaced: dict[str, str] = {}
    any_translated = False
    for i, (id_phrase, en_phrase) in enumerate(_PHRASE_SORTED):
        if " " not in id_phrase:
            continue
        pat = re.compile(r"\b" + re.escape(id_phrase) + r"\b", re.IGNORECASE)
        if pat.search(working):
            ph = f"__PHR{i}__"
            working = pat.sub(ph, working)
            replaced[ph.lower()] = en_phrase
            any_translated = True

    raw_tokens = working.split()
    while raw_tokens and raw_tokens[0].lower() in ID_SKIP_LEAD_WORDS and len(raw_tokens) > 1:
        raw_tokens = raw_tokens[1:]
        any_translated = True

    # (low_token, en_value, is_hit, is_phrase)
    translated_tokens: list[tuple[str, str, bool, bool]] = []
    untranslated: list[str] = []

    for tok in raw_tokens:
        low = tok.lower()
        if low in replaced:
            en_val = replaced[low]
            if en_val:
                translated_tokens.append((low, en_val, True, True))
            continue
        en_val, hit = _translate_single_token(tok, cat_map)
        if hit:
            any_translated = True
            if en_val:
                translated_tokens.append((low, en_val, True, False))
        else:
            untranslated.append(tok)
            translated_tokens.append((low, tok, False, False))

    if not translated_tokens:
        return "", any_translated, untranslated

    no_connector = all(low not in _NO_SWAP_TOKENS for low, _, _, _ in translated_tokens)

    if len(translated_tokens) == 2 and no_connector:
        t0_low, t0_en, _, t0_phrase = translated_tokens[0]
        t1_low, t1_en, _, _ = translated_tokens[1]
        if (not t0_phrase and t0_low in ID_HEAD_SWAP_WORDS and t1_low not in ID_TRAILING_MODIFIERS):
            result_parts = [t1_en, t0_en]
        elif t1_low in ID_TRAILING_MODIFIERS:
            result_parts = [t1_en, t0_en]
        else:
            result_parts = [t0_en, t1_en]
    elif (
        len(translated_tokens) == 3
        and no_connector
        and all(is_hit for _, _, is_hit, _ in translated_tokens)
        and not translated_tokens[0][3]
        and (
            translated_tokens[0][0] in ID_HEAD_SWAP_WORDS
            or translated_tokens[2][0] in ID_TRAILING_MODIFIERS
        )
    ):
        result_parts = [
            translated_tokens[2][1],
            translated_tokens[1][1],
            translated_tokens[0][1],
        ]
    else:
        result_parts = [en for _, en, _, _ in translated_tokens]

    deduped: list[str] = []
    for part in result_parts:
        for w in part.split():
            if not deduped or deduped[-1].lower() != w.lower():
                deduped.append(w)

    return " ".join(deduped), any_translated, untranslated


def _map_to_english_internal(
    raw_name: str,
    category: str = "hard",
    *,
    use_fuzzy: bool = True,
    threshold: float = FUZZY_THRESHOLD,
    allow_partial: bool = False,
    online_translator: Any = None,
) -> dict[str, Any]:
    """Versi internal map_to_english() yang ikut mengembalikan matched_key."""
    raw_str = re.sub(r"\s+", " ", str(raw_name or "")).strip()
    key = normalize_for_lookup(raw_str)
    if not key:
        return {
            "raw": raw_str,
            "en": "",
            "method": "empty",
            "confidence": 0,
            "untranslated_tokens": [],
            "matched_key": None,
        }

    cat_map = _CATEGORY_MAPS.get(category, HARD_SKILL_ID_TO_EN)

    # 1. Exact category map (frasa penuh & tanda kurung verbatim lebih prioritas)
    if key in cat_map:
        return {
            "raw": raw_str,
            "en": normalize_display_name(cat_map[key]),
            "method": "exact",
            "confidence": 100,
            "untranslated_tokens": [],
            "matched_key": key,
        }

    # 2. Fuzzy category map
    if use_fuzzy and cat_map:
        matched, ratio = fuzzy_match(key, list(cat_map.keys()), threshold=threshold)
        if matched is not None:
            return {
                "raw": raw_str,
                "en": normalize_display_name(cat_map[matched]),
                "method": "fuzzy",
                "confidence": int(round(ratio * 100)),
                "untranslated_tokens": [],
                "matched_key": matched,
            }

    # 2b. Frasa dengan tanda kurung (contoh: "Analisis Data (Excel)" -> "Data Analysis (Excel)")
    #     Dijalankan setelah exact/fuzzy penuh agar "IMK (UI/UX)" tetap kena exact map terlebih dulu.
    m_paren = _PAREN_SPLIT_RE.match(raw_str)
    if m_paren:
        base_raw = m_paren.group(1).strip()
        inner_raw = m_paren.group(2).strip()
        if base_raw and inner_raw:
            base_res = _map_to_english_internal(
                base_raw,
                category=category,
                use_fuzzy=use_fuzzy,
                threshold=threshold,
                allow_partial=allow_partial,
                online_translator=None,
            )
            if base_res["method"] in ("exact", "fuzzy", "rule") and (
                allow_partial or not base_res["untranslated_tokens"]
            ):
                inner_parts: list[str] = []
                for part in inner_raw.split(","):
                    p = part.strip()
                    if not p:
                        continue
                    p_res = _map_to_english_internal(
                        p,
                        category=category,
                        use_fuzzy=False,
                        allow_partial=allow_partial,
                        online_translator=None,
                    )
                    if p_res["method"] in ("exact", "rule") and not p_res["untranslated_tokens"]:
                        inner_parts.append(p_res["en"])
                    else:
                        inner_parts.append(normalize_display_name(p))
                combined_en = f"{base_res['en']} ({', '.join(inner_parts)})" if inner_parts else base_res["en"]
                return {
                    "raw": raw_str,
                    "en": combined_en,
                    "method": base_res["method"],
                    "confidence": base_res["confidence"],
                    "untranslated_tokens": base_res["untranslated_tokens"],
                    "matched_key": base_res["matched_key"],
                }

    # 3. Rule-based + stemmer formal & colloquial whitelisted
    #    Default allow_partial=False agar tidak menghasilkan Indoglish setengah matang
    #    seperti "Guru Language" atau "Understanding Beberapa Language".
    en_rule, hit, untranslated = _translate_chunk_rule_based(key, cat_map)
    if hit and en_rule and (allow_partial or not untranslated):
        return {
            "raw": raw_str,
            "en": normalize_display_name(en_rule),
            "method": "rule",
            "confidence": 85 if not untranslated else 65,
            "untranslated_tokens": untranslated,
            "matched_key": None,
        }

    # 4. Opsional: fallback online_mapper.OnlineTranslator (HANYA jika diberikan & enabled=True)
    if online_translator is not None:
        online_en = online_translator.translate(raw_str)
        if online_en:
            return {
                "raw": raw_str,
                "en": normalize_display_name(online_en),
                "method": "online",
                "confidence": 60,
                "untranslated_tokens": [],
                "matched_key": None,
            }

    # 5. Clean passthrough
    return {
        "raw": raw_str,
        "en": normalize_display_name(raw_str),
        "method": "passthrough",
        "confidence": 0,
        "untranslated_tokens": untranslated,
        "matched_key": None,
    }


def map_to_english(
    raw_name: str,
    category: str = "hard",
    *,
    use_fuzzy: bool = True,
    threshold: float = FUZZY_THRESHOLD,
    allow_partial: bool = False,
    online_translator: Any = None,
) -> dict[str, Any]:
    """
    Petakan nama skill / prodi / bidang berbahasa Indonesia/campuran ke bahasa Inggris standar.
    Urutan lapis: exact → fuzzy → parenthetical/rule/stem/colloquial → opsi online_translator → passthrough.
    """
    detail = _map_to_english_internal(
        raw_name,
        category=category,
        use_fuzzy=use_fuzzy,
        threshold=threshold,
        allow_partial=allow_partial,
        online_translator=online_translator,
    )
    return {
        "raw": detail["raw"],
        "en": detail["en"],
        "method": detail["method"],
        "confidence": detail["confidence"],
        "untranslated_tokens": detail["untranslated_tokens"],
    }


def to_english(raw_name: str, category: str = "hard", **kwargs: Any) -> str:
    """Wrapper ringkas yang mengembalikan string bahasa Inggris hasil map_to_english()."""
    return str(map_to_english(raw_name, category=category, **kwargs)["en"])