package com.vasthavai.shield

import android.content.Context
import android.telephony.SmsManager
import android.util.Log
import org.json.JSONArray

/**
 * "Family Protection" feature: the user saves one or more family phone
 * numbers in the app (see app_ui.html). The moment a fake/scam call or
 * file is detected anywhere in the app (CallRecordingWatcherService,
 * LiveShieldService, or a manual file check), [alertFamilyIfNeeded] is
 * called, which sends those saved numbers a short automatic SMS warning.
 *
 * This is plain SmsManager (not WhatsApp): WhatsApp has no way to send a
 * message automatically/silently without its paid Business API, while
 * SmsManager can send directly once the user has granted SEND_SMS and
 * has pre-configured these numbers themselves inside the app.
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
     * Sends a short Malayalam warning SMS to every saved family number.
     * Called automatically whenever a check anywhere in the app comes
     * back "fake"/scam. Silently does nothing if no numbers are saved
     * or if SEND_SMS permission hasn't been granted (checked by caller).
     */
    fun alertFamilyIfNeeded(context: Context, reason: String) {
        val numbers = getNumbers(context)
        if (numbers.isEmpty()) return

        val message = "🚨 Vasthav AI മുന്നറിയിപ്പ്: നിങ്ങളുടെ കുടുംബാംഗത്തിന് ഒരു വ്യാജ/സ്കാം കോൾ ലഭിച്ചതായി കണ്ടെത്തി ($reason). ദയവായി അവരെ വിളിച്ച് കാര്യം അന്വേഷിക്കുക."

        try {
            val smsManager = context.getSystemService(SmsManager::class.java)
                ?: SmsManager.getDefault()
            numbers.forEach { number ->
                try {
                    val parts = smsManager.divideMessage(message)
                    smsManager.sendMultipartTextMessage(number, null, parts, null, null)
                } catch (e: Exception) {
                    Log.w(TAG, "Failed to SMS $number: ${e.message}")
                }
            }
        } catch (e: Exception) {
            Log.w(TAG, "SmsManager unavailable: ${e.message}")
        }
    }
}
