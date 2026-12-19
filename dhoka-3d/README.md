<div align="center">

# 🛡️ DHOKA 3D

### دھوکہ 3D — ٹھگوں کو پہچانیں، اس سے پہلے کہ وہ آپ کو ٹھگیں
**A 3D fraud-defence game that trains Pakistanis to recognise and refuse scams — by *practising* it, under pressure, in their own language.**

![Python](https://img.shields.io/badge/python-3.8%2B-3776AB?logo=python&logoColor=white)
![pygame](https://img.shields.io/badge/pygame-2.x-2ea44f)
![PyOpenGL](https://img.shields.io/badge/PyOpenGL-3D-ff8c00)
![Urdu](https://img.shields.io/badge/%D8%A7%D8%B1%D8%AF%D9%88-supported-0b7a3b)
![Voice](https://img.shields.io/badge/voice-talk%20%2B%20listen-8a2be2)
![Platform](https://img.shields.io/badge/Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)
![License](https://img.shields.io/badge/license-MIT-brightgreen)
![Made in Pakistan](https://img.shields.io/badge/made%20in-Pakistan%20%F0%9F%87%B5%F0%9F%87%B0-01411C)

<img src="docs/screenshots/demo_walk.gif" width="760" alt="Walking through the 3D bazaar">

[🚀 Quick start](#-quick-start) · [✨ Features](#-features) · [🎙️ Voice mode](#️-voice-assistant--play-with-your-voice) · [🎮 Controls](#-controls) · [📸 Gallery](#-gallery) · [🧪 Evaluation](#-evaluation--research-kit) · [❓ FAQ](#-troubleshooting--faq)

</div>

---

## 🤔 Why Dhoka?

Smartphones and mobile wallets reached millions of Pakistanis faster than digital-safety skills. Posters and warnings tell people **what** a scam is — but nobody gets to **practise refusing one**, with a countdown running, a "bank officer" shouting in Urdu, and their savings on the line.

**Dhoka puts you inside that moment.** You walk through a bazaar, your home or a campus. Your phone rings. You have seconds to decide. Every choice has a consequence, and afterwards the game shows you **exactly which red flags you missed**.

<div align="center">
<img src="docs/screenshots/03_phone_decision.png" width="49%" alt="Phone call scam decision screen">
<img src="docs/screenshots/05_scammed_glitch.png" width="49%" alt="Scammed: glitch effect and flying coins">
</div>

> 💡 **Tip:** play with headphones and try **Voice mode** (`F5`). You can answer the scammer *out loud* — "block", "verify", "ignore".

---

## 📑 Table of contents

<details open>
<summary><b>Click to expand / collapse</b></summary>

1. [Quick start](#-quick-start)
2. [Features](#-features)
3. [Voice assistant — play with your voice](#️-voice-assistant--play-with-your-voice)
4. [Controls](#-controls)
5. [How a round works](#-how-a-round-works)
6. [Gallery](#-gallery)
7. [Can you spot the scam? (mini quiz)](#-can-you-spot-the-scam)
8. [Add your own scams](#-add-your-own-scams-no-code)
9. [Evaluation & research kit](#-evaluation--research-kit)
10. [HCI & Computer Graphics concepts](#-hci--computer-graphics-concepts-applied)
11. [Project structure & architecture](#-project-structure--architecture)
12. [Troubleshooting & FAQ](#-troubleshooting--faq)
13. [Roadmap](#️-roadmap)
14. [Credits, license & disclaimer](#-credits-license--disclaimer)

</details>

---

## 🚀 Quick start

> You need **Python 3.8+**. Full library list (with what each one is for): see **[requirements.md](requirements.md)**.

```bash
# 1. get the code
git clone https://github.com/YOUR-USERNAME/dhoka-3d.git
cd dhoka-3d

# 2. install the libraries
pip install -r requirements.txt

# 3. play!
python dhoka3d.py
```

<details>
<summary>🪟 <b>Windows + Spyder / Anaconda users (click)</b></summary>

1. Open **Anaconda Prompt** and run:
   ```
   pip install -r requirements.txt
   ```
2. Open `dhoka3d.py` in **Spyder** and press **F5**.
3. If the window freezes or doesn't open: `Run → Configuration per file → "Execute in an external system terminal"`.
4. Re-running? Use **Consoles → Restart kernel** between runs.

</details>

<details>
<summary>🐧 <b>Linux / 🍎 macOS (click)</b></summary>

```bash
# Linux only: OpenGL utility library
sudo apt install libglu1-mesa

python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python dhoka3d.py
```
macOS: PyOpenGL works with pygame's legacy OpenGL context; if microphone access is requested, allow it for your terminal/Python.

</details>

**First launch:** the game generates all its sounds/music itself (about 1–2 s). If you installed `edge-tts`, it also prepares Urdu + English voice clips in the background (needs internet **once**, then they are cached in `audio/`).

---

## ✨ Features

<table>
<tr>
<td width="50%" valign="top">

### 🎮 Gameplay
- **3 places:** Bazaar · Home · Campus
- **4 characters** with different savings & scam exposure
- **29 scenarios** (21 scams + 8 genuine messages)
- **3 levels:** Day → Evening → Night, getting harder
- **5 actions** per scam, countdown timer
- **Genuine messages mixed in** — blocking everything is punished
- **Adaptive difficulty** targets *your* weak spots
- **Hints, retry/practice, trust badges, ranks**
- **Game over** if your savings run out

</td>
<td width="50%" valign="top">

### 🎬 3D & graphics
- Real-time **OpenGL** scenes built from primitives
- **Third-person avatar** that walks, holds a phone, cheers 🎉 or slumps 😞
- Moving **rickshaws**, swaying bunting, ceiling fan, fountain, flying birds
- **Day/evening/night lighting**, sky gradient, clouds, lamp glow
- **Stress effects:** tunnel vision, blur, camera shake, dimming light
- **Glitch + flying coins** when you get scammed
- LOD, culling, display lists for smooth play

</td>
</tr>
<tr>
<td valign="top">

### 🎙️ Audio & voice
- **Everything is synthesised** — no sound files needed
- Phone **ring**, SMS / WhatsApp / app tones, vibration
- **Ambience** per place (crowd, birds, crickets, clock & TV)
- **Dynamic music** that turns tense as the timer drops
- **Voice assistant:** the game *talks* and *listens* (EN + اردو)

</td>
<td valign="top">

### 🌍 Inclusive by design
- **Full Urdu UI** with right-to-left layout
- **Low-literacy mode:** icons + read-aloud
- **Colour-blind palette**, large text, captions
- **Fully playable by keyboard *or* voice**
- Settings are remembered between sessions

</td>
</tr>
<tr>
<td valign="top">

### 📊 Learning that's measurable
- Built-in **pre-test / post-test**
- **SUS** usability questionnaire (10 items)
- **Weak-spot report** after every level
- **Teacher / bank dashboard** + CSV export
- **Certificate** (PNG) with your rank

</td>
<td valign="top">

### 🧩 Easy to extend
- Scams are **data** (`scenarios.json`) — add one without coding
- Drop in your own **recorded voice clips**
- One readable Python file, heavily commented
- Screenshot key (`F12`) for reports

</td>
</tr>
</table>

---

## 🎙️ Voice assistant — play with your voice

Press **`F5`** in the menu (or any time). Dhoka then **reads every screen aloud** and **listens for your answer** — no keyboard needed.

```mermaid
flowchart LR
    A[🎤 You speak] --> B[Mic + voice detection]
    B --> C[Speech recognition<br/>Urdu / English]
    C --> D{Which command?}
    D -->|block / verify / ignore...| E[Chooses the option<br/>exactly like pressing 1-5]
    D -->|start / continue / scam...| F[Navigates the menus & tests]
    E --> G[🔊 Game reads the result,<br/>red flags & explanation]
    F --> G
```

<details open>
<summary><b>🗣️ What can I say? (click to collapse)</b></summary>

| Where | Say this (English) | یا اردو میں |
|---|---|---|
| **Menu** | `start game` · `character` · `place` · `difficulty` · `language` · `pre test` · `scam book` · `dashboard` · `my name` | `شروع` · `کردار` · `مقام` · `دشواری` · `زبان` · `ٹیسٹ` · `سکیم بک` · `ڈیش بورڈ` |
| **Menu (direct)** | `student` · `uncle` · `housewife` · `shopkeeper` · `bazaar` · `home` · `campus` · `easy / normal / hard` · `urdu` · `english` | `طالب علم` · `انکل` · `کیمپس` · `بازار` · `آسان` · `سخت` |
| **Scam decision** | `share` · `ask` · `ignore` · `verify` · `block` — or `one` … `five` — or `hint` | `دے دو` · `پوچھو` · `چھوڑو` · `تصدیق` · `بلاک` · `اشارہ` |
| **Result card** | `continue` · `retry` · `repeat` | `آگے` · `دوبارہ مشق` · `دہراؤ` |
| **Tests** | `scam` or `genuine` (also `not a scam`) | `ٹھگی` یا `اصلی` |
| **SUS survey** | `one` … `five` | `ایک` … `پانچ` |
| **Anywhere** | `continue`, `back`, `menu`, `resume`, `quit` | `آگے`, `واپس`, `مینو`, `جاری`, `باہر` |

Natural sentences work too: *"I will block it"*, *"don't share the code"* (→ ignore), *"call the bank to verify"*.

</details>

**What the game reads aloud:** menu & tutorial · incoming call/SMS/WhatsApp · the full scam message (the caller speaks in a male voice) · the options · the verdict, points, money lost/saved · every red flag · the explanation · level reports · test questions · SUS questions · the scam book.

**Fair play:** the countdown **pauses while the assistant is reading** (press `SPACE` to skip the voice). The microphone is muted while the game talks, so it never hears itself — **headphones recommended**.

<details>
<summary>⚙️ <b>What does voice mode need?</b></summary>

| Part | Needs | Install |
|---|---|---|
| 🔊 Game *talks* | internet once (clips are cached) | `pip install edge-tts` |
| 🎤 Game *listens* | microphone + internet (Google speech recognition) | `pip install SpeechRecognition sounddevice` |

No `pyaudio` required — Dhoka captures the mic itself with `sounddevice` (easy on Windows). If something is missing, the menu tells you exactly what to install.

</details>

---

## 🎮 Controls

| Key | Action | | Key | Action |
|---|---|---|---|---|
| `W A S D` | Move (hold `SHIFT` to run) | | `1`–`5` | Choose an action |
| Mouse / arrows | Look around | | `H` | Hint (−10 pts) |
| `TAB` | First / third person | | `R` | Retry the scenario (practice) |
| `SPACE` | Answer phone sooner / skip voice | | `ENTER` | Continue |
| `ESC` | Pause | | `F12` | Save a screenshot |

<details>
<summary>📋 <b>Menu & accessibility keys</b></summary>

| Key | Action | Key | Action |
|---|---|---|---|
| `U` | Player name | `F1` | Colour-blind palette |
| `C` | Character | `F2` | Large text |
| `P` | Place | `F3` | Captions |
| `L` | Language (English ⇄ اردو) | `F4` | Low-literacy mode (icons + read-aloud) |
| `N` | Difficulty | `F5` | **Voice assistant** |
| `T` | Pre-test | `F6` | Mute |
| `B` | Scam Book | `F7` | Sound test |
| `D` | Dashboard | `-` / `+` | Volume |

</details>

---

## 🔁 How a round works

```mermaid
flowchart LR
    A[🚶 Explore the place] --> B[📱 Phone rings / buzzes]
    B --> C{⏱️ Decide in seconds}
    C -->|Share / tap / pay| D[💸 SCAMMED<br/>glitch + coins fly]
    C -->|Reply & ask| E[⚠️ Risky]
    C -->|Ignore| F[😐 Safe, not reported]
    C -->|Verify / Block| G[🛡️ SAFE + points]
    D --> H[📖 Red flags + why]
    E --> H
    F --> H
    G --> H
    H --> I{More rounds?}
    I -->|yes| A
    I -->|no| J[📊 Level report<br/>weak spots + badges]
```

| Action | If it's a **scam** | If it's **genuine** |
|---|---|---|
| 🅰️ Do what they ask | 💸 lose money, −60 pts | fine, +50 |
| 🅱️ Reply & ask | partial loss, −20 pts | fine, +40 |
| 🅲 Ignore | +45 pts (but *report* next time) | **+80 pts** |
| 🅳 Verify on the official number | **+80 pts** | +60 |
| 🅴 Block & report | **+100 pts** | ❌ over-block, −60 |

Answer with plenty of time left for a **speed bonus**. Finish a level without losing money for the **Zero-loss** badge.

---

## 📸 Gallery

<div align="center">

| 🏙️ Bazaar (day) | 🌙 Bazaar (night) |
|:---:|:---:|
| <img src="docs/screenshots/02_bazaar_walk.png" width="420"> | <img src="docs/screenshots/08_night_bazaar.png" width="420"> |
| 🏠 Home (evening) | 🎓 Campus + fountain |
| <img src="docs/screenshots/09_home_evening.png" width="420"> | <img src="docs/screenshots/10_campus_fountain.png" width="420"> |
| 😰 Stress effects | 🎉 Correct decision |
| <img src="docs/screenshots/04_stress.png" width="420"> | <img src="docs/screenshots/07_correct_cheer.png" width="420"> |
| 🇵🇰 Urdu (RTL) menu | 🇵🇰 Urdu gameplay |
| <img src="docs/screenshots/12_menu_urdu.png" width="420"> | <img src="docs/screenshots/13_urdu_decision.png" width="420"> |
| 🎙️ Voice mode | 📖 Scam Book |
| <img src="docs/screenshots/14_voice_mode.png" width="420"> | <img src="docs/screenshots/15_scam_book.png" width="420"> |
| 📊 Teacher / bank dashboard | 🏅 Certificate |
| <img src="docs/screenshots/16_dashboard.png" width="420"> | <img src="docs/screenshots/18_certificate.png" width="420"> |

<br>

<img src="docs/screenshots/demo_stress.gif" width="640" alt="Stress effects as the timer runs out">

*The countdown at work: vignette closes in, the picture blurs and shakes.*

</div>

---

## 🧠 Can you spot the scam?

Warm up before you play — click each box to reveal the answer.

<details>
<summary>1️⃣ &nbsp;<i>"Your account will be blocked in 10 minutes. We just sent a 6-digit code. Read it to me now."</i> — a caller from "Wallet Support"</summary>

🚨 **SCAM.** Real wallets never ask for your OTP or PIN. Red flags: **OTP request + urgency + pretending to be support**. → *Hang up and call the official number yourself.*
</details>

<details>
<summary>2️⃣ &nbsp;<i>"Rs 3,500 debited at ABC Mart. If this was not you, call the number on the back of your card. We never ask for your PIN or OTP."</i></summary>

✅ **GENUINE.** No link, no urgency, asks for no secrets, tells you to use the number on *your card*. Blocking it would waste points!
</details>

<details>
<summary>3️⃣ &nbsp;<i>"Ready to buy your sofa. To pay you, scan this QR code and enter your PIN."</i></summary>

🚨 **SCAM.** You never scan a code or type a PIN to *receive* money. A PIN is only for **sending**.
</details>

<details>
<summary>4️⃣ &nbsp;<i>"Salam, I'm your cousin Bilal, new number, phone broke. Send Rs 40,000 now. Don't tell anyone."</i></summary>

🚨 **SCAM.** New number + emotional pressure + secrecy + money. → *Call your cousin on his OLD number first.*
</details>

---

## ➕ Add your own scams (no code)

All scenarios live in **`scenarios.json`** (created on first run). Open it, copy an entry, change the text, save, restart the game. New built-in scams from future updates are merged in automatically.

```json
{
  "id": "my_new_scam",
  "ch": "wa",                       // call | sms | wa | app
  "sender": "Lucky Draw",
  "sender_ur": "Lucky Draw",
  "num": "+92 300 1234567",
  "scam": true,                     // false = genuine message
  "cats": ["link", "money"],        // otp | urgency | link | money | authority | emotion
  "flags": ["link", "fee", "greed", "unofficial"],
  "en": "You won! Pay Rs 500 fee: bit.ly/xyz",
  "ur": "آپ جیت گئے! 500 روپے فیس بھیجیں: bit.ly/xyz",
  "ex_en": "You cannot win a draw you never entered.",
  "ex_ur": "جس ڈرا میں حصہ نہیں لیا اس میں انعام نہیں نکلتا۔",
  "loss": 0.2,                      // share of savings lost if you fall for it
  "who": {"student": 1.5},          // how often each character meets it
  "places": []                      // [] = everywhere, or ["bazaar","campus","home"]
}
```
*(JSON has no comments — remove the `//` notes in your real file.)* Flag keys available: `otp unofficial urgency authority link fee greed emotional newnumber overpay fakeproof remoteapp fear spoof qr` (scams) and `g_nolink g_nosecret g_known g_calm g_own` (genuine).

**Own voice recordings?** Save `audio/<id>_ur.wav` (caller) or `audio/<id>_ex_ur.wav` (explanation) — your files are used before any generated voice.

---

## 🧪 Evaluation & research kit

Dhoka is built to produce **evidence**, not just fun.

```mermaid
flowchart LR
    A[Volunteer] --> B[📝 Pre-test<br/>6 screenshots: scam or genuine?]
    B --> C[🎮 Play 3 levels]
    C --> D[📝 Post-test<br/>6 NEW items]
    D --> E[📋 SUS questionnaire]
    E --> F[(dhoka_progress.json)]
    F --> G[📊 Dashboard + CSV export]
```

| Metric | Where it comes from | Target |
|---|---|---|
| Awareness improvement | post-test score − pre-test score | clear positive change |
| Usability | **SUS** (0–100) | ≥ 70 |
| Decision speed | average seconds per decision | ↓ over levels |
| Weak spots | per-category failure rate | see dashboard |

Press **`D`** in the menu for the dashboard (averages, weakest categories, top scores, recent sessions) and **`E`** inside it to export `dhoka_export.csv` for Excel / SPSS. Each finished session also earns a **certificate PNG** (name + rank + score).

---

## 🎓 HCI & Computer Graphics concepts applied

<details>
<summary><b>🧍 HCI principles (click)</b></summary>

| Principle | In Dhoka |
|---|---|
| Visibility of system status | Savings bar, timer, level/round, badges always on screen |
| Feedback | Instant sound + visual + score, then an explanation card |
| Error prevention & recovery | Safe failure (virtual money), practice retry of the same scenario |
| Learnability | Tutorial screen, plain-language prompts, hint button |
| Consistency & affordance | Same phone UI and five fixed actions every level |
| Cognitive load under pressure | One decision at a time; urgency is the thing being studied |
| Trust & deception cues | Teaches sender, link, urgency and request patterns |
| Localisation | Urdu RTL, local scams, local places, Urdu voices |
| Accessibility | Voice control, low-literacy mode, captions, colour-blind palette, large text, keyboard play |
| User testing | SUS + pre/post test built in |

</details>

<details>
<summary><b>🖥️ Computer-graphics concepts (click)</b></summary>

| Concept | Where |
|---|---|
| 3D modelling & primitives | Stalls, rooms, campus, phone, rickshaws, low-poly humans |
| Transformations | Walk cycle, phone shake, camera moves, spinning fan, flapping wings |
| Camera & projection | First/third person, over-the-shoulder, FOV narrowing with stress |
| Lighting & shading | Day / evening / night, point lamps, phone-screen glow, fog |
| Texturing | Procedural cobble/grass/wood/brick, Urdu text on 3D signboards |
| Animation | Characters, rickshaws, bunting, fountain, flag, birds, coins |
| Shaders / post-processing | Vignette (tunnel vision), blur, glitch, glow billboards |
| Particle systems | Coins, sparks, fountain water |
| Optimisation | Display lists, LOD, culling, procedural textures |

</details>

---

## 🗂️ Project structure & architecture

```
dhoka-3d/
├── dhoka3d.py            # the whole game (single, commented file)
├── README.md             # you are here
├── requirements.md       # every library explained
├── requirements.txt      # pip install -r requirements.txt
├── LICENSE
├── .gitignore
└── docs/
    └── screenshots/      # images & GIFs used in this README

# created at runtime (git-ignored):
#   scenarios.json · dhoka_progress.json · dhoka_settings.json
#   audio/ · fonts/ · dhoka_certificate_*.png · dhoka_export.csv
```

```mermaid
graph TD
    L[Game loop 60 FPS] --> R[OpenGL renderer<br/>worlds · avatar · particles · post-FX]
    L --> H[HUD<br/>pygame surface → texture]
    L --> A[Audio engine<br/>synthesised sounds + music]
    L --> V[Voice assistant]
    V --> N[Narrator<br/>TTS: edge-tts / gTTS / pyttsx3]
    V --> M[Mic<br/>sounddevice + speech recognition]
    M -->|text| P[Command parser EN/UR]
    P -->|same as key presses| L
    L --> D[(scenarios.json)]
    L --> S[(dhoka_progress.json)]
```

---

## ❓ Troubleshooting & FAQ

<details>
<summary><b>The window doesn't open / Spyder freezes</b></summary>

Run from a terminal (`python dhoka3d.py`) or in Spyder choose *Run → Configuration per file → Execute in an external system terminal*. Restart the kernel between runs.
</details>

<details>
<summary><b>No sound at all</b></summary>

Press `F7` (sound test) in the menu. The top-right corner of the menu shows the audio status, e.g. `Audio OK (44100 Hz, 2 ch)` or the reason it is off. Check `F6` (mute) and the volume (`-` / `+`).
</details>

<details>
<summary><b>The caller's voice / read-aloud doesn't work</b></summary>

`pip install edge-tts` and be online once — the menu shows `Voice: preparing clips n/116…` then `Voice ready`. Behind a firewall/VPN? Try `pip install gTTS` too. Offline? English-only fallback via `pip install pyttsx3`.
</details>

<details>
<summary><b>The microphone doesn't react</b></summary>

`pip install SpeechRecognition sounddevice`, allow microphone access, press `F5`. The red/green panel at the bottom-left shows the mic state (*Listening / Speaking – mic paused / No internet*). Use headphones, speak after the assistant finishes, keep sentences short.
</details>

<details>
<summary><b>Urdu shows boxes or disconnected letters</b></summary>

`pip install arabic-reshaper python-bidi`. If your PC fonts lack some Urdu letters, Dhoka downloads **Noto Sans Arabic** into `fonts/` automatically (internet needed once). You can also set `URDU_FONT_PATH` at the top of the script.
</details>

<details>
<summary><b>Low FPS on an old laptop</b></summary>

Lower `W, H = 1280, 720` near the top of `dhoka3d.py` (e.g. `960, 540`), close other apps, and use the Day level first (fewer lights).
</details>

<details>
<summary><b>Is my voice / data sent anywhere?</b></summary>

Only if you enable Voice mode: your speech is sent to **Google's speech-recognition service**, and text-to-speech uses **Microsoft Edge / Google TTS** servers. Nothing else leaves your PC. Progress and settings stay in local JSON files.
</details>

---

## 🗺️ Roadmap

- [x] 3 playable 3D places, 4 characters, 3 levels
- [x] Urdu + English, RTL layout
- [x] Stress effects, glitch, particles, post-processing
- [x] Voice assistant (talk + listen)
- [x] Pre/post test, SUS, dashboard, certificate
- [x] Scam Book, hints, adaptive difficulty
- [ ] More regional languages (Punjabi, Sindhi, Pashto)
- [ ] Mobile (Android) port
- [ ] Cloud dashboard + API so banks can add their own scam cases
- [ ] Multiplayer "family challenge" mode
- [ ] Offline speech recognition (Vosk)

Ideas or new scam patterns? **Open an issue or PR** — every real Pakistani scam you add makes someone safer. 🇵🇰

---

## 👩‍💻 Credits, license & disclaimer

**Author:** Rubab Waheed · Reg. No. 242201041 · BSCS-5-A  
**Institute:** Institute of Space Technology, KICSIT Kahuta Campus  
**Course:** Human-Computer Interaction & Computer Graphics (Lab)  
**Supervisor:** Ma'am Ayesha Maqsood

**Built with:** [pygame](https://www.pygame.org) · [PyOpenGL](https://pyopengl.sourceforge.net) · [NumPy](https://numpy.org) · [arabic-reshaper](https://github.com/mpcabd/python-arabic-reshaper) · [python-bidi](https://github.com/MeirKriheli/python-bidi) · [edge-tts](https://github.com/rany2/edge-tts) · [SpeechRecognition](https://github.com/Uberi/speech_recognition) · [sounddevice](https://python-sounddevice.readthedocs.io) · Noto Sans Arabic font (SIL OFL).

Licensed under the **MIT License** — see [LICENSE](LICENSE).

> ⚠️ **Disclaimer:** Dhoka 3D is an **educational** project. All phone numbers, links, brand-like names and amounts in the scenarios are **fictional** and not affiliated with any real company, bank, wallet, telecom or government body. Real helplines and procedures differ — if you are targeted by a real scam, contact your bank or the relevant authority through their **official** channels.

<div align="center">

**If Dhoka taught you something, give it a ⭐ and share it with someone's parents or grandparents.**

*Stay alert. Pause. Verify. Never share your OTP.* 🛡️

</div>
