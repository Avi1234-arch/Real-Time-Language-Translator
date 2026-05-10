# =============================================================================
# translator_cli.py — Command-Line Version of the Real-Time Translator
#
# Use this if you don't want a GUI or are running in a headless environment.
# Run:  python translator_cli.py
# =============================================================================

from translator_core import (
    create_recognizer,
    listen_from_mic,
    translate_text,
    speak_with_gtts,
    TranslationHistory,
    LANGUAGES,
)
import sys


def choose_language(prompt, default):
    """Let the user pick a language by name from the terminal."""
    lang_list = list(LANGUAGES.keys())
    print(f"\n{prompt}")
    for i, name in enumerate(lang_list, 1):
        print(f"  {i:>2}. {name}")
    choice = input(f"\nEnter number (default = {default}): ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(lang_list):
        return lang_list[int(choice) - 1]
    return default


def run_cli():
    print("=" * 60)
    print("   🌐  Real-Time Language Translator  —  CLI Mode")
    print("=" * 60)

    # ── Language setup ──────────────────────────────────────────────
    src_name = choose_language("Select SOURCE language:", "English")
    tgt_name = choose_language("Select TARGET language:", "Hindi")
    src_codes = LANGUAGES[src_name]   # (translate_code, gtts_code, sr_code)
    tgt_codes = LANGUAGES[tgt_name]

    print(f"\n🎙  Speaking in  : {src_name}  ({src_codes[2]})")
    print(f"📤  Translating to: {tgt_name}  ({tgt_codes[0]})")
    print("\nPress Ctrl+C at any time to stop.\n")

    recognizer = create_recognizer()
    history    = TranslationHistory()

    # ── Real-time loop ───────────────────────────────────────────────
    round_num = 0
    try:
        while True:
            round_num += 1
            print(f"─── Round {round_num} {'─'*40}")
            print("🎙  Listening for speech...")

            # Step 1: Speech → Text
            text, err = listen_from_mic(recognizer, source_lang=src_codes[2])
            if err:
                print(f"⚠️   {err}")
                continue
            if not text:
                print("⚠️   No speech captured, trying again…")
                continue

            print(f"📥  You said    : {text}")

            # Step 2: Translate
            translated, detected, err = translate_text(text, tgt_codes[0], src_codes[0])
            if err:
                print(f"❌  Translation error: {err}")
                continue

            print(f"📤  Translation : {translated}")
            print(f"🔍  Detected src: {detected.upper()}")

            # Step 3: Speak
            tts_err = speak_with_gtts(translated, lang=tgt_codes[1])
            if tts_err:
                print(f"🔇  TTS error: {tts_err}")

            # Step 4: Log
            history.add(text, translated, detected, tgt_codes[0])

    except KeyboardInterrupt:
        print("\n\n🛑  Translator stopped by user.")
        if history.entries:
            save = input("💾  Save history to file? (y/n): ").strip().lower()
            if save == "y":
                path = input("   File path (default: translation_history.txt): ").strip()
                path = path or "translation_history.txt"
                err = history.save_to_file(path)
                print(f"   ✅  Saved to {path}" if not err else f"   ❌  {err}")
        print("Goodbye! 👋")
        sys.exit(0)


if __name__ == "__main__":
    run_cli()
