"""
feature4.py
Service for the "Career Navigation System" feature.

Two tabs:
1. Career Explorer (read-only) -> browse skills per active career field.
2. Career Matcher (interactive) -> user picks skills, system scores fit.

Note on exploration log:
Anonymous exploration logs do NOT come from GForm. They are stored in memory
(`_LOG`, `_LOG_SKILL`) to keep this local tool simple. If persistence is needed
later, store them in a separate log_storage.json (do NOT mix with data_storage.json).
"""

from collections import Counter
from datetime import datetime
from functools import lru_cache
import re

from normalizer import is_noise_skill, normalize_for_lookup, to_english

# =========================================================
# IN-MEMORY LOG STATE
# =========================================================

_LOG: list[dict] = []          # {log_id, bidang_hasil_top1_id, skor_kecocokan_top1, created_at}
_LOG_SKILL: list[dict] = []    # {log_id, skill_id}
_LOG_NEXT_ID = 1


# =========================================================
# INTERNAL HELPERS
# =========================================================

def _skill_map(skill_state):
    return {s["skill_id"]: s for s in skill_state}


def _bidang_map(bidang_state):
    return {b["bidang_id"]: b["nama_bidang"] for b in bidang_state}


def _normalize_skill_id_set(user_skill_ids) -> set:
    """Convert iterable of skill IDs to a clean set (casts ASCII digit strings to int)."""
    out = set()
    for sid in (user_skill_ids or ()):
        if sid is None or isinstance(sid, bool):
            continue
        if isinstance(sid, str):
            s = sid.strip()
            if not s:
                continue
            out.add(int(s) if (s.isascii() and s.isdigit()) else s)
        else:
            out.add(sid)
    return out


@lru_cache(maxsize=4096)
def _cached_en_key(jenis: str, raw_key: str) -> str:
    """Cache normalized EN translation key to avoid repeated fuzzy scans."""
    if not raw_key:
        return ""
    if jenis in ("hard", "soft"):
        en_name = to_english(raw_key, category=jenis)
        return normalize_for_lookup(en_name or raw_key)
    return raw_key


def _canonical_skill_key(skill: dict) -> tuple[str, str]:
    """
    Build a (jenis_skill, normalized_en_name) identity key so legacy Indonesian
    duplicate IDs (e.g., 'Berpikir Kritis' vs 'Critical Thinking') map together
    even if stale rows remain in master_storage.json.
    """
    jenis = str(skill.get("jenis_skill") or "").strip().lower()
    raw_key = normalize_for_lookup(skill.get("nama_skill") or "")
    return (jenis, _cached_en_key(jenis, raw_key))


def _is_already_canonical(skill: dict, canon_key: tuple[str, str]) -> bool:
    return normalize_for_lookup(skill.get("nama_skill") or "") == canon_key[1]


def _active_bidang_ids(responden, bidang_state) -> set:
    """Return bidang_ids that are non-excluded AND referenced by >= 1 respondent."""
    excluded_ids = {
        b["bidang_id"]
        for b in bidang_state
        if _is_excluded_bidang(b.get("nama_bidang"))
    }
    valid_ids = {b["bidang_id"] for b in bidang_state}
    return {
        r["bidang_id"]
        for r in responden
        if r.get("bidang_id") is not None
        and r["bidang_id"] in valid_ids
        and r["bidang_id"] not in excluded_ids
    }


def _active_skill_ids(responden, bidang_state) -> set:
    """Return skill_ids referenced by at least one active (non-excluded) respondent."""
    active_bids = _active_bidang_ids(responden, bidang_state)
    sids = set()
    for r in responden:
        if r.get("bidang_id") not in active_bids:
            continue
        sids.update(r.get("skill_dibutuhkan_hard", []) or [])
        sids.update(r.get("skill_dibutuhkan_soft", []) or [])
    return sids


def _active_skill_freq(responden, bidang_state) -> Counter:
    """Global frequency of skill_ids across active respondents (deduped per respondent)."""
    active_bids = _active_bidang_ids(responden, bidang_state)
    counter = Counter()
    for r in responden:
        if r.get("bidang_id") not in active_bids:
            continue
        seen = set(r.get("skill_dibutuhkan_hard", []) or []) | set(
            r.get("skill_dibutuhkan_soft", []) or []
        )
        for sid in seen:
            counter[sid] += 1
    return counter


def _build_canonical_skill_stats(responden, skill_state, bidang_id):
    """
    Count canonical skills required in a single bidang (deduped per respondent).

    Returns:
    - freq_by_canon: Counter[(jenis, en_key)] -> respondent count
    - rep_by_canon: dict[(jenis, en_key)] -> representative skill dict
    """
    smap = _skill_map(skill_state)
    freq_by_canon = Counter()
    sid_counts_by_canon: dict[tuple[str, str], Counter] = {}
    sid_objs_by_canon: dict[tuple[str, str], dict] = {}

    for r in responden:
        if r.get("bidang_id") != bidang_id:
            continue
        seen_canon = set()
        raw_sids = list(r.get("skill_dibutuhkan_hard", []) or []) + list(
            r.get("skill_dibutuhkan_soft", []) or []
        )
        for sid in raw_sids:
            s = smap.get(sid)
            if not s or is_noise_skill(s.get("nama_skill")):
                continue
            ckey = _canonical_skill_key(s)
            if not ckey[1]:
                continue
            sid_counts_by_canon.setdefault(ckey, Counter())[sid] += 1
            sid_objs_by_canon.setdefault(ckey, {})[sid] = s
            if ckey not in seen_canon:
                seen_canon.add(ckey)
                freq_by_canon[ckey] += 1

    rep_by_canon = {}
    for ckey, s_counter in sid_counts_by_canon.items():
        objs = sid_objs_by_canon[ckey]
        best_sid = max(
            s_counter.keys(),
            key=lambda sid: (
                _is_already_canonical(objs[sid], ckey),
                s_counter[sid],
                sid,
            ),
        )
        rep_by_canon[ckey] = objs[best_sid]

    return freq_by_canon, rep_by_canon


def _freq_skill_per_bidang(responden, bidang_id):
    """Frequency of raw skill_ids required in a given bidang (deduped per respondent)."""
    counter = Counter()
    for r in responden:
        if r.get("bidang_id") == bidang_id:
            seen = set(r.get("skill_dibutuhkan_hard", []) or []) | set(
                r.get("skill_dibutuhkan_soft", []) or []
            )
            for sid in seen:
                counter[sid] += 1
    return counter


# =========================================================
# TAB 1 — CAREER EXPLORER (read-only)
# =========================================================

_EXCLUDED_BIDANG_EXACT = {
    "", "-", "n/a", "na", "none", "null", "nil",
    "tidak ada", "tidak", "kosong", "belum", "belom", "blm",
    "fresh graduate", "freshgrad",
}

_EXCLUDED_BIDANG_PATTERNS = (
    # belum bekerja / belum berkerja / belum kerja / blm kerja / tidak bekerja / belum/tidak bekerja
    re.compile(r"\b(?:belum|belom|blm|tidak|tdk)\s+(?:(?:atau|dan)\s+)?(?:(?:tidak|tdk)\s+)?(?:pernah\s+)?(?:ber?kerja|kerja)\b"),
    # belum mendapat(kan) / dapat / ada / punya pekerjaan (atau kerja/kerjaan)
    re.compile(r"\b(?:belum|belom|blm|tidak|tdk)\s+(?:me?n?dap[ae]t(?:kan)?|dap[ae]t|dpt|ada|punya|memiliki)\s+(?:pekerjaan|kerja(?:an)?)\b"),
    # mencari kerja / pencari kerja / cari kerja
    re.compile(r"\b(?:mencari|cari|pencari)\s+(?:pekerjaan|kerja)\b"),
    # job seeker / unemployed / not working / not employed / looking for a job / no job
    re.compile(r"\bjob\s*seekers?\b"),
    re.compile(r"\b(?:menganggur|nganggur|unemployed|unemployment|not\s+(?:yet\s+)?(?:working|employed))\b"),
    re.compile(r"\blooking\s+for\s+(?:a\s+)?(?:job|work)\b"),
    re.compile(r"\bno\s+(?:current\s+)?job\b"),
)


