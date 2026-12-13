package com.vasthavai.shield

import android.app.Service
import android.content.Intent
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
import android.os.IBinder
import android.util.DisplayMetrics
import android.view.Gravity
import android.view.WindowManager
import android.widget.TextView
import kotlinx.coroutines.*
import okhttp3.*
import okhttp3.MediaType.Companion.toMediaTypeOrNull
import okhttp3.RequestBody.Companion.toRequestBody
import org.json.JSONObject
import java.io.ByteArrayOutputStream

class LiveShieldService : Service() {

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

    // Replace with your live Render backend URL (also update app_ui.html's SERVER_URL)
    private val baseServerUrl = "https://sathyam-ai.onrender.com"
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
        val resultCode = intent?.getIntExtra("RESULT_CODE", -1) ?: -1
        val resultData: Intent? = intent?.getParcelableExtra("DATA")
        if (resultCode != -1 && resultData != null) {
            val manager = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
            mediaProjection = manager.getMediaProjection(resultCode, resultData)
            startAudioCapture()
            startScreenFrameCapture()
        }
        return START_STICKY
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
