package com.vasthavai.shield

/**
 * Single source of truth for the backend URL and the app-level API key.
 *
 * IMPORTANT (confirm before shipping): this must be the ACTUAL live Render
 * service URL. The backend was renamed from "Sathyam AI" to "Vasthav AI",
 * so if the Render service itself was also renamed/recreated, this URL
 * needs to be updated to match -- otherwise the app silently calls a
 * stale or dead backend. Check the service's URL in the Render dashboard.
 *
 * API_KEY must match the backend's APP_API_KEY environment variable
 * (see vasthav-backend/app.py). This is a simple shared-secret check, not
 * per-user login -- its only job is to stop a stranger who finds this URL
 * from hammering the free Reality Defender/Hive quota or running up a
 * Hive bill on your account. Keep this value in sync with Render.
 */
object VasthavConfig {
    const val BASE_SERVER_URL = "https://vasthav-ai.onrender.com" // set per user: service renamed to "Vasthav AI" on Render
    const val API_KEY = "" // TODO: set to match APP_API_KEY on Render, then keep both in sync
    const val API_KEY_HEADER = "X-Vasthav-Key"

    fun requestBuilder(url: String): okhttp3.Request.Builder {
        val builder = okhttp3.Request.Builder().url(url)
        if (API_KEY.isNotBlank()) {
            builder.addHeader(API_KEY_HEADER, API_KEY)
        }
        return builder
    }
}
