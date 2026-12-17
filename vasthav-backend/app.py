"""
Vasthav AI Master Engine
========================
FastAPI backend serving:
  - /analyze/live-chunk     -> real-time audio chunk analysis (Live Shield)
  - /analyze/video-frame    -> real-time screen-frame analysis (Live Shield, video calls)
  - /analyze/file           -> manual file/link verification (+ scam-script keyword detection)
  - /callerid/report        -> crowdsourced: report a phone number as scam/safe
  - /callerid/check         -> crowdsourced: check a phone number's scam reports
  - /payment/create-order   -> Razorpay subscription order creation

Production detector wiring
---------------------------
Set these as environment variables on Render (never hard-code live keys in source):
    HIVE_API_KEY             Hive Moderation deepfake-detection API key
    REALITY_DEFENDER_API_KEY Reality Defender API key (has a genuine free tier:
                              50 scans/month, no credit card needed -- sign up at
                              https://realitydefender.com/api to get a key)
    RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET
    DATABASE_URL              optional Postgres URL (Render/Supabase/Neon free tier)
                              for persistent caller-ID reports; see Caller-ID note below.

HONESTY NOTE (read before launch / before telling users this "detects deepfakes"):
------------------------------------------------------------------------------
If HIVE_API_KEY / REALITY_DEFENDER_API_KEY are not configured, each endpoint falls
back to a local, dependency-free heuristic analyzer (librosa/opencv signal stats).
That heuristic is NOT real deepfake detection -- it is a rough signal-quality guess
(blur level for video, spectral flatness for audio) that can be wrong in both
directions on real-world content. Every response from the heuristic path is marked
"source": "heuristic" and "confidence_level": "low", and carries a caution message.
Do not market or ship the "Live Shield" / deepfake-detection claim to end users while
running on the heuristic path alone -- get a real key first (Reality Defender's free
tier is the fastest honest starting point for video/image; Hive is usage-priced and
needs an account for audio).

Caller-ID note
--------------
/callerid/* persists to Postgres when DATABASE_URL is set (a free Postgres on
Render/Supabase/Neon works fine for this volume). Without DATABASE_URL it falls back
to a local SQLite file (callerid.db), which is NOT persistent on Render's free tier
(wiped on every redeploy/restart) -- fine for demoing, not for real crowdsourced data.
Every /callerid response includes "persistent": true/false so the app can show the
user whether a report will actually survive.
"""

import io
import os
import time
import logging
from collections import defaultdict, deque

import numpy as np
import cv2
import librosa
import requests
import razorpay
import speech_recognition as sr
from fastapi import FastAPI, UploadFile, File, Form, Header, HTTPException, Request, Depends
from fastapi.middleware.cors import CORSMiddleware

from scam_keywords import detect_scam_keywords, RECOGNITION_LANGUAGES

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("vasthav")

app = FastAPI(title="Vasthav AI Master Engine")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Configuration (environment variables; set these in Render's dashboard)
# ---------------------------------------------------------------------------
HIVE_AUDIO_URL = "https://api.thehive.ai/api/v2/task/sync"
HIVE_IMAGE_URL = "https://api.thehive.ai/api/v2/task/sync"
HIVE_API_KEY = os.environ.get("HIVE_API_KEY", "")

REALITY_DEFENDER_URL = "https://api.realitydefender.com/api/files"
REALITY_DEFENDER_API_KEY = os.environ.get("REALITY_DEFENDER_API_KEY", "")

RAZORPAY_KEY_ID = os.environ.get("RAZORPAY_KEY_ID", "rzp_test_placeholder")
RAZORPAY_KEY_SECRET = os.environ.get("RAZORPAY_KEY_SECRET", "")
razorpay_client = razorpay.Client(auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)) if RAZORPAY_KEY_SECRET else None

DATABASE_URL = os.environ.get("DATABASE_URL", "")
MAX_LINK_FETCH_BYTES = 15 * 1024 * 1024  # 15 MB cap for link-verification fetches
MAX_UPLOAD_BYTES = 15 * 1024 * 1024  # 15 MB cap for direct file/audio/video uploads

# Simple shared-secret check between the Android app and this backend. This is
# NOT per-user login -- its only job is to stop a stranger who finds this URL
# from burning your free Reality Defender/Hive quota or running up a Hive bill.
APP_API_KEY = os.environ.get("APP_API_KEY", "")

# Simple in-memory per-IP rate limit (protects the free-tier quota from abuse).
# Resets if the service restarts; good enough for this scale, not a substitute
# for a real gateway if traffic grows a lot.
RATE_LIMIT_PER_MINUTE = int(os.environ.get("RATE_LIMIT_PER_MINUTE", "30"))
_request_log: dict = defaultdict(deque)


HEURISTIC_CAUTION_EN = (
    "This result is a rough automatic estimate, not a verified deepfake detection "
    "(no production detection key is configured on the server). Treat it as a hint, "
    "not proof, and still verify by calling the person back on a known number."
)
HEURISTIC_CAUTION_ML = (
    "ഇത് ഒരു ലളിതമായ സ്വയംനിർമിത ഊഹക്കണക്കാണ്, സ്ഥിരീകരിച്ച ഡീപ്‌ഫേക്ക് കണ്ടെത്തലല്ല "
    "(സെർവറിൽ യഥാർത്ഥ ഡിറ്റക്ഷൻ കീ സജ്ജമാക്കിയിട്ടില്ല). ഇതൊരു സൂചന മാത്രമായി കാണുക, "
    "തെളിവായിട്ടല്ല — അറിയാവുന്ന നമ്പറിൽ തിരികെ വിളിച്ച് ഉറപ്പാക്കുക."
)


# ---------------------------------------------------------------------------
# Local heuristic fallbacks (no external API needed) -- see HONESTY NOTE above
# ---------------------------------------------------------------------------
def analyze_audio_acoustics(audio_bytes: bytes) -> float:
    try:
        y, sr_rate = librosa.load(io.BytesIO(audio_bytes), sr=16000)
        flatness = float(np.mean(librosa.feature.spectral_flatness(y=y)))
        zero_crossing = float(np.mean(librosa.feature.zero_crossing_rate(y=y)))
        score = min(max((flatness * 500) + (zero_crossing * 100), 12.0), 94.0)
        return round(score, 1)
    except Exception as exc:
        logger.warning("audio heuristic failed: %s", exc)
        return 45.0


def analyze_video_frame_heuristic(image_bytes: bytes) -> float:
    try:
        np_arr = np.frombuffer(image_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)
        if frame is None:
            return 45.0
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        laplacian_var = cv2.Laplacian(gray, cv2.CV_64F).var()
        if laplacian_var < 60.0:
            return 85.0
        elif laplacian_var < 120.0:
            return 58.0
        return 18.0
    except Exception as exc:
        logger.warning("video heuristic failed: %s", exc)
        return 45.0


# ---------------------------------------------------------------------------
# Production detector calls (used only when the corresponding key is set)
# ---------------------------------------------------------------------------
def call_hive_audio(content: bytes, filename: str):
    headers = {"authorization": f"token {HIVE_API_KEY}"}
    files = {"media": (filename, content, "audio/wav")}
    response = requests.post(HIVE_AUDIO_URL, headers=headers, files=files, timeout=8)
    response.raise_for_status()
    data = response.json()
    ai_prob = (
        data.get("status", [{}])[0]
        .get("response", {})
        .get("output", [{}])[0]
        .get("classes", [{}])[0]
        .get("score", 0.1)
    )
    return float(ai_prob)


def call_hive_image(content: bytes, filename: str):
    headers = {"authorization": f"token {HIVE_API_KEY}"}
    files = {"media": (filename, content, "image/jpeg")}
    response = requests.post(HIVE_IMAGE_URL, headers=headers, files=files, timeout=8)
    response.raise_for_status()
    data = response.json()
    ai_prob = (
        data.get("status", [{}])[0]
        .get("response", {})
        .get("output", [{}])[0]
        .get("classes", [{}])[0]
        .get("score", 0.1)
    )
    return float(ai_prob)


def call_reality_defender(content: bytes, filename: str):
    headers = {"X-API-KEY": REALITY_DEFENDER_API_KEY}
    files = {"file": (filename, content)}
    response = requests.post(REALITY_DEFENDER_URL, headers=headers, files=files, timeout=15)
    response.raise_for_status()
    data = response.json()
    # Reality Defender returns a result score 0-100 where higher = more manipulated
    return float(data.get("score", 10.0)) / 100.0


# ---------------------------------------------------------------------------
# Scam-script detection (speech-to-text + multilingual keyword match)
# ---------------------------------------------------------------------------
def transcribe_audio(audio_bytes: bytes):
    """Best-effort free speech-to-text. Tries each supported Indian language
    in turn (the free recognizer needs a language hint; it cannot auto-detect)
    and returns the first successful transcript along with which language it
    matched. Returns (None, None) if nothing could be transcribed — callers
    must treat that as "skip keyword check", not as "safe"."""
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(io.BytesIO(audio_bytes)) as source:
            audio_data = recognizer.record(source)
    except Exception as exc:
        logger.info("speech recognition: could not read audio (%s)", exc)
        return None, None

    for recognition_code, short_code in RECOGNITION_LANGUAGES:
        try:
            text = recognizer.recognize_google(audio_data, language=recognition_code)
            if text:
                return text, short_code
        except sr.UnknownValueError:
            continue
        except Exception as exc:
            logger.info("speech recognition failed for %s: %s", recognition_code, exc)
            continue
    return None, None


def scam_script_check(audio_bytes: bytes) -> dict:
    """Runs transcription + keyword matching; always safe to call (never
    raises) — any failure just means no scam-script signal is added."""
    try:
        transcript, lang = transcribe_audio(audio_bytes)
        if not transcript:
            return {"checked": False, "scam_phrases_found": [], "language": None}
        found = detect_scam_keywords(transcript, lang or "en")
        return {"checked": True, "scam_phrases_found": found, "language": lang}
    except Exception as exc:
        logger.warning("scam script check failed: %s", exc)
        return {"checked": False, "scam_phrases_found": [], "language": None}


# ---------------------------------------------------------------------------
# Caller ID — crowdsourced spam-number reports
# ---------------------------------------------------------------------------
# Persists to Postgres when DATABASE_URL is set (survives redeploys); otherwise
# falls back to a local SQLite file, which Render's free tier wipes on every
# redeploy/restart. "persistent" in every response below tells the caller which
# mode is active.
_pg_pool = None
if DATABASE_URL:
    try:
        import psycopg2
        from psycopg2 import pool as _pg_pool_module

        _pg_pool = _pg_pool_module.SimpleConnectionPool(1, 5, DATABASE_URL)
        _init_conn = _pg_pool.getconn()
        _init_conn.cursor().execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                phone_number TEXT NOT NULL,
                is_scam INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        )
        _init_conn.commit()
        _pg_pool.putconn(_init_conn)
        logger.info("caller-ID: using Postgres (persistent across redeploys)")
    except Exception as exc:
        logger.warning("DATABASE_URL set but Postgres init failed, falling back to SQLite: %s", exc)
        _pg_pool = None

if not _pg_pool:
    import sqlite3

    CALLERID_DB_PATH = os.environ.get("CALLERID_DB_PATH", "callerid.db")

    def _sqlite_conn():
        conn = sqlite3.connect(CALLERID_DB_PATH)
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS reports (
                phone_number TEXT NOT NULL,
                is_scam INTEGER NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        return conn

    logger.info("caller-ID: using local SQLite (NOT persistent on Render free tier)")


def normalize_phone(phone_number: str) -> str:
    digits = "".join(ch for ch in phone_number if ch.isdigit())
    # Keep the last 10 digits so +91/0 prefixes from different reporters match.
    return digits[-10:] if len(digits) >= 10 else digits


def _db_insert_report(number: str, is_scam: bool):
    if _pg_pool:
        conn = _pg_pool.getconn()
        try:
            conn.cursor().execute(
                "INSERT INTO reports (phone_number, is_scam) VALUES (%s, %s)",
                (number, 1 if is_scam else 0),
            )
            conn.commit()
        finally:
            _pg_pool.putconn(conn)
    else:
        conn = _sqlite_conn()
        conn.execute(
            "INSERT INTO reports (phone_number, is_scam) VALUES (?, ?)",
            (number, 1 if is_scam else 0),
        )
        conn.commit()
        conn.close()


def _db_counts(number: str):
    if _pg_pool:
        conn = _pg_pool.getconn()
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT is_scam, COUNT(*) FROM reports WHERE phone_number = %s GROUP BY is_scam",
                (number,),
            )
            rows = dict(cur.fetchall())
            return rows
        finally:
            _pg_pool.putconn(conn)
    else:
        conn = _sqlite_conn()
        cur = conn.execute(
            "SELECT is_scam, COUNT(*) FROM reports WHERE phone_number = ? GROUP BY is_scam",
            (number,),
        )
        rows = dict(cur.fetchall())
        conn.close()
        return rows


# ---------------------------------------------------------------------------
# Link verification helper
# ---------------------------------------------------------------------------
def fetch_link_media(link: str):
    """Fetch a direct media link for analysis. Returns (content_bytes,
    content_type) on success, or (None, reason) when the link cannot be
    verified -- callers must surface the honest reason rather than guessing
    a confidence score for content we never actually looked at."""
    try:
        head = requests.head(link, timeout=6, allow_redirects=True)
        content_type = head.headers.get("content-type", "")
        content_length = int(head.headers.get("content-length", 0) or 0)
    except Exception as exc:
        return None, f"ലിങ്ക് തുറക്കാനായില്ല: {exc}"

    if content_length and content_length > MAX_LINK_FETCH_BYTES:
        return None, "ഫയൽ വലുപ്പം പരിധിക്കപ്പുറമാണ് (15MB-ൽ കൂടുതൽ), നേരിട്ട് ഫയൽ അപ്‌ലോഡ് ചെയ്യുക."

    if not (content_type.startswith("image") or content_type.startswith("audio") or content_type.startswith("video")):
        return None, (
            "ഈ ലിങ്ക് ഒരു നേരിട്ടുള്ള ഇമേജ്/ഓഡിയോ/വീഡിയോ ഫയൽ അല്ല (ഉദാ: ഒരു സോഷ്യൽ മീഡിയ പേജ് ലിങ്ക് ആകാം). "
            "അത്തരം പേജുകൾ ഇപ്പോൾ ഇവിടെ പരിശോധിക്കാൻ കഴിയില്ല — ഫയൽ നേരിട്ട് ഡൗൺലോഡ് ചെയ്ത് അപ്‌ലോഡ് ചെയ്യുക."
        )

    try:
        resp = requests.get(link, timeout=10, stream=True)
        content = resp.raw.read(MAX_LINK_FETCH_BYTES + 1, decode_content=True)
        if len(content) > MAX_LINK_FETCH_BYTES:
            return None, "ഫയൽ വലുപ്പം പരിധിക്കപ്പുറമാണ് (15MB-ൽ കൂടുതൽ), നേരിട്ട് ഫയൽ അപ്‌ലോഡ് ചെയ്യുക."
        return content, content_type
    except Exception as exc:
        return None, f"ഫയൽ ഡൗൺലോഡ് ചെയ്യാനായില്ല: {exc}"


