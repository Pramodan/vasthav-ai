package com.vasthavai.shield

import android.Manifest
import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import android.webkit.JavascriptInterface
import android.webkit.WebView
import android.webkit.WebViewClient
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.ActivityCompat

class MainActivity : AppCompatActivity() {

    private lateinit var mediaProjectionManager: MediaProjectionManager
    private lateinit var webView: WebView

    private val projectionLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK && result.data != null) {
            val serviceIntent = Intent(this, LiveShieldService::class.java).apply {
                putExtra("RESULT_CODE", result.resultCode)
                putExtra("DATA", result.data)
            }
            startForegroundService(serviceIntent)
            webView.evaluateJavascript("onShieldStarted && onShieldStarted()", null)
        } else {
            // User cancelled the "start capture" system dialog — reflect that
            // back in the UI instead of leaving the button stuck in a wrong state.
            webView.evaluateJavascript("onShieldCancelled && onShieldCancelled()", null)
        }
    }

    // RECORD_AUDIO is a dangerous permission: AudioPlaybackCaptureConfiguration
    // (used by LiveShieldService to listen to call/video audio) throws a
    // SecurityException at runtime if it isn't granted, even though it's
    // declared in the manifest. We ask for it right before starting the
    // screen/audio capture flow, not on every app launch.
    private val recordAudioPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        if (granted) {
            requestOverlayThenStartProjection()
        } else {
            webView.evaluateJavascript("onShieldCancelled && onShieldCancelled()", null)
        }
    }

    private val overlayPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) {
        if (Settings.canDrawOverlays(this)) {
            projectionLauncher.launch(mediaProjectionManager.createScreenCaptureIntent())
        } else {
            webView.evaluateJavascript("onShieldCancelled && onShieldCancelled()", null)
        }
    }

    // Lets the user point the app at the folder where their phone's own
    // call-recording app saves recordings (e.g. "Call Recordings",
    // "Recordings/Call"), so ordinary SIM calls can be auto-checked the
    // moment the recording file is written — see CallRecordingWatcherService.
    private val folderPickerLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val uri = result.data?.data ?: return@registerForActivityResult
        contentResolver.takePersistableUriPermission(
            uri,
            Intent.FLAG_GRANT_READ_URI_PERMISSION
        )
        getSharedPreferences(CallRecordingWatcherService.PREFS, Context.MODE_PRIVATE)
            .edit()
            .putString(CallRecordingWatcherService.KEY_FOLDER_URI, uri.toString())
            .remove("initialised")
            .apply()

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ActivityCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            ActivityCompat.requestPermissions(this, arrayOf(Manifest.permission.POST_NOTIFICATIONS), 101)
        }

        startForegroundService(Intent(this, CallRecordingWatcherService::class.java))
        webView.evaluateJavascript("onCallWatcherStarted && onCallWatcherStarted()", null)
    }

    // Caller ID & Spam number check: needs READ_PHONE_STATE + READ_CALL_LOG
    // (the latter is required on Android 10+ to read the incoming_number
    // extra). Once granted, we enable the CallerIdReceiver, which is
    // disabled by default in the manifest so it does nothing until the
    // user explicitly turns this on. Family Protection alerts use an
    // smsto: intent (see FamilyProtectionHelper) and need no extra
    // permission here.
    private val callerIdPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestMultiplePermissions()
    ) { grants ->
        if (grants[Manifest.permission.READ_PHONE_STATE] == true &&
            grants[Manifest.permission.READ_CALL_LOG] == true
        ) {
            setCallerIdReceiverEnabled(true)
        }
        webView.evaluateJavascript("refreshCallerIdStatus && refreshCallerIdStatus()", null)
    }

    private fun setCallerIdReceiverEnabled(enabled: Boolean) {
        val component = ComponentName(this, CallerIdReceiver::class.java)
        val newState = if (enabled) {
            PackageManager.COMPONENT_ENABLED_STATE_ENABLED
        } else {
            PackageManager.COMPONENT_ENABLED_STATE_DISABLED
        }
        packageManager.setComponentEnabledSetting(component, newState, PackageManager.DONT_KILL_APP)
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            webViewClient = object : WebViewClient() {
                override fun onPageFinished(view: WebView?, url: String?) {
                    super.onPageFinished(view, url)
                    // Push the real, current native state into the UI once the
                    // page has loaded, so reopening the app (e.g. after Live
                    // Shield was left running) shows the correct status instead
                    // of always resetting to "off".
                    val liveShieldActive = LiveShieldService.isRunning
                    view?.evaluateJavascript(
                        "window.__vasthavShieldActive = $liveShieldActive; refreshAllStatuses && refreshAllStatuses();",
                        null
                    )
                }
            }
            addJavascriptInterface(WebAppInterface(), "AndroidBridge")
            loadUrl("file:///android_asset/app_ui.html")
        }
        setContentView(webView)

        mediaProjectionManager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
    }

    private fun requestOverlayThenStartProjection() {
        if (Settings.canDrawOverlays(this)) {
            projectionLauncher.launch(mediaProjectionManager.createScreenCaptureIntent())
        } else {
            overlayPermissionLauncher.launch(
                Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName"))
            )
        }
    }

    inner class WebAppInterface {
        @JavascriptInterface
        fun startLiveProtection() {
            runOnUiThread {
                if (ActivityCompat.checkSelfPermission(this@MainActivity, Manifest.permission.RECORD_AUDIO)
                    != PackageManager.PERMISSION_GRANTED
                ) {
                    recordAudioPermissionLauncher.launch(Manifest.permission.RECORD_AUDIO)
                } else {
                    requestOverlayThenStartProjection()
                }
            }
        }

        @JavascriptInterface
        fun stopLiveProtection() {
            stopService(Intent(this@MainActivity, LiveShieldService::class.java))
        }

        @JavascriptInterface
        fun isLiveShieldActive(): Boolean = LiveShieldService.isRunning

        // "സാധാരണ കോൾ ഓട്ടോ-ചെക്ക്" feature: user picks the folder their
        // phone already saves call recordings to, once; after that every
        // new recording is checked automatically with no further action.
        @JavascriptInterface
        fun pickCallRecordingFolder() {
            runOnUiThread {
                val intent = Intent(Intent.ACTION_OPEN_DOCUMENT_TREE)
                folderPickerLauncher.launch(intent)
            }
        }

        @JavascriptInterface
        fun isCallWatcherActive(): Boolean {
            return getSharedPreferences(CallRecordingWatcherService.PREFS, Context.MODE_PRIVATE)
                .contains(CallRecordingWatcherService.KEY_FOLDER_URI)
        }

        @JavascriptInterface
        fun stopCallWatcher() {
            getSharedPreferences(CallRecordingWatcherService.PREFS, Context.MODE_PRIVATE)
                .edit().clear().apply()
            stopService(Intent(this@MainActivity, CallRecordingWatcherService::class.java))
        }

        // ---------------------------------------------------------------
        // Caller ID & Spam number check
        // ---------------------------------------------------------------
        @JavascriptInterface
        fun isCallerIdActive(): Boolean {
            val enabledSetting = packageManager.getComponentEnabledSetting(
                ComponentName(this@MainActivity, CallerIdReceiver::class.java)
            )
            return enabledSetting == PackageManager.COMPONENT_ENABLED_STATE_ENABLED
        }

        @JavascriptInterface
        fun startCallerId() {
            runOnUiThread {
                val needed = arrayOf(
                    Manifest.permission.READ_PHONE_STATE,
                    Manifest.permission.READ_CALL_LOG
                )
                val missing = needed.filter {
                    ActivityCompat.checkSelfPermission(this@MainActivity, it) !=
                        PackageManager.PERMISSION_GRANTED
                }
                if (missing.isEmpty()) {
                    setCallerIdReceiverEnabled(true)
                    webView.evaluateJavascript("refreshCallerIdStatus && refreshCallerIdStatus()", null)
                } else {
                    callerIdPermissionLauncher.launch(missing.toTypedArray())
                }
            }
        }

        @JavascriptInterface
        fun stopCallerId() {
            setCallerIdReceiverEnabled(false)
        }

        // ---------------------------------------------------------------
        // Family Protection (one-tap SMS alert to saved family numbers,
        // via an smsto: intent — see FamilyProtectionHelper; no SEND_SMS
        // permission needed)
        // ---------------------------------------------------------------
        @JavascriptInterface
        fun getFamilyNumbers(): String {
            return FamilyProtectionHelper.getNumbersAsJson(this@MainActivity)
        }

        @JavascriptInterface
        fun addFamilyNumber(number: String) {
            FamilyProtectionHelper.addNumber(this@MainActivity, number)
        }

        @JavascriptInterface
        fun removeFamilyNumber(number: String) {
            FamilyProtectionHelper.removeNumber(this@MainActivity, number)
        }
    }
}
