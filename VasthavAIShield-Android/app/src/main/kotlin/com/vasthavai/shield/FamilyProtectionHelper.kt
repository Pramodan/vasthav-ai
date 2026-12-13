package com.vasthavai.shield

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.util.Log
import org.json.JSONArray

/**
 * "Family Protection" feature: the user saves one or more family phone
 * numbers in the app (see app_ui.html). The moment a fake/scam call or
 * file is detected anywhere in the app (CallRecordingWatcherService,
 * LiveShieldService, or a manual file check), [alertFamilyIfNeeded] is
 * called, which opens the phone's own Messages app with a warning
 * message pre-filled to every saved number — one tap away from sending.
 *
 * This deliberately does NOT use SmsManager to send silently/automatically.
 * Google Play restricts the SEND_SMS permission to apps that are the
 * device's default SMS/Phone/Assistant handler; a non-default app like
 * this one sending SMS in the background risks Play Store rejection or
 * suspension. Using an ACTION_SENDTO ("smsto:") intent needs no SEND_SMS
 * permission at all — it just hands off to the user's own Messages app,
 * pre-filled and ready, and the user (or whoever is holding the phone)
 * taps Send.
 */
object FamilyProtectionHelper {

    private const val PREFS = "vasthav_family_protection"
    private const val KEY_NUMBERS = "family_numbers"
    private const val TAG = "FamilyProtection"

    fun getNumbers(context: Context): List<String> {
        val raw = context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_NUMBERS, "[]") ?: "[]"
        val arr = JSONArray(raw)
        return (0 until arr.length()).map { arr.getString(it) }
    }

    fun getNumbersAsJson(context: Context): String {
        return context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString(KEY_NUMBERS, "[]") ?: "[]"
    }

    fun addNumber(context: Context, number: String) {
        val trimmed = number.trim()
        if (trimmed.isEmpty()) return
        val current = getNumbers(context).toMutableList()
        if (!current.contains(trimmed)) {
            current.add(trimmed)
            save(context, current)
        }
    }

    fun removeNumber(context: Context, number: String) {
        val current = getNumbers(context).toMutableList()
        current.remove(number)
        save(context, current)
    }

    private fun save(context: Context, numbers: List<String>) {
        val arr = JSONArray()
        numbers.forEach { arr.put(it) }
        context.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(KEY_NUMBERS, arr.toString())
            .apply()
    }

    /**
     * Opens the phone's Messages app with a Malayalam warning pre-filled
     * to every saved family number, ready to send with one tap. Called
     * automatically whenever a check anywhere in the app comes back
     * "fake"/scam. Does nothing if no numbers are saved.
     *
     * Needs no SEND_SMS permission (see class doc) — uses an implicit
     * ACTION_SENDTO "smsto:" intent, which the user's own Messages app
     * handles. The numbers are joined with ";" so a single compose
     * screen is pre-filled with every saved family number at once
     * (supported by Android's default Messages app and most others).
     */
    fun alertFamilyIfNeeded(context: Context, reason: String) {
        val numbers = getNumbers(context)
        if (numbers.isEmpty()) return

        val message = "🚨 Vasthav AI മുന്നറിയിപ്പ്: നിങ്ങളുടെ കുടുംബാംഗത്തിന് ഒരു വ്യാജ/സ്കാം കോൾ ലഭിച്ചതായി കണ്ടെത്തി ($reason). ദയവായി അവരെ വിളിച്ച് കാര്യം അന്വേഷിക്കുക."

        try {
            val recipients = numbers.joinToString(";")
            val intent = Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:$recipients")).apply {
                putExtra("sms_body", message)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            if (intent.resolveActivity(context.packageManager) != null) {
                context.startActivity(intent)
            } else {
                Log.w(TAG, "No SMS app available to handle smsto: intent")
            }
        } catch (e: Exception) {
            Log.w(TAG, "Could not open SMS composer: ${e.message}")
        }
    }
}
