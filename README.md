# 🌐 Real-Time Language Translator — Python App

A voice-and-text language translator built with Python.  
Supports **20 languages**, real-time microphone input, natural TTS output, a full Tkinter GUI, and translation history saving.

---

## 📁 Project Files

```
translator_project/
├── translator_core.py   ← Core engine (speech, translation, TTS, history)
├── translator_app.py    ← GUI app (Tkinter — recommended)
├── translator_cli.py    ← Terminal/CLI app (no GUI needed)
└── README.md
```

---

## ⚙️ Step-by-Step Setup

### Step 1 — Python Version
Make sure you have **Python 3.8 or higher** installed.
```bash
python --version
```

### Step 2 — Install Dependencies
Run the following in your terminal (Command Prompt or PowerShell on Windows):

```bash
# Core libraries
pip install SpeechRecognition
pip install googletrans==4.0.0rc1
pip install gTTS
pip install pyttsx3
pip install pygame

# PyAudio for microphone access (Windows-specific wheel)
pip install pipwin
pipwin install pyaudio

# If pipwin fails, download the .whl from:
# https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio
# Then: pip install PyAudio‑0.2.11‑cp310‑cp310‑win_amd64.whl
```

### Step 3 — Verify Microphone
Your default system microphone will be used automatically.
To list all available mics, run this in Python:
```python
from translator_core import list_microphones
for idx, name in list_microphones():
    print(idx, name)
```

---

## 🚀 How to Run

### Option A — Tkinter GUI (Recommended)
```bash
python translator_app.py
```

### Option B — Command Line
```bash
python translator_cli.py
```

---

## 🖥️ GUI Feature Guide

| Feature | How to Use |
|---|---|
| **Language Selection** | Use the "From" and "To" dropdowns to choose any of 20 languages |
| **Swap Languages** | Click the ⇄ button to instantly swap source and target |
| **Voice Input** | Click "🎙 Start Listening" — speak, it translates in a loop |
| **Text Input** | Type in the Original box, click "⚡ Translate Text" |
| **Speak Result** | Click "🔊 Speak Result" to hear the translated text |
| **TTS Engine** | Switch between gTTS (online, natural) and pyttsx3 (offline) |
| **History** | All translations logged in the history panel automatically |
| **Save History** | Click "💾 Save History" to export a .txt file |

---

## 🌍 Supported Languages

| Language   | Translate Code | Speech Code |
|---|---|---|
| English    | en   | en-US |
| Hindi      | hi   | hi-IN |
| French     | fr   | fr-FR |
| Spanish    | es   | es-ES |
| German     | de   | de-DE |
| Japanese   | ja   | ja-JP |
| Chinese    | zh-cn| zh-CN |
| Arabic     | ar   | ar-SA |
| Portuguese | pt   | pt-PT |
| Russian    | ru   | ru-RU |
| Italian    | it   | it-IT |
| Korean     | ko   | ko-KR |
| Bengali    | bn   | bn-BD |
| Tamil      | ta   | ta-IN |
| Telugu     | te   | te-IN |
| Gujarati   | gu   | gu-IN |
| Marathi    | mr   | mr-IN |
| Urdu       | ur   | ur-PK |
| Turkish    | tr   | tr-TR |
| Dutch      | nl   | nl-NL |

---

## 🔧 Switching Languages Dynamically

### In the GUI
Simply select from the dropdowns at any time — even mid-session.

### In the CLI
Choose at startup. To change, restart the script (Ctrl+C, then `python translator_cli.py`).

### In Code
```python
from translator_core import translate_text, LANGUAGES

# Translate to French
result, _, err = translate_text("Hello world", target_lang="fr")

# Use the LANGUAGES dict to get codes
tgt_codes = LANGUAGES["Japanese"]   # ("ja", "ja", "ja-JP")
result, _, err = translate_text("Good morning", target_lang=tgt_codes[0])
```

---

## 🏗️ Architecture Explained

### `translator_core.py`
| Function | What it does |
|---|---|
| `create_recognizer()` | Creates a configured SpeechRecognition instance |
| `listen_from_mic()` | Captures microphone audio → returns recognized text |
| `listen_from_text()` | Pass-through for typed text (unifies input paths) |
| `translate_text()` | Calls Google Translate API via googletrans |
| `speak_with_gtts()` | Creates MP3 via gTTS, plays via pygame |
| `speak_with_pyttsx3()` | Offline TTS using Windows SAPI5 voices |
| `TranslationHistory` | Class: stores entries, saves to .txt |
| `LANGUAGES` | Dict of 20 languages with all required codes |

### `translator_app.py`
Tkinter GUI that wraps the core engine. Uses threading so the GUI never freezes during network calls (translation, TTS). All UI updates from threads go through `self.after()` (Tkinter's thread-safe update mechanism).

### `translator_cli.py`
Simple while-loop that calls core functions sequentially. Good for quick testing or headless servers.

---

## ❗ Common Issues & Fixes

| Problem | Fix |
|---|---|
| `PyAudio install fails` | Use `pipwin install pyaudio` or install from .whl |
| `No speech detected` | Check mic in Windows Sound Settings, speak louder |
| `googletrans error` | Use `pip install googletrans==4.0.0rc1` exactly |
| `gTTS error / no sound` | Install pygame: `pip install pygame` |
| `pyttsx3 crashes` | Run `pip install --upgrade pyttsx3` |
| `Recognition always fails` | Check internet connection (Google Speech API needs it) |

---

## 📦 All pip Commands in One Block

```bash
pip install SpeechRecognition googletrans==4.0.0rc1 gTTS pyttsx3 pygame pipwin
pipwin install pyaudio
```

---

## 📝 License
MIT — free to use, modify, and share.
