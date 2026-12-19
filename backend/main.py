"""
main.py
Server utama FastAPI untuk Alumni Skill Tool (offline, plug-and-play).

Filosofi:
- TIDAK ada master hardcode di kode. Master dimuat dari master_storage.json.
- Jika file belum ada, mulai kosong. Upload pertama mengisi master dari Excel
  (semua entitas baru otomatis approved via normalizer.py).
- Tidak ada konsep "pending". Tidak ada review manual.

File state:
- master_storage.json  : {prodi, bidang, skill, pencapaian, alias, meta}
- data_storage.json    : {responden}

Port default: 8001.
Jalankan: uvicorn main:app --reload --port 8001
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
import json
import os
from typing import Optional

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

import feature1
import feature2
import feature3
import feature4
import normalizer
import upload
import boto3
from botocore.config import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv


# =========================================================
# PATH & STORAGE CONFIG (S3 if env complete, local if empty)
# =========================================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
load_dotenv(os.path.join(BASE_DIR, ".env"))

MASTER_KEY = "master_storage.json"
DATA_KEY = "data_storage.json"
MASTER_FILE = os.path.join(BASE_DIR, MASTER_KEY)
DATA_FILE = os.path.join(BASE_DIR, DATA_KEY)

S3_ENDPOINT = os.getenv("ENDPOINT", "").strip().rstrip("/")
S3_REGION = os.getenv("REGION", "").strip() or "us-east-1"
S3_BUCKET = os.getenv("BUCKET", "").strip()
S3_ACCESS_KEY = os.getenv("ACCESS_KEY_ID", "").strip()
S3_SECRET_KEY = os.getenv("SECRET_ACCESS_KEY", "").strip()

_s3_required = {
    "ENDPOINT": S3_ENDPOINT,
    "BUCKET": S3_BUCKET,
    "ACCESS_KEY_ID": S3_ACCESS_KEY,
    "SECRET_ACCESS_KEY": S3_SECRET_KEY,
}
S3_MISSING_ENV = [k for k, v in _s3_required.items() if not v]

if not S3_MISSING_ENV:
    S3_CLIENT = boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        region_name=S3_REGION,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"},
            request_checksum_calculation="when_required",
            response_checksum_validation="when_required",
        ),
    )
    print(f"[storage] S3 aktif (bucket: {S3_BUCKET}) + fallback lokal: {BASE_DIR}")
else:
    S3_CLIENT = None
    if any(_s3_required.values()):
        print(
            f"[storage] WARNING env S3 belum lengkap ({', '.join(S3_MISSING_ENV)}) "
            f"— pakai fallback lokal: {BASE_DIR}"
        )
    else:
        print(f"[storage] mode lokal aktif: {BASE_DIR}")


def _read_json(key: str, local_path: str) -> tuple[Optional[dict], str]:
    """Coba baca dari S3 dulu; jika belum ada atau error, fallback ke lokal."""
    if S3_CLIENT is not None:
        try:
            resp = S3_CLIENT.get_object(Bucket=S3_BUCKET, Key=key)
            return json.loads(resp["Body"].read().decode("utf-8")), "s3"
        except ClientError as e:
            code = str(e.response.get("Error", {}).get("Code", ""))
            if code in ("NoSuchKey", "404", "NotFound"):
                print(f"[storage] {key} belum ada di S3 — cek fallback lokal")
            else:
                print(f"[storage] gagal baca {key} dari S3 ({e}) — fallback ke lokal")
        except Exception as e:
            print(f"[storage] error baca {key} dari S3 ({e}) — fallback ke lokal")

    if not os.path.exists(local_path):
        return None, "none"
    with open(local_path, "r", encoding="utf-8") as f:
        return json.load(f), "local"


def _write_json(key: str, local_path: str, payload: dict) -> dict:
    """Selalu simpan ke lokal sebagai fallback, lalu upload ke S3 jika aktif."""
    raw = json.dumps(payload, indent=2, ensure_ascii=False)
    result = {"local": False, "s3": False, "s3_error": None}

    # 1. Tulis ke path lama (BASE_DIR) sebagai fallback
    try:
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        with open(local_path, "w", encoding="utf-8") as f:
            f.write(raw)
        result["local"] = True
    except Exception as e:
        print(f"[storage] gagal simpan fallback lokal {local_path}: {e}")

    # 2. Tulis ke S3 sebagai penyimpanan utama yang persisten
    if S3_CLIENT is not None:
        try:
            S3_CLIENT.put_object(
                Bucket=S3_BUCKET,
                Key=key,
                Body=raw.encode("utf-8"),
                ContentType="application/json; charset=utf-8",
            )
            result["s3"] = True
        except Exception as e:
            result["s3_error"] = str(e)
            print(
                f"[storage] WARNING gagal upload {key} ke S3: {e} "
                "(data sementara hanya ada di disk lokal!)"
            )

    if not result["local"] and not result["s3"]:
        raise RuntimeError(f"Gagal menyimpan {key} ke lokal maupun S3.")

    return result

# =========================================================
# STATE GLOBAL (kosong di awal — terisi dari master_storage.json / upload)
# =========================================================

PRODI: list[dict] = []
BIDANG: list[dict] = []
SKILL: list[dict] = []
PENCAPAIAN: list[dict] = []
ALIAS: dict[str, str] = {}

RESPONDEN: list[dict] = []


# =========================================================
# META BLOCK (helper empty state)
# =========================================================

def meta_block(jumlah_responden: int, extra: Optional[dict] = None) -> dict:
    """
    Blok meta standar untuk semua featureN.get_all().
    FE cukup cek `meta.ada_data` untuk empty state.
    """
    ada = jumlah_responden > 0
    meta = {
        "jumlah_responden": jumlah_responden,
        "ada_data": ada,
        "pesan": None if ada else "Belum ada data. Silakan upload Excel terlebih dahulu.",
    }
    if extra:
        meta.update(extra)
    return meta


# =========================================================
# EVENT BUS (SSE)
# =========================================================

class EventBus:
    def __init__(self):
        self._subs: set[asyncio.Queue] = set()

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._subs.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subs.discard(q)

    async def publish(self, event: str, data: dict) -> None:
        for q in list(self._subs):
            try:
                q.put_nowait((event, data))
            except asyncio.QueueFull:
                pass


bus = EventBus()


# =========================================================
# PERSIST: MASTER
# =========================================================
def _normalize_existing_master() -> bool:
    changed = False
    mapping = (
        (PRODI, "nama_prodi"),
        (BIDANG, "nama_bidang"),
        (SKILL, "nama_skill"),
        (PENCAPAIAN, "nama_pencapaian"),
    )
    for collection, key in mapping:
        for item in collection:
            if key in item and isinstance(item[key], str):
                formatted = normalizer.normalize_display_name(item[key])
                if formatted != item[key]:
                    item[key] = formatted
                    changed = True
    return changed

def _load_master() -> None:
    global PRODI, BIDANG, SKILL, PENCAPAIAN, ALIAS

    try:
        data, source = _read_json(MASTER_KEY, MASTER_FILE)
        if data is None:
            print("[master] belum ada di S3 maupun lokal — mulai kosong")
            ALIAS = dict(normalizer.DEFAULT_ALIAS)
            return

        PRODI = data.get("prodi", [])
        BIDANG = data.get("bidang", [])
        SKILL = data.get("skill", [])
        PENCAPAIAN = data.get("pencapaian", [])
        ALIAS = data.get("alias") or dict(normalizer.DEFAULT_ALIAS)
        print(
            f"[master] dimuat dari {source}: {len(SKILL)} skill, {len(PENCAPAIAN)} pencapaian, "
            f"{len(ALIAS)} alias, {len(PRODI)} prodi, {len(BIDANG)} bidang"
        )
        # Hindari fallback lokal menimpa data S3 yang lebih baru saat gangguan sementara
        if _normalize_existing_master() and (source == "s3" or S3_CLIENT is None):
            _save_master()
    except Exception as e:
        print(f"[master] gagal load: {e} — mulai kosong")
        ALIAS = dict(normalizer.DEFAULT_ALIAS)


def _save_master() -> dict:
    payload = {
        "prodi": PRODI,
        "bidang": BIDANG,
        "skill": SKILL,
        "pencapaian": PENCAPAIAN,
        "alias": ALIAS,
        "meta": {
            "total_skill": len(SKILL),
            "total_pencapaian": len(PENCAPAIAN),
            "total_alias": len(ALIAS),
            "total_prodi": len(PRODI),
            "total_bidang": len(BIDANG),
        },
    }
    res = _write_json(MASTER_KEY, MASTER_FILE, payload)
    print(
        f"[master] tersimpan (local={res['local']}, s3={res['s3']}): "
        f"{len(SKILL)} skill, {len(PENCAPAIAN)} pencapaian, "
        f"{len(ALIAS)} alias, {len(PRODI)} prodi, {len(BIDANG)} bidang"
    )
    return res


# =========================================================
# PERSIST: RESPONDEN
# =========================================================

def _load_data() -> None:
    global RESPONDEN
    try:
        data, source = _read_json(DATA_KEY, DATA_FILE)
        if data is None:
            print("[data] belum ada di S3 maupun lokal — mulai kosong")
            return
        RESPONDEN = data.get("responden", [])
        print(f"[data] {len(RESPONDEN)} responden dimuat dari {source}")
    except Exception as e:
        print(f"[data] gagal: {e}")


def _save_data() -> dict:
    res = _write_json(DATA_KEY, DATA_FILE, {"responden": RESPONDEN})
    print(
        f"[data] {len(RESPONDEN)} responden tersimpan "
        f"(local={res['local']}, s3={res['s3']})"
    )
    return res

# =========================================================
# PAYLOAD BUILDER (featureN + meta)
# =========================================================

def _payload_feature1() -> dict:
    payload = feature1.get_all(RESPONDEN, SKILL, PENCAPAIAN, PRODI, BIDANG)
    payload["meta"] = meta_block(len(RESPONDEN))
    return payload


def _payload_feature2() -> dict:
    payload = feature2.get_all(RESPONDEN, SKILL, PENCAPAIAN, PRODI, BIDANG)
    payload["meta"] = meta_block(len(RESPONDEN), extra={
        "ada_data_gap": any(r.get("skill_gap") for r in RESPONDEN),
        "catatan": (
            "'Gap' di sini adalah INFERENSI: skill yang dibutuhkan "
            "mayoritas alumni di bidang yang sama, tapi tidak disebut "
            "oleh responden. Bukan self-assessment."
        ),
    })
    return payload


def _payload_feature3() -> dict:
    payload = feature3.get_all(RESPONDEN, SKILL, PENCAPAIAN, PRODI, BIDANG)
    payload["meta"] = meta_block(len(RESPONDEN))
    return payload


def _payload_feature4() -> dict:
    payload = feature4.get_all(RESPONDEN, SKILL, PENCAPAIAN, PRODI, BIDANG)
    payload["meta"] = meta_block(len(RESPONDEN))
    return payload


def _payload_all() -> dict:
    return {
        "feature1": _payload_feature1(),
        "feature2": _payload_feature2(),
        "feature3": _payload_feature3(),
        "feature4": _payload_feature4(),
        "meta": meta_block(len(RESPONDEN)),
    }


# =========================================================
# APP
# =========================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    _load_master()
    _load_data()
    yield


app = FastAPI(
    title="Alumni Skill Tool (Offline, Plug-and-Play)",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://127.0.0.1:3000", "http://localhost:3000", "http://0.0.0.0:3000", "https://kelompok13-tracerstudyapp-c762b4ce.reverhost.com"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# ROUTES: STATUS
# =========================================================

@app.get("/status")
def status():
    return {
        "storage_mode": "s3_with_local_fallback" if S3_CLIENT is not None else "local_only",
        "s3_missing_env": S3_MISSING_ENV if S3_CLIENT is None and any(_s3_required.values()) else [],
        "ada_data": len(RESPONDEN) > 0,
        "jumlah_responden": len(RESPONDEN),
        "jumlah_skill_master": len(SKILL),
        "jumlah_pencapaian_master": len(PENCAPAIAN),
        "jumlah_alias": len(ALIAS),
        "jumlah_prodi": len(PRODI),
        "jumlah_bidang": len(BIDANG),
    }


# =========================================================
# ROUTES: INGEST
# =========================================================

@app.post("/ingest")
async def ingest(
    files: Optional[list[UploadFile]] = File(default=None),
    file: Optional[UploadFile] = File(default=None),
):
    global RESPONDEN

    incoming: list[UploadFile] = []
    if files:
        incoming.extend(files)
    if file is not None:
        incoming.append(file)

    if not incoming:
        return {"ok": False, "error": "Minimal 1 file Excel harus diunggah."}

    payload_files: list[tuple[str, bytes]] = []
    for f in incoming:
        content = await f.read()
        if not content:
            return {"ok": False, "error": f"File '{f.filename or 'tanpa nama'}' kosong."}
        payload_files.append((f.filename or "upload.xlsx", content))

    try:
        new_responden, summary = upload.ingest_multiple_excel(
            payload_files, SKILL, PENCAPAIAN, PRODI, BIDANG, ALIAS
        )
    except Exception as e:
        return {"ok": False, "error": str(e)}

    RESPONDEN = new_responden

    # persist: master & data
    _save_master()
    _save_data()

    # broadcast ke semua subscriber
    await bus.publish("feature1-update", _payload_feature1())
    await bus.publish("feature2-update", _payload_feature2())
    await bus.publish("feature3-update", _payload_feature3())
    await bus.publish("feature4-update", _payload_feature4())

    return {"ok": True, "summary": summary}


# =========================================================
# ROUTES: RESPONDEN
# =========================================================

@app.get("/responden")
def get_responden(page: int = 1, limit: int = 10):

        # Mapping ID menjadi nama
        prodi_map = {
            p["prodi_id"]: p["nama_prodi"]
            for p in PRODI
        }

        bidang_map = {
            b["bidang_id"]: b["nama_bidang"]
            for b in BIDANG
        }

        # Siapkan data untuk tabel Laravel
        rows = []

        for r in RESPONDEN:
            rows.append({
                "angkatan": r.get("angkatan"),
                "prodi": prodi_map.get(r.get("prodi_id"), "-"),
                "bidang": bidang_map.get(r.get("bidang_id"), "-"),
                "waktu_tunggu": r.get("waktu_kerja_pertama_bulan", 0),
                "kesesuaian": r.get("status_kesesuaian", "-"),
            })

        # Pagination
        page = max(page, 1)
        limit = max(min(limit, 100), 1)

        start = (page - 1) * limit

        return {
            "data": rows[start:start + limit],
            "total": len(rows)
        }

# =========================================================
# ROUTES: DELETE RESPONDEN
# =========================================================

@app.delete("/responden")
async def delete_responden():
    global RESPONDEN

    # Kosongkan seluruh data responden
    RESPONDEN = []

    # Simpan perubahan
    _save_data()

    # Update seluruh feature
    await bus.publish("feature1-update", _payload_feature1())
    await bus.publish("feature2-update", _payload_feature2())
    await bus.publish("feature3-update", _payload_feature3())
    await bus.publish("feature4-update", _payload_feature4())

    return {
        "ok": True,
        "message": "Data responden berhasil dihapus.",
        "jumlah_responden": 0
    }

# =========================================================
# ROUTES: FEATURE 1, 2 (REST fallback)
# =========================================================

@app.get("/feature1/data")
def feature1_data():
    return _payload_feature1()


@app.get("/feature2/data")
def feature2_data():
    return _payload_feature2()


# =========================================================
# ROUTES: FEATURE 3 (filter)
# =========================================================

@app.get("/feature3/filters")
def feature3_filters():
    return feature3.get_filter_options(RESPONDEN, BIDANG)


@app.get("/feature3/data")
def feature3_data(angkatan: Optional[int] = None, bidang_id: Optional[int] = None):
    payload = feature3.get_dashboard(
        RESPONDEN, SKILL, PENCAPAIAN, PRODI, BIDANG,
        angkatan=angkatan, bidang_id=bidang_id,
    )
    payload["meta"] = meta_block(
        len(RESPONDEN),
        extra={"filter": {"angkatan": angkatan, "bidang_id": bidang_id}},
    )
    return payload


# =========================================================
# ROUTES: FEATURE 4
# =========================================================

@app.get("/feature4/data")
def feature4_data():
    return _payload_feature4()


class MatchRequest(BaseModel):
    skill_ids: list[int]


@app.post("/feature4/match")
def feature4_match(req: MatchRequest):
    result = feature4.match_skills(
        req.skill_ids, RESPONDEN, SKILL, PENCAPAIAN, BIDANG, top_n=5
    )

    if not result.get("ok"):
        return result

    match_meta = result.get("meta", {})
    result["meta"] = meta_block(len(RESPONDEN), extra=match_meta)

    return result

# =========================================================
# ROUTES: SSE
# =========================================================

def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.get("/stream")
async def stream():
    async def gen():
        q = bus.subscribe()
        try:
            # snapshot awal — semua feature sekaligus
            yield _sse("init", _payload_all())

            while True:
                try:
                    event, data = await asyncio.wait_for(q.get(), timeout=15)
                    yield _sse(event, data)
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            bus.unsubscribe(q)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )
    
if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=3000, reload=True)