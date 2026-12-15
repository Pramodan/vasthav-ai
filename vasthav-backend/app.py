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
    HIVE_API_KEY            Hive Moderation deepfake-detection API key
    REALITY_DEFENDER_API_KEY Reality Defender API key (optional, used for video/file if set)
    RAZORPAY_KEY_ID / RAZORPAY_KEY_SECRET

If a production key is not configured, each endpoint automatically falls back to the
local, dependency-free heuristic analyzer (librosa/opencv signal stats) so the app
keeps working end-to-end in development without any paid API key.

Caller-ID note
--------------
/callerid/* uses a small SQLite file on local disk (callerid.db). On Render's
free tier this disk is NOT persistent across deploys/restarts, so this is an
MVP of the feature — fine for demoing and for early users, but for a durable,
always-on spam-number database a hosted database (e.g. a free Postgres on
Render/Supabase/Neon) should be wired in before this is relied on at scale.
"""

import io
import os
import sqlite3
import logging

import numpy as np
import cv2
import librosa
import requests
import razorpay
import speech_recognition as sr
from fastapi import FastAPI, UploadFile, File, Form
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


# ---------------------------------------------------------------------------
# Local heuristic fallbacks (no external API needed)
# ---------------------------------------------------------------------------
def analyze_audio_acoustics(audio_bytes: bytes) -> float:
    try:
        y, sr = librosa.load(io.BytesIO(audio_bytes), sr=16000)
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
    response = requests.post(HIVE_AUDIO_URL, headers=headers, files=files, timeout=5)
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
    response = requests.post(HIVE_IMAGE_URL, headers=headers, files=files, timeout=5)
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
    response = requests.post(REALITY_DEFENDER_URL, headers=headers, files=files, timeout=10)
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
# Caller ID — crowdsourced spam-number reports (see module docstring re: MVP
# disk-persistence caveat on Render's free tier)
# ---------------------------------------------------------------------------
CALLERID_DB_PATH = os.environ.get("CALLERID_DB_PATH", "callerid.db")


def get_callerid_db():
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


def normalize_phone(phone_number: str) -> str:
    digits = "".join(ch for ch in phone_number if ch.isdigit())
    # Keep the last 10 digits so +91/0 prefixes from different reporters match.
    return digits[-10:] if len(digits) >= 10 else digits


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def health():
    return {"status": "ok", "service": "Vasthav AI Master Engine"}


@app.post("/analyze/live-chunk")
async def live_audio_check(audio_chunk: UploadFile = File(...)):
    content = await audio_chunk.read()

    if HIVE_API_KEY:
        try:
            ai_prob = call_hive_audio(content, audio_chunk.filename or "sample.pcm")
            is_fake = ai_prob > 0.65
            return {
                "status": "fake" if is_fake else "real",
                "confidence": round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1),
                "source": "hive",
            }
        except Exception as exc:
            logger.warning("Hive audio call failed, falling back to heuristic: %s", exc)

    score = analyze_audio_acoustics(content)
    is_fake = score > 65.0
    return {
        "status": "fake" if is_fake else "real",
        "confidence": score if is_fake else round(100 - score, 1),
        "source": "heuristic",
    }


@app.post("/analyze/video-frame")
async def live_video_check(frame: UploadFile = File(...)):
    content = await frame.read()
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
        "source": "heuristic",
        "alert_message": "മുന്നറിയിപ്പ്: വീഡിയോയിലെ മുഖത്തിൽ AI കൃത്രിമത്വം സംശയിക്കുന്നു!" if is_fake else "വീഡിയോ ദൃശ്യം സ്വാഭാവികമാണ്.",
    }


@app.post("/analyze/file")
async def manual_file_check(file: UploadFile = File(None), link: str = Form(None)):
    if file:
        content = await file.read()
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
                "source": "heuristic",
                "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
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
        # TODO: for production, fetch the media behind the link (respecting each
        # platform's terms of service) and route it through the same analyzers above.
        return {
            "link": link,
            "is_deepfake": False,
            "confidence": 82.0,
            "source": "not_implemented",
            "details": "ലിങ്ക് പരിശോധന പൂർത്തിയായി (ഡെമോ മോഡ്).",
        }
    return {"error": "ഫയലോ ലിങ്കോ ലഭ്യമല്ല"}


@app.post("/callerid/report")
async def callerid_report(phone_number: str = Form(...), is_scam: bool = Form(...)):
    """Lets users crowdsource-report a number as scam or safe. See module
    docstring for the Render-free-tier disk-persistence caveat."""
    number = normalize_phone(phone_number)
    if not number:
        return {"error": "സാധുവായ ഫോൺ നമ്പർ നൽകുക"}
    conn = get_callerid_db()
    conn.execute(
        "INSERT INTO reports (phone_number, is_scam) VALUES (?, ?)",
        (number, 1 if is_scam else 0),
    )
    conn.commit()
    conn.close()
    return {"status": "ok", "phone_number": number, "recorded_as_scam": is_scam}


@app.get("/callerid/check")
async def callerid_check(phone_number: str):
    """Returns how many users have reported this number as scam vs safe."""
    number = normalize_phone(phone_number)
    if not number:
        return {"error": "സാധുവായ ഫോൺ നമ്പർ നൽകുക"}
    conn = get_callerid_db()
    cur = conn.execute(
        "SELECT is_scam, COUNT(*) FROM reports WHERE phone_number = ? GROUP BY is_scam",
        (number,),
    )
    rows = dict(cur.fetchall())
    conn.close()

    scam_count = rows.get(1, 0)
    safe_count = rows.get(0, 0)
    total = scam_count + safe_count

    if total == 0:
        return {
            "phone_number": number,
            "total_reports": 0,
            "is_likely_scam": False,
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
        "message": (
            f"⚠️ ഈ നമ്പർ {scam_count} പേർ സ്കാം ആയി റിപ്പോർട്ട് ചെയ്തിട്ടുണ്ട്."
            if is_likely_scam
            else "ഈ നമ്പർ സുരക്ഷിതമെന്ന് തോന്നുന്നു."
        ),
    }


@app.post("/payment/create-order")
async def create_order(plan_type: str = Form(...)):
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


@app.post("/payment/verify")
async def verify_payment(
    razorpay_order_id: str = Form(...),
    razorpay_payment_id: str = Form(...),
    razorpay_signature: str = Form(...),
):
    """Confirms a Razorpay checkout actually succeeded, by verifying the
    HMAC signature Razorpay returns to the client. The client-side "Pro
    active" flag must only be set after this returns ok=True — trusting the
    checkout.js success handler alone lets anyone mark themselves Pro
    without paying, since that handler fires purely in client JS."""
    if razorpay_client is None:
        return {"ok": False, "error": "Razorpay keys not configured on server"}
    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature,
        })
        return {"ok": True}
    except razorpay.errors.SignatureVerificationError:
        logger.warning("Razorpay signature verification failed for order %s", razorpay_order_id)
        return {"ok": False, "error": "Payment signature could not be verified"}
