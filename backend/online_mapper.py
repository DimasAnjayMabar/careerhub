"""
online_helper.py
Optional, stdlib-only MyMemory REST API translation fallback (OFF by default).

Safeguards:
  1. Disabled by default (enabled=False) so Excel uploads stay offline, fast,
     and deterministic unless explicitly opted in.
  2. Short HTTP timeout (default 2.0s) so slow networks never stall uploads.
  3. Persistent atomic JSON cache (translation_cache.json) so each unknown
     phrase is requested at most once across runs.
  4. Batch circuit breaker: after `max_consecutive_failures` network/timeout/
     quota errors (default 2), remaining lookups in the batch skip instantly
     with zero wait until the cooldown window expires or reset_circuit() runs.
  5. Quality & quota guards: enforces MyMemory's 500-byte UTF-8 query limit,
     rejects warning strings ("MYMEMORY WARNING", "QUERY LENGTH LIMIT"), and
     skips unchanged/empty outputs.

API reference (verified Dec 2026):
  - Endpoint: GET https://api.mymemory.translated.net/get?q=...&langpair=id|en
  - Optional `de` email raises free quota from 5,000 to 50,000 chars/day.
  - Zero third-party dependencies (uses Python stdlib only).

CLI review helper (run locally after ingesting a new batch):
  python online_helper.py --input unknown_terms.json --output suggested_aliases.json
"""

from __future__ import annotations

import argparse
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable, Iterable

MYMEMORY_ENDPOINT = "https://api.mymemory.translated.net/get"
MAX_QUERY_BYTES = 500
_WARNING_MARKERS = (
    "MYMEMORY WARNING",
    "QUERY LENGTH LIMIT",
    "INVALID LANGUAGE PAIR",
    "NO QUERY SPECIFIED",
)
_WS_RE = re.compile(r"\s+")

FetchFn = Callable[[str, float], tuple[int, dict[str, Any]]]


def _clean_text(text: str) -> str:
    return _WS_RE.sub(" ", str(text or "")).strip()


def _default_fetch(url: str, timeout: float) -> tuple[int, dict[str, Any]]:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "tracer-study-normalizer/1.0 (offline-first fallback)",
            "Accept": "application/json",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = getattr(resp, "status", 200)
            body = resp.read().decode("utf-8", errors="replace")
            return int(status), json.loads(body)
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        try:
            payload = json.loads(body) if body else {}
        except json.JSONDecodeError:
            payload = {}
        return int(exc.code), payload


