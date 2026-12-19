"""
normalizer.py
Algoritma normalisasi plug-and-play untuk skill, pencapaian, prodi, bidang.

Filosofi:
- TIDAK ADA konsep "pending". Semua entitas baru otomatis jadi master (approved).
- Normalisasi berlapis:
    1. Case & whitespace (lowercase, trim, collapse space)
    2. Override skill / Alias manual (teamwork → kerja tim, py → python, si → sistem informasi, ...)
    3. Fuzzy match ke master (ratio ≥ 0.9) → merge otomatis
    4. Tidak match → buat entitas BARU (approved, display name dirapikan) + tambah ke master + alias
- Semua otomatis, tanpa review manual.

Modul ini TIDAK menyimpan state. State (master & alias_map) disediakan oleh
main.py dan diteruskan sebagai parameter. Setiap resolve_* mengembalikan dict
berisi hasil + metadata agar mudah diaudit.

Dependensi: hanya stdlib (difflib, re) + pandas (untuk cek NaN).
"""

from __future__ import annotations

import re
from difflib import SequenceMatcher
from typing import Optional

import pandas as pd


# =========================================================
# KONSTANTA
# =========================================================

# Threshold fuzzy match: hanya merge kalau SANGAT mirip.
FUZZY_THRESHOLD = 0.9

# Panjang minimum untuk fuzzy match (hindari "C" vs "C++" merge).
FUZZY_MIN_LEN = 4

# Pengecualian hardcode: pasangan yang TIDAK BOLEH di-merge meski mirip.
# Key = tuple (lower_a, lower_b) yang diurutkan.
FUZZY_BLACKLIST: set[tuple[str, str]] = {
    ("c", "c++"),
    ("c", "c#"),
    ("c++", "c#"),
    ("sql", "nosql"),
    ("java", "javascript"),
    ("ai", "ai ethics"),
    ("r", "r studio"),
    ("go", "google"),
    ("react", "react native"),
}

# Alias manual awal (dapat diperluas dari master_storage.json).
# Key = lowercase teks user, value = lowercase nama master yang dituju.
DEFAULT_ALIAS: dict[str, str] = {
    # --- soft skill ---
    "teamwork": "kerja tim",
    "team work": "kerja tim",
    "kerjasama tim": "kerja tim",
    "kerjasama": "kerja tim",
    "communication": "komunikasi",
    "problem-solving": "problem solving",
    "problem solving skill": "problem solving",
    "time management": "manajemen waktu",
    "leadership": "kepemimpinan",
    "critical thinking": "berpikir kritis",
    "negosiation": "negosiasi",
    "adaptif": "adaptif & cepat belajar",
    "cepat belajar": "adaptif & cepat belajar",
    "public speaking": "komunikasi",
    "presentasi": "komunikasi",
    # --- hard skill ---
    "py": "python",
    "js": "javascript",
    "node.js": "javascript",
    "nodejs": "javascript",
    "git": "git & version control",
    "git version control": "git & version control",
    "dataviz": "data visualization",
    "data visualisation": "data visualization",
    "ml": "machine learning",
    "seo": "seo/sem",
    "sem": "seo/sem",
    "seo sem": "seo/sem",
    "powerbi": "power bi",
    "power-bi": "power bi",
    "restful api": "rest api",
    "restful": "rest api",
    "cloud": "cloud (aws/gcp)",
    "aws": "cloud (aws/gcp)",
    "gcp": "cloud (aws/gcp)",
    # --- Microsoft Office apps (terpisah: Word, Excel, PPT) ---
    "word": "word",
    "ms word": "word",
    "ms. word": "word",
    "microsoft word": "word",
    "excel": "excel",
    "ms excel": "excel",
    "ms. excel": "excel",
    "microsoft excel": "excel",
    "excel advanced": "excel",
    "advanced excel": "excel",
    "ppt": "ppt",
    "ms ppt": "ppt",
    "powerpoint": "ppt",
    "power point": "ppt",
    "ms powerpoint": "ppt",
    "ms. powerpoint": "ppt",
    "microsoft powerpoint": "ppt",
    # --- design tools → Figma ---
    "canva": "figma",
    "adobe": "figma",
    "photoshop": "figma",
    "illustrator": "figma",
    "sketch": "figma",
    # --- soft skill sinonim ---
    "teliti": "berpikir kritis",
    "kreatif": "problem solving",
    "detail oriented": "berpikir kritis",
    "analitis": "berpikir kritis",
    "analytical": "berpikir kritis",
    "manajemen konflik": "negosiasi",
    "conflict resolution": "negosiasi",
    # --- prodi (singkatan & variasi) ---
    "if": "informatika",
    "teknik informatika": "informatika",
    "informatics": "informatika",
    "si": "sistem informasi",
    "sysinfo": "sistem informasi",
    "information system": "sistem informasi",
    "information systems": "sistem informasi",
    "mb": "manajemen bisnis",
    "manajemen": "manajemen bisnis",
    "business management": "manajemen bisnis",
    "ak": "akuntansi",
    "accounting": "akuntansi",
    "dkv": "desain komunikasi visual",
    "deskomvis": "desain komunikasi visual",
    "visual communication design": "desain komunikasi visual",
    # --- bidang pekerjaan (singkatan & variasi) ---
    "se": "software engineering",
    "software engineer": "software engineering",
    "software developer": "software engineering",
    "software dev": "software engineering",
    "data": "data & analytics",
    "data analyst": "data & analytics",
    "data analytics": "data & analytics",
    "data science": "data & analytics",
    "data scientist": "data & analytics",
    "dm": "digital marketing",
    "digital marketer": "digital marketing",
    "marketing": "digital marketing",
    "fa": "finance & accounting",
    "finance": "finance & accounting",
    "accounting staff": "finance & accounting",
    "ui/ux": "ui/ux & product design",
    "ui ux": "ui/ux & product design",
    "ux": "ui/ux & product design",
    "ui": "ui/ux & product design",
    "product design": "ui/ux & product design",
    "product designer": "ui/ux & product design",
    "ux designer": "ui/ux & product design",
    "ui designer": "ui/ux & product design",
    # --- pencapaian ---
    "aws certified cloud practitioner": "aws certified cloud practitioner",
    "google analytics": "google analytics certificate",
    "excel expert": "microsoft excel expert",
    "google ux": "google ux design certificate",
    "hackathon": "hackathon nasional",
}

# Override khusus resolve_skill() agar TIDAK menimpa alias_map bersama
# (contoh: "ui/ux" tetap jadi "ui/ux & product design" untuk bidang).
_SKILL_ALIAS_OVERRIDE: dict[str, str] = {
    "ui/ux": "ui/ux",
    "ui ux": "ui/ux",
    "ui": "ui/ux",
    "ux": "ui/ux",
}

# Skill yang kurung-nya BAGIAN dari identitas (jangan di-strip ke base_key).
# "IMK (UI/UX)" adalah skill tersendiri, berbeda dari "IMK" maupun "UI/UX".
_KEEP_PARENTHETICAL_SKILLS: set[str] = {"imk (ui/ux)", "imk (ui ux)"}

# Placeholder kosong → dianggap tidak ada nilai.
PLACEHOLDER_EMPTY = {"", "-", "n/a", "na", "none", "tidak ada", "tidak", "null", "nil"}

# Token artifact sisa parsing & frasa non-skill.
_PROTECTED_ARTIFACT_RE = re.compile(r"__protected_\d+__", re.IGNORECASE)

_NOISE_PHRASES = (
    "tidak berguna",
    "tidak relevan",
    "tidak sesuai",
    "tidak nyambung",
    "tidak ada hubungan",
    "tidak terpakai",
    "tidak kepakai",
    "pekerjaan saya",
    "jurusan saya",
    "belum bekerja",
    "tidak bekerja",
)

# Skill payung Office yang diabaikan karena Word, Excel, dan PPT sudah tercatat terpisah.
_IGNORED_UMBRELLA_SKILLS = {
    "microsoft office",
    "ms office",
    "ms. office",
    "office",
    "office 365",
    "microsoft 365",
    "microsoft office 365",
    "microsoft office suite",
}

# Kata penghubung/preposisi yang dibiarkan lowercase bila bukan kata pertama
# dan berdiri sendiri (bukan bagian dari istilah bertanda '/' atau '-').
_LOWER_WORDS = {
    "dan", "atau", "di", "ke", "dari", "untuk", "pada", "yang", "dengan", "dalam", "sebagai",
    "of", "and", "or", "for", "in", "on", "to", "with", "by", "at", "as", "the", "a", "an", "vs",
}

# Pengecualian kapitalisasi tampilan (brand, akronim, istilah teknis & pajak/akuntansi).
_SPECIAL_CASES: dict[str, str] = {
    # Brand / mixed-case tech & software
    "javascript": "JavaScript",
    "typescript": "TypeScript",
    "mysql": "MySQL",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "nosql": "NoSQL",
    "graphql": "GraphQL",
    "nodejs": "Node.js",
    "node.js": "Node.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "vuejs": "Vue.js",
    "vue.js": "Vue.js",
    "reactjs": "React.js",
    "react.js": "React.js",
    "fastapi": "FastAPI",
    "pytorch": "PyTorch",
    "tensorflow": "TensorFlow",
    "numpy": "NumPy",
    "scipy": "SciPy",
    "opencv": "OpenCV",
    "github": "GitHub",
    "gitlab": "GitLab",
    "linkedin": "LinkedIn",
    "powerbi": "Power BI",
    "powerpoint": "PowerPoint",
    "quickbooks": "QuickBooks",
    "salesforce": "Salesforce",
    "devops": "DevOps",
    "devsecops": "DevSecOps",
    "jquery": "jQuery",
    "wordpress": "WordPress",
    "autocad": "AutoCAD",
    "latex": "LaTeX",
    "ios": "iOS",
    "macos": "macOS",
    ".net": ".NET",
    "asp.net": "ASP.NET",
    "vb.net": "VB.NET",
    "ecommerce": "E-Commerce",
    "e-commerce": "E-Commerce",
    "e-faktur": "e-Faktur",
    "e-spt": "e-SPT",
    "e-filing": "e-Filing",
    "pph": "PPh",
    "saas": "SaaS",
    "paas": "PaaS",
    "iaas": "IaaS",
    "2d": "2D",
    "3d": "3D",
    "b2b": "B2B",
    "b2c": "B2C",
    "c#": "C#",
    "c++": "C++",
    "scikit-learn": "scikit-learn",
    "ms": "MS",
    "phd": "PhD",
    # Acronyms
    "imk": "IMK",
    "sql": "SQL",
    "pl/sql": "PL/SQL",
    "t-sql": "T-SQL",
    "vba": "VBA",
    "vlookup": "VLOOKUP",
    "html": "HTML",
    "css": "CSS",
    "php": "PHP",
    "api": "API",
    "rest": "REST",
    "ui": "UI",
    "ux": "UX",
    "ui/ux": "UI/UX",
    "ci/cd": "CI/CD",
    "ai": "AI",
    "ml": "ML",
    "nlp": "NLP",
    "it": "IT",
    "hr": "HR",
    "hrd": "HRD",
    "erp": "ERP",
    "sap": "SAP",
    "myob": "MYOB",
    "seo": "SEO",
    "sem": "SEM",
    "smm": "SMM",
    "qa": "QA",
    "qc": "QC",
    "aws": "AWS",
    "gcp": "GCP",
    "kpi": "KPI",
    "roi": "ROI",
    "crm": "CRM",
    "bi": "BI",
    "etl": "ETL",
    "oop": "OOP",
    "mvc": "MVC",
    "jwt": "JWT",
    "http": "HTTP",
    "https": "HTTPS",
    "ssh": "SSH",
    "dns": "DNS",
    "vpn": "VPN",
    "pdf": "PDF",
    "ppt": "PPT",
    "spss": "SPSS",
    "psak": "PSAK",
    "ifrs": "IFRS",
    "gaap": "GAAP",
    "ppn": "PPN",
    "npwp": "NPWP",
    "vat": "VAT",
    "esg": "ESG",
    "iso": "ISO",
    "cpa": "CPA",
    "cma": "CMA",
    "cfa": "CFA",
    "cia": "CIA",
    "acca": "ACCA",
    "bumn": "BUMN",
    "umkm": "UMKM",
    "sdm": "SDM",
    "pr": "PR",
    "r&d": "R&D",
    "p&l": "P&L",
    "f&b": "F&B",
    "q&a": "Q&A",
    "iot": "IoT",
    "s1": "S1",
    "s2": "S2",
    "s3": "S3",
    "d3": "D3",
    "d4": "D4",
    "ii": "II",
    "iii": "III",
    "iv": "IV",
}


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
# HELPER INTERNAL: RESOLVE GENERIK
# =========================================================

def _resolve_generic(
    raw_name,
    state: list[dict],
    name_key: str,
    id_key: str,
    alias_map: dict[str, str],
    *,
    use_fuzzy: bool = True,
    extra_fields: Optional[dict] = None,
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

    # --- Lapis 1: alias ---
    alias_target = alias_map.get(key)
    if alias_target:
        target_key = normalize_for_lookup(alias_target)
        for item in state:
            if normalize_for_lookup(item[name_key]) == target_key:
                return {
                    id_key: item[id_key], name_key: item[name_key],
                    "is_new": False, "match_method": "alias",
                    "raw": raw_str, "fuzzy_ratio": None,
                }

    # --- Lapis 2: exact ---
    for item in state:
        if normalize_for_lookup(item[name_key]) == key:
            alias_map.setdefault(key, item[name_key])
            return {
                id_key: item[id_key], name_key: item[name_key],
                "is_new": False, "match_method": "exact",
                "raw": raw_str, "fuzzy_ratio": None,
            }

    # --- Lapis 3: fuzzy ---
    if use_fuzzy:
        candidates_by_key: dict[str, dict] = {
            normalize_for_lookup(item[name_key]): item for item in state
        }
        best_key, ratio = fuzzy_match(key, list(candidates_by_key.keys()))
        if best_key is not None:
            item = candidates_by_key[best_key]
            alias_map.setdefault(key, item[name_key])
            return {
                id_key: item[id_key], name_key: item[name_key],
                "is_new": False, "match_method": "fuzzy",
                "raw": raw_str, "fuzzy_ratio": round(ratio, 3),
            }

    # --- Lapis 4: baru (pakai alias_target bila ada supaya cold-start konsisten) ---
    canonical_raw = alias_target if alias_target else raw_str
    display_name = normalize_display_name(canonical_raw)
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

    # --- Lapis 1: override skill dulu, lalu alias_map (full key → base_key) ---
    is_override = False
    alias_target = _SKILL_ALIAS_OVERRIDE.get(key)
    if not alias_target and has_paren:
        alias_target = _SKILL_ALIAS_OVERRIDE.get(base_key)
    if alias_target:
        is_override = True
    else:
        alias_target = alias_map.get(key)
        if not alias_target and has_paren:
            alias_target = alias_map.get(base_key)

    if alias_target:
        target_key = normalize_for_lookup(alias_target)
        s = _match_in_state(
            lambda x: normalize_for_lookup(x["nama_skill"]) == target_key
            and x["jenis_skill"] == jenis
        )
        if s:
            if not is_override:
                alias_map.setdefault(key, s["nama_skill"])
            return {
                "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                "is_new": False, "match_method": "alias",
                "raw": raw_str, "fuzzy_ratio": None,
            }

    # --- Lapis 2 & 3: exact & fuzzy hanya dijalankan jika TIDAK ada override ---
    if not is_override:
        # --- Lapis 2: exact (full key, lalu base_key jika sudah ada di master) ---
        for candidate_key in ((key, base_key) if has_paren else (key,)):
            s = _match_in_state(
                lambda x: normalize_for_lookup(x["nama_skill"]) == candidate_key
                and x["jenis_skill"] == jenis
            )
            if s:
                alias_map.setdefault(key, s["nama_skill"])
                return {
                    "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                    "is_new": False, "match_method": "exact",
                    "raw": raw_str, "fuzzy_ratio": None,
                }

        # --- Lapis 3: fuzzy (hanya dalam jenis yang sama) ---
        candidates = {
            normalize_for_lookup(x["nama_skill"]): x
            for x in skill_state if x["jenis_skill"] == jenis
        }
        match_key = base_key if has_paren else key
        best_key, ratio = fuzzy_match(match_key, list(candidates.keys()))
        if best_key is not None:
            s = candidates[best_key]
            alias_map.setdefault(key, s["nama_skill"])
            return {
                "skill_id": s["skill_id"], "nama_skill": s["nama_skill"],
                "is_new": False, "match_method": "fuzzy",
                "raw": raw_str, "fuzzy_ratio": round(ratio, 3),
            }

    # --- Lapis 4: baru (pakai alias_target bila ada supaya cold-start konsisten) ---
    canonical_raw = alias_target if alias_target else raw_str
    display_name = normalize_display_name(canonical_raw)
    new_id = max([s["skill_id"] for s in skill_state] + [0]) + 1
    new_skill = {
        "skill_id": new_id,
        "nama_skill": display_name,
        "jenis_skill": jenis,
        "status": "approved",
        "dibuat_dari": [raw_str],
    }
    skill_state.append(new_skill)
    if not is_override:
        alias_map.setdefault(key, display_name)
        if alias_target:
            alias_map.setdefault(normalize_for_lookup(alias_target), display_name)

    return {
        "skill_id": new_id, "nama_skill": display_name,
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

    # --- alias ---
    alias_target = alias_map.get(key)
    if alias_target:
        target_key = normalize_for_lookup(alias_target)
        for p in pencapaian_state:
            if normalize_for_lookup(p["nama_pencapaian"]) == target_key and p["jenis"] == jenis:
                return {
                    "pencapaian_id": p["pencapaian_id"], "nama_pencapaian": p["nama_pencapaian"],
                    "is_new": False, "match_method": "alias", "raw": raw_str,
                }

    # --- exact ---
    for p in pencapaian_state:
        if normalize_for_lookup(p["nama_pencapaian"]) == key and p["jenis"] == jenis:
            alias_map.setdefault(key, p["nama_pencapaian"])
            return {
                "pencapaian_id": p["pencapaian_id"], "nama_pencapaian": p["nama_pencapaian"],
                "is_new": False, "match_method": "exact", "raw": raw_str,
            }

    # --- baru (pakai alias_target bila ada supaya cold-start konsisten) ---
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
    alias_map.setdefault(key, display_name)
    if alias_target:
        alias_map.setdefault(normalize_for_lookup(alias_target), display_name)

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
    """Resolve 1 nama prodi → prodi_id. Auto-insert jika baru."""
    return _resolve_generic(
        raw_name,
        prodi_state,
        name_key="nama_prodi",
        id_key="prodi_id",
        alias_map=alias_map,
        use_fuzzy=True,
    )


# =========================================================
# RESOLVE: BIDANG
# =========================================================

def resolve_bidang(
    raw_name,
    bidang_state: list[dict],
    alias_map: dict[str, str],
) -> dict:
    """Resolve 1 nama bidang pekerjaan → bidang_id. Auto-insert jika baru."""
    return _resolve_generic(
        raw_name,
        bidang_state,
        name_key="nama_bidang",
        id_key="bidang_id",
        alias_map=alias_map,
        use_fuzzy=True,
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