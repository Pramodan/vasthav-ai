package com.vasthavai.shield

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Build
import android.os.IBinder
import androidx.core.app.NotificationCompat
import androidx.documentfile.provider.DocumentFile
import kotlinx.coroutines.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.MultipartBody
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject

/**
 * Watches the folder where the phone's own call-recording app saves its
 * recordings (chosen once by the user via Storage Access Framework) and,
 * the moment a NEW recording file appears there, automatically uploads it
 * to the Vasthav AI backend for deepfake/voice-clone analysis and shows
 * the result as a notification.
 *
 * This is the closest thing to "automatic" checking of ordinary SIM phone
 * calls that Android allows a third-party app to do: Android has no public
 * API that lets an app listen to a live cellular call's audio, so we react
 * to the recording file the instant it is written instead (i.e. right
 * after the call ends, with no action needed from the user).
 */
class CallRecordingWatcherService : Service() {

    companion object {
        const val PREFS = "vasthav_call_watcher"
        const val KEY_FOLDER_URI = "folder_uri"
        const val KEY_SEEN_FILES = "seen_files"
        const val NOTIF_CHANNEL_ID = "vasthav_call_alerts"
        const val NOTIF_CHANNEL_NAME = "കോൾ പരിശോധന അലേർട്ടുകൾ"
        const val FOREGROUND_NOTIF_ID = 9001
        const val POLL_INTERVAL_MS = 7000L
    }

    private val serviceScope = CoroutineScope(Dispatchers.IO + Job())
    private val client = OkHttpClient()
    // Single source of truth: see the same comment in LiveShieldService.kt.
    private val baseServerUrl = "https://vasthav-backend.onrender.com"

    override fun onCreate() {
        super.onCreate()
        createNotificationChannel()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        startForeground(FOREGROUND_NOTIF_ID, buildForegroundNotification())

        val prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val folderUriString = prefs.getString(KEY_FOLDER_URI, null)
        if (folderUriString == null) {
            stopSelf()
            return START_NOT_STICKY
        }

        serviceScope.launch {
            val folderUri = Uri.parse(folderUriString)
            while (isActive) {
                try {
                    checkForNewRecordings(folderUri)
                } catch (e: Exception) {
                    e.printStackTrace()
                }
                delay(POLL_INTERVAL_MS)
            }
        }
        return START_STICKY
    }

    private fun checkForNewRecordings(folderUri: Uri) {
        val folder = DocumentFile.fromTreeUri(this, folderUri) ?: return
        val prefs = getSharedPreferences(PREFS, Context.MODE_PRIVATE)
        val seen = prefs.getStringSet(KEY_SEEN_FILES, emptySet())?.toMutableSet() ?: mutableSetOf()

        val audioFiles = folder.listFiles().filter { doc ->
            doc.isFile &&
                (doc.type?.startsWith("audio") == true ||
                    doc.name?.endsWith(".m4a", true) == true ||
                    doc.name?.endsWith(".3gp", true) == true ||
                    doc.name?.endsWith(".amr", true) == true ||
                    doc.name?.endsWith(".mp3", true) == true ||
                    doc.name?.endsWith(".wav", true) == true)
        }

        // First run after enabling the watcher: just record what's already there,
        // don't flood the user with alerts for old recordings.
        if (seen.isEmpty() && !prefs.contains("initialised")) {
            val initial = audioFiles.map { "${it.uri}|${it.lastModified()}" }.toSet()
            prefs.edit()
                .putStringSet(KEY_SEEN_FILES, initial)
                .putBoolean("initialised", true)
                .apply()
            return
        }

        for (doc in audioFiles) {
            val fingerprint = "${doc.uri}|${doc.lastModified()}"
            if (seen.contains(fingerprint)) continue
            seen.add(fingerprint)
            prefs.edit().putStringSet(KEY_SEEN_FILES, seen).apply()
            analyzeAndNotify(doc)
        }
    }

    private fun analyzeAndNotify(doc: DocumentFile) {
        val name = doc.name ?: "call_recording"
        try {
            val input = contentResolver.openInputStream(doc.uri) ?: return
            val bytes = input.use { it.readBytes() }
            if (bytes.isEmpty()) return

            val body = MultipartBody.Builder()
                .setType(MultipartBody.FORM)
                .addFormDataPart(
                    "file", name,
                    bytes.toRequestBody("audio/*".toMediaTypeOrNull())
                )
                .build()

            client.newCall(
                Request.Builder().url("$baseServerUrl/analyze/file").post(body).build()
            ).execute().use { res ->
                if (!res.isSuccessful) return
                val json = JSONObject(res.body?.string() ?: "{}")
                val isFake = json.optBoolean("is_deepfake", false)
                val confidence = json.optDouble("confidence", 50.0)
                val scamWarning = json.optString("scam_warning", "")
                showResultNotification(name, isFake, confidence, scamWarning)
                if (isFake) {
                    FamilyProtectionHelper.alertFamilyIfNeeded(
                        applicationContext,
                        "ഫോൺ കോൾ ഓട്ടോ-ചെക്ക്"
                    )
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    private fun showResultNotification(
        fileName: String,
        isFake: Boolean,
        confidence: Double,
        scamWarning: String = ""
    ) {
        val title = if (isFake) {
            "🚨 മുന്നറിയിപ്പ്: ഈ കോൾ സംശയാസ്പദം"
        } else {
            "🟢 ഈ കോൾ സുരക്ഷിതമാണ്"
        }
        var text = if (isFake) {
            "AI വ്യാജ ശബ്ദത്തിന്റെ ലക്ഷണങ്ങൾ കണ്ടെത്തി ($confidence%). ശ്രദ്ധിക്കുക — പണം/OTP ആവശ്യപ്പെട്ടാൽ വിശ്വസിക്കരുത്."
        } else {
            "AI ക്ലോൺ ലക്ഷണങ്ങളൊന്നും കണ്ടെത്തിയില്ല ($confidence%)."
        }
        if (scamWarning.isNotBlank()) {
            text += "\n$scamWarning"
        }

        val notification = NotificationCompat.Builder(this, NOTIF_CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(title)
            .setContentText(text)
            .setStyle(NotificationCompat.BigTextStyle().bigText(text))
            .setPriority(NotificationCompat.PRIORITY_HIGH)
            .setAutoCancel(true)
            .build()

        val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        manager.notify(fileName.hashCode(), notification)
    }

    private fun buildForegroundNotification() =
        NotificationCompat.Builder(this, NOTIF_CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_lock)
            .setContentTitle("Vasthav AI: കോൾ ഓട്ടോ-ചെക്ക് സജീവം")
            .setContentText("പുതിയ കോൾ റെക്കോർഡിംഗ് വന്നാൽ സ്വയം പരിശോധിക്കും.")
            .setOngoing(true)
            .build()

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                NOTIF_CHANNEL_ID, NOTIF_CHANNEL_NAME, NotificationManager.IMPORTANCE_HIGH
            )
            val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(channel)
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        serviceScope.cancel()
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