class OnlineTranslator:
    """Optional cached MyMemory client with automatic offline circuit breaker."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        cache_path: str | Path = "translation_cache.json",
        langpair: str = "id|en",
        email: str | None = None,
        timeout: float = 2.0,
        max_consecutive_failures: int = 2,
        cooldown_seconds: float = 60.0,
        save_cache: bool = True,
        fetch_fn: FetchFn | None = None,
    ) -> None:
        self.enabled = bool(enabled)
        self.cache_path = Path(cache_path)
        self.langpair = langpair.strip() or "id|en"
        self.email = (email or os.environ.get("MYMEMORY_EMAIL") or "").strip() or None
        self.timeout = max(0.2, float(timeout))
        self.max_consecutive_failures = max(1, int(max_consecutive_failures))
        self.cooldown_seconds = max(0.0, float(cooldown_seconds))
        self.save_cache = bool(save_cache)
        self._fetch_fn: FetchFn = fetch_fn or _default_fetch

        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._circuit_opened_at: float | None = None
        self._last_error: str | None = None
        self._cache: dict[str, str] = self._load_cache()

        self.stats: dict[str, int] = {
            "cache_hits": 0,
            "api_hits": 0,
            "skipped_disabled": 0,
            "skipped_circuit": 0,
            "skipped_invalid": 0,
            "errors": 0,
        }

    @classmethod
    def from_env(
        cls,
        *,
        cache_path: str | Path = "translation_cache.json",
        timeout: float = 2.0,
    ) -> "OnlineTranslator":
        raw_flag = os.environ.get("ENABLE_ONLINE_TRANSLATION", "").strip().lower()
        enabled = raw_flag in {"1", "true", "yes", "on"}
        return cls(
            enabled=enabled,
            cache_path=cache_path,
            email=os.environ.get("MYMEMORY_EMAIL"),
            timeout=timeout,
        )

    @property
    def is_circuit_open(self) -> bool:
        with self._lock:
            return self._is_circuit_open_unlocked()

    @property
    def last_error(self) -> str | None:
        with self._lock:
            return self._last_error

    def reset_circuit(self) -> None:
        with self._lock:
            self._consecutive_failures = 0
            self._circuit_opened_at = None
            self._last_error = None

    def _is_circuit_open_unlocked(self) -> bool:
        if self._circuit_opened_at is None:
            return False
        if (time.monotonic() - self._circuit_opened_at) >= self.cooldown_seconds:
            # Half-open: allow next attempt after cooldown expires.
            self._circuit_opened_at = None
            self._consecutive_failures = 0
            return False
        return True

    def _cache_key(self, text: str) -> str:
        return f"{self.langpair}:{_clean_text(text).lower()}"

    def _load_cache(self) -> dict[str, str]:
        if not self.cache_path.exists():
            return {}
        try:
            data = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return {str(k): str(v) for k, v in data.items() if isinstance(v, str)}
        except Exception:
            pass
        return {}

    def _persist_cache_unlocked(self) -> None:
        if not self.save_cache:
            return
        try:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.cache_path.with_suffix(self.cache_path.suffix + ".tmp")
            tmp_path.write_text(
                json.dumps(self._cache, ensure_ascii=False, indent=2, sort_keys=True),
                encoding="utf-8",
            )
            os.replace(tmp_path, self.cache_path)
        except OSError:
            pass

    def _record_failure_unlocked(self, reason: str) -> None:
        self.stats["errors"] += 1
        self._last_error = reason
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.max_consecutive_failures:
            self._circuit_opened_at = time.monotonic()

    def _record_success_unlocked(self) -> None:
        self._consecutive_failures = 0
        self._circuit_opened_at = None
        self._last_error = None

    def _build_url(self, text: str) -> str:
        params = {"q": text, "langpair": self.langpair}
        if self.email:
            params["de"] = self.email
        return f"{MYMEMORY_ENDPOINT}?{urllib.parse.urlencode(params)}"

    def _is_valid_translation(self, original: str, candidate: str) -> bool:
        if not candidate:
            return False
        upper = candidate.upper()
        if any(marker in upper for marker in _WARNING_MARKERS):
            return False
        if candidate.lower() == original.lower():
            return False
        return True

    def translate(self, text: str) -> str | None:
        """
        Return an English translation string from cache or MyMemory, or None
        when disabled, offline, rate-limited, invalid, or circuit breaker open.
        """
        cleaned = _clean_text(text)
        if not cleaned or len(cleaned) < 2:
            self.stats["skipped_invalid"] += 1
            return None

        if len(cleaned.encode("utf-8")) > MAX_QUERY_BYTES:
            self.stats["skipped_invalid"] += 1
            return None

        key = self._cache_key(cleaned)

        # Cache hits are always safe even offline or when disabled.
        with self._lock:
            cached = self._cache.get(key)
            if cached is not None:
                self.stats["cache_hits"] += 1
                return cached

            if not self.enabled:
                self.stats["skipped_disabled"] += 1
                return None

            if self._is_circuit_open_unlocked():
                self.stats["skipped_circuit"] += 1
                return None

        url = self._build_url(cleaned)
        try:
            http_status, payload = self._fetch_fn(url, self.timeout)
        except Exception as exc:
            with self._lock:
                self._record_failure_unlocked(f"{type(exc).__name__}: {exc}")
            return None

        resp_status = payload.get("responseStatus", http_status) if isinstance(payload, dict) else http_status
        try:
            resp_status_int = int(resp_status)
        except (TypeError, ValueError):
            resp_status_int = http_status

        if http_status == 429 or resp_status_int == 429:
            with self._lock:
                self._record_failure_unlocked("HTTP/MyMemory 429 quota reached")
                # Quota hit applies to the whole batch immediately.
                self._circuit_opened_at = time.monotonic()
            return None

        if http_status >= 500 or http_status == 403 or resp_status_int >= 400:
            with self._lock:
                self._record_failure_unlocked(f"HTTP {http_status} / responseStatus {resp_status_int}")
            return None

        resp_data = payload.get("responseData") if isinstance(payload, dict) else None
        raw_translated = resp_data.get("translatedText", "") if isinstance(resp_data, dict) else ""
        translated = _clean_text(raw_translated)

        if any(m in translated.upper() for m in ("MYMEMORY WARNING", "QUERY LENGTH LIMIT")):
            with self._lock:
                self._record_failure_unlocked(translated)
                if "LIMIT" in translated.upper() or "WARNING" in translated.upper():
                    self._circuit_opened_at = time.monotonic()
            return None

        with self._lock:
            self._record_success_unlocked()
            if not self._is_valid_translation(cleaned, translated):
                self.stats["skipped_invalid"] += 1
                return None
            self._cache[key] = translated
            self.stats["api_hits"] += 1
            self._persist_cache_unlocked()
            return translated

    def suggest_batch(self, items: Iterable[str]) -> list[dict[str, Any]]:
        """
        Translate unique unknown terms into reviewable suggestion records
        instead of silently mutating mapper.py or master DB IDs.
        """
        seen: set[str] = set()
        results: list[dict[str, Any]] = []
        for raw in items:
            cleaned = _clean_text(raw)
            low = cleaned.lower()
            if not cleaned or low in seen:
                continue
            seen.add(low)

            was_cached = self._cache_key(cleaned) in self._cache
            suggestion = self.translate(cleaned)
            source = "cache" if (suggestion and was_cached) else ("mymemory" if suggestion else "unresolved")
            results.append(
                {
                    "raw": cleaned,
                    "suggested_en": suggestion,
                    "source": source,
                    "needs_review": True,
                }
            )
        return results


def build_suggestions_file(
    unknown_terms: Iterable[str],
    output_path: str | Path = "suggested_aliases.json",
    *,
    translator: OnlineTranslator | None = None,
    cache_path: str | Path = "translation_cache.json",
    email: str | None = None,
    timeout: float = 2.0,
) -> dict[str, Any]:
    """
    Generate a human-reviewable JSON staging file from unknown terms
    (e.g., report["detail_baru"] entries from normalizer.build_normalization_report()).
    """
    client = translator or OnlineTranslator(
        enabled=True,
        cache_path=cache_path,
        email=email,
        timeout=timeout,
    )
    suggestions = client.suggest_batch(unknown_terms)
    payload = {
        "langpair": client.langpair,
        "circuit_open": client.is_circuit_open,
        "last_error": client.last_error,
        "stats": dict(client.stats),
        "suggestions": suggestions,
    }
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def _main() -> None:
    parser = argparse.ArgumentParser(
        description="Suggest English translations for unknown Indonesian alumni terms via MyMemory (cached, review-first)."
    )
    parser.add_argument(
        "--input",
        required=True,
        help="Path to JSON file containing a list of strings, or a dict with detail_baru/untranslated keys.",
    )
    parser.add_argument(
        "--output",
        default="suggested_aliases.json",
        help="Output staging JSON path (default: suggested_aliases.json).",
    )
    parser.add_argument(
        "--cache",
        default="translation_cache.json",
        help="Persistent cache JSON path (default: translation_cache.json).",
    )
    parser.add_argument(
        "--email",
        default=os.environ.get("MYMEMORY_EMAIL"),
        help="Optional email ('de' param) to raise MyMemory free quota from 5k to 50k chars/day.",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="HTTP timeout per lookup in seconds (default: 2.0).",
    )
    args = parser.parse_args()

    raw_data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    terms: list[str] = []
    if isinstance(raw_data, list):
        for item in raw_data:
            if isinstance(item, str):
                terms.append(item)
            elif isinstance(item, dict) and "raw" in item:
                terms.append(str(item["raw"]))
    elif isinstance(raw_data, dict):
        if "detail_baru" in raw_data and isinstance(raw_data["detail_baru"], list):
            for entry in raw_data["detail_baru"]:
                if isinstance(entry, dict) and "raw" in entry:
                    terms.append(str(entry["raw"]))
                elif isinstance(entry, str):
                    terms.append(entry)
        elif "untranslated" in raw_data and isinstance(raw_data["untranslated"], list):
            terms.extend(str(x) for x in raw_data["untranslated"])

    result = build_suggestions_file(
        terms,
        args.output,
        cache_path=args.cache,
        email=args.email,
        timeout=args.timeout,
    )
    print(
        f"Wrote {len(result['suggestions'])} entries to {args.output} "
        f"(api_hits={result['stats']['api_hits']}, cache_hits={result['stats']['cache_hits']}, "
        f"circuit_open={result['circuit_open']})"
    )


if __name__ == "__main__":
    _main()