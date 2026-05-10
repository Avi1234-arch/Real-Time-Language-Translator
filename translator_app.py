# =============================================================================
# translator_app.py — Real-Time Language Translator  (Tkinter GUI)
#
# Features:
#   ✓ Voice input via microphone
#   ✓ Text input option
#   ✓ Language selection dropdowns (20 languages)
#   ✓ gTTS speech output with pygame
#   ✓ Real-time translation loop
#   ✓ Full translation history with save-to-file
#   ✓ Swap languages button
#   ✓ Dark, modern UI
# =============================================================================

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time

# Import our core engine
from translator_core import (
    create_recognizer,
    listen_from_mic,
    translate_text,
    speak_with_gtts,
    TranslationHistory,
    LANGUAGES,
)

# ─────────────────────────────────────────────
# COLOUR PALETTE  (dark industrial theme)
# ─────────────────────────────────────────────
BG          = "#0f1117"   # main background
PANEL       = "#1a1d27"   # card / panel background
BORDER      = "#2e3148"   # subtle border
ACCENT      = "#4f8ef7"   # primary blue accent
ACCENT2     = "#7c5cbf"   # secondary purple accent
SUCCESS     = "#3ecf8e"   # green
WARNING     = "#f7b731"   # amber
ERROR       = "#fc5c65"   # red
TEXT        = "#e8eaf6"   # primary text
MUTED       = "#8892b0"   # secondary/muted text
FONT_MAIN   = ("Segoe UI", 11)
FONT_BOLD   = ("Segoe UI", 11, "bold")
FONT_TITLE  = ("Segoe UI", 18, "bold")
FONT_MONO   = ("Consolas", 10)
FONT_SMALL  = ("Segoe UI", 9)


# ─────────────────────────────────────────────
# HELPER — Rounded button factory
# ─────────────────────────────────────────────

def make_button(parent, text, command, bg=ACCENT, fg="white", width=14, **kw):
    """Create a styled flat button (tk.Button has no border-radius, we fake it with padding)."""
    btn = tk.Button(
        parent, text=text, command=command,
        bg=bg, fg=fg, activebackground=BORDER, activeforeground=TEXT,
        font=FONT_BOLD, relief="flat", cursor="hand2",
        padx=12, pady=6, width=width, **kw
    )
    btn.bind("<Enter>", lambda e: btn.config(bg=_lighten(bg)))
    btn.bind("<Leave>", lambda e: btn.config(bg=bg))
    return btn


def _lighten(hex_color):
    """Very simple hex colour brightener for hover effect."""
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i+2], 16) for i in (0, 2, 4))
    r, g, b = min(r + 30, 255), min(g + 30, 255), min(b + 30, 255)
    return f"#{r:02x}{g:02x}{b:02x}"


# ─────────────────────────────────────────────
# MAIN APPLICATION CLASS
# ─────────────────────────────────────────────

class TranslatorApp(tk.Tk):
    """
    Main application window.
    Inherits from tk.Tk so it IS the root window — no separate root.mainloop needed.
    """

    def __init__(self):
        super().__init__()

        # ── Window setup ──────────────────────────────
        self.title("🌐 Real-Time Language Translator")
        self.geometry("900x700")
        self.minsize(750, 600)
        self.configure(bg=BG)
        self.resizable(True, True)

        # ── State variables ───────────────────────────
        self.recognizer     = create_recognizer()
        self.history        = TranslationHistory()
        self.is_listening   = False      # is the live loop running?
        self.listen_thread  = None
        self.tts_engine     = tk.StringVar(value="gTTS (Online)")  # TTS choice

        # Language selections (display names from LANGUAGES dict)
        lang_names          = list(LANGUAGES.keys())
        self.src_lang_var   = tk.StringVar(value="English")
        self.tgt_lang_var   = tk.StringVar(value="Hindi")

        # ── Build UI ──────────────────────────────────
        self._build_header()
        self._build_lang_bar(lang_names)
        self._build_io_panels()
        self._build_controls()
        self._build_history_panel()
        self._build_status_bar()

        # ── Protocol ──────────────────────────────────
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ─────────────────────────────────────────
    # UI BUILDER METHODS
    # ─────────────────────────────────────────

    def _build_header(self):
        """Top title bar with app name and tagline."""
        frame = tk.Frame(self, bg=PANEL, pady=14)
        frame.pack(fill="x", padx=0, pady=0)

        tk.Label(frame, text="🌐  Real-Time Language Translator",
                 font=FONT_TITLE, bg=PANEL, fg=TEXT).pack()
        tk.Label(frame, text="Voice & Text  ·  20 Languages  ·  Instant Speech Output",
                 font=FONT_SMALL, bg=PANEL, fg=MUTED).pack()

    def _build_lang_bar(self, lang_names):
        """Language selector row: [Source ▼]  ⇄  [Target ▼]  + TTS selector."""
        frame = tk.Frame(self, bg=BG, pady=10)
        frame.pack(fill="x", padx=20)

        # Style the comboboxes
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TCombobox",
                         fieldbackground=PANEL, background=PANEL,
                         foreground=TEXT, selectbackground=ACCENT,
                         bordercolor=BORDER, arrowcolor=ACCENT,
                         padding=6)

        # Source language
        tk.Label(frame, text="From:", font=FONT_BOLD, bg=BG, fg=MUTED).pack(side="left")
        src_cb = ttk.Combobox(frame, textvariable=self.src_lang_var,
                               values=lang_names, state="readonly", width=14)
        src_cb.pack(side="left", padx=(4, 10))

        # Swap button
        swap_btn = tk.Button(frame, text="⇄", font=("Segoe UI", 14, "bold"),
                              bg=ACCENT2, fg="white", relief="flat",
                              cursor="hand2", padx=8, pady=2,
                              command=self._swap_languages)
        swap_btn.pack(side="left", padx=6)

        # Target language
        tk.Label(frame, text="To:", font=FONT_BOLD, bg=BG, fg=MUTED).pack(side="left", padx=(10, 4))
        tgt_cb = ttk.Combobox(frame, textvariable=self.tgt_lang_var,
                               values=lang_names, state="readonly", width=14)
        tgt_cb.pack(side="left", padx=(0, 20))

        # TTS engine choice
        tk.Label(frame, text="Voice:", font=FONT_BOLD, bg=BG, fg=MUTED).pack(side="left")
        tts_cb = ttk.Combobox(frame, textvariable=self.tts_engine,
                               values=["gTTS (Online)", "pyttsx3 (Offline)"],
                               state="readonly", width=16)
        tts_cb.pack(side="left", padx=4)

    def _build_io_panels(self):
        """Two side-by-side text areas: Original | Translated."""
        container = tk.Frame(self, bg=BG)
        container.pack(fill="both", expand=True, padx=20, pady=(0, 6))
        container.columnconfigure(0, weight=1)
        container.columnconfigure(1, weight=1)
        container.rowconfigure(1, weight=1)

        # ── Labels ──
        tk.Label(container, text="📥  Original", font=FONT_BOLD,
                 bg=BG, fg=ACCENT).grid(row=0, column=0, sticky="w", pady=(6, 2))
        tk.Label(container, text="📤  Translation", font=FONT_BOLD,
                 bg=BG, fg=SUCCESS).grid(row=0, column=1, sticky="w", pady=(6, 2), padx=(20, 0))

        # ── Original text box (editable — for typed input) ──
        self.original_text = tk.Text(
            container, wrap="word", bg=PANEL, fg=TEXT,
            insertbackground=ACCENT, font=FONT_MAIN,
            relief="flat", bd=0, padx=10, pady=10,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=ACCENT
        )
        self.original_text.grid(row=1, column=0, sticky="nsew")

        # ── Translated text box (read-only) ──
        self.translated_text = tk.Text(
            container, wrap="word", bg=PANEL, fg=SUCCESS,
            font=FONT_MAIN, relief="flat", bd=0, padx=10, pady=10,
            highlightthickness=1, highlightbackground=BORDER,
            highlightcolor=SUCCESS, state="disabled"
        )
        self.translated_text.grid(row=1, column=1, sticky="nsew", padx=(20, 0))

    def _build_controls(self):
        """Action buttons row below the text panels."""
        frame = tk.Frame(self, bg=BG, pady=8)
        frame.pack(fill="x", padx=20)

        # Microphone / Stop listening toggle
        self.mic_btn = make_button(frame, "🎙 Start Listening", self._toggle_listening,
                                    bg=ACCENT, width=16)
        self.mic_btn.pack(side="left", padx=(0, 8))

        # Translate typed text manually
        make_button(frame, "⚡ Translate Text", self._translate_typed,
                    bg=ACCENT2, width=15).pack(side="left", padx=(0, 8))

        # Speak the translation aloud
        make_button(frame, "🔊 Speak Result", self._speak_result,
                    bg="#2ecc71", width=14).pack(side="left", padx=(0, 8))

        # Clear both panels
        make_button(frame, "🗑 Clear", self._clear_panels,
                    bg="#555e7b", width=8).pack(side="left", padx=(0, 8))

        # Save history
        make_button(frame, "💾 Save History", self._save_history,
                    bg=WARNING, fg="#111", width=13).pack(side="right")

    def _build_history_panel(self):
        """Collapsible history section at the bottom."""
        self.history_frame = tk.Frame(self, bg=BG)
        self.history_frame.pack(fill="both", padx=20, pady=(0, 4))

        header = tk.Frame(self.history_frame, bg=PANEL, pady=4)
        header.pack(fill="x")
        tk.Label(header, text="📜  Translation History",
                 font=FONT_BOLD, bg=PANEL, fg=MUTED).pack(side="left", padx=10)

        # Clear history button
        make_button(header, "Clear History", self._clear_history,
                    bg=ERROR, width=12).pack(side="right", padx=6)

        self.history_box = tk.Text(
            self.history_frame, height=7, bg=PANEL, fg=MUTED,
            font=FONT_MONO, relief="flat", bd=0, padx=8, pady=6,
            state="disabled", highlightthickness=1,
            highlightbackground=BORDER
        )
        self.history_box.pack(fill="both", expand=True)

    def _build_status_bar(self):
        """Bottom status strip showing app state."""
        bar = tk.Frame(self, bg=PANEL, pady=5)
        bar.pack(fill="x", side="bottom")
        self.status_var = tk.StringVar(value="Ready — select a language pair and start translating!")
        tk.Label(bar, textvariable=self.status_var,
                 font=FONT_SMALL, bg=PANEL, fg=MUTED).pack(side="left", padx=12)

    # ─────────────────────────────────────────
    # HELPER — Thread-safe UI writers
    # ─────────────────────────────────────────

    def _set_original(self, text):
        """Write to the original text box (clears first)."""
        self.original_text.delete("1.0", "end")
        self.original_text.insert("1.0", text)

    def _set_translated(self, text):
        """Write to the translated text box (read-only guard lifted)."""
        self.translated_text.config(state="normal")
        self.translated_text.delete("1.0", "end")
        self.translated_text.insert("1.0", text)
        self.translated_text.config(state="disabled")

    def _set_status(self, msg, color=MUTED):
        self.status_var.set(msg)
        # We can't easily change label colour dynamically in a packed label,
        # so we'll keep it simple here.

    def _append_history(self, entry):
        """Add one entry to the on-screen history box."""
        self.history_box.config(state="normal")
        line = (f"[{entry['timestamp']}]  "
                f"{entry['source_lang'].upper()} → {entry['target_lang'].upper()}\n"
                f"  ▶ {entry['original']}\n"
                f"  ◀ {entry['translated']}\n"
                f"{'─'*60}\n")
        self.history_box.insert("end", line)
        self.history_box.see("end")
        self.history_box.config(state="disabled")

    # ─────────────────────────────────────────
    # ACTION — Swap languages
    # ─────────────────────────────────────────

    def _swap_languages(self):
        """Swap source and target language selections."""
        src = self.src_lang_var.get()
        tgt = self.tgt_lang_var.get()
        self.src_lang_var.set(tgt)
        self.tgt_lang_var.set(src)
        self._set_status(f"Swapped: {tgt} ↔ {src}")

    # ─────────────────────────────────────────
    # ACTION — Translate typed text
    # ─────────────────────────────────────────

    def _translate_typed(self):
        """
        Read whatever is in the original text box, translate it,
        and display the result. Runs in a background thread so the
        GUI doesn't freeze during network calls.
        """
        text = self.original_text.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Empty Input", "Please type something in the Original box.")
            return
        threading.Thread(target=self._do_translate, args=(text,), daemon=True).start()

    def _do_translate(self, original_text):
        """Background worker: translate + update UI + log history."""
        src_name = self.src_lang_var.get()
        tgt_name = self.tgt_lang_var.get()
        src_code = LANGUAGES[src_name][0]   # googletrans code
        tgt_code = LANGUAGES[tgt_name][0]

        self._set_status("⏳ Translating…")
        translated, detected_src, error = translate_text(
            original_text, target_lang=tgt_code,
            source_lang="auto" if src_code == "en" else src_code
        )

        if error:
            self._set_status(f"❌ {error}")
            self._set_translated(f"[Error: {error}]")
            return

        # Update UI from the background thread via `after` (thread-safe)
        self.after(0, self._set_translated, translated)
        self._set_status(f"✅ Translated from {detected_src.upper()} → {tgt_code.upper()}")

        # Log to history
        entry = self.history.add(original_text, translated, detected_src, tgt_code)
        self.after(0, self._append_history, entry)

    # ─────────────────────────────────────────
    # ACTION — Start / Stop live listening loop
    # ─────────────────────────────────────────

    def _toggle_listening(self):
        """Toggle the real-time microphone loop on/off."""
        if self.is_listening:
            self._stop_listening()
        else:
            self._start_listening()

    def _start_listening(self):
        self.is_listening = True
        self.mic_btn.config(text="⏹ Stop Listening", bg=ERROR)
        self._set_status("🎙 Listening… speak now!")
        self.listen_thread = threading.Thread(target=self._live_loop, daemon=True)
        self.listen_thread.start()

    def _stop_listening(self):
        self.is_listening = False
        self.mic_btn.config(text="🎙 Start Listening", bg=ACCENT)
        self._set_status("🔇 Listening stopped.")

    def _live_loop(self):
        """
        Continuous real-time translation loop.
        Runs on a background thread; communicates back to UI via self.after().
        Loop exits when self.is_listening is set to False.
        """
        src_name = self.src_lang_var.get()
        src_sr_code = LANGUAGES[src_name][2]   # BCP-47 for speech recognition

        while self.is_listening:
            # ── Step 1: Listen ──
            self.after(0, self._set_status, "🎙 Listening…")
            text, err = listen_from_mic(self.recognizer, source_lang=src_sr_code,
                                        timeout=5, phrase_limit=12)

            if err:
                self.after(0, self._set_status, f"⚠️  {err}")
                time.sleep(0.5)
                continue

            if not text:
                continue

            # ── Step 2: Show original ──
            self.after(0, self._set_original, text)
            self.after(0, self._set_status, "⏳ Translating…")

            # ── Step 3: Translate ──
            tgt_name = self.tgt_lang_var.get()
            tgt_code = LANGUAGES[tgt_name][0]
            src_code = LANGUAGES[src_name][0]

            translated, detected, err = translate_text(text, tgt_code, src_code)
            if err:
                self.after(0, self._set_status, f"❌ {err}")
                continue

            # ── Step 4: Show translation ──
            self.after(0, self._set_translated, translated)
            self.after(0, self._set_status, f"✅ {src_name} → {tgt_name}")

            # ── Step 5: Speak ──
            tgt_gtts = LANGUAGES[tgt_name][1]
            self._run_tts(translated, tgt_gtts)

            # ── Step 6: Log history ──
            entry = self.history.add(text, translated, detected, tgt_code)
            self.after(0, self._append_history, entry)

    # ─────────────────────────────────────────
    # ACTION — Speak current translation
    # ─────────────────────────────────────────

    def _speak_result(self):
        """Speak whatever is in the translated text box."""
        text = self.translated_text.get("1.0", "end").strip()
        if not text or text.startswith("[Error"):
            messagebox.showwarning("Nothing to Speak", "No translation available yet.")
            return
        tgt_name = self.tgt_lang_var.get()
        tgt_gtts = LANGUAGES[tgt_name][1]
        threading.Thread(target=self._run_tts, args=(text, tgt_gtts), daemon=True).start()

    def _run_tts(self, text, lang_code):
        """Select and run the correct TTS engine."""
        from translator_core import speak_with_pyttsx3
        engine = self.tts_engine.get()
        if engine == "gTTS (Online)":
            err = speak_with_gtts(text, lang=lang_code)
        else:
            err = speak_with_pyttsx3(text)
        if err:
            self.after(0, self._set_status, f"🔇 TTS Error: {err}")

    # ─────────────────────────────────────────
    # ACTION — Clear panels
    # ─────────────────────────────────────────

    def _clear_panels(self):
        self.original_text.delete("1.0", "end")
        self._set_translated("")
        self._set_status("Cleared.")

    # ─────────────────────────────────────────
    # ACTION — Save history to file
    # ─────────────────────────────────────────

    def _save_history(self):
        if not self.history.entries:
            messagebox.showinfo("No History", "Nothing to save yet.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")],
            initialfile="translation_history.txt"
        )
        if path:
            err = self.history.save_to_file(path)
            if err:
                messagebox.showerror("Save Failed", err)
            else:
                messagebox.showinfo("Saved", f"History saved to:\n{path}")

    # ─────────────────────────────────────────
    # ACTION — Clear history
    # ─────────────────────────────────────────

    def _clear_history(self):
        self.history.clear()
        self.history_box.config(state="normal")
        self.history_box.delete("1.0", "end")
        self.history_box.config(state="disabled")
        self._set_status("History cleared.")

    # ─────────────────────────────────────────
    # CLOSE HANDLER
    # ─────────────────────────────────────────

    def _on_close(self):
        """Gracefully stop threads before closing."""
        self._stop_listening()
        time.sleep(0.3)
        self.destroy()


# ─────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app = TranslatorApp()
    app.mainloop()
