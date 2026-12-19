# 📦 Requirements — Dhoka 3D

Everything you need to install, **what each library does**, and **what stops working if you skip it**.

> ⚡ **Just want it to work?**
> ```bash
> pip install -r requirements.txt
> python dhoka3d.py
> ```
> That one command installs everything below (core + Urdu + voice).

---

## 1. System requirements

| | Minimum | Recommended |
|---|---|---|
| **Python** | 3.8 | 3.10 – 3.12 |
| **OS** | Windows 10/11, Linux, macOS | Windows 10/11 |
| **Graphics** | Any GPU/driver with **OpenGL 2.1+** (integrated graphics is fine) | — |
| **RAM** | 2 GB | 4 GB |
| **Disk** | ~30 MB (code + screenshots) + ~10 MB for cached voice clips | — |
| **Screen** | 1280 × 720 | — |
| **Audio out** | Speakers or headphones | 🎧 headphones (so the mic doesn't hear the game) |
| **Microphone** | Only for *voice control* | Headset mic |
| **Internet** | Only for voice (see §4) | — |

Tested with: Python 3.12 · pygame 2.6 · PyOpenGL 3.1 · NumPy 2.x.

---

## 2. The libraries at a glance

| # | Library | Role | Required? | If missing… |
|---|---|---|---|---|
| 1 | **pygame** | window, input, fonts, 2D HUD, audio mixer | ✅ **Required** | game can't start |
| 2 | **PyOpenGL** | all the 3D rendering | ✅ **Required** | game can't start |
| 3 | **NumPy** | procedural textures, synthesised sounds & music | ✅ **Required** | game can't start |
| 4 | **arabic-reshaper** | joins Urdu letters correctly | 🟡 Strongly recommended | Urdu mode is disabled (English only) |
| 5 | **python-bidi** | right-to-left text order for Urdu | 🟡 Strongly recommended | Urdu mode is disabled |
| 6 | **edge-tts** | natural Urdu + English voices (caller, read-aloud) | 🟢 Recommended | no spoken voices (text + sound effects still work) |
| 7 | **SpeechRecognition** | turns your speech into text (voice control) | 🔵 For voice control | can't *listen* to you (keyboard still works) |
| 8 | **sounddevice** | records the microphone | 🔵 For voice control | can't *listen* (see PyAudio alternative) |
| 9 | gTTS | backup text-to-speech if edge-tts fails | ⚪ Optional | edge-tts only |
| 10 | pyttsx3 | offline English text-to-speech (no internet) | ⚪ Optional | no offline voice |
| 11 | PyAudio | alternative to `sounddevice` for the mic | ⚪ Optional | `sounddevice` is used instead |
| 12 | Pillow | *only* needed to rebuild the README GIFs | ⚪ Dev only | nothing |

Python's standard library covers everything else (`json`, `csv`, `threading`, `queue`, `hashlib`, `asyncio`, …) — nothing to install.

---

## 3. Install, step by step

### 3.1 Core (the game itself)

```bash
pip install pygame PyOpenGL numpy
```

### 3.2 Urdu support

```bash
pip install arabic-reshaper python-bidi
```
- Dhoka checks that your Windows fonts can really draw every Urdu letter. If not, it **auto-downloads the free *Noto Sans Arabic* font** into a `fonts/` folder (internet needed once).
- To use your own font, set `URDU_FONT_PATH = r"C:\path\to\font.ttf"` at the top of `dhoka3d.py`.

### 3.3 Voice — the game *talks*

```bash
pip install edge-tts
```
Optional backups:
```bash
pip install gTTS          # alternative online voice
pip install pyttsx3       # offline English voice (uses Windows SAPI)
```
First launch downloads ~116 short clips (2 languages × 29 scenarios × message + explanation) and caches them in `audio/`. After that, the scam calls work **offline**. New sentences (e.g. result summaries) are generated on first use and cached too.

### 3.4 Voice — the game *listens*

```bash
pip install SpeechRecognition sounddevice
```
Then press **`F5`** in the game. You don't need PyAudio.

---

## 4. Which features need the internet?

| Feature | Internet? |
|---|---|
| 3D game, sounds, music, ambience, Urdu UI, tests, dashboard, certificate | ❌ **No** — works fully offline |
| Spoken voices (first time) | ✅ once, then cached |
| Spoken voices (already cached) | ❌ No |
| Listening to your voice (Google Speech Recognition) | ✅ **Yes**, every time |
| Auto-download of the Urdu font | ✅ once, only if your PC fonts need it |

---

## 5. Platform notes

<details>
<summary>🪟 <b>Windows (Anaconda / Spyder)</b></summary>

1. Open **Anaconda Prompt** → `pip install -r requirements.txt`.
2. In **Spyder**: open `dhoka3d.py` → **F5**. If the window doesn't appear: *Run → Configuration per file → Execute in an external system terminal*.
3. Between runs use **Consoles → Restart kernel**.
4. You may see pip messages such as *"dependency conflicts… transformers requires sentencepiece"* — these are about **other** packages already on your PC and are **harmless** for Dhoka. To avoid them completely, use a fresh virtual environment:
   ```bash
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
5. `PyAudio` often fails to build on Windows — **you don't need it**. Use `sounddevice` (already in `requirements.txt`).
   If you really want PyAudio: `pip install pipwin` then `pipwin install pyaudio`.
6. Windows may ask for **microphone permission**: Settings → Privacy → Microphone → allow desktop apps.
</details>

<details>
<summary>🐧 <b>Linux (Ubuntu / Debian)</b></summary>

```bash
sudo apt update
sudo apt install python3-venv libglu1-mesa libportaudio2
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python dhoka3d.py
```
- `libglu1-mesa` → OpenGL utility library (PyOpenGL needs it).
- `libportaudio2` → microphone access for `sounddevice`.
- No GPU / running in a VM? Mesa software rendering works (slower).
</details>

<details>
<summary>🍎 <b>macOS</b></summary>

```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python dhoka3d.py
```
Apple deprecated OpenGL but it still runs. Allow microphone access for Terminal/Python when asked.
</details>

<details>
<summary>📴 <b>Installing offline / for a lab with no internet</b></summary>

On a PC **with** internet:
```bash
pip download -r requirements.txt -d wheels
```
Copy the `wheels/` folder to the lab PC, then:
```bash
pip install --no-index --find-links wheels -r requirements.txt
```
Also copy the generated `audio/` and `fonts/` folders next to `dhoka3d.py` so voices and Urdu font work without internet.
</details>

---

## 6. Check your install

```bash
python -c "import pygame, OpenGL, numpy; print('✅ core OK')"
python -c "import arabic_reshaper, bidi; print('✅ Urdu OK')"
python -c "import edge_tts; print('✅ voices OK')"
python -c "import speech_recognition, sounddevice; print('✅ voice control OK')"
```
Or just start the game — the **top-right corner of the menu** tells you the status:

| What you see | Meaning |
|---|---|
| `Audio OK (44100 Hz, 2 ch)` | sound works |
| `Voice ready: 116 clips (edge-tts)` | spoken voices ready |
| `Voice: preparing clips 12/116 …` | still downloading, wait a minute |
| `Voice: offline → pip install edge-tts` | voice library missing or no internet |
| Bottom-left mic panel *Listening…* | the game can hear you |
| `Mic needs: pip install SpeechRecognition sounddevice` | voice-control libraries missing |

---

## 7. Common installation problems

| Problem | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'OpenGL'` | `pip install PyOpenGL` (capital **P**, **O**, **G**, **L**) |
| `OpenGL.error.NullFunctionError` / blank window | update your graphics driver; try the external-terminal run mode |
| `ImportError: libGLU.so.1` (Linux) | `sudo apt install libglu1-mesa` |
| `OSError: PortAudio library not found` (Linux) | `sudo apt install libportaudio2` |
| `pip install pyaudio` fails | skip it — use `sounddevice` |
| Urdu letters appear as boxes | install `arabic-reshaper python-bidi`; allow the one-time font download |
| `edge-tts` can't connect | check firewall/VPN; try `pip install gTTS` |
| Everything silent | press `F7` in the menu; check `F6` (mute) and system volume |
| Old pip can't find a package | `python -m pip install --upgrade pip` |

Still stuck? Open an **Issue** on GitHub and paste: your OS, Python version (`python --version`), and the text shown in the top-right corner of the menu.