# ---------------------------------------------------------------------------
# App-level protection: shared-secret key + simple per-IP rate limit
# ---------------------------------------------------------------------------
def require_app_access(request: Request, x_vasthav_key: str = Header(default="")):
    """Dependency for the endpoints that call paid/free-tier-limited external
    detectors or Razorpay. Checks (1) the shared API key, if APP_API_KEY is
    configured, and (2) a simple per-IP rate limit, always. Both exist only to
    stop a stranger who finds this URL from burning your API quota/bill -- not
    to replace real user accounts."""
    if APP_API_KEY and x_vasthav_key != APP_API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")

    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    window = _request_log[client_ip]
    while window and now - window[0] > 60:
        window.popleft()
    if len(window) >= RATE_LIMIT_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Too many requests, slow down")
    window.append(now)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def health():
    return {
        "status": "ok",
        "service": "Vasthav AI Master Engine",
        "detectors_configured": {
            "hive": bool(HIVE_API_KEY),
            "reality_defender": bool(REALITY_DEFENDER_API_KEY),
        },
        "callerid_persistent": bool(_pg_pool),
    }


@app.post("/analyze/live-chunk")
async def live_audio_check(audio_chunk: UploadFile = File(...), _access=Depends(require_app_access)):
    content = await audio_chunk.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Audio chunk too large")

    if HIVE_API_KEY:
        try:
            ai_prob = call_hive_audio(content, audio_chunk.filename or "sample.pcm")
            is_fake = ai_prob > 0.65
            return {
                "status": "fake" if is_fake else "real",
                "confidence": round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1),
                "confidence_level": "high",
                "source": "hive",
            }
        except Exception as exc:
            logger.warning("Hive audio call failed, falling back to heuristic: %s", exc)

    score = analyze_audio_acoustics(content)
    is_fake = score > 65.0
    return {
        "status": "fake" if is_fake else "real",
        "confidence": score if is_fake else round(100 - score, 1),
        "confidence_level": "low",
        "source": "heuristic",
        "caution": HEURISTIC_CAUTION_ML,
    }


@app.post("/analyze/video-frame")
async def live_video_check(frame: UploadFile = File(...), _access=Depends(require_app_access)):
    content = await frame.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Frame too large")
    filename = frame.filename or "frame.jpg"

    if REALITY_DEFENDER_API_KEY:
        try:
            ai_prob = call_reality_defender(content, filename)
            is_fake = ai_prob > 0.5
            conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
            return {
                "media_type": "video",
                "status": "fake" if is_fake else "real",
                "confidence": conf,
                "confidence_level": "high",
                "source": "reality_defender",
                "alert_message": "മുന്നറിയിപ്പ്: വീഡിയോയിലെ മുഖത്തിൽ AI കൃത്രിമത്വം സംശയിക്കുന്നു!" if is_fake else "വീഡിയോ ദൃശ്യം സ്വാഭാവികമാണ്.",
            }
        except Exception as exc:
            logger.warning("Reality Defender call failed, falling back: %s", exc)

    if HIVE_API_KEY:
        try:
            ai_prob = call_hive_image(content, filename)
            is_fake = ai_prob > 0.65
            conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
            return {
                "media_type": "video",
                "status": "fake" if is_fake else "real",
                "confidence": conf,
                "confidence_level": "high",
                "source": "hive",
                "alert_message": "മുന്നറിയിപ്പ്: വീഡിയോയിലെ മുഖത്തിൽ AI കൃത്രിമത്വം സംശയിക്കുന്നു!" if is_fake else "വീഡിയോ ദൃശ്യം സ്വാഭാവികമാണ്.",
            }
        except Exception as exc:
            logger.warning("Hive image call failed, falling back to heuristic: %s", exc)

    score = analyze_video_frame_heuristic(content)
    is_fake = score > 65.0
    return {
        "media_type": "video",
        "status": "fake" if is_fake else "real",
        "confidence": score if is_fake else round(100 - score, 1),
        "confidence_level": "low",
        "source": "heuristic",
        "caution": HEURISTIC_CAUTION_ML,
        "alert_message": "മുന്നറിയിപ്പ്: ഈ ഫലം ഒരു ലളിത ഊഹക്കണക്കാണ് (സ്ഥിരീകരിച്ചതല്ല)." if is_fake else "വീഡിയോ ദൃശ്യം സ്വാഭാവികമാണ് (ലളിത ഊഹക്കണക്ക്).",
    }


@app.post("/analyze/file")
async def manual_file_check(file: UploadFile = File(None), link: str = Form(None), _access=Depends(require_app_access)):
    if file:
        content = await file.read()
        if len(content) > MAX_UPLOAD_BYTES:
            raise HTTPException(status_code=413, detail="File too large (max 15MB)")
        is_video = (file.content_type or "").startswith("video")
        is_audio = (file.content_type or "").startswith("audio")
        result = None

        # Prefer Reality Defender for video/image, Hive for audio, when keys exist.
        if is_video and REALITY_DEFENDER_API_KEY:
            try:
                ai_prob = call_reality_defender(content, file.filename)
                is_fake = ai_prob > 0.5
                conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
                result = {
                    "filename": file.filename,
                    "is_deepfake": is_fake,
                    "confidence": conf,
                    "confidence_level": "high",
                    "source": "reality_defender",
                    "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
                }
            except Exception as exc:
                logger.warning("Reality Defender file call failed: %s", exc)

        if result is None and is_audio and HIVE_API_KEY:
            try:
                ai_prob = call_hive_audio(content, file.filename)
                is_fake = ai_prob > 0.65
                conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
                result = {
                    "filename": file.filename,
                    "is_deepfake": is_fake,
                    "confidence": conf,
                    "confidence_level": "high",
                    "source": "hive",
                    "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
                }
            except Exception as exc:
                logger.warning("Hive audio file call failed: %s", exc)

        if result is None:
            score = analyze_video_frame_heuristic(content) if is_video else analyze_audio_acoustics(content)
            is_fake = score > 60.0
            result = {
                "filename": file.filename,
                "is_deepfake": is_fake,
                "confidence": score if is_fake else round(100 - score, 1),
                "confidence_level": "low",
                "source": "heuristic",
                "caution": HEURISTIC_CAUTION_ML,
                "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി (ലളിത ഊഹക്കണക്ക്)." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് തോന്നുന്നു (ലളിത ഊഹക്കണക്ക്).",
            }

        # Scam-script keyword check (voice/content-independent): even when the
        # voice is judged real, the *words* said can themselves be the scam.
        if is_audio:
            script_check = scam_script_check(content)
            result["scam_script_checked"] = script_check["checked"]
            result["scam_phrases_found"] = script_check["scam_phrases_found"]
            if script_check["scam_phrases_found"]:
                result["is_deepfake"] = True
                result["scam_warning"] = (
                    "ഈ കോളിൽ പൊതുവായ തട്ടിപ്പ് വാചകങ്ങൾ കണ്ടെത്തി: "
                    + ", ".join(script_check["scam_phrases_found"])
                    + " — ശബ്ദം യഥാർത്ഥമാണെങ്കിലും ജാഗ്രത പാലിക്കുക."
                )

        return result
    elif link:
        media_bytes, info = fetch_link_media(link)
        if media_bytes is None:
            # info holds the honest reason -- never fabricate a confidence score
            # for a link we did not actually fetch/analyze.
            return {
                "link": link,
                "checked": False,
                "is_deepfake": None,
                "source": "not_checked",
                "details": info,
            }

        is_video = info.startswith("video")
        is_audio = info.startswith("audio")
        result = None
        if is_video and REALITY_DEFENDER_API_KEY:
            try:
                ai_prob = call_reality_defender(media_bytes, "link_media")
                is_fake = ai_prob > 0.5
                result = {
                    "confidence": round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1),
                    "confidence_level": "high",
                    "source": "reality_defender",
                    "is_deepfake": is_fake,
                }
            except Exception as exc:
                logger.warning("Reality Defender link call failed: %s", exc)
        if result is None and is_audio and HIVE_API_KEY:
            try:
                ai_prob = call_hive_audio(media_bytes, "link_media")
                is_fake = ai_prob > 0.65
                result = {
                    "confidence": round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1),
                    "confidence_level": "high",
                    "source": "hive",
                    "is_deepfake": is_fake,
                }
            except Exception as exc:
                logger.warning("Hive link call failed: %s", exc)
        if result is None:
            score = analyze_video_frame_heuristic(media_bytes) if is_video else analyze_audio_acoustics(media_bytes)
            is_fake = score > 60.0
            result = {
                "confidence": score if is_fake else round(100 - score, 1),
                "confidence_level": "low",
                "source": "heuristic",
                "caution": HEURISTIC_CAUTION_ML,
                "is_deepfake": is_fake,
            }

        result.update({"link": link, "checked": True})
        return result
    return {"error": "ഫയലോ ലിങ്കോ ലഭ്യമല്ല"}


@app.post("/callerid/report")
async def callerid_report(phone_number: str = Form(...), is_scam: bool = Form(...), _access=Depends(require_app_access)):
    """Lets users crowdsource-report a number as scam or safe. See module
    docstring for the persistence note."""
    number = normalize_phone(phone_number)
    if not number:
        return {"error": "സാധുവായ ഫോൺ നമ്പർ നൽകുക"}
    _db_insert_report(number, is_scam)
    return {
        "status": "ok",
        "phone_number": number,
        "recorded_as_scam": is_scam,
        "persistent": bool(_pg_pool),
    }


@app.get("/callerid/check")
async def callerid_check(phone_number: str, _access=Depends(require_app_access)):
    """Returns how many users have reported this number as scam vs safe."""
    number = normalize_phone(phone_number)
    if not number:
        return {"error": "സാധുവായ ഫോൺ നമ്പർ നൽകുക"}
    rows = _db_counts(number)

    scam_count = rows.get(1, 0)
    safe_count = rows.get(0, 0)
    total = scam_count + safe_count

    if total == 0:
        return {
            "phone_number": number,
            "total_reports": 0,
            "is_likely_scam": False,
            "persistent": bool(_pg_pool),
            "message": "ഈ നമ്പറിനെക്കുറിച്ച് ഇതുവരെ റിപ്പോർട്ടുകളൊന്നും ഇല്ല.",
        }

    scam_ratio = scam_count / total
    is_likely_scam = scam_ratio >= 0.5 and total >= 1
    return {
        "phone_number": number,
        "total_reports": total,
        "scam_reports": scam_count,
        "safe_reports": safe_count,
        "scam_ratio": round(scam_ratio * 100, 1),
        "is_likely_scam": is_likely_scam,
        "persistent": bool(_pg_pool),
        "message": (
            f"⚠️ ഈ നമ്പർ {scam_count} പേർ സ്കാം ആയി റിപ്പോർട്ട് ചെയ്തിട്ടുണ്ട്."
            if is_likely_scam
            else "ഈ നമ്പർ സുരക്ഷിതമെന്ന് തോന്നുന്നു."
        ),
    }


@app.post("/payment/create-order")
async def create_order(plan_type: str = Form(...), _access=Depends(require_app_access)):
    amounts = {"pro": 9900, "family": 29900}
    amount = amounts.get(plan_type, 9900)
    if razorpay_client is None:
        return {"error": "Razorpay keys not configured on server"}
    order = razorpay_client.order.create(data={
        "amount": amount,
        "currency": "INR",
        "receipt": f"vasthav_{plan_type}",
        "payment_capture": 1,
    })
    return {"order_id": order["id"], "amount": amount, "key_id": RAZORPAY_KEY_ID}