def _is_excluded_bidang(nama_bidang) -> bool:
    """True if nama_bidang indicates unemployed, job seeker, or empty placeholder."""
    raw_clean = re.sub(r"\s+", " ", str(nama_bidang or "").strip().lower())
    if raw_clean in _EXCLUDED_BIDANG_EXACT:
        return True

    alpha_clean = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9\s]+", " ", raw_clean)).strip()
    return any(p.search(alpha_clean) for p in _EXCLUDED_BIDANG_PATTERNS)


def get_card_bidang(
    nama_bidang,
    responden,
    skill_state,
    pencapaian_state,
    bidang_state,
):
    """
    Summary card for 1 career field: top 5 hard skills, top 5 soft skills,
    top 3 certifications. Aggregates across active matching IDs if duplicates exist.
    """
    if _is_excluded_bidang(nama_bidang):
        return {"nama_bidang": nama_bidang, "hard": [], "soft": [], "sertifikasi": []}

    target_key = normalize_for_lookup(nama_bidang)
    active_bids = _active_bidang_ids(responden, bidang_state)
    matching_bid_ids = {
        b["bidang_id"]
        for b in bidang_state
        if b["bidang_id"] in active_bids
        and normalize_for_lookup(b.get("nama_bidang")) == target_key
    }

    if not matching_bid_ids:
        return {"nama_bidang": nama_bidang, "hard": [], "soft": [], "sertifikasi": []}

    smap = _skill_map(skill_state)
    pmap = {p["pencapaian_id"]: p for p in pencapaian_state}

    hard_counter = Counter()
    soft_counter = Counter()
    sert_counter = Counter()

    for r in responden:
        if r.get("bidang_id") not in matching_bid_ids:
            continue

        seen_hard = set()
        for sid in (r.get("skill_dibutuhkan_hard", []) or []):
            s = smap.get(sid)
            if s and s["jenis_skill"] == "hard" and not is_noise_skill(s.get("nama_skill")):
                name = s["nama_skill"]
                if name not in seen_hard:
                    seen_hard.add(name)
                    hard_counter[name] += 1

        seen_soft = set()
        for sid in (r.get("skill_dibutuhkan_soft", []) or []):
            s = smap.get(sid)
            if s and s["jenis_skill"] == "soft" and not is_noise_skill(s.get("nama_skill")):
                name = s["nama_skill"]
                if name not in seen_soft:
                    seen_soft.add(name)
                    soft_counter[name] += 1

        seen_sert = set()
        for pid in (r.get("pencapaian_sertifikasi", []) or []):
            p = pmap.get(pid)
            if p and p["jenis"] == "sertifikasi":
                name = p["nama_pencapaian"]
                if name not in seen_sert:
                    seen_sert.add(name)
                    sert_counter[name] += 1

    top_hard = sorted(hard_counter.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
    top_soft = sorted(soft_counter.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:5]
    top_sert = sorted(sert_counter.items(), key=lambda kv: (-kv[1], kv[0].lower()))[:3]

    return {
        "nama_bidang": nama_bidang,
        "hard": [{"skill": k, "jumlah": v} for k, v in top_hard],
        "soft": [{"skill": k, "jumlah": v} for k, v in top_soft],
        "sertifikasi": [{"sertifikasi": k, "jumlah": v} for k, v in top_sert],
    }


def browse_bidang(responden, skill_state, pencapaian_state, bidang_state):
    """All active career field cards (excludes unemployed and zero-respondent orphans)."""
    active_bids = _active_bidang_ids(responden, bidang_state)
    active_bidang = sorted(
        (b for b in bidang_state if b["bidang_id"] in active_bids),
        key=lambda b: (b.get("nama_bidang") or "").lower(),
    )

    seen_names = set()
    unique_names = []
    for b in active_bidang:
        nm = b["nama_bidang"]
        nk = normalize_for_lookup(nm)
        if nk not in seen_names:
            seen_names.add(nk)
            unique_names.append(nm)

    return {
        "bidang": unique_names,
        "cards": [
            get_card_bidang(nm, responden, skill_state, pencapaian_state, active_bidang)
            for nm in unique_names
        ],
    }


# =========================================================
# TAB 2 — CAREER MATCHER
# =========================================================

def weighted_overlap_score(user_skills, responden, skill_state, bidang_id):
    """
    Calculate weighted match score between user_skills and a career field.

    Weights:
    - hard skill = 0.7, soft skill = 0.3
    - skill weight = (freq / max_freq) * type_weight
    - score = matched_weight / total_weight

    Matches by raw skill_id OR canonical (jenis, English name) key so stale
    legacy Indonesian IDs do not silently score 0%.

    Return:
    {
        "skor": float (0..1),
        "match": [{skill_id, nama_skill, jenis}, ...],
        "gap":   [{skill_id, nama_skill, jenis}, ...],
        "total_bobot": float,
    }
    """
    user_id_set = _normalize_skill_id_set(user_skills)
    smap = _skill_map(skill_state)
    user_canon_keys = {
        _canonical_skill_key(smap[sid])
        for sid in user_id_set
        if sid in smap and not is_noise_skill(smap[sid].get("nama_skill"))
    }

    freq_by_canon, rep_by_canon = _build_canonical_skill_stats(
        responden, skill_state, bidang_id
    )

    if not freq_by_canon:
        return {"skor": 0.0, "match": [], "gap": [], "total_bobot": 0.0}

    max_freq = max(freq_by_canon.values())
    total_bobot = 0.0
    matched_bobot = 0.0
    match = []
    gap = []

    for ckey, f in freq_by_canon.items():
        s = rep_by_canon[ckey]
        jenis = s["jenis_skill"]
        bobot_jenis = 0.7 if jenis == "hard" else 0.3
        bobot_skill = (f / max_freq) * bobot_jenis
        total_bobot += bobot_skill

        item = {
            "skill_id": s["skill_id"],
            "nama_skill": s["nama_skill"],
            "jenis": jenis,
        }
        if s["skill_id"] in user_id_set or ckey in user_canon_keys:
            matched_bobot += bobot_skill
            match.append(item)
        else:
            gap.append(item)

    skor = matched_bobot / total_bobot if total_bobot > 0 else 0.0
    match.sort(key=lambda x: (0 if x["jenis"] == "hard" else 1, x["nama_skill"].lower()))
    gap.sort(key=lambda x: (0 if x["jenis"] == "hard" else 1, x["nama_skill"].lower()))

    return {
        "skor": round(skor, 4),
        "match": match,
        "gap": gap,
        "total_bobot": round(total_bobot, 4),
    }


def recommend_bidang(
    user_skills,
    responden,
    skill_state,
    pencapaian_state,
    bidang_state,
    top_n=5,
):
    """
    Recommend top N active career fields for user_skills (set/list of skill_id).
    Excludes unemployed, zero-respondent orphans, and zero-match results.
    """
    if top_n is not None and top_n <= 0:
        return []

    active_bids = _active_bidang_ids(responden, bidang_state)
    hasil = []
    for b in bidang_state:
        if b["bidang_id"] not in active_bids:
            continue
        res = weighted_overlap_score(user_skills, responden, skill_state, b["bidang_id"])
        if res["skor"] <= 0:
            continue
        hasil.append({
            "bidang_id": b["bidang_id"],
            "nama_bidang": b["nama_bidang"],
            "skor": res["skor"],
            "match": res["match"],
            "gap": res["gap"],
        })

    hasil.sort(key=lambda x: (-x["skor"], -len(x["match"]), x["nama_bidang"].lower()))
    return hasil[:top_n] if top_n is not None else hasil


# =========================================================
# EXPLORATION LOG
# =========================================================

def catat_log_eksplorasi(bidang_top1_id, skor, skill_ids):
    """Record anonymous exploration event in memory. Return log_id."""
    global _LOG_NEXT_ID
    log_id = _LOG_NEXT_ID
    _LOG_NEXT_ID += 1

    _LOG.append({
        "log_id": log_id,
        "bidang_hasil_top1_id": bidang_top1_id,
        "skor_kecocokan_top1": round(float(skor), 4),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })
    for sid in skill_ids:
        _LOG_SKILL.append({"log_id": log_id, "skill_id": sid})

    return log_id


def insight_skill_paling_dicari(skill_state, top_n=10):
    """Most frequently selected skills in Career Matcher (from in-memory log)."""
    if not _LOG_SKILL or (top_n is not None and top_n <= 0):
        return []

    smap = _skill_map(skill_state)

    # Pick canonical display label per (jenis, en_key) so legacy + EN IDs share counts
    canon_entries = [(s, _canonical_skill_key(s)) for s in skill_state]
    canon_entries.sort(
        key=lambda pair: (_is_already_canonical(pair[0], pair[1]), pair[0]["skill_id"])
    )
    label_by_canon: dict[tuple[str, str], str] = {}
    for s, ckey in canon_entries:
        if ckey[1]:
            label_by_canon[ckey] = s["nama_skill"]

    counter = Counter()
    for row in _LOG_SKILL:
        s = smap.get(row["skill_id"])
        if not s:
            continue
        ckey = _canonical_skill_key(s)
        label = label_by_canon.get(ckey, s["nama_skill"])
        counter[label] += 1

    ranked = sorted(counter.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    if top_n is not None:
        ranked = ranked[:top_n]
    return [{"skill": k, "jumlah": v} for k, v in ranked]


# =========================================================
# SSE ENTRY POINT
# =========================================================

def get_all(responden, skill_state, pencapaian_state, prodi_state, bidang_state):
    """
    Initial feature4 snapshot (without user input) for SSE `init` / `feature4-update`.

    Note: `meta` is NOT populated here — it is added by main.py (meta_block).
    """
    active_sids = _active_skill_ids(responden, bidang_state)
    global_freq = _active_skill_freq(responden, bidang_state)

    def _build_options(jenis: str) -> list[dict]:
        best_by_canon: dict[tuple[str, str], dict] = {}
        for s in skill_state:
            if s["skill_id"] not in active_sids:
                continue
            if s.get("jenis_skill") != jenis:
                continue
            if s.get("status") != "approved":
                continue
            if is_noise_skill(s.get("nama_skill")):
                continue

            ckey = _canonical_skill_key(s)
            prev = best_by_canon.get(ckey)
            if prev is None:
                best_by_canon[ckey] = s
            else:
                prev_rank = (
                    _is_already_canonical(prev, ckey),
                    global_freq.get(prev["skill_id"], 0),
                    prev["skill_id"],
                )
                cur_rank = (
                    _is_already_canonical(s, ckey),
                    global_freq.get(s["skill_id"], 0),
                    s["skill_id"],
                )
                if cur_rank > prev_rank:
                    best_by_canon[ckey] = s

        items = [
            {"skill_id": s["skill_id"], "nama_skill": s["nama_skill"]}
            for s in best_by_canon.values()
        ]
        items.sort(key=lambda x: x["nama_skill"].lower())
        return items

    return {
        "explorer": browse_bidang(responden, skill_state, pencapaian_state, bidang_state),
        "skill_options": {
            "hard": _build_options("hard"),
            "soft": _build_options("soft"),
        },
        "insight": insight_skill_paling_dicari(skill_state),
    }


# =========================================================
# REST ENTRY POINT (matcher)
# =========================================================

def match_skills(
    user_skill_ids,
    responden,
    skill_state,
    pencapaian_state,
    bidang_state,
    top_n=5,
):
    """
    Called by POST /feature4/match.
    user_skill_ids: list[int] or set[int]
    """
    user_skills = _normalize_skill_id_set(user_skill_ids)
    if not user_skills:
        return {
            "ok": False,
            "error": "Select at least 1 skill.",
            "hasil": [],
        }

    hasil = recommend_bidang(
        user_skills, responden, skill_state, pencapaian_state, bidang_state, top_n
    )

    log_id = None
    if hasil:
        top1 = hasil[0]
        log_id = catat_log_eksplorasi(top1["bidang_id"], top1["skor"], list(user_skills))

    return {
        "ok": True,
        "hasil": hasil,
        "insight": insight_skill_paling_dicari(skill_state),
        "log_id": log_id,
        "meta": {
            "jumlah_user_skill": len(user_skills),
            "catatan": (
                "These recommendations aggregate historical alumni patterns rather than "
                "personal predictions or AI forecasts. Use them for initial exploration."
            ),
        },
    }