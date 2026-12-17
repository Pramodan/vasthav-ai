plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "com.vasthavai.shield"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.vasthavai.shield"
        minSdk = 29 // AudioPlaybackCaptureConfiguration requires API 29+
        targetSdk = 34
        versionCode = 2
        versionName = "1.1.0"

        // Shared-secret app API key: never hardcoded/committed. Read from an
        // env var (set locally, or from a GitHub Actions secret in CI -- see
        // .github/workflows/android-release.yml) and baked in as a
        // BuildConfig constant only inside the built binary, never in
        // source control. Must match APP_API_KEY on the Render backend.
        buildConfigField(
            "String",
            "VASTHAV_APP_API_KEY",
            "\"" + (System.getenv("VASTHAV_APP_API_KEY") ?: "") + "\""
        )
    }

    buildFeatures {
        buildConfig = true
    }

    // Release signing: reads from environment variables so the keystore
    // itself and its passwords never have to be committed to the repo.
    // In CI (see .github/workflows/android-release.yml) these are set from
    // GitHub Actions secrets; the keystore file is decoded from a secret at
    // build time into app/release.jks. Locally, Android Studio can also set
    // these as Gradle properties / env vars if you ever build a release here.
    val releaseStoreFile = System.getenv("ANDROID_KEYSTORE_PATH")
    val releaseStorePassword = System.getenv("ANDROID_KEYSTORE_PASSWORD")
    val releaseKeyAlias = System.getenv("ANDROID_KEY_ALIAS")
    val releaseKeyPassword = System.getenv("ANDROID_KEY_PASSWORD")
    val hasReleaseSigning = !releaseStoreFile.isNullOrBlank()

    signingConfigs {
        if (hasReleaseSigning) {
            create("release") {
                storeFile = file(releaseStoreFile!!)
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }

    buildTypes {
        release {
            isMinifyEnabled = false
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )
            if (hasReleaseSigning) {
                signingConfig = signingConfigs.getByName("release")
            }
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    kotlinOptions {
        jvmTarget = "17"
    }

    sourceSets["main"].apply {
        kotlin.srcDirs("src/main/kotlin")
    }
}

dependencies {
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.7.3")
    implementation("androidx.appcompat:appcompat:1.6.1")
    implementation("androidx.activity:activity-ktx:1.9.0")
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.documentfile:documentfile:1.0.1")
}
