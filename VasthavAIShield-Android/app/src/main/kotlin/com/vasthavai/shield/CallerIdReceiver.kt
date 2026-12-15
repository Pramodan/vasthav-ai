package com.vasthavai.shield

import android.app.NotificationChannel
import android.app.NotificationManager
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import okhttp3.Request
import org.json.JSONObject

/**
 * "Caller ID & Spam number check" feature: listens for an incoming call
 * (android.intent.action.PHONE_STATE), reads the ringing number, and asks
 * the backend's crowdsourced /callerid/check whether other Vasthav AI
 * users have reported that number as a scam — showing the verdict as a
 * high-priority notification the instant the phone starts ringing.
 *
 * This receiver is declared disabled in the manifest by default and is
 * only enabled/disabled at runtime (see MainActivity.WebAppInterface
 * startCallerId/stopCallerId) once the user turns the feature on, since
 * it needs READ_PHONE_STATE/READ_CALL_LOG permissions granted first.
 */
class CallerIdReceiver : BroadcastReceiver() {

    companion object {
        const val NOTIF_CHANNEL_ID = "vasthav_callerid_alerts"
        const val NOTIF_CHANNEL_NAME = "Caller ID അലേർട്ടുകൾ"
        // Single source of truth: see the same comment in LiveShieldService.kt.
        private const val BASE_SERVER_URL = "https://vasthav-backend.onrender.com"
    }

    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action != "android.intent.action.PHONE_STATE") return

        val state = intent.getStringExtra("state")
        if (state != "RINGING") return

        if (ContextCompat.checkSelfPermission(context, android.Manifest.permission.READ_CALL_LOG)
            != PackageManager.PERMISSION_GRANTED
        ) {
            return
        }

        val incomingNumber = intent.getStringExtra("incoming_number") ?: return
        if (incomingNumber.isBlank()) return

        createNotificationChannel(context)

        CoroutineScope(Dispatchers.IO).launch {
            try {
                val client = OkHttpClient()
                val url = "$BASE_SERVER_URL/callerid/check?phone_number=${incomingNumber.trim()}"
                client.newCall(Request.Builder().url(url).get().build()).execute().use { res ->
                    if (!res.isSuccessful) return@use
                    val json = JSONObject(res.body?.string() ?: "{}")
                    val isLikelyScam = json.optBoolean("is_likely_scam", false)
                    val totalReports = json.optInt("total_reports", 0)
                    val message = json.optString("message", "")
                    showCallerIdNotification(context, incomingNumber, isLikelyScam, totalReports, message)
                }
            } catch (e: Exception) {
                e.printStackTrace()
            }
        }
    }

    private fun showCallerIdNotification(
        context: Context,
        number: String,
        isLikelyScam: Boolean,
        totalReports: Int,
        message: String
    ) {
        val title = if (isLikelyScam) {
            "🚨 സ്കാം സാധ്യതയുള്ള കോൾ: $number"
        } else if (totalReports > 0) {
            "✅ സുരക്ഷിതം എന്ന് റിപ്പോർട്ട് ചെയ്യപ്പെട്ട നമ്പർ: $number"
        } else {
            "📵 അപരിചിത നമ്പർ: $number"
        }

        val notification = NotificationCompat.Builder(context, NOTIF_CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_dialog_alert)
            .setContentTitle(title)
            .setContentText(message)
            .setStyle(NotificationCompat.BigTextStyle().bigText(message))
            .setPriority(NotificationCompat.PRIORITY_MAX)
            .setCategory(NotificationCompat.CATEGORY_CALL)
            .setAutoCancel(true)
            .build()

        val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        manager.notify(number.hashCode(), notification)

        if (isLikelyScam) {
            FamilyProtectionHelper.alertFamilyIfNeeded(context, "വരുന്ന കോൾ ($number)")
        }
    }

    private fun createNotificationChannel(context: Context) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                NOTIF_CHANNEL_ID, NOTIF_CHANNEL_NAME, NotificationManager.IMPORTANCE_HIGH
            )
            val manager = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(channel)
        }
    }
}
