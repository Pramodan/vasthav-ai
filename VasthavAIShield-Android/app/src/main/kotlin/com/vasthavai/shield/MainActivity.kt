package com.vasthavai.shield

import android.Manifest
import android.app.Activity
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

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        webView = WebView(this).apply {
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.allowFileAccess = true
            webViewClient = WebViewClient()
            addJavascriptInterface(WebAppInterface(), "AndroidBridge")
            loadUrl("file:///android_asset/app_ui.html")
        }
        setContentView(webView)

        mediaProjectionManager = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        if (!Settings.canDrawOverlays(this)) {
            startActivity(Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:$packageName")))
        }
    }

    inner class WebAppInterface {
        @JavascriptInterface
        fun startLiveProtection() {
            runOnUiThread {
                projectionLauncher.launch(mediaProjectionManager.createScreenCaptureIntent())
            }
        }

        @JavascriptInterface
        fun stopLiveProtection() {
            stopService(Intent(this@MainActivity, LiveShieldService::class.java))
        }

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
    }
}
