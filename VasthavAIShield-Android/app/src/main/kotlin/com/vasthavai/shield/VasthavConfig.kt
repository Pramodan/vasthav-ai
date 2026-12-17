package com.vasthavai.shield

/**
 * Single source of truth for the backend URL and the app-level API key.
 *
 * BASE_SERVER_URL is the confirmed live Render web service URL. If the
 * Render service is ever renamed or recreated, update this to match --
 * otherwise the app silently calls a stale or dead backend.
 *
 * API_KEY must match the backend's APP_API_KEY environment variable
 * (see vasthav-backend/app.py). This is a simple shared-secret check, not
 * per-user login -- its only job is to stop a stranger who finds this URL
 * from hammering the free Reality Defender/Hive quota or running up a
 * Hive bill on your account.
 *
 * The key itself is NEVER hardcoded or committed here -- it is injected at
 * build time from the VASTHAV_APP_API_KEY environment variable (locally,
 * or from a GitHub Actions secret in CI; see
 * .github/workflows/android-release.yml and app/build.gradle.kts) and
 * baked into BuildConfig, which only exists inside the compiled app, never
 * in source control.
 */
object VasthavConfig {
    const val BASE_SERVER_URL = "https://vasthav-backend.onrender.com" // confirmed live Render URL (Dec 17, 2026)
    val API_KEY: String = BuildConfig.VASTHAV_APP_API_KEY // set via env var at build time; keep in sync with Render's APP_API_KEY
    const val API_KEY_HEADER = "X-Vasthav-Key"

    fun requestBuilder(url: String): okhttp3.Request.Builder {
        val builder = okhttp3.Request.Builder().url(url)
        if (API_KEY.isNotBlank()) {
            builder.addHeader(API_KEY_HEADER, API_KEY)
        }
        return builder
    }
}
