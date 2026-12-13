"""
Sathyam AI Master Engine
========================
FastAPI backend serving:
  - /analyze/live-chunk     -> real-time audio chunk analysis (Live Shield)
  - /analyze/video-frame    -> real-time screen-frame analysis (Live Shield, video calls)
  - /analyze/file           -> manual file/link verification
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
"""

import io
import os
import logging

import numpy as np
import cv2
import librosa
import requests
import razorpay
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("sathyam")

app = FastAPI(title="Sathyam AI Master Engine")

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
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/")
async def health():
    return {"status": "ok", "service": "Sathyam AI Master Engine"}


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

        # Prefer Reality Defender for video/image, Hive for audio, when keys exist.
        if is_video and REALITY_DEFENDER_API_KEY:
            try:
                ai_prob = call_reality_defender(content, file.filename)
                is_fake = ai_prob > 0.5
                conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
                return {
                    "filename": file.filename,
                    "is_deepfake": is_fake,
                    "confidence": conf,
                    "source": "reality_defender",
                    "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
                }
            except Exception as exc:
                logger.warning("Reality Defender file call failed: %s", exc)

        if is_audio and HIVE_API_KEY:
            try:
                ai_prob = call_hive_audio(content, file.filename)
                is_fake = ai_prob > 0.65
                conf = round(ai_prob * 100 if is_fake else (1 - ai_prob) * 100, 1)
                return {
                    "filename": file.filename,
                    "is_deepfake": is_fake,
                    "confidence": conf,
                    "source": "hive",
                    "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
                }
            except Exception as exc:
                logger.warning("Hive audio file call failed: %s", exc)

        score = analyze_video_frame_heuristic(content) if is_video else analyze_audio_acoustics(content)
        is_fake = score > 60.0
        return {
            "filename": file.filename,
            "is_deepfake": is_fake,
            "confidence": score if is_fake else round(100 - score, 1),
            "source": "heuristic",
            "details": "AI കൃത്രിമത്വത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി." if is_fake else "സ്വാഭാവിക ഉള്ളടക്കമാണെന്ന് സ്ഥിരീകരിച്ചു.",
        }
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


@app.post("/payment/create-order")
async def create_order(plan_type: str = Form(...)):
    amounts = {"pro": 9900, "family": 29900}
    amount = amounts.get(plan_type, 9900)
    if razorpay_client is None:
        return {"error": "Razorpay keys not configured on server"}
    order = razorpay_client.order.create(data={
        "amount": amount,
        "currency": "INR",
        "receipt": f"sathyam_{plan_type}",
        "payment_capture": 1,
    })
    return {"order_id": order["id"], "amount": amount, "key_id": RAZORPAY_KEY_ID}
