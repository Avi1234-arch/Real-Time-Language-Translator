# =============================================================================
# translator_core.py — Core Engine for Real-Time Language Translator
# All the heavy-lifting functions: speech input, translation, speech output
# =============================================================================

import speech_recognition as sr
from googletrans import Translator
from gtts import gTTS
import pyttsx3
import os
import tempfile
import pygame
import time


# ─────────────────────────────────────────────
# SECTION 1 — SPEECH RECOGNIZER SETUP
# ─────────────────────────────────────────────

def create_recognizer(energy_threshold=300, pause_threshold=0.8):
    """
    Create and configure a SpeechRecognizer instance.
    
    energy_threshold : minimum mic energy to consider as speech (higher = less sensitive)
    pause_threshold  : seconds of silence before a phrase is considered complete
    """
    recognizer = sr.Recognizer()
    recognizer.energy_threshold = energy_threshold
    recognizer.pause_threshold = pause_threshold
    recognizer.dynamic_energy_threshold = True   # auto-adjusts to ambient noise
    return recognizer


def list_microphones():
    """Return a list of (index, name) tuples for all available microphones."""
    mics = []
    for index, name in enumerate(sr.Microphone.list_microphone_names()):
        mics.append((index, name))
    return mics


# ─────────────────────────────────────────────
# SECTION 2 — SPEECH TO TEXT
# ─────────────────────────────────────────────

def listen_from_mic(recognizer, source_lang="en-US", mic_index=None, timeout=5, phrase_limit=10):
    """
    Capture audio from microphone and convert it to text using Google Speech API.

    Parameters:
        recognizer  : sr.Recognizer instance
        source_lang : BCP-47 language code for recognition (e.g. 'en-US', 'hi-IN')
        mic_index   : specific microphone device index (None = system default)
        timeout     : seconds to wait for speech to start before giving up
        phrase_limit: max seconds for a single phrase capture

    Returns:
        (text: str, error: str | None)
        On success → ("recognised text", None)
        On failure → ("", "error description")
    """
    mic = sr.Microphone(device_index=mic_index)
    with mic as source:
        # Calibrate for ambient noise for 1 second before listening
        recognizer.adjust_for_ambient_noise(source, duration=1)
        try:
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)
        except sr.WaitTimeoutError:
            return "", "No speech detected within timeout. Please try again."

    try:
        text = recognizer.recognize_google(audio, language=source_lang)
        return text.strip(), None
    except sr.UnknownValueError:
        return "", "Could not understand audio. Please speak more clearly."
    except sr.RequestError as e:
        return "", f"Speech Recognition API error: {e}"


def listen_from_text(text):
    """
    Pass-through for typed input — returns the text as-is with no error.
    Used so the GUI can unify the voice and text input code paths.
    """
    return text.strip(), None


# ─────────────────────────────────────────────
# SECTION 3 — TRANSLATION
# ─────────────────────────────────────────────

def translate_text(text, target_lang="hi", source_lang="auto"):
    """
    Translate text using Google Translate (via googletrans library).

    Parameters:
        text        : the string to translate
        target_lang : 2-letter ISO language code for the output language (e.g. 'hi', 'fr')
        source_lang : source language code or 'auto' for automatic detection

    Returns:
        (translated_text: str, detected_source: str, error: str | None)
    """
    if not text:
        return "", "en", "Input text is empty."

    translator = Translator()
    try:
        result = translator.translate(text, dest=target_lang, src=source_lang)
        detected = result.src  # language that was auto-detected
        return result.text, detected, None
    except Exception as e:
        return "", "en", f"Translation error: {e}"


# ─────────────────────────────────────────────
# SECTION 4 — TEXT TO SPEECH  (gTTS + pygame)
# ─────────────────────────────────────────────

def speak_with_gtts(text, lang="hi"):
    """
    Convert text to speech using Google Text-to-Speech (gTTS) and play it.
    gTTS gives natural-sounding voices for many languages.

    Saves audio to a temporary MP3, plays it via pygame, then deletes the file.
    
    Returns:
        error: str | None
    """
    if not text:
        return "No text to speak."
    try:
        tts = gTTS(text=text, lang=lang, slow=False)

        # Write to a temp file (avoids file-locking issues on Windows)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as fp:
            tmp_path = fp.name
        tts.save(tmp_path)

        # Play using pygame mixer
        pygame.mixer.init()
        pygame.mixer.music.load(tmp_path)
        pygame.mixer.music.play()

        # Wait for playback to finish
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)

        pygame.mixer.music.unload()
        os.remove(tmp_path)
        return None

    except Exception as e:
        return f"TTS error: {e}"


def speak_with_pyttsx3(text, lang_hint="en"):
    """
    Fallback TTS using pyttsx3 (fully offline, Windows SAPI5 voices).
    Sound quality is lower than gTTS but works without internet.

    lang_hint is informational only — pyttsx3 uses whatever voices are
    installed on the system; it does not auto-switch voice language.
    
    Returns:
        error: str | None
    """
    if not text:
        return "No text to speak."
    try:
        engine = pyttsx3.init()
        engine.setProperty("rate", 160)    # words per minute
        engine.setProperty("volume", 0.9)  # 0.0 – 1.0
        engine.say(text)
        engine.runAndWait()
        engine.stop()
        return None
    except Exception as e:
        return f"pyttsx3 TTS error: {e}"


# ─────────────────────────────────────────────
# SECTION 5 — HISTORY MANAGER
# ─────────────────────────────────────────────

class TranslationHistory:
    """
    Simple in-memory log of every translation performed.
    Supports saving to a plain-text file.
    """

    def __init__(self):
        self.entries = []   # list of dicts

    def add(self, original, translated, src_lang, tgt_lang):
        """Record one translation event."""
        entry = {
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "source_lang": src_lang,
            "target_lang": tgt_lang,
            "original": original,
            "translated": translated,
        }
        self.entries.append(entry)
        return entry

    def save_to_file(self, filepath="translation_history.txt"):
        """
        Write all history entries to a UTF-8 text file.
        Returns error string on failure, None on success.
        """
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write("=" * 60 + "\n")
                f.write("       TRANSLATION HISTORY\n")
                f.write("=" * 60 + "\n\n")
                for i, e in enumerate(self.entries, 1):
                    f.write(f"[{i}] {e['timestamp']}\n")
                    f.write(f"    {e['source_lang'].upper()} → {e['target_lang'].upper()}\n")
                    f.write(f"    Original   : {e['original']}\n")
                    f.write(f"    Translated : {e['translated']}\n\n")
            return None
        except Exception as e:
            return str(e)

    def clear(self):
        """Wipe all history entries."""
        self.entries.clear()


# ─────────────────────────────────────────────
# SECTION 6 — LANGUAGE REFERENCE TABLE
# ─────────────────────────────────────────────

# Dict mapping human-readable names to (googletrans code, gtts code, sr BCP-47 code)
LANGUAGES = {
    "English"    : ("en", "en", "en-US"),
    "Hindi"      : ("hi", "hi", "hi-IN"),
    "French"     : ("fr", "fr", "fr-FR"),
    "Spanish"    : ("es", "es", "es-ES"),
    "German"     : ("de", "de", "de-DE"),
    "Japanese"   : ("ja", "ja", "ja-JP"),
    "Chinese"    : ("zh-cn", "zh-CN", "zh-CN"),
    "Arabic"     : ("ar", "ar", "ar-SA"),
    "Portuguese" : ("pt", "pt", "pt-PT"),
    "Russian"    : ("ru", "ru", "ru-RU"),
    "Italian"    : ("it", "it", "it-IT"),
    "Korean"     : ("ko", "ko", "ko-KR"),
    "Bengali"    : ("bn", "bn", "bn-BD"),
    "Tamil"      : ("ta", "ta", "ta-IN"),
    "Telugu"     : ("te", "te", "te-IN"),
    "Gujarati"   : ("gu", "gu", "gu-IN"),
    "Marathi"    : ("mr", "mr", "mr-IN"),
    "Urdu"       : ("ur", "ur", "ur-PK"),
    "Turkish"    : ("tr", "tr", "tr-TR"),
    "Dutch"      : ("nl", "nl", "nl-NL"),
}
