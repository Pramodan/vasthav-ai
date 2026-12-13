"""
Multilingual scam-script / keyword detection.

This complements the acoustic/visual deepfake detectors: even when a voice is
a real human (not an AI clone), the *words* being said can themselves be the
giveaway of a scam call (OTP fraud, "digital arrest", fake KYC update, parcel/
customs scams, lottery scams, remote-access-app scams, etc). Vasthav AI flags
these phrases regardless of whether the voice itself is flagged as fake.

Keyword lists are intentionally short and high-signal (common real-world scam
phrases reported in India) rather than exhaustive, to keep false positives low.
"""

SCAM_PHRASES = {
    "en": [
        "otp", "one time password", "kyc update", "account will be blocked",
        "account blocked", "account suspended", "send money", "gift card",
        "urgent payment", "digital arrest", "cbi", "income tax notice",
        "customs department", "parcel held", "you have won", "lottery",
        "claim your prize", "share your pin", "share your otp",
        "remote access", "anydesk", "teamviewer", "install this app",
        "bank account frozen", "legal action", "arrest warrant",
    ],
    "hi": [
        "ओटीपी", "खाता बंद", "खाता सस्पेंड", "तुरंत भुगतान", "डिजिटल अरेस्ट",
        "सीबीआई", "आयकर नोटिस", "कस्टम विभाग", "पार्सल रोका", "लॉटरी",
        "इनाम जीता", "अपना पिन शेयर करें", "रिमोट एक्सेस", "एनीडेस्क",
        "बैंक खाता फ्रीज", "गिरफ्तारी वारंट",
    ],
    "ml": [
        "ഒടിപി", "അക്കൗണ്ട് ബ്ലോക്ക്", "അക്കൗണ്ട് സസ്പെൻഡ്", "ഉടൻ പണം അയക്കൂ",
        "ഡിജിറ്റൽ അറസ്റ്റ്", "സിബിഐ", "ആദായ നികുതി നോട്ടീസ്", "കസ്റ്റംസ്",
        "പാഴ്സൽ തടഞ്ഞു", "ലോട്ടറി", "സമ്മാനം നേടി", "പിൻ പങ്കിടരുത്",
        "റിമോട്ട് ആക്സസ്", "എനിഡെസ്ക്", "ബാങ്ക് അക്കൗണ്ട് മരവിപ്പിച്ചു",
        "അറസ്റ്റ് വാറണ്ട്",
    ],
    "ta": [
        "ஓடிபி", "கணக்கு முடக்கப்பட்டது", "கணக்கு இடைநிறுத்தம்", "உடனடி பணம்",
        "டிஜிட்டல் கைது", "சிபிஐ", "வருமான வரி அறிவிப்பு", "சுங்கத் துறை",
        "பார்சல் தடுக்கப்பட்டது", "லாட்டரி", "பரிசு வென்றீர்கள்",
        "பின் பகிர வேண்டாம்", "தொலை அணுகல்", "வங்கி கணக்கு முடக்கம்",
        "கைது வாரண்ட்",
    ],
    "te": [
        "ఓటిపి", "ఖాతా బ్లాక్", "ఖాతా సస్పెండ్", "తక్షణ చెల్లింపు",
        "డిజిటల్ అరెస్ట్", "సిబిఐ", "ఆదాయపు పన్ను నోటీసు", "కస్టమ్స్ శాఖ",
        "పార్సెల్ నిలిపివేయబడింది", "లాటరీ", "బహుమతి గెలిచారు",
        "పిన్ షేర్ చేయవద్దు", "రిమోట్ యాక్సెస్", "బ్యాంక్ ఖాతా స్తంభన",
        "అరెస్ట్ వారెంట్",
    ],
    "kn": [
        "ಒಟಿಪಿ", "ಖಾತೆ ಬ್ಲಾಕ್", "ಖಾತೆ ಸ್ಥಗಿತ", "ತಕ್ಷಣ ಪಾವತಿ",
        "ಡಿಜಿಟಲ್ ಅರೆಸ್ಟ್", "ಸಿಬಿಐ", "ಆದಾಯ ತೆರಿಗೆ ಸೂಚನೆ", "ಕಸ್ಟಮ್ಸ್ ಇಲಾಖೆ",
        "ಪಾರ್ಸೆಲ್ ತಡೆಹಿಡಿಯಲಾಗಿದೆ", "ಲಾಟರಿ", "ಬಹುಮಾನ ಗೆದ್ದಿದ್ದೀರಿ",
        "ಪಿನ್ ಹಂಚಿಕೊಳ್ಳಬೇಡಿ", "ರಿಮೋಟ್ ಆಕ್ಸೆಸ್", "ಬ್ಯಾಂಕ್ ಖಾತೆ ಸ್ಥಗಿತ",
        "ಬಂಧನ ವಾರಂಟ್",
    ],
}

# Languages tried, in order, when transcribing audio whose spoken language is
# unknown (free speech-recognition APIs need a language hint, they don't
# auto-detect). Ordered with Indian languages first since that is this app's
# primary audience.
RECOGNITION_LANGUAGES = [
    ("ml-IN", "ml"),
    ("hi-IN", "hi"),
    ("en-IN", "en"),
    ("ta-IN", "ta"),
    ("te-IN", "te"),
    ("kn-IN", "kn"),
]


def detect_scam_keywords(transcript: str, lang: str = "en") -> list[str]:
    """Return the scam phrases found in `transcript` for the given language,
    plus always checking the English list (scam calls often mix in English
    words like "OTP" or "CBI" even inside another language)."""
    if not transcript:
        return []
    text = transcript.lower()
    found = []
    phrase_lists = SCAM_PHRASES.get(lang, []) + (SCAM_PHRASES["en"] if lang != "en" else [])
    for phrase in phrase_lists:
        if phrase.lower() in text and phrase not in found:
            found.append(phrase)
    return found
