package com.vasthavai.shield

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.PixelFormat
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.AudioAttributes
import android.media.AudioFormat
import android.media.AudioPlaybackCaptureConfiguration
import android.media.AudioRecord
import android.media.Image
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.IBinder
import android.util.DisplayMetrics
import android.view.Gravity
import android.view.WindowManager
import android.widget.TextView
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import kotlinx.coroutines.*
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.ByteArrayOutputStream

class LiveShieldService : Service() {

    companion object {
        // Tracks whether Live Shield is currently running so the UI (and
        // MainActivity, via the JS bridge) can reflect the real state after
        // the app is reopened, instead of always assuming it's off.
        @Volatile
        var isRunning: Boolean = false
            private set

        const val NOTIF_CHANNEL_ID = "vasthav_live_shield"
        const val NOTIF_CHANNEL_NAME = "Live Shield സജീവം"
        const val FOREGROUND_NOTIF_ID = 9002
    }

    private lateinit var windowManager: WindowManager
    private lateinit var floatingBadge: TextView
    private var mediaProjection: MediaProjection? = null
    private var audioRecord: AudioRecord? = null

    // --- Screen-frame capture (video-call deepfake detection) ---
    private var imageReader: ImageReader? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var lastFrameSentAt = 0L
    private val frameIntervalMs = 2500L // throttle: send at most one frame every 2.5s

    private val serviceScope = CoroutineScope(Dispatchers.IO + Job())
    private val client = OkHttpClient()

    // Single source of truth for the backend host. If this ever changes,
    // also update app_ui.html's SERVER_URL, CallerIdReceiver's
    // BASE_SERVER_URL and CallRecordingWatcherService's baseServerUrl.
    private val baseServerUrl = "https://vasthav-backend.onrender.com"
    private val audioEndpoint = "$baseServerUrl/analyze/live-chunk"
    private val videoEndpoint = "$baseServerUrl/analyze/video-frame"

    override fun onCreate() {
        super.onCreate()
        windowManager = getSystemService(WINDOW_SERVICE) as WindowManager
        floatingBadge = TextView(this).apply {
            text = "🟢 Vasthav AI: സുരക്ഷിതം"
            setTextColor(Color.WHITE)
            setBackgroundColor(Color.parseColor("#16A34A"))
            setPadding(32, 18, 32, 18)
            textSize = 13f
        }

        val params = WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.END
            x = 24
            y = 120
        }
        windowManager.addView(floatingBadge, params)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        // REQUIRED: this service is started with startForegroundService() and
        // declares foregroundServiceType="mediaProjection" in the manifest.
        // Android kills the app (ForegroundServiceDidNotStartInTimeException)
        // if startForeground() isn't called within seconds of that — so this
        // must run first, before any capture setup.
        createNotificationChannel()
        val notification = NotificationCompat.Builder(this, NOTIF_CHANNEL_ID)
            .setSmallIcon(android.R.drawable.ic_lock_idle_lock)
            .setContentTitle("Vasthav AI Live Shield സജീവം")
            .setContentText("കോളുകളും വീഡിയോ കോളുകളും തത്സമയം പരിശോധിക്കുന്നു.")
            .setOngoing(true)
            .build()
        ServiceCompat.startForeground(
            this,
            FOREGROUND_NOTIF_ID,
            notification,
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION
            } else {
                0
            }
        )

        val resultCode = intent?.getIntExtra("RESULT_CODE", -1) ?: -1
        val resultData: Intent? = intent?.getParcelableExtra("DATA")
        if (resultCode != -1 && resultData != null) {
            val manager = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            mediaProjection = manager.getMediaProjection(resultCode, resultData)
            isRunning = true
            startAudioCapture()
            startScreenFrameCapture()
        } else {
            // Started without valid projection data (e.g. after an unexpected
            // process restart) — nothing useful to do, stop cleanly rather
            // than sit as a dead foreground service.
            stopSelf()
        }
        return START_STICKY
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val channel = NotificationChannel(
                NOTIF_CHANNEL_ID, NOTIF_CHANNEL_NAME, NotificationManager.IMPORTANCE_LOW
            )
            val manager = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
            manager.createNotificationChannel(channel)
        }
    }

    // ------------------------------------------------------------------
    // Audio capture (voice-call deepfake detection)
    // ------------------------------------------------------------------
    private fun startAudioCapture() {
        val projection = mediaProjection ?: return
        val config = AudioPlaybackCaptureConfiguration.Builder(projection)
            .addMatchingUsage(AudioAttributes.USAGE_MEDIA)
            .addMatchingUsage(AudioAttributes.USAGE_VOICE_COMMUNICATION)
            .build()

        val sampleRate = 16000
        val bufferSize = AudioRecord.getMinBufferSize(sampleRate, AudioFormat.CHANNEL_IN_MONO, AudioFormat.ENCODING_PCM_16BIT)

        audioRecord = AudioRecord.Builder()
            .setAudioFormat(
                AudioFormat.Builder()
                    .setEncoding(AudioFormat.ENCODING_PCM_16BIT)
                    .setSampleRate(sampleRate)
                    .setChannelMask(AudioFormat.CHANNEL_IN_MONO)
                    .build()
            )
            .setBufferSizeInBytes(bufferSize)
            .setAudioPlaybackCaptureConfig(config)
            .build()

        audioRecord?.startRecording()

        serviceScope.launch {
            val chunk = ByteArray(sampleRate * 4)
            while (isActive) {
                val read = audioRecord?.read(chunk, 0, chunk.size) ?: 0
                if (read > 0) sendAudioChunk(chunk.copyOf(read))
                delay(2000)
            }
        }
    }

    private fun sendAudioChunk(bytes: ByteArray) {
        val body = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("audio_chunk", "sample.pcm", bytes.toRequestBody("application/octet-stream".toMediaTypeOrNull()))
            .build()

        try {
            client.newCall(Request.Builder().url(audioEndpoint).post(body).build()).execute().use { res ->
                if (res.isSuccessful) {
                    val json = JSONObject(res.body?.string() ?: "{}")
                    updateBadgeFromResult(json, prefix = "ശബ്ദം")
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    // ------------------------------------------------------------------
    // Screen-frame capture (video-call deepfake detection)
    // ------------------------------------------------------------------
    private fun startScreenFrameCapture() {
        val projection = mediaProjection ?: return

        val metrics = DisplayMetrics()
        windowManager.defaultDisplay.getRealMetrics(metrics)
        // Downscale captured frames to keep upload size and CPU use low.
        val width = (metrics.widthPixels / 2).coerceAtLeast(240)
        val height = (metrics.heightPixels / 2).coerceAtLeast(320)
        val density = metrics.densityDpi

        imageReader = ImageReader.newInstance(width, height, PixelFormat.RGBA_8888, 2)

        virtualDisplay = projection.createVirtualDisplay(
            "VasthavAIShieldCapture",
            width, height, density,
            android.hardware.display.DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader?.surface,
            null, null
        )

        imageReader?.setOnImageAvailableListener({ reader ->
            val now = System.currentTimeMillis()
            val image: Image? = reader.acquireLatestImage()
            if (image == null) return@setOnImageAvailableListener
            try {
                if (now - lastFrameSentAt >= frameIntervalMs) {
                    lastFrameSentAt = now
                    val jpegBytes = imageToJpegBytes(image, width, height)
                    if (jpegBytes != null) sendVideoFrame(jpegBytes)
                }
            } finally {
                image.close()
            }
        }, null)
    }

    private fun imageToJpegBytes(image: Image, width: Int, height: Int): ByteArray? {
        return try {
            val plane = image.planes[0]
            val buffer = plane.buffer
            val pixelStride = plane.pixelStride
            val rowStride = plane.rowStride
            val rowPadding = rowStride - pixelStride * width

            val bitmap = Bitmap.createBitmap(
                width + rowPadding / pixelStride, height, Bitmap.Config.ARGB_8888
            )
            bitmap.copyPixelsFromBuffer(buffer)

            val cropped = if (rowPadding == 0) bitmap else Bitmap.createBitmap(bitmap, 0, 0, width, height)
            val stream = ByteArrayOutputStream()
            cropped.compress(Bitmap.CompressFormat.JPEG, 70, stream)
            stream.toByteArray()
        } catch (e: Exception) {
            e.printStackTrace()
            null
        }
    }

    private fun sendVideoFrame(jpegBytes: ByteArray) {
        val body = MultipartBody.Builder()
            .setType(MultipartBody.FORM)
            .addFormDataPart("frame", "frame.jpg", jpegBytes.toRequestBody("image/jpeg".toMediaTypeOrNull()))
            .build()

        try {
            client.newCall(Request.Builder().url(videoEndpoint).post(body).build()).execute().use { res ->
                if (res.isSuccessful) {
                    val json = JSONObject(res.body?.string() ?: "{}")
                    updateBadgeFromResult(json, prefix = "വീഡിയോ")
                }
            }
        } catch (e: Exception) {
            e.printStackTrace()
        }
    }

    // ------------------------------------------------------------------
    // Shared badge update
    // ------------------------------------------------------------------
    private var lastFamilyAlertAtMs = 0L

    private fun updateBadgeFromResult(json: JSONObject, prefix: String) {
        val isFake = json.optString("status") == "fake"
        val conf = json.optDouble("confidence", 85.0)
        CoroutineScope(Dispatchers.Main).launch {
            if (isFake) {
                floatingBadge.text = "🚨 മുന്നറിയിപ്പ്: $prefix AI വ്യാജം ($conf%)"
                floatingBadge.setBackgroundColor(Color.parseColor("#DC2626"))
                // Debounce: a live stream sends many chunks/frames, so only
                // alert family once every 2 minutes per fake detection, not
                // on every single chunk.
                val now = System.currentTimeMillis()
                if (now - lastFamilyAlertAtMs > 2 * 60 * 1000) {
                    lastFamilyAlertAtMs = now
                    FamilyProtectionHelper.alertFamilyIfNeeded(applicationContext, "$prefix ലൈവ് കോൾ")
                }
            } else {
                floatingBadge.text = "🟢 സുരക്ഷിതം: $prefix യഥാർത്ഥമാണ് ($conf%)"
                floatingBadge.setBackgroundColor(Color.parseColor("#16A34A"))
            }
        }
    }

    override fun onDestroy() {
        super.onDestroy()
        isRunning = false
        serviceScope.cancel()
        audioRecord?.stop()
        audioRecord?.release()
        imageReader?.close()
        virtualDisplay?.release()
        mediaProjection?.stop()
        if (::floatingBadge.isInitialized) windowManager.removeView(floatingBadge)
    }

    override fun onBind(intent: Intent?): IBinder? = null
}
