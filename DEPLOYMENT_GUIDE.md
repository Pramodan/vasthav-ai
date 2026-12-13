# Vasthav AI — Deployment Guide

## 1. Backend (`vasthav-backend/`) → Render

1. Push the whole `vasthav-ai-project` folder to a new GitHub repo (e.g. `vasthav-ai`).
2. Go to https://dashboard.render.com → **New** → **Web Service** → connect your GitHub repo → select the `vasthav-backend` folder as the root directory.
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn app:app --host 0.0.0.0 --port $PORT`
   - **Instance type:** Free tier is fine to start.
4. Under **Environment**, add these keys (from `.env.example`):
   - `HIVE_API_KEY` — from https://thehive.ai (deepfake/voice moderation API)
   - `REALITY_DEFENDER_API_KEY` — from https://realitydefender.com
   - `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` — from Razorpay Dashboard → Settings → API Keys
   - Leave any of these blank and that endpoint automatically falls back to the built-in heuristic analyzer — nothing breaks.
5. Deploy. Render gives you a URL like `https://vasthav-backend.onrender.com`.
6. Copy that URL and paste it in two places:
   - `VasthavAIShield-Android/app/src/main/assets/app_ui.html` → `SERVER_URL` constant
   - `VasthavAIShield-Android/app/src/main/kotlin/com/vasthavai/shield/LiveShieldService.kt` → `baseServerUrl` constant

## 2. Website (`vasthav-website/`) → Netlify

1. Go to https://app.netlify.com → **Add new site** → **Deploy manually** → drag-and-drop the `vasthav-website` folder (or connect the GitHub repo and set the publish directory to `vasthav-website`).
2. Netlify gives you a URL like `https://vasthav-ai.netlify.app`.
3. Your live Privacy Policy URL (needed for Play Console) will be:
   `https://vasthav-ai.netlify.app/privacy.html`

## 3. Android App (`VasthavAIShield-Android/`) → Google Play Console

1. Open the `VasthavAIShield-Android` folder in Android Studio (Hedgehog or newer).
2. Let Gradle sync — it will download the Android Gradle Plugin, Kotlin plugin and the OkHttp/Coroutines/AppCompat/core-ktx dependencies automatically.
3. Confirm `serverUrl` / `SERVER_URL` have been updated to your live Render URL (step 1.6 above).
4. **Build → Generate Signed Bundle / APK** → choose **Android App Bundle (.aab)** → create (or reuse) a keystore → build the **release** variant.
5. Go to https://play.google.com/console → **Create app** → fill in the app name ("Vasthav AI Shield"), category, and content rating.
6. Under **App content** → **Privacy Policy**, paste the Netlify privacy URL from step 2.3.
7. Under **Production** (or **Internal testing** first, recommended), upload the `.aab` file.
8. Add screenshots, feature graphic, and short/long description (can reuse text from `vasthav-website/index.html`).
9. Submit for review.

## Notes on permissions Google will ask about

- `SYSTEM_ALERT_WINDOW` (floating badge) and `FOREGROUND_SERVICE_MEDIA_PROJECTION` (screen + audio capture) both require a **Prominent Disclosure** screen in your app explaining why you need them before the system permission dialog appears — this is required by Play policy for apps with these permissions. Consider adding a short in-app disclosure screen in `MainActivity` before calling `createScreenCaptureIntent()`.
- Internal audio capture (`AudioPlaybackCaptureConfiguration`) only captures audio from apps that opt in to being captured (most apps do, by default, except some DRM-protected ones) — WhatsApp/video-call audio capture support can vary by Android OEM and version; test on a few real devices before launch.

## Ongoing: swapping in real detector keys

The backend already calls Hive Moderation and Reality Defender when their API keys are set (see `app.py`). No code changes needed later — just add the keys in Render's Environment tab and redeploy (Render redeploys automatically when you push to GitHub, or click **Manual Deploy** → **Deploy latest commit**).
