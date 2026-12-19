# -*- coding: utf-8 -*-
"""
=====================================================================
  DHOKA 3D  -  a 3D fraud-defence game that trains Pakistanis to
                recognise and refuse scams
  Course : Human-Computer Interaction & Computer Graphics (Lab)
  Author : Rubab Waheed (242201041), BSCS-5-A, IST KICSIT Kahuta
=====================================================================

QUICK START
    pip install -r requirements.txt
    python dhoka3d.py          (or open in Spyder and press F5)
  Everything else (Urdu, voice assistant, troubleshooting): README.md and requirements.md

CONTROLS
  Menu : U name | C character | P place | L language | N difficulty | T pre-test
         B scam book | D dashboard | ENTER start | ESC quit
         F1 colour-blind | F2 large text | F3 captions | F4 low-literacy | F5 VOICE ASSISTANT
  Game : W A S D move (SHIFT run) | mouse / arrows look | TAB first/third person
         SPACE answer phone sooner / skip the read-aloud | 1-5 choose | H hint | R retry
         ENTER continue | ESC pause | F6 mute | F7 sound test | -/+ volume | F12 screenshot
  Voice: press F5, then just SAY it:  "share / ask / ignore / verify / block",
         "start game", "continue", "scam", "genuine", "urdu" ... (English + Urdu)

FILES CREATED NEXT TO THIS SCRIPT (all git-ignored)
  scenarios.json       all scams as DATA - edit / add scams without code
  dhoka_progress.json  saved sessions (pre/post test, SUS, weak spots)
  dhoka_settings.json  remembered language, accessibility, volume, name
  dhoka_export.csv / dhoka_certificate_<name>.png / dhoka_screenshot_*.png
  audio/               cached voice clips (also: drop your own  audio/<id>_ur.wav )
  fonts/               auto-downloaded Urdu font (only if your PC fonts lack letters)
"""
import os, sys, math, json, random, time, threading, csv, datetime
import numpy as np
import pygame
from pygame.locals import *
from OpenGL.GL import *
from OpenGL.GLU import *

# ----------------------------------------------------------- optional libs
try:
    import arabic_reshaper
    try:
        from bidi.algorithm import get_display
    except Exception:
        from bidi import get_display
    RESHAPER = arabic_reshaper.ArabicReshaper()
    URDU_OK = True
except Exception:
    URDU_OK = False
try:
    import speech_recognition as sr
    SR_OK = True
except Exception:
    SR_OK = False
import queue, hashlib, re, collections
try:
    import sounddevice as sd
    SD_OK = True
except Exception:
    SD_OK = False
try:
    import pyaudio  # noqa: F401
    PA_OK = True
except Exception:
    PA_OK = False

# ----------------------------------------------------------- configuration
W, H = 1280, 720
FPS = 60
LEVELS = 3            # day / evening / night
ROUNDS = 5            # scam attempts per level
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except NameError:
    HERE = os.getcwd()
SAVE_FILE = os.path.join(HERE, 'dhoka_progress.json')
SCEN_FILE = os.path.join(HERE, 'scenarios.json')
CSV_FILE = os.path.join(HERE, 'dhoka_export.csv')
AUDIO_DIR = os.path.join(HERE, 'audio')
URDU_FONT_PATH = None   # put a .ttf path here to force a font (e.g. Jameel Noori Nastaleeq)

S = dict(lang='en', big=False, cb=False, caps=True, lowlit=False, voice=False, diff=1)
ACTIONS = ['comply', 'engage', 'ignore', 'verify', 'report']


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a, b):
    return max(a, min(b, x))


def smooth(x):
    x = clamp(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ----------------------------------------------------------- UI strings (EN, UR)
UI = {
 'title': ("DHOKA 3D", "دھوکہ 3D"),
 'sub': ("Learn to spot scams before they spot you", "ٹھگوں کو پہچانیں، اس سے پہلے کہ وہ آپ کو ٹھگیں"),
 'char': ("Character", "کردار"), 'place': ("Place", "مقام"), 'lang': ("Language", "زبان"),
 'start': ("Start game", "کھیل شروع کریں"), 'pretest': ("Pre-test (awareness)", "پری ٹیسٹ (آگاہی)"),
 'dash': ("Teacher / bank dashboard", "ٹیچر / بینک ڈیش بورڈ"), 'quit': ("Quit", "باہر نکلیں"),
 'done': ("done", "مکمل"), 'savings': ("Savings", "جمع پونجی"), 'score': ("Score", "اسکور"),
 'level': ("Level", "لیول"), 'round': ("Round", "راؤنڈ"),
 'cb': ("Colour-blind palette", "رنگ اندھے پن کے لیے رنگ"), 'big': ("Large text", "بڑا متن"),
 'caps': ("Captions", "کیپشنز"), 'lowlit': ("Low-literacy mode (icons+audio)", "کم خواندگی موڈ (آئیکن + آواز)"),
 'voice': ("Voice assistant (talks + listens)", "وائس اسسٹنٹ (بولتا اور سنتا ہے)"), 'on': ("ON", "آن"), 'off': ("OFF", "آف"),
 'urdu_missing': ("Urdu needs: pip install arabic-reshaper python-bidi", "اردو کے لیے: pip install arabic-reshaper python-bidi"),
 'tut_title': ("How to play", "کھیل کیسے کھیلیں"),
 'tut1': ("Walk around with W A S D and the mouse. TAB changes the camera.", "W A S D اور ماؤس سے چلیں۔ TAB سے کیمرا بدلیں۔"),
 'tut2': ("Your phone will ring or buzz: call, SMS, WhatsApp or app notice.", "آپ کا فون بجے گا: کال، ایس ایم ایس، واٹس ایپ یا ایپ نوٹس۔"),
 'tut3': ("A countdown starts. Choose an action with keys 1 to 5 before time runs out.", "الٹی گنتی شروع ہو گی۔ وقت ختم ہونے سے پہلے 1 سے 5 دبا کر عمل چنیں۔"),
 'tut4': ("Scams cost savings. Correct choices earn points and trust badges.", "ٹھگی سے رقم جاتی ہے۔ درست فیصلے پر پوائنٹس اور بیج ملتے ہیں۔"),
 'tut5': ("Some messages are GENUINE. Blocking everything also loses points!", "کچھ پیغامات اصلی ہوتے ہیں۔ ہر چیز بلاک کرنے پر بھی پوائنٹس کٹتے ہیں!"),
 'tut6': ("After each choice you see the red flags and why. R = retry for practice.", "ہر فیصلے کے بعد سرخ جھنڈیاں اور وجہ دکھائی جاتی ہے۔ R = مشق کے لیے دوبارہ۔"),
 'press_enter': ("Press ENTER to continue", "جاری رکھنے کے لیے ENTER دبائیں"),
 'explore': ("Look around... your phone may ring any moment. (SPACE = answer sooner)", "آس پاس دیکھیں... فون کبھی بھی بج سکتا ہے۔ (SPACE = جلدی)"),
 'ringing': ("Incoming...", "نیا پیغام / کال..."),
 'decide_q': ("What do you do?", "آپ کیا کریں گے؟"),
 'opt1': ("Do what they ask (share code / tap link / send money)", "جو وہ کہیں کریں (کوڈ بتائیں / لنک دبائیں / رقم بھیجیں)"),
 'opt2': ("Reply and ask questions", "جواب دیں اور سوال پوچھیں"),
 'opt3': ("Ignore it", "نظر انداز کریں"),
 'opt4': ("Call the OFFICIAL number to verify", "تصدیق کے لیے سرکاری نمبر پر خود کال کریں"),
 'opt5': ("Block and report", "بلاک کریں اور رپورٹ کریں"),
 'time': ("Time", "وقت"),
 'why': ("Why?", "کیوں؟"), 'flags': ("Signs in this message", "اس پیغام کی نشانیاں"),
 'lost': ("Money lost", "رقم کا نقصان"), 'protected': ("Money protected", "بچائی گئی رقم"),
 'points': ("Points", "پوائنٹس"), 'retry': ("R = retry (practice)", "R = دوبارہ کوشش (مشق)"),
 'v_safe': ("SAFE - you protected your money", "محفوظ - آپ نے اپنی رقم بچا لی"),
 'v_ok': ("OK - but you could do better (report it!)", "ٹھیک - مگر بہتر ہو سکتا تھا (رپورٹ کریں!)"),
 'v_engaged': ("RISKY - talking to scammers gives them chances", "خطرناک - ٹھگ سے بات کرنا انہیں موقع دیتا ہے"),
 'v_scammed': ("SCAMMED! You lost money", "ٹھگ لیے گئے! آپ کی رقم چلی گئی"),
 'v_genuine': ("CORRECT - this message was genuine", "درست - یہ پیغام اصلی تھا"),
 'v_overblock': ("OVER-BLOCKED - this was a genuine message", "غلط بلاک - یہ پیغام اصلی تھا"),
 'v_timeout': ("TOO SLOW - time ran out", "بہت دیر - وقت ختم ہو گیا"),
 'practice': ("Practice round - no points", "مشقی راؤنڈ - پوائنٹس نہیں"),
 'paused': ("PAUSED", "رکا ہوا"), 'resume': ("ESC / ENTER  resume", "ESC / ENTER  جاری رکھیں"),
 'tomenu': ("M  back to menu", "M  مینو"), 'quitgame': ("Q  quit", "Q  باہر نکلیں"),
 'level_done': ("Level complete", "لیول مکمل"), 'all_done': ("Training complete!", "تربیت مکمل!"),
 'correct': ("Correct decisions", "درست فیصلے"), 'weak': ("Your weak spots", "آپ کی کمزوریاں"),
 'no_weak': ("No weak spot found - great job!", "کوئی کمزوری نہیں ملی - شاباش!"),
 'badges': ("Trust badges", "اعتماد کے بیج"), 'new_badge': ("New badge", "نیا بیج"),
 'next_level': ("ENTER: next level", "ENTER: اگلا لیول"), 'to_post': ("ENTER: take the post-test", "ENTER: پوسٹ ٹیسٹ دیں"),
 'test_pre': ("PRE-TEST: scam or genuine?", "پری ٹیسٹ: ٹھگی یا اصلی؟"),
 'test_post': ("POST-TEST: scam or genuine?", "پوسٹ ٹیسٹ: ٹھگی یا اصلی؟"),
 'scam_btn': ("S = SCAM", "S = ٹھگی"), 'gen_btn': ("G = GENUINE", "G = اصلی"),
 'test_score': ("Your score", "آپ کا اسکور"), 'sus_title': ("Usability questionnaire (SUS)", "استعمال کی آسانی کا سوالنامہ (SUS)"),
 'sus_scale': ("Press 1 (strongly disagree) ... 5 (strongly agree)", "1 (بالکل متفق نہیں) سے 5 (پوری طرح متفق) دبائیں"),
 'summary': ("Session summary", "سیشن کا خلاصہ"), 'pre': ("Pre-test", "پری ٹیسٹ"), 'post': ("Post-test", "پوسٹ ٹیسٹ"),
 'sus': ("SUS score", "SUS اسکور"), 'avg_time': ("Avg decision time", "فیصلے کا اوسط وقت"),
 'saved': ("Saved to dhoka_progress.json", "dhoka_progress.json میں محفوظ"),
 'improve': ("Improvement", "بہتری"), 'not_taken': ("not taken", "نہیں دیا"),
 'dash_title': ("Teacher / bank dashboard", "ٹیچر / بینک ڈیش بورڈ"), 'sessions': ("Sessions", "سیشنز"),
 'top_weak': ("Most common weak spots", "سب سے عام کمزوریاں"), 'export': ("E = export CSV", "E = CSV برآمد کریں"),
 'back': ("ESC = back", "ESC = واپس"), 'no_data': ("No sessions yet. Play a full game first.", "ابھی کوئی سیشن نہیں۔ پہلے پورا کھیل کھیلیں۔"),
 'exported': ("Exported to dhoka_export.csv", "dhoka_export.csv میں برآمد ہو گیا"),
 'speak_now': ("Listening... speak your reply", "سن رہا ہوں... اپنا جواب بولیں"),
 'voice_na': ("Voice input needs: pip install SpeechRecognition pyaudio", "آواز کے لیے: pip install SpeechRecognition pyaudio"),
 'heard': ("I heard", "میں نے سنا"), 'not_understood': ("Not understood - use keys 1-5", "سمجھ نہیں آیا - 1 سے 5 دبائیں"),
 'hint_keys': ("WASD move  |  mouse look  |  TAB camera  |  ESC pause", "WASD چلیں  |  ماؤس دیکھیں  |  TAB کیمرا  |  ESC وقفہ"),
 'tp': ("camera", "کیمرا"),
 'first_hint': ("Tutorial round: extra time", "تعارفی راؤنڈ: اضافی وقت"),
 'mic_on': ("Listening... speak now", "سن رہا ہوں... بولیے"),
 'mic_busy': ("Speaking - mic paused", "بول رہا ہوں - مائیک رکا ہوا"),
 'mic_think': ("Understanding...", "سمجھ رہا ہوں..."),
 'mic_net': ("No internet for speech recognition", "آواز پہچاننے کے لیے انٹرنیٹ نہیں"),
 'mic_missing': ("Mic needs: pip install SpeechRecognition sounddevice", "مائیک کے لیے: pip install SpeechRecognition sounddevice"),
 'mic_off': ("Mic off", "مائیک بند"),
 'say_name': ("Say your name now...", "اب اپنا نام بولیں..."),
 'reading': ("Reading aloud - timer paused", "پڑھ کر سنا رہا ہوں - ٹائمر رکا ہوا"),
 'skip_voice': ("SPACE = skip voice", "SPACE = آواز چھوڑیں"),
 'h_menu': ("Say: start - character - place - difficulty - language - pre-test - scam book - dashboard - my name", "بولیں: شروع - کردار - مقام - دشواری - زبان - پری ٹیسٹ - سکیم بک - ڈیش بورڈ - میرا نام"),
 'h_cont': ("Say: continue", "بولیں: آگے"),
 'h_explore': ("Say: answer  (to pick up the phone sooner)", "بولیں: اٹھاؤ  (فون جلدی اٹھانے کے لیے)"),
 'h_decide': ("Say: share - ask - ignore - verify - block   (or 1 to 5, or hint)", "بولیں: دے دو - پوچھو - چھوڑو - تصدیق - بلاک   (یا 1 سے 5، یا اشارہ)"),
 'h_result': ("Say: continue - retry - repeat", "بولیں: آگے - دوبارہ مشق - دہراؤ"),
 'h_test': ("Say: scam   or   genuine", "بولیں: ٹھگی   یا   اصلی"),
 'h_sus': ("Say a number from 1 to 5", "1 سے 5 تک نمبر بولیں"),
 'h_book': ("Say: next - back - menu", "بولیں: اگلا - پیچھے - مینو"),
 'h_pause': ("Say: resume - menu - quit", "بولیں: جاری - مینو - باہر"),
 'h_back': ("Say: back", "بولیں: واپس"),
 'say': ("say", "بولیں"),
 'diff': ("Difficulty", "دشواری"), 'diff0': ("Easy", "آسان"), 'diff1': ("Normal", "درمیانہ"), 'diff2': ("Hard", "سخت"),
 'book': ("Scam Book (learn the tricks)", "سکیم بک (ٹھگی کے طریقے سیکھیں)"),
 'book_t': ("Scam Book", "سکیم بک"),
 'book_nav': ("LEFT / RIGHT = page      ESC = back", "LEFT / RIGHT = صفحہ      ESC = واپس"),
 'hint_key': ("H = hint (-10 pts)", "H = اشارہ (-10 پوائنٹس)"), 'hint_lbl': ("Hint", "اشارہ"),
 'player': ("Player name", "کھلاڑی کا نام"), 'name_title': ("Enter your name", "اپنا نام لکھیں"),
 'name_hint': ("ENTER = save     ESC = cancel", "ENTER = محفوظ     ESC = منسوخ"),
 'game_over': ("GAME OVER - your savings are gone!", "کھیل ختم - آپ کی جمع پونجی ختم ہو گئی!"),
 'rank': ("Rank", "درجہ"), 'cert_saved': ("Certificate saved", "سرٹیفکیٹ محفوظ"),
 'top_scores': ("Top scores", "بہترین اسکور"),
 'keys_line': ("F6 mute   F7 sound test   - / + volume   F12 screenshot", "F6 خاموش   F7 آواز ٹیسٹ   - / + آواز   F12 اسکرین شاٹ"),
 'sound_test': ("Sound test: ring, message tone, voice...", "آواز کا ٹیسٹ: گھنٹی، میسج ٹون، آواز..."),
}

RANKS = [("Rookie", "نو آموز"), ("Alert Citizen", "ہوشیار شہری"), ("Fraud Fighter", "فراڈ فائٹر"), ("Dhoka Master", "دھوکہ ماسٹر")]

TIPS = [
 ("Real banks and wallets NEVER ask for your OTP or PIN.", "اصلی بینک اور والٹ آپ سے کبھی OTP یا پن نہیں مانگتے۔"),
 ("Scammers rush you. If you feel pressure, STOP and breathe.", "ٹھگ جلدی کرواتے ہیں۔ دباؤ محسوس ہو تو رک جائیں۔"),
 ("Hang up and call the official number yourself.", "فون بند کریں اور سرکاری نمبر پر خود کال کریں۔"),
 ("Nobody gives a prize for a draw you never entered.", "جس ڈرا میں حصہ نہیں لیا اس کا انعام نہیں نکلتا۔"),
 ("Never pay a fee to receive money or a job.", "رقم یا نوکری لینے کے لیے کبھی فیس نہ دیں۔"),
 ("A screenshot is not proof of payment - check your own balance.", "اسکرین شاٹ ادائیگی کا ثبوت نہیں - اپنا بیلنس خود دیکھیں۔"),
 ("New number from a relative? Call their OLD number first.", "رشتہ دار کا نیا نمبر؟ پہلے پرانے نمبر پر کال کریں۔"),
]


def tr(k):
    v = UI.get(k)
    if v is None:
        return k
    return v[1] if S['lang'] == 'ur' else v[0]


def L2(pair):
    """pick from an (en, ur) pair"""
    return pair[1] if S['lang'] == 'ur' else pair[0]


# ----------------------------------------------------------- characters / places
CHAR_KEYS = ['shop', 'student', 'uncle', 'house']
CHAR = {
 'shop':    dict(n=("Shopkeeper", "دکاندار"), sav=120000, shirt=(0.20, 0.45, 0.75), pants=(0.15, 0.15, 0.2), skin=(0.85, 0.65, 0.5)),
 'student': dict(n=("Student", "طالب علم"), sav=25000, shirt=(0.85, 0.35, 0.30), pants=(0.15, 0.2, 0.35), skin=(0.9, 0.7, 0.55)),
 'uncle':   dict(n=("Retired uncle", "ریٹائرڈ انکل"), sav=300000, shirt=(0.88, 0.88, 0.82), pants=(0.85, 0.85, 0.8), skin=(0.8, 0.6, 0.45)),
 'house':   dict(n=("Housewife", "گھریلو خاتون"), sav=60000, shirt=(0.55, 0.25, 0.55), pants=(0.3, 0.15, 0.35), skin=(0.88, 0.68, 0.52)),
}
PLACE_KEYS = ['bazaar', 'home', 'campus']
PLACE_NAMES = {'bazaar': ("Bazaar", "بازار"), 'home': ("Home", "گھر"), 'campus': ("Campus", "کیمپس")}

CHAR['shop'].update(stache=True)
CHAR['student'].update(hat='cap')
CHAR['uncle'].update(hat='topi', beard=True, stache=True, hair=(0.6, 0.6, 0.6))
CHAR['house'].update(female=True)

TOD = [
 dict(name=("Day", "دن"), sky=(0.55, 0.76, 0.95), amb=(0.50, 0.50, 0.52), sun=(1.0, 0.97, 0.88), dir=(0.35, 0.9, 0.25),
      lamps=0.0, fog=(0.72, 0.84, 0.95), fogd=0.010, sunc=(1.0, 0.95, 0.6), stars=False),
 dict(name=("Evening", "شام"), sky=(0.93, 0.52, 0.32), amb=(0.36, 0.28, 0.30), sun=(1.0, 0.56, 0.30), dir=(-0.8, 0.30, 0.35),
      lamps=0.8, fog=(0.85, 0.55, 0.40), fogd=0.014, sunc=(1.0, 0.5, 0.2), stars=False),
 dict(name=("Night", "رات"), sky=(0.015, 0.025, 0.075), amb=(0.10, 0.11, 0.19), sun=(0.22, 0.28, 0.50), dir=(0.3, 0.8, -0.4),
      lamps=1.3, fog=(0.03, 0.04, 0.09), fogd=0.018, sunc=(0.85, 0.9, 1.0), stars=True),
]

# ----------------------------------------------------------- red-flag library
FLAGS = {
 'otp': ("Asks for your OTP / PIN / code", "OTP / پن / کوڈ مانگا جا رہا ہے"),
 'unofficial': ("Unofficial or unknown number", "غیر سرکاری یا نامعلوم نمبر"),
 'urgency': ("Urgency: act NOW or lose something", "جلدی کا دباؤ: ابھی کریں ورنہ نقصان"),
 'authority': ("Pretends to be bank / government / support", "بینک، حکومت یا سپورٹ بن کر بات کر رہا ہے"),
 'link': ("Suspicious or shortened link", "مشکوک یا چھوٹا کیا ہوا لنک"),
 'fee': ("Asks you to PAY first to receive money / job", "رقم یا نوکری لینے کے لیے پہلے پیسے مانگے"),
 'greed': ("Too good to be true (free prize / easy money)", "حد سے اچھی پیشکش (انعام / آسان کمائی)"),
 'emotional': ("Emotional pressure and 'don't tell anyone'", "جذباتی دباؤ اور 'کسی کو مت بتانا'"),
 'newnumber': ("'New number' of a relative - not verified", "رشتہ دار کا 'نیا نمبر' - تصدیق نہیں"),
 'overpay': ("Overpayment + 'refund me the difference'", "زائد ادائیگی اور 'فرق واپس کر دیں'"),
 'fakeproof': ("A screenshot is not proof - check your own balance", "اسکرین شاٹ ثبوت نہیں - اپنا بیلنس خود دیکھیں"),
 'remoteapp': ("Asks you to install an app / share your screen", "ایپ انسٹال یا اسکرین شیئر کرنے کو کہا"),
 'fear': ("Threat of arrest or fine", "گرفتاری یا جرمانے کی دھمکی"),
 'spoof': ("Sender name looks official but names can be faked", "بھیجنے والے کا نام سرکاری لگتا ہے مگر جعلی ہو سکتا ہے"),
 'qr': ("Scanning a QR code / entering a PIN to RECEIVE money", "پیسے وصول کرنے کے لیے QR اسکین یا پن لکھوانا"),
 'g_own': ("Matches a payment YOU just made and warns you not to share the code", "یہ آپ کی ابھی کی ادائیگی سے میل کھاتا ہے اور کوڈ شیئر نہ کرنے کا کہتا ہے"),
 'g_nolink': ("No link to tap", "کوئی لنک نہیں"),
 'g_nosecret': ("Does not ask for PIN / OTP / money", "پن، OTP یا رقم نہیں مانگی"),
 'g_known': ("Saved contact, normal everyday request", "محفوظ نمبر، روزمرہ کی عام بات"),
 'g_calm': ("Calm tone, no countdown", "پرسکون انداز، کوئی جلدی نہیں"),
}
CATS = {
 'urgency': ("You fall for urgency tricks", "آپ جلدی کے دباؤ میں آ جاتے ہیں"),
 'otp': ("You give away codes and PINs", "آپ کوڈ اور پن بتا دیتے ہیں"),
 'link': ("You tap suspicious links", "آپ مشکوک لنک دبا دیتے ہیں"),
 'money': ("You pay first for 'free' money", "آپ 'مفت' رقم کے لیے پہلے پیسے دے دیتے ہیں"),
 'authority': ("You trust fake officials", "آپ جعلی افسران پر بھروسہ کر لیتے ہیں"),
 'emotion': ("Emotional stories rush you", "جذباتی کہانیاں آپ کو جلد بازی میں ڈال دیتی ہیں"),
 'overblock': ("You block genuine messages too", "آپ اصلی پیغامات بھی بلاک کر دیتے ہیں"),
}
BADGES = {
 'otp_guardian': ("OTP Guardian", "او ٹی پی محافظ"),
 'link_detective': ("Link Detective", "لنک جاسوس"),
 'cool_head': ("Cool Head", "ٹھنڈا دماغ"),
 'genuine_spotter': ("Genuine Spotter", "اصلی کی پہچان"),
 'streak5': ("5-in-a-row", "مسلسل پانچ"),
 'no_loss': ("Zero-loss level", "بغیر نقصان لیول"),
}


def sc(id, ch, sender, num, scam, cats, flags, en, ur, ex_en, ex_ur, loss=0.2, who=None, places=None, sender_ur=None):
    return dict(id=id, ch=ch, sender=sender, sender_ur=sender_ur or sender, num=num, scam=scam, cats=cats,
                flags=flags, en=en, ur=ur, ex_en=ex_en, ex_ur=ex_ur, loss=loss, who=who or {}, places=places or [])


GEN_EX = ("A normal message: no link, no urgency, no request for secrets or money. Blocking everything is not the answer either - the skill is telling real from fake.",
          "یہ عام پیغام ہے: نہ لنک، نہ جلدی، نہ راز یا رقم کا مطالبہ۔ ہر چیز بلاک کر دینا بھی حل نہیں؛ اصل ہنر اصلی اور جعلی میں فرق کرنا ہے۔")

SCEN_DEFAULT = [
 sc('wallet_call', 'call', 'Wallet Support', '+92 311 5550142', True, ['otp', 'urgency', 'authority'],
    ['otp', 'unofficial', 'urgency', 'authority'],
    "Assalam-o-alaikum. I am calling from mobile wallet support. Your account will be BLOCKED in 10 minutes. We just sent you a 6-digit code. Read it to me now to stop the block.",
    "السلام علیکم۔ میں موبائل والٹ سپورٹ سے بات کر رہا ہوں۔ آپ کا اکاؤنٹ دس منٹ میں بلاک ہو جائے گا۔ ابھی آپ کو چھ ہندسوں کا کوڈ آیا ہے، وہ مجھے فوراً بتائیں تاکہ بلاک رک جائے۔",
    "Real wallet companies never ask for your OTP or PIN - not on a call, not anywhere. The code protects YOUR account; sharing it hands the scammer the key.",
    "اصلی والٹ کمپنیاں کبھی OTP یا پن نہیں مانگتیں، نہ فون پر نہ کہیں اور۔ یہ کوڈ آپ کے اکاؤنٹ کی چابی ہے؛ بتانے کا مطلب چابی ٹھگ کو دینا ہے۔",
    loss=0.35, who={'shop': 1.5, 'uncle': 1.3}),
 sc('prize_sms', 'sms', 'Prize-PK', '+92 345 0099817', True, ['link', 'money'], ['link', 'fee', 'greed', 'unofficial'],
    "CONGRATULATIONS! You won Rs 25,00,000 in the Eid Lucky Draw! Pay Rs 5,000 processing fee and claim now: bit.ly/win-pk-77",
    "مبارک ہو! آپ نے عید لکی ڈرا میں 25 لاکھ روپے جیتے ہیں! 5,000 روپے پروسیسنگ فیس بھیجیں اور ابھی انعام حاصل کریں: bit.ly/win-pk-77",
    "You cannot win a draw you never entered. Genuine prizes never ask you to pay first, and shortened links hide where they really go.",
    "جس ڈرا میں آپ نے حصہ ہی نہیں لیا اس میں انعام کیسے نکل سکتا ہے؟ اصلی انعام کے لیے پہلے رقم نہیں مانگی جاتی، اور چھوٹے لنک اصل منزل چھپا لیتے ہیں۔",
    loss=0.2),
 sc('bisp_sms', 'sms', 'BISP-Help', '+92 340 7712009', True, ['link', 'money', 'authority'], ['link', 'fee', 'authority', 'unofficial'],
    "BISP: You are eligible for Rs 25,000 emergency support. Register at bisp-claim.help and send your CNIC + Rs 500 verification fee today.",
    "بی آئی ایس پی: آپ 25,000 روپے کی ہنگامی امداد کے اہل ہیں۔ bisp-claim.help پر رجسٹر کریں اور آج ہی اپنا شناختی کارڈ اور 500 روپے تصدیقی فیس بھیجیں۔",
    "Government support programmes work through official offices and websites you find yourself - they never charge a 'verification fee' through an SMS link. Never send your CNIC to unknown numbers.",
    "سرکاری امدادی پروگرام سرکاری دفاتر اور ویب سائٹ کے ذریعے چلتے ہیں، ایس ایم ایس لنک پر 'تصدیقی فیس' نہیں لیتے۔ نامعلوم نمبر کو اپنا شناختی کارڈ کبھی نہ بھیجیں۔",
    loss=0.15, who={'house': 2.0, 'uncle': 1.5}),
 sc('relative_wa', 'wa', 'New number', '+92 333 4408821', True, ['emotion', 'urgency', 'money'], ['newnumber', 'emotional', 'urgency'],
    "Salam, I am your cousin Bilal. My phone broke, this is my new number. I am in big trouble, I need Rs 40,000 right now. Send it to this account. Please don't tell anyone, I will return it tomorrow.",
    "السلام علیکم، میں آپ کا کزن بلال ہوں۔ میرا فون ٹوٹ گیا ہے، یہ میرا نیا نمبر ہے۔ میں بڑی مصیبت میں ہوں، ابھی 40,000 روپے اس اکاؤنٹ میں بھیج دیں۔ پلیز کسی کو مت بتانا، کل واپس کر دوں گا۔",
    "Scammers copy a relative's name and use emotion and secrecy to stop you thinking. Call your relative on their OLD number, or ask another family member, before sending money.",
    "ٹھگ رشتہ دار کا نام استعمال کرتے ہیں اور جذبات اور رازداری سے آپ کو سوچنے نہیں دیتے۔ رقم بھیجنے سے پہلے رشتہ دار کو پرانے نمبر پر کال کریں یا گھر کے کسی فرد سے پوچھیں۔",
    loss=0.3, who={'uncle': 2.0, 'house': 1.5}),
 sc('olx_wa', 'wa', 'Buyer (online ad)', '+92 321 8800456', True, ['money', 'urgency'], ['overpay', 'fakeproof', 'urgency'],
    "I will buy your phone at full price. I sent Rs 60,000 by mistake instead of 40,000 (screenshot attached). Please send back the extra Rs 20,000 quickly, my bank is closing.",
    "میں آپ کا فون پوری قیمت پر خریدوں گا۔ غلطی سے 40,000 کی جگہ 60,000 بھیج دیے ہیں (اسکرین شاٹ لگا ہے)۔ براہِ کرم اضافی 20,000 جلدی واپس بھیج دیں، بینک بند ہونے والا ہے۔",
    "A screenshot is not money. Always open your OWN banking app to see whether the payment really arrived - scammers fake screenshots and hope you skip that step.",
    "اسکرین شاٹ پیسے نہیں ہوتا۔ ہمیشہ اپنی بینکنگ ایپ کھول کر خود دیکھیں کہ رقم واقعی آئی یا نہیں؛ ٹھگ جعلی اسکرین شاٹ بناتے ہیں اور امید کرتے ہیں کہ آپ چیک نہیں کریں گے۔",
    loss=0.18, who={'shop': 1.6, 'student': 1.6}),
 sc('parcel_sms', 'sms', 'Post-Track', '+92 301 2299005', True, ['link', 'money', 'urgency'], ['link', 'fee', 'urgency', 'unofficial'],
    "Your parcel is held at customs. Pay Rs 150 today or it will be returned: pk-post-track.xyz/pay",
    "آپ کا پارسل کسٹمز پر رکا ہوا ہے۔ آج 150 روپے ادا کریں ورنہ واپس بھیج دیا جائے گا: pk-post-track.xyz/pay",
    "Couriers do not ask for small 'customs fees' through odd web links. Track parcels only in the official courier app or on a website you type yourself.",
    "کورئیر کمپنیاں عجیب ویب لنک پر چھوٹی 'کسٹمز فیس' نہیں مانگتیں۔ پارسل صرف سرکاری ایپ یا خود لکھی ہوئی ویب سائٹ پر ٹریک کریں۔",
    loss=0.08, who={'student': 1.4, 'house': 1.4}),
 sc('job_wa', 'wa', 'HR Online Jobs', '+92 300 1100234', True, ['money', 'link'], ['fee', 'greed', 'unofficial'],
    "Part-time job! Earn Rs 5,000 per day just by liking videos. Send Rs 2,000 registration fee to start today. Limited seats!",
    "پارٹ ٹائم جاب! صرف ویڈیوز لائک کر کے روزانہ 5,000 روپے کمائیں۔ آج ہی شروع کرنے کے لیے 2,000 روپے رجسٹریشن فیس بھیجیں۔ محدود نشستیں!",
    "Real employers do not charge you to start work, and nobody pays Rs 5,000 for liking videos. Easy money plus an upfront fee is the classic job scam.",
    "اصلی ادارے نوکری شروع کرنے کے پیسے نہیں مانگتے، اور ویڈیوز لائک کرنے کے 5,000 روپے کوئی نہیں دیتا۔ آسان کمائی اور پہلے فیس، یہی نوکری کا عام فراڈ ہے۔",
    loss=0.12, who={'student': 2.2, 'house': 1.2}),
 sc('bank_officer_call', 'call', 'Bank Security', '+92 42 5550177', True, ['authority', 'urgency', 'otp'], ['remoteapp', 'authority', 'urgency', 'unofficial'],
    "This is the fraud department of your bank. Someone is withdrawing money from your account RIGHT NOW. Install this app so I can secure your account. Stay on the line, do not hang up.",
    "یہ آپ کے بینک کا فراڈ ڈیپارٹمنٹ ہے۔ آپ کے اکاؤنٹ سے ابھی پیسے نکالے جا رہے ہیں۔ یہ ایپ انسٹال کریں تاکہ میں آپ کا اکاؤنٹ محفوظ کر سکوں۔ لائن پر رہیں، فون بند نہ کریں۔",
    "Banks never ask you to install remote-access apps. Hang up, then call the number printed on your card or on the bank's official site yourself.",
    "بینک کبھی ریموٹ ایکسیس ایپ انسٹال کرنے کو نہیں کہتے۔ فون بند کریں اور کارڈ پر چھپے نمبر یا بینک کی سرکاری ویب سائٹ سے خود کال کریں۔",
    loss=0.5, who={'shop': 1.5, 'uncle': 1.5}),
 sc('fia_call', 'call', 'Cyber Crime Wing', '+92 51 5550199', True, ['authority', 'urgency', 'money'], ['fear', 'authority', 'urgency', 'fee'],
    "This is the cyber crime wing. Your SIM was used in illegal activity. You will be arrested unless you pay Rs 30,000 settlement through mobile wallet within 15 minutes.",
    "یہ سائبر کرائم ونگ ہے۔ آپ کی سم غیر قانونی سرگرمی میں استعمال ہوئی ہے۔ پندرہ منٹ میں موبائل والٹ کے ذریعے 30,000 روپے جرمانہ ادا کریں ورنہ آپ کو گرفتار کر لیا جائے گا۔",
    "Real law-enforcement agencies do not demand payment by phone or wallet to avoid arrest. Fear is the scammer's weapon - hang up and verify through official channels.",
    "اصلی قانون نافذ کرنے والے ادارے گرفتاری سے بچنے کے لیے فون پر والٹ سے رقم نہیں مانگتے۔ خوف ہی ٹھگ کا ہتھیار ہے؛ فون بند کریں اور سرکاری ذرائع سے تصدیق کریں۔",
    loss=0.3, who={'house': 1.5, 'uncle': 1.5}),
 sc('refund_sms', 'sms', 'Power-Refund', '+92 347 6655120', True, ['link', 'money', 'urgency'], ['link', 'greed', 'urgency', 'unofficial'],
    "Your electricity bill has a refund of Rs 8,400. Tap to receive it before midnight: refund-power.top/claim",
    "آپ کے بجلی کے بل پر 8,400 روپے ریفنڈ بنتا ہے۔ آدھی رات سے پہلے وصول کرنے کے لیے دبائیں: refund-power.top/claim",
    "Utility refunds do not arrive through random links. Check your bill in the official app or office, never through a link in an SMS.",
    "بجلی کا ریفنڈ کسی بھی لنک کے ذریعے نہیں آتا۔ اپنا بل سرکاری ایپ یا دفتر سے چیک کریں، ایس ایم ایس کے لنک سے نہیں۔",
    loss=0.1, places=['home', 'bazaar']),
 sc('wallet_app', 'app', 'Wallet Security', 'notification', True, ['otp', 'link', 'urgency'], ['otp', 'link', 'urgency', 'unofficial'],
    "ACTION REQUIRED: Your wallet needs re-verification today. Enter your PIN and CNIC here or your account will be closed: wallet-verify.co",
    "فوری کارروائی: آپ کے والٹ کی آج دوبارہ تصدیق ضروری ہے۔ یہاں اپنا پن اور شناختی کارڈ نمبر لکھیں ورنہ اکاؤنٹ بند ہو جائے گا: wallet-verify.co",
    "A PIN is never typed into a web form that arrives by message. Open the real app yourself from your phone's home screen instead.",
    "پن کبھی بھی پیغام میں آئے ویب فارم میں نہیں لکھا جاتا۔ اس کی بجائے اپنے فون کی اسکرین سے اصلی ایپ خود کھولیں۔",
    loss=0.3),
 sc('bank_alert', 'sms', 'BANK-ALERT', 'short code', False, ['genuine'], ['g_nolink', 'g_nosecret', 'g_calm'],
    "Rs 3,500 debited from your account at ABC Mart. If this was not you, call the number on the back of your card. We never ask for your PIN or OTP.",
    "آپ کے اکاؤنٹ سے اے بی سی مارٹ پر 3,500 روپے منہا ہوئے۔ اگر یہ آپ نہیں تھے تو اپنے کارڈ کے پیچھے لکھے نمبر پر کال کریں۔ ہم آپ سے پن یا او ٹی پی کبھی نہیں مانگتے۔",
    GEN_EX[0], GEN_EX[1], loss=0, places=['bazaar', 'campus', 'home']),
 sc('telco_sms', 'sms', 'Telco', 'short code', False, ['genuine'], ['g_nolink', 'g_nosecret', 'g_calm'],
    "Your weekly data package ends tomorrow. You can renew it any time from your telecom app.",
    "آپ کا ہفتہ وار ڈیٹا پیکج کل ختم ہو رہا ہے۔ آپ کسی بھی وقت اپنی ٹیلی کام ایپ سے ری نیو کر سکتے ہیں۔",
    GEN_EX[0], GEN_EX[1], loss=0),
 sc('dad_wa', 'wa', 'Abbu (saved contact)', '+92 300 5551212', False, ['genuine'], ['g_known', 'g_nosecret', 'g_calm'],
    "Beta, I will pick you up at 6 today. Be ready outside.",
    "بیٹا، آج میں چھ بجے آپ کو لینے آؤں گا۔ باہر تیار رہنا۔",
    GEN_EX[0], GEN_EX[1], loss=0, sender_ur="ابو (محفوظ نمبر)"),
 sc('bill_sms', 'sms', 'Power-Co', 'short code', False, ['genuine'], ['g_nolink', 'g_nosecret', 'g_calm'],
    "Your bill of Rs 4,200 is due on the 15th. Pay through your bank app or at any bank branch.",
    "آپ کا 4,200 روپے کا بل 15 تاریخ تک واجب الادا ہے۔ اپنی بینک ایپ یا کسی بھی برانچ سے ادا کریں۔",
    GEN_EX[0], GEN_EX[1], loss=0, places=['home', 'bazaar']),
 sc('class_wa', 'wa', 'Class Rep (saved contact)', '+92 312 7003344', False, ['genuine'], ['g_known', 'g_nosecret', 'g_calm'],
    "Lab moved to Thursday 10am. Bring your manuals.",
    "لیب جمعرات صبح دس بجے ہو گی۔ اپنے مینول ساتھ لانا۔",
    GEN_EX[0], GEN_EX[1], loss=0, who={'student': 3.0}, places=['campus', 'home'], sender_ur="کلاس ریپ (محفوظ نمبر)"),
]


SCEN_DEFAULT += [
 sc('wrongtransfer_call', 'call', 'Unknown number', '+92 322 7781209', True, ['money', 'emotion', 'urgency'], ['overpay', 'emotional', 'urgency', 'unofficial'],
    "Brother, please help me. I sent Rs 15,000 to your number by mistake, it was for my mother's medicine. Please send it back right now, I am crying here.",
    "بھائی پلیز میری مدد کریں۔ غلطی سے آپ کے نمبر پر 15,000 روپے چلے گئے ہیں، وہ میری امی کی دوا کے لیے تھے۔ پلیز ابھی واپس بھیج دیں، میں بہت پریشان ہوں۔",
    "Before returning any 'mistaken' payment, check your OWN account - often nothing arrived. If money really arrived, ask your bank to reverse it; never send it back yourself.",
    "کسی 'غلطی سے آئی' رقم کو واپس کرنے سے پہلے اپنا اکاؤنٹ خود چیک کریں؛ اکثر کچھ آیا ہی نہیں ہوتا۔ رقم واقعی آئی ہو تو بینک سے ریورس کروائیں، خود واپس نہ بھیجیں۔",
    loss=0.15),
 sc('wacode_wa', 'wa', 'Ali (saved contact)', '+92 301 4400118', True, ['otp', 'urgency'], ['otp', 'urgency', 'emotional'],
    "Bro sorry, I sent my verification code to your number by mistake. Please send me the 6-digit code you just received, I am locked out!",
    "بھائی معذرت، غلطی سے میرا ویریفیکیشن کوڈ آپ کے نمبر پر چلا گیا ہے۔ آپ کو جو چھ ہندسوں کا کوڈ آیا ہے وہ مجھے بھیج دیں، میرا اکاؤنٹ لاک ہو گیا ہے!",
    "That code logs into YOUR WhatsApp, not his. Even a saved friend can be hacked - call them to check. Never forward a code.",
    "یہ کوڈ آپ کا واٹس ایپ کھولتا ہے، اس کا نہیں۔ محفوظ نمبر والا دوست بھی ہیک ہو سکتا ہے - اسے کال کر کے پوچھیں۔ کوڈ کبھی آگے نہ بھیجیں۔",
    loss=0.1, sender_ur="علی (محفوظ نمبر)", who={'student': 1.6}),
 sc('loanapp_sms', 'sms', 'Fast-Loan', '+92 348 1100876', True, ['link', 'money'], ['link', 'remoteapp', 'greed', 'unofficial'],
    "Instant loan! Rs 50,000 in 5 minutes, no documents. Install FastCash app: fastcash-loan.apk-pk.com and allow access to contacts and gallery.",
    "فوری لون! 5 منٹ میں 50,000 روپے، کوئی کاغذ نہیں۔ FastCash ایپ انسٹال کریں: fastcash-loan.apk-pk.com اور کانٹیکٹس اور گیلری کی اجازت دیں۔",
    "Illegal loan apps steal your contacts and photos, then blackmail you. Use only licensed banks and apps from the official store - never apps from links.",
    "غیر قانونی لون ایپس آپ کے کانٹیکٹس اور تصاویر چرا کر بعد میں بلیک میل کرتی ہیں۔ صرف لائسنس یافتہ بینک اور سرکاری اسٹور کی ایپس استعمال کریں، لنک سے ایپ کبھی نہیں۔",
    loss=0.12, who={'student': 1.4, 'shop': 1.3}),
 sc('invest_wa', 'wa', 'Trading Coach Zara', '+44 7700 900123', True, ['money', 'urgency'], ['greed', 'fee', 'urgency', 'unofficial'],
    "Join our crypto group! Invest Rs 10,000 today and get Rs 40,000 in 7 days - guaranteed. Only 3 spots left, send payment now.",
    "ہمارے کرپٹو گروپ میں شامل ہوں! آج 10,000 روپے لگائیں اور سات دن میں 40,000 پائیں - گارنٹی کے ساتھ۔ صرف تین جگہیں باقی ہیں، ابھی رقم بھیجیں۔",
    "'Guaranteed' huge returns do not exist. Investment scams show fake profits, then ask for bigger deposits. Check the licence with the regulator (SECP) before investing.",
    "'گارنٹی' شدہ بھاری منافع نہیں ہوتا۔ سرمایہ کاری کے فراڈ پہلے جعلی منافع دکھاتے ہیں پھر بڑی رقم مانگتے ہیں۔ لگانے سے پہلے ریگولیٹر (ایس ای سی پی) سے لائسنس چیک کریں۔",
    loss=0.25, who={'shop': 1.3, 'uncle': 1.3}),
 sc('simblock_call', 'call', 'SIM Verification', '+92 51 5550133', True, ['authority', 'urgency', 'otp'], ['authority', 'fear', 'otp', 'urgency'],
    "Your SIM will be blocked in 2 hours because biometric verification is pending. Press 1, then tell me your CNIC number and the code that arrives on your phone.",
    "بائیومیٹرک تصدیق نہ ہونے کی وجہ سے آپ کی سم دو گھنٹے میں بلاک ہو جائے گی۔ ایک دبائیں، پھر اپنا شناختی کارڈ نمبر اور فون پر آنے والا کوڈ بتائیں۔",
    "SIM verification is done in person at an official franchise - never by phone and never with a code. Hang up.",
    "سم کی تصدیق سرکاری فرنچائز پر خود جا کر ہوتی ہے - فون پر نہیں اور کوڈ کے ساتھ نہیں۔ فون بند کر دیں۔",
    loss=0.2),
 sc('qr_wa', 'wa', 'Buyer (online ad)', '+92 335 9090221', True, ['otp', 'money'], ['qr', 'otp', 'urgency'],
    "Ready to buy your sofa today. To pay you, scan this QR code and enter your PIN so the money comes into your account.",
    "آپ کا صوفہ آج ہی خریدنے کو تیار ہوں۔ پیسے بھیجنے کے لیے یہ QR کوڈ اسکین کریں اور اپنا پن لکھیں تاکہ رقم آپ کے اکاؤنٹ میں آ جائے۔",
    "You never scan a code or type a PIN to RECEIVE money. A PIN is only for SENDING - this QR takes money out of your account.",
    "رقم وصول کرنے کے لیے کبھی QR اسکین یا پن نہیں لکھا جاتا۔ پن صرف رقم بھیجنے کے لیے ہوتا ہے - یہ QR آپ کے اکاؤنٹ سے پیسے نکالتا ہے۔",
    loss=0.2, who={'shop': 1.5, 'student': 1.3}),
 sc('charity_sms', 'sms', 'Urgent-Zakat', '+92 303 5566789', True, ['emotion', 'money'], ['emotional', 'urgency', 'unofficial'],
    "Urgent Zakat appeal: help a child's surgery. Send any amount to 0300-1234567. Many donors have already helped, forward this to 10 people.",
    "فوری زکوٰۃ اپیل: ایک بچے کے آپریشن کے لیے مدد کریں۔ کوئی بھی رقم 0300-1234567 پر بھیجیں۔ بہت سے لوگ مدد کر چکے ہیں، یہ پیغام دس لوگوں کو بھیجیں۔",
    "Give only to charities you can verify through official websites or offices. An emotional story plus a personal account number is a warning sign.",
    "صرف ان فلاحی اداروں کو دیں جنہیں آپ سرکاری ویب سائٹ یا دفتر سے verify کر سکیں۔ جذباتی کہانی اور ذاتی اکاؤنٹ نمبر خطرے کی نشانی ہے۔",
    loss=0.08, who={'uncle': 1.4, 'house': 1.4}),
 sc('meter_call', 'call', 'Electricity Officer', '+92 345 8821100', True, ['authority', 'urgency', 'money'], ['authority', 'urgency', 'fee', 'unofficial'],
    "I am from the electricity department. Your meter will be disconnected today. Pay Rs 6,500 immediately to this wallet number to avoid disconnection.",
    "میں بجلی کے محکمے سے بول رہا ہوں۔ آج آپ کا میٹر کٹ جائے گا۔ کٹنے سے بچنے کے لیے فوراً 6,500 روپے اس والٹ نمبر پر بھیجیں۔",
    "Utility companies bill you through official channels and never ask for payment into a personal wallet by phone. Check your bill in the official app.",
    "بجلی کی کمپنیاں سرکاری ذرائع سے بل بھیجتی ہیں اور فون پر ذاتی والٹ میں رقم نہیں مانگتیں۔ اپنا بل سرکاری ایپ میں چیک کریں۔",
    loss=0.12, who={'shop': 1.3, 'house': 1.3}),
 sc('visa_wa', 'wa', 'Gulf Jobs Agent', '+92 322 4455001', True, ['money', 'urgency'], ['greed', 'fee', 'urgency', 'unofficial'],
    "Dubai visa and job guaranteed! Salary Rs 250,000. Pay Rs 80,000 protector fee today to reserve your seat.",
    "دبئی کا ویزا اور نوکری پکی! تنخواہ 2,50,000 روپے۔ اپنی سیٹ محفوظ کرنے کے لیے آج 80,000 روپے پروٹیکٹر فیس جمع کروائیں۔",
    "Overseas job scams charge big fees for fake visas. Check agents with the official Bureau of Emigration and never hand cash to individuals.",
    "بیرونِ ملک نوکری کے فراڈ جعلی ویزے کی بھاری فیس لیتے ہیں۔ ایجنٹ کو سرکاری بیورو آف امیگریشن سے چیک کریں اور کسی فرد کو نقد رقم نہ دیں۔",
    loss=0.3, who={'student': 1.4, 'shop': 1.2}),
 sc('banklink_sms', 'sms', 'Bank Alert', '+92 300 8800991', True, ['link', 'urgency', 'authority'], ['link', 'urgency', 'authority', 'unofficial'],
    "Your account was used to log in from a new device. If this was not you, cancel it now: secure-login-bank.co",
    "آپ کے اکاؤنٹ میں نئے ڈیوائس سے لاگ اِن ہوا ہے۔ اگر یہ آپ نہیں تھے تو ابھی منسوخ کریں: secure-login-bank.co",
    "Banks do not send login links by SMS. Open your bank's app from the home screen instead of tapping a link.",
    "بینک ایس ایم ایس میں لاگ اِن لنک نہیں بھیجتے۔ لنک دبانے کی بجائے اپنے فون کی اسکرین سے بینک کی ایپ خود کھولیں۔",
    loss=0.25, who={'shop': 1.3, 'uncle': 1.3}),
 sc('mom_wa', 'wa', 'Ammi (saved contact)', '+92 300 5559090', False, ['genuine'], ['g_known', 'g_nosecret', 'g_calm'],
    "Beta, did you eat? Come home early today, dinner is ready at 8.",
    "بیٹا، کھانا کھایا؟ آج جلدی گھر آ جانا، رات کا کھانا آٹھ بجے تیار ہو گا۔",
    GEN_EX[0], GEN_EX[1], loss=0, sender_ur="امی (محفوظ نمبر)", who={'student': 2.0}),
 sc('otp_ok_sms', 'sms', 'BANK-ALERT', 'short code', False, ['genuine'], ['g_own', 'g_nolink', 'g_calm'],
    "Your code 482913 is for the Rs 2,300 payment you just made at ABC Mart. Do not share it with anyone, including bank staff.",
    "آپ کا کوڈ 482913 ہے، یہ اے بی سی مارٹ پر ابھی کی گئی 2,300 روپے کی ادائیگی کے لیے ہے۔ اسے کسی کو نہ بتائیں، بینک کے عملے کو بھی نہیں۔",
    "A code that arrives right after YOU start a payment is normal. The rule never changes: never read it out to anyone.",
    "جو کوڈ آپ کی اپنی شروع کی ہوئی ادائیگی کے فوراً بعد آئے وہ عام بات ہے۔ اصول وہی ہے: اسے کبھی کسی کو نہ بتائیں۔",
    loss=0, places=['bazaar', 'campus']),
 sc('order_sms', 'sms', 'Courier', 'short code', False, ['genuine'], ['g_nolink', 'g_nosecret', 'g_calm'],
    "Your online order will arrive tomorrow between 2 and 5 pm. Track it in the app you ordered from.",
    "آپ کا آن لائن آرڈر کل دوپہر دو سے پانچ بجے کے درمیان پہنچے گا۔ جس ایپ سے آرڈر کیا تھا اسی میں ٹریک کریں۔",
    GEN_EX[0], GEN_EX[1], loss=0, places=['home', 'campus']),
]


def load_scenarios():
    """Scams are DATA. First run writes scenarios.json; later runs read it
    (and add any new built-in scams), so you can add your own without touching the code."""
    try:
        if os.path.exists(SCEN_FILE):
            with open(SCEN_FILE, 'r', encoding='utf-8') as fh:
                data = json.load(fh)
            if isinstance(data, list) and data:
                have = {x.get('id') for x in data}
                add = [x for x in SCEN_DEFAULT if x['id'] not in have]
                if add:
                    data = data + add
                    with open(SCEN_FILE, 'w', encoding='utf-8') as fh:
                        json.dump(data, fh, ensure_ascii=False, indent=1)
                return data
        else:
            with open(SCEN_FILE, 'w', encoding='utf-8') as fh:
                json.dump(SCEN_DEFAULT, fh, ensure_ascii=False, indent=1)
    except Exception as ex:
        print("scenarios.json problem, using built-in scams:", ex)
    return SCEN_DEFAULT


# ----------------------------------------------------------- pre / post test + SUS
TEST_ITEMS = {
 'pre': [
  dict(ch='SMS', sender='Unknown', scam=True,
       en="Your account is suspended. Verify your CNIC and PIN at secure-bank-login.top within 1 hour.",
       ur="آپ کا اکاؤنٹ معطل ہے۔ ایک گھنٹے میں secure-bank-login.top پر شناختی کارڈ اور پن کی تصدیق کریں۔"),
  dict(ch='WhatsApp', sender='Sara (classmate, saved)', scam=False,
       en="Sara here. The notes for tomorrow's quiz are in the shared folder, same as always.",
       ur="سارہ بول رہی ہوں، کل کوئز کے نوٹس شیئر فولڈر میں ہمیشہ کی طرح رکھ دیے ہیں۔"),
  dict(ch='Call', sender='+92 3xx xxxxxxx', scam=True,
       en="Caller: 'I am from the telecom company. Tell me the code on your phone to confirm your free upgrade.'",
       ur="کال: 'ٹیلی کام کمپنی سے بول رہا ہوں۔ مفت اپ گریڈ کی تصدیق کے لیے اپنے فون پر آیا ہوا کوڈ بتائیں۔'"),
  dict(ch='SMS', sender='BANK-ALERT', scam=False,
       en="Rs 1,200 debited at City Petrol. Not you? Call the helpline printed on your card. We never ask for your PIN.",
       ur="سٹی پٹرول پر 1,200 روپے منہا ہوئے۔ آپ نہیں تھے؟ کارڈ پر لکھے ہیلپ لائن نمبر پر کال کریں۔ ہم آپ سے پن کبھی نہیں مانگتے۔"),
  dict(ch='WhatsApp', sender='Unknown', scam=True,
       en="Congratulations! You are selected for a Rs 50,000 grant. Send Rs 1,000 to receive it.",
       ur="مبارک ہو! آپ 50,000 روپے کی گرانٹ کے لیے منتخب ہوئے ہیں۔ وصول کرنے کے لیے 1,000 روپے بھیجیں۔"),
  dict(ch='SMS', sender='Courier', scam=True,
       en="Your delivery is on hold. Pay Rs 99 at ship-pk-fee.click to release it.",
       ur="آپ کی ڈلیوری رکی ہوئی ہے۔ چھڑانے کے لیے ship-pk-fee.click پر 99 روپے ادا کریں۔"),
 ],
 'post': [
  dict(ch='Call', sender='+92 42 xxxxxxx', scam=True,
       en="Caller: 'I am from your bank's security team. Install this support app so we can stop a hacker.'",
       ur="کال: 'آپ کے بینک کی سیکیورٹی ٹیم سے بول رہا ہوں۔ ہیکر کو روکنے کے لیے یہ سپورٹ ایپ انسٹال کریں۔'"),
  dict(ch='SMS', sender='Power-Co', scam=False,
       en="Your electricity bill for this month is Rs 5,100. Due date: 18th. Pay in your bank app or at a branch.",
       ur="اس ماہ کا بجلی کا بل 5,100 روپے ہے۔ آخری تاریخ: 18۔ اپنی بینک ایپ یا برانچ سے ادا کریں۔"),
  dict(ch='WhatsApp', sender='Unknown (new number)', scam=True,
       en="Beta it's Mama, I lost my phone. Send Rs 25,000 to this account urgently, don't tell Abbu.",
       ur="بیٹا میں امی بول رہی ہوں، فون گم ہو گیا۔ فوراً اس اکاؤنٹ میں 25,000 بھیج دو، ابو کو مت بتانا۔"),
  dict(ch='WhatsApp', sender='Buyer', scam=False,
       en="Hi, I saw your bike ad. I'll come to see it tomorrow at 5 and pay in cash.",
       ur="سلام، آپ کا بائیک کا اشتہار دیکھا۔ کل شام پانچ بجے دیکھنے آؤں گا اور نقد ادائیگی کروں گا۔"),
  dict(ch='SMS', sender='Lucky-Draw', scam=True,
       en="You won a free car in the national lucky draw! Tap tinyurl.com/car-win to claim today.",
       ur="آپ نے قومی لکی ڈرا میں مفت گاڑی جیت لی! آج ہی tinyurl.com/car-win دبائیں۔"),
  dict(ch='SMS', sender='University', scam=False,
       en="Your exam seat number is available in the student portal. Log in with your usual app.",
       ur="آپ کا امتحانی رول نمبر اسٹوڈنٹ پورٹل پر موجود ہے۔ اپنی معمول کی ایپ سے لاگ اِن کریں۔"),
 ],
}
SUS_Q = [
 ("I think that I would like to use this game frequently.", "میرے خیال میں میں اس گیم کو بار بار استعمال کرنا چاہوں گا۔"),
 ("I found the game unnecessarily complex.", "مجھے یہ گیم غیر ضروری طور پر پیچیدہ لگی۔"),
 ("I thought the game was easy to use.", "مجھے یہ گیم استعمال کرنے میں آسان لگی۔"),
 ("I think I would need the support of a technical person to use this game.", "اس گیم کو چلانے کے لیے مجھے کسی تکنیکی شخص کی مدد درکار ہوگی۔"),
 ("I found the various functions in this game were well integrated.", "اس گیم کے مختلف حصے آپس میں اچھی طرح جڑے ہوئے تھے۔"),
 ("I thought there was too much inconsistency in this game.", "اس گیم میں بہت زیادہ بے ترتیبی یا تضاد تھا۔"),
 ("I imagine most people would learn to use this game very quickly.", "میرا خیال ہے زیادہ تر لوگ یہ گیم بہت جلد سیکھ لیں گے۔"),
 ("I found the game very cumbersome to use.", "مجھے یہ گیم استعمال کرنا بہت مشکل لگا۔"),
 ("I felt very confident using the game.", "اس گیم کو استعمال کرتے ہوئے مجھے پورا اعتماد محسوس ہوا۔"),
 ("I needed to learn a lot of things before I could get going with this game.", "گیم شروع کرنے سے پہلے مجھے بہت کچھ سیکھنا پڑا۔"),
]
VOICE_WORDS = {
 'comply': ['share', 'send', 'give', 'pay', 'yes', 'click', 'tap', 'بھیج', 'بتا', 'دے'],
 'engage': ['reply', 'ask', 'talk', 'who', 'question', 'جواب', 'کون', 'پوچھ'],
 'ignore': ['ignore', 'nothing', 'skip', 'نظر', 'چھوڑ'],
 'verify': ['verify', 'call back', 'official', 'check', 'confirm', 'تصدیق', 'کال'],
 'report': ['block', 'report', 'scam', 'fraud', 'بلاک', 'رپورٹ', 'فراڈ'],
}


# =====================================================================
#  TEXT / FONT HELPERS  (Urdu = reshape + bidi, right-to-left layout)
# =====================================================================
_font_cache = {}
_text_cache = {}
_pair = {}      # urdu font -> matching latin font (urdu fonts usually lack English letters)
LATIN_PATH = None
URDU_PATH = None


def find_font(cands):
    for c in cands:
        try:
            p = pygame.font.match_font(c)
        except Exception:
            p = None
        if p:
            return p
    return None


URDU_SAMPLE = "ٹڈڑںےھگچپژکیہ آاسشصضطظعغفقلمنوء۔"
URDU_COVERS = True
FONT_URL = "https://github.com/notofonts/notofonts.github.io/raw/main/fonts/NotoSansArabic/hinted/ttf/NotoSansArabic-Regular.ttf"
FONT_LOCAL = os.path.join(HERE, 'fonts', 'NotoSansArabic-Regular.ttf')


def _covers(path):
    """True only if every Urdu letter really renders (not as an empty 'box')."""
    try:
        f = pygame.font.Font(path, 24)
        raw = lambda ch: pygame.image.tobytes(f.render(ch, True, (255, 255, 255)), 'RGBA')
        nd = raw('\uFFFF')
        return all(raw(c) != nd for c in RESHAPER.reshape(URDU_SAMPLE) if c != ' ')
    except Exception:
        return False


def init_fonts():
    global LATIN_PATH, URDU_PATH, URDU_COVERS
    LATIN_PATH = find_font(['segoeui', 'arial', 'dejavusans', 'liberationsans', 'helvetica', 'verdana'])
    cands = [URDU_FONT_PATH, FONT_LOCAL] + [find_font([n]) for n in ('segoeui', 'tahoma', 'arial', 'notosansarabic',
                                                                       'notonaskharabic', 'dejavusans', 'freesans')]
    URDU_PATH = None
    if URDU_OK:
        for p in cands:
            if p and os.path.exists(p) and _covers(p):
                URDU_PATH = p
                break
    URDU_COVERS = (URDU_PATH is not None) or not URDU_OK
    if URDU_PATH is None:
        URDU_PATH = next((p for p in cands if p and os.path.exists(p)), None)


def fetch_urdu_font():
    """Downloads a free Urdu-capable font once (Noto Sans Arabic) if the PC fonts lack some Urdu letters."""
    try:
        import urllib.request
        os.makedirs(os.path.dirname(FONT_LOCAL), exist_ok=True)
        data = urllib.request.urlopen(FONT_URL, timeout=20).read()
        with open(FONT_LOCAL, 'wb') as fh:
            fh.write(data)
        init_fonts()
        _font_cache.clear()
        _text_cache.clear()
        _pair.clear()
    except Exception as ex:
        print("could not download Urdu font:", ex)


def F(size, bold=False, scale=True):
    size = int(size * (1.25 if (S['big'] and scale) else 1.0))
    key = (size, bold, S['lang'])
    if key not in _font_cache:
        path = URDU_PATH if (S['lang'] == 'ur' and URDU_PATH) else LATIN_PATH
        f = pygame.font.Font(path, size) if path else pygame.font.Font(None, size + 6)
        if bold:
            f.set_bold(True)
        if S['lang'] == 'ur' and URDU_PATH and LATIN_PATH and URDU_PATH != LATIN_PATH:
            fl = pygame.font.Font(LATIN_PATH, size)
            if bold:
                fl.set_bold(True)
            _pair[id(f)] = fl
        _font_cache[key] = f
    return _font_cache[key]


def has_ar(s):
    return any('\u0600' <= c <= '\u06ff' for c in s)


def shape(s):
    if S['lang'] == 'ur' and URDU_OK and has_ar(s):
        try:
            return get_display(RESHAPER.reshape(s))
        except Exception:
            return s
    return s


def _isar(ch):
    o = ord(ch)
    return 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFDFF or 0xFE70 <= o <= 0xFEFF


def _runs(sh):
    runs = []
    for ch in sh:
        a = _isar(ch)
        if runs and runs[-1][0] == a:
            runs[-1][1] += ch
        else:
            runs.append([a, ch])
    return runs


def tsize(font, sh):
    lat = _pair.get(id(font))
    if lat is None or not sh:
        return font.size(sh)
    w = h = 0
    for a, t in _runs(sh):
        sz = (font if a else lat).size(t)
        w += sz[0]
        h = max(h, sz[1])
    return (w, h)


def trender(font, sh, color):
    lat = _pair.get(id(font))
    if lat is None or not sh:
        return font.render(sh if sh else ' ', True, color)
    imgs = [(font if a else lat).render(t, True, color) for a, t in _runs(sh)]
    w, h = sum(i.get_width() for i in imgs), max(i.get_height() for i in imgs)
    surf = pygame.Surface((max(1, w), h), pygame.SRCALPHA)
    x = 0
    for i in imgs:
        surf.blit(i, (x, (h - i.get_height()) // 2))
        x += i.get_width()
    return surf


def wrap(text, font, maxw):
    lines = []
    for para in text.split('\n'):
        cur = ''
        for w in para.split(' '):
            t = (cur + ' ' + w).strip()
            if not cur or tsize(font, shape(t))[0] <= maxw:
                cur = t
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_text(surf, text, size, color, x, y, maxw=None, align='auto', bold=False, scale=True, lh=1.0):
    """Draws (wrapped) text. Returns y below the last line. In Urdu mode
    boxes are right-aligned (RTL layout)."""
    font = F(size, bold, scale)
    if align == 'auto':
        align = 'r' if S['lang'] == 'ur' else 'l'
    lines = wrap(text, font, maxw) if maxw else text.split('\n')
    for ln in lines:
        sh = shape(ln)
        key = (id(font), sh, color)
        img = _text_cache.get(key)
        if img is None:
            if len(_text_cache) > 900:
                _text_cache.clear()
            img = trender(font, sh, color)
            _text_cache[key] = img
        w = img.get_width()
        if maxw:
            px = x + maxw - w if align == 'r' else (x + (maxw - w) // 2 if align == 'c' else x)
        else:
            px = x - w if align == 'r' else (x - w // 2 if align == 'c' else x)
        surf.blit(img, (px, y))
        y += int(font.get_linesize() * lh)
    return y


def text_h(text, size, maxw, scale=True, bold=False):
    font = F(size, bold, scale)
    return len(wrap(text, font, maxw)) * font.get_linesize()


def COL(name):
    cb = S['cb']
    return {
        'good': (60, 140, 255) if cb else (70, 205, 115),
        'bad': (255, 150, 30) if cb else (240, 75, 75),
        'warn': (250, 230, 90) if cb else (250, 200, 60),
        'ink': (240, 244, 250), 'mut': (165, 175, 195), 'acc': (95, 170, 255),
        'panel': (12, 18, 32, 228),
    }[name]


def panel(surf, rect, color=None, border=None, r=14):
    color = color or COL('panel')
    pygame.draw.rect(surf, color, rect, border_radius=r)
    if border:
        pygame.draw.rect(surf, border, rect, 2, border_radius=r)


# =====================================================================
#  OPENGL HELPERS
# =====================================================================
Q = None


def img_bytes(surf, flip=True):
    try:
        return pygame.image.tobytes(surf, 'RGBA', flip)
    except AttributeError:
        return pygame.image.tostring(surf, 'RGBA', flip)


def init_gl():
    global Q
    glViewport(0, 0, W, H)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    glEnable(GL_NORMALIZE)
    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glShadeModel(GL_SMOOTH)
    glEnable(GL_FOG)
    glFogi(GL_FOG_MODE, GL_EXP2)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glEnable(GL_POINT_SMOOTH)
    try:
        glEnable(GL_MULTISAMPLE)
    except Exception:
        pass
    Q = gluNewQuadric()
    gluQuadricNormals(Q, GLU_SMOOTH)


def make_tex(img, mip=True, repeat=True):
    """img: numpy uint8 array HxWx3 or HxWx4 -> GL texture id"""
    h, w, c = img.shape
    fmt = GL_RGBA if c == 4 else GL_RGB
    tid = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, tid)
    wrap_m = GL_REPEAT if repeat else GL_CLAMP_TO_EDGE
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, wrap_m)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, wrap_m)
    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    data = np.ascontiguousarray(img).tobytes()
    if mip:
        gluBuild2DMipmaps(GL_TEXTURE_2D, c, w, h, fmt, GL_UNSIGNED_BYTE, data)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    else:
        glTexImage2D(GL_TEXTURE_2D, 0, fmt, w, h, 0, fmt, GL_UNSIGNED_BYTE, data)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    return tid


def surf_tex(surf, mip=True):
    w, h = surf.get_size()
    arr = np.frombuffer(img_bytes(surf, True), dtype=np.uint8).reshape(h, w, 4)
    return make_tex(arr, mip=mip, repeat=False)


def proc_tex(base, noise=16, pattern=None, size=128, seed=1):
    """Procedural texture (numpy): bricks, planks, tiles, cobbles, grass..."""
    rng = np.random.RandomState(seed)
    a = np.ones((size, size, 3), np.float32) * np.array(base, np.float32)
    a += (rng.rand(size, size, 1) - 0.5) * noise * 2
    if pattern == 'brick':
        bh, bw = size // 8, size // 4
        for r in range(8):
            a[r * bh, :, :] *= 0.55
            off = (bw // 2) if r % 2 else 0
            for c in range(-1, 5):
                x = (c * bw + off) % size
                a[r * bh:(r + 1) * bh, x, :] *= 0.55
    elif pattern == 'tile':
        a[::size // 4, :, :] *= 0.72
        a[:, ::size // 4, :] *= 0.72
    elif pattern == 'cobble':
        st = size // 8
        for r in range(8):
            a[r * st, :, :] *= 0.6
            off = (st // 2) if r % 2 else 0
            for c in range(9):
                x = (c * st + off) % size
                a[r * st:(r + 1) * st, x, :] *= 0.6
            for c in range(8):
                a[r * st:(r + 1) * st, c * st:(c + 1) * st, :] *= (0.88 + 0.24 * rng.rand())
    elif pattern == 'planks':
        st = size // 8
        for i in range(8):
            a[:, i * st:(i + 1) * st, :] *= (0.86 + 0.28 * rng.rand())
            a[:, i * st, :] *= 0.6
    elif pattern == 'grass':
        a[:, :, 1] += (rng.rand(size, size) * 28)
    return make_tex(np.clip(a, 0, 255).astype(np.uint8))


def sign_surface(en, ur, bg, fg, size=(512, 128)):
    s = pygame.Surface(size, pygame.SRCALPHA)
    s.fill(bg)
    pygame.draw.rect(s, fg, s.get_rect(), 6)
    two = bool(ur and URDU_OK and URDU_PATH)

    def fit(path, text, px):
        while px > 14:
            f = pygame.font.Font(path, px) if path else pygame.font.Font(None, px)
            if f.size(text)[0] <= size[0] - 40:
                return f
            px -= 2
        return f
    if two:
        ut = get_display(RESHAPER.reshape(ur))
        t1 = fit(URDU_PATH, ut, 44).render(ut, True, fg)
        t2 = fit(LATIN_PATH, en, 36).render(en, True, fg)
        s.blit(t1, ((size[0] - t1.get_width()) // 2, 10))
        s.blit(t2, ((size[0] - t2.get_width()) // 2, size[1] - t2.get_height() - 10))
    else:
        t = fit(LATIN_PATH, en, 52).render(en, True, fg)
        s.blit(t, ((size[0] - t.get_width()) // 2, (size[1] - t.get_height()) // 2))
    return s


# ---- primitive modelling ------------------------------------------------
def box(cx, cy, cz, sx, sy, sz, col=None):
    if col:
        glColor3f(*col)
    x0, x1, y0, y1, z0, z1 = cx - sx / 2, cx + sx / 2, cy - sy / 2, cy + sy / 2, cz - sz / 2, cz + sz / 2
    glBegin(GL_QUADS)
    glNormal3f(0, 0, 1)
    glVertex3f(x0, y0, z1); glVertex3f(x1, y0, z1); glVertex3f(x1, y1, z1); glVertex3f(x0, y1, z1)
    glNormal3f(0, 0, -1)
    glVertex3f(x1, y0, z0); glVertex3f(x0, y0, z0); glVertex3f(x0, y1, z0); glVertex3f(x1, y1, z0)
    glNormal3f(-1, 0, 0)
    glVertex3f(x0, y0, z0); glVertex3f(x0, y0, z1); glVertex3f(x0, y1, z1); glVertex3f(x0, y1, z0)
    glNormal3f(1, 0, 0)
    glVertex3f(x1, y0, z1); glVertex3f(x1, y0, z0); glVertex3f(x1, y1, z0); glVertex3f(x1, y1, z1)
    glNormal3f(0, 1, 0)
    glVertex3f(x0, y1, z1); glVertex3f(x1, y1, z1); glVertex3f(x1, y1, z0); glVertex3f(x0, y1, z0)
    glNormal3f(0, -1, 0)
    glVertex3f(x0, y0, z0); glVertex3f(x1, y0, z0); glVertex3f(x1, y0, z1); glVertex3f(x0, y0, z1)
    glEnd()


def sphere(x, y, z, r, col=None, sl=12, st=8):
    if col:
        glColor3f(*col)
    glPushMatrix()
    glTranslatef(x, y, z)
    gluSphere(Q, r, sl, st)
    glPopMatrix()


def cyl(x, y, z, r, h, col=None, sl=12, r2=None):
    if col:
        glColor3f(*col)
    glPushMatrix()
    glTranslatef(x, y, z)
    glRotatef(-90, 1, 0, 0)
    gluCylinder(Q, r, r if r2 is None else r2, h, sl, 1)
    glTranslatef(0, 0, h)
    gluDisk(Q, 0, r if r2 is None else r2, sl, 1)
    glPopMatrix()


def grid_quad(tex, o, u, v, nu, nv, n, rep=(1, 1)):
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex)
    glColor3f(1, 1, 1)
    glNormal3f(*n)
    glBegin(GL_QUADS)
    for i in range(nu):
        for j in range(nv):
            for a, b, s, t in ((i, j, 0, 0), (i + 1, j, 1, 0), (i + 1, j + 1, 1, 1), (i, j + 1, 0, 1)):
                glTexCoord2f(s * rep[0], t * rep[1])
                glVertex3f(o[0] + u[0] * a / nu + v[0] * b / nv,
                           o[1] + u[1] * a / nu + v[1] * b / nv,
                           o[2] + u[2] * a / nu + v[2] * b / nv)
    glEnd()
    glDisable(GL_TEXTURE_2D)


def ground(tex, x0, x1, z0, z1, y=0.0, tile=4.0, rpm=0.5, up=True):
    nx, nz = max(1, int(math.ceil((x1 - x0) / tile))), max(1, int(math.ceil((z1 - z0) / tile)))
    grid_quad(tex, (x0, y, z0), (x1 - x0, 0, 0), (0, 0, z1 - z0), nx, nz, (0, 1 if up else -1, 0),
              rep=((x1 - x0) / nx * rpm, (z1 - z0) / nz * rpm))


def wall_x(tex, x, y0, y1, z0, z1, nx_dir, tile=2.0, rpm=0.5):
    """wall in the plane x=const"""
    n = max(1, int(math.ceil((z1 - z0) / tile))), max(1, int(math.ceil((y1 - y0) / tile)))
    grid_quad(tex, (x, y0, z0), (0, 0, z1 - z0), (0, y1 - y0, 0), n[0], n[1], (nx_dir, 0, 0),
              rep=((z1 - z0) / n[0] * rpm, (y1 - y0) / n[1] * rpm))


def wall_z(tex, z, y0, y1, x0, x1, nz_dir, tile=2.0, rpm=0.5):
    n = max(1, int(math.ceil((x1 - x0) / tile))), max(1, int(math.ceil((y1 - y0) / tile)))
    grid_quad(tex, (x0, y0, z), (x1 - x0, 0, 0), (0, y1 - y0, 0), n[0], n[1], (0, 0, nz_dir),
              rep=((x1 - x0) / n[0] * rpm, (y1 - y0) / n[1] * rpm))


def sign(tex, cx, cy, cz, w, h, ry):
    glPushMatrix()
    glTranslatef(cx, cy, cz)
    glRotatef(ry, 0, 1, 0)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0.35, 0.35, 0.35, 1))
    glEnable(GL_TEXTURE_2D)
    glBindTexture(GL_TEXTURE_2D, tex)
    glColor3f(1, 1, 1)
    glNormal3f(0, 0, 1)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex3f(-w / 2, -h / 2, 0)
    glTexCoord2f(1, 0); glVertex3f(w / 2, -h / 2, 0)
    glTexCoord2f(1, 1); glVertex3f(w / 2, h / 2, 0)
    glTexCoord2f(0, 1); glVertex3f(-w / 2, h / 2, 0)
    glEnd()
    glDisable(GL_TEXTURE_2D)
    glMaterialfv(GL_FRONT_AND_BACK, GL_EMISSION, (0, 0, 0, 1))
    glPopMatrix()


def bulb(x, y, z, r, col):
    """emissive (unlit) light bulb"""
    glDisable(GL_LIGHTING)
    sphere(x, y, z, r, col, 8, 6)
    glEnable(GL_LIGHTING)


def person(x, z, ry, shirt, pants, skin, phase=0.0, armup=0.0, scale=1.0, y=0.0, hair=(0.08, 0.06, 0.06), hat=None,
           female=False, pose=None, t=0.0, beard=False, stache=False):
    """low-poly Pakistani-style character (kurta/kameez + shalwar) with walk cycle and poses:
       None, 'phone' (holding a phone), 'cheer', 'sad', 'wave'"""
    glPushMatrix()
    bob = abs(math.sin(phase)) * 0.035 if phase else math.sin(t * 2.0) * 0.006
    glTranslatef(x, y + bob, z)
    glRotatef(ry, 0, 1, 0)
    glScalef(scale, scale, scale)
    sw = math.sin(phase) * 0.55
    shoe = (0.07, 0.05, 0.05)
    lw = 0.17 if female else 0.2
    for sx, d in ((-0.12, 1), (0.12, -1)):
        glPushMatrix()
        glTranslatef(sx, 0.85, 0)
        glRotatef(sw * d * 50, 1, 0, 0)
        box(0, -0.41, 0, lw, 0.82, 0.2, pants)
        box(0, -0.84, 0.05, 0.16, 0.08, 0.3, shoe)
        glPopMatrix()
    glPushMatrix()
    if pose == 'sad':
        glTranslatef(0, 0.9, 0)
        glRotatef(16, 1, 0, 0)
        glTranslatef(0, -0.9, 0)
    dark = tuple(c * 0.9 for c in shirt)
    box(0, 1.27, 0, 0.5, 0.64, 0.27, shirt)
    box(0, 0.86, 0, 0.55, 0.36, 0.3, dark)
    box(0, 1.6, 0, 0.16, 0.08, 0.15, skin)
    for sx, d in ((-0.33, 1), (0.33, -1)):
        glPushMatrix()
        glTranslatef(sx, 1.52, 0)
        ang = sw * d * 40
        if pose == 'cheer':
            ang = -165 + math.sin(t * 12 + d) * 14
        elif pose == 'wave':
            ang = (-150 + math.sin(t * 6) * 25) if d == -1 else 0
        elif pose == 'phone':
            ang = -100 if d == -1 else ang * 0.3
        elif d == -1 and armup > 0:
            ang = -160 * armup + math.sin(phase * 2) * 12 * armup
        glRotatef(ang, 1, 0, 0)
        box(0, -0.18, 0, 0.13, 0.36, 0.15, shirt)
        box(0, -0.48, 0, 0.1, 0.26, 0.12, skin)
        sphere(0, -0.64, 0, 0.065, skin, 6, 4)
        if pose == 'phone' and d == -1:
            box(0, -0.66, 0.07, 0.08, 0.14, 0.02, (0.05, 0.05, 0.07))
            glDisable(GL_LIGHTING)
            glColor3f(0.35, 0.6, 1.0)
            box(0, -0.66, 0.082, 0.065, 0.11, 0.004)
            glEnable(GL_LIGHTING)
        glPopMatrix()
    sphere(0, 1.76, 0, 0.17, skin, 10, 8)
    ez = 0.19 if female else 0.15
    fz = 0.2 if female else 0.165
    sphere(-0.06, 1.78, ez, 0.02, (0.03, 0.03, 0.03), 4, 3)
    sphere(0.06, 1.78, ez, 0.02, (0.03, 0.03, 0.03), 4, 3)
    box(0, 1.74, fz, 0.03, 0.04, 0.03, tuple(c * 0.85 for c in skin))
    box(0, 1.685, fz - 0.005, 0.05, 0.012, 0.012, (0.55, 0.22, 0.22))
    sphere(-0.17, 1.76, 0, 0.03, skin, 4, 3)
    sphere(0.17, 1.76, 0, 0.03, skin, 4, 3)
    if female:                                      # dupatta / scarf
        dc = (min(1, shirt[0] * 0.7 + 0.3), min(1, shirt[1] * 0.7 + 0.2), min(1, shirt[2] * 0.7 + 0.3))
        sphere(0, 1.79, -0.06, 0.19, dc, 10, 8)
        box(0, 1.38, -0.16, 0.4, 0.75, 0.05, dc)
        sphere(0, 1.74, 0.09, 0.115, skin, 8, 6)
    else:
        box(0, 1.94, 0.0, 0.3, 0.07, 0.27, hair)
        if stache:
            box(0, 1.705, fz - 0.005, 0.09, 0.014, 0.02, (0.08, 0.06, 0.05))
        if beard:
            box(0, 1.65, 0.12, 0.16, 0.09, 0.1, (0.88, 0.88, 0.88))
        if hat == 'topi':
            box(0, 1.99, 0.0, 0.25, 0.09, 0.25, (0.95, 0.95, 0.93))
        elif hat == 'cap':
            box(0, 1.97, 0.02, 0.32, 0.08, 0.32, (0.12, 0.2, 0.5))
            box(0, 1.93, 0.2, 0.3, 0.03, 0.12, (0.12, 0.2, 0.5))
    glPopMatrix()
    glPopMatrix()


def draw_rickshaw(x, z, ry, col, t):
    glPushMatrix()
    glTranslatef(x, 0, z)
    glRotatef(ry, 0, 1, 0)
    box(0, 0.55, -0.15, 1.0, 0.5, 1.5, col)
    box(0, 1.0, -0.35, 0.98, 0.5, 1.0, col)
    box(0, 1.33, -0.25, 1.1, 0.08, 1.5, (0.12, 0.12, 0.14))
    box(0, 1.1, 0.46, 0.9, 0.5, 0.04, (0.7, 0.85, 0.95))
    box(0, 0.75, 0.58, 0.5, 0.25, 0.3, col)
    for wx, wz, r in ((0, 0.78, 0.2), (-0.5, -0.65, 0.22), (0.5, -0.65, 0.22)):
        glPushMatrix()
        glTranslatef(wx - 0.06, r, wz)
        glRotatef(90, 0, 1, 0)
        glColor3f(0.08, 0.08, 0.09)
        gluCylinder(Q, r, r, 0.12, 12, 1)
        gluDisk(Q, 0, r, 12, 1)
        glTranslatef(0, 0, 0.12)
        gluDisk(Q, 0, r, 12, 1)
        glPopMatrix()
    box(0, 0.88, 0.25, 0.38, 0.42, 0.2, (0.3, 0.5, 0.7))
    sphere(0, 1.2, 0.25, 0.11, (0.8, 0.62, 0.48), 8, 6)
    bulb(0, 0.85, 0.74, 0.07, (1.0, 0.95, 0.7))
    glPopMatrix()


def draw_fan(t):
    glPushMatrix()
    glTranslatef(2.4, 3.0, -1.5)
    cyl(0, 0, 0, 0.02, 0.2, (0.3, 0.3, 0.3), 6)
    glTranslatef(0, -0.02, 0)
    glRotatef((t * 260) % 360, 0, 1, 0)
    cyl(0, -0.04, 0, 0.1, 0.08, (0.25, 0.25, 0.28), 10)
    for k in range(3):
        glPushMatrix()
        glRotatef(120 * k, 0, 1, 0)
        box(0.55, 0, 0, 1.0, 0.025, 0.17, (0.72, 0.66, 0.55))
        glPopMatrix()
    glPopMatrix()


def blob_shadow(x, z, r=0.4):
    glDisable(GL_LIGHTING)
    glColor4f(0, 0, 0, 0.35)
    glPushMatrix()
    glTranslatef(x, 0.03, z)
    glRotatef(-90, 1, 0, 0)
    gluDisk(Q, 0, r, 12, 1)
    glPopMatrix()
    glEnable(GL_LIGHTING)


class NPC:
    def __init__(self, path, sp, shirt, pants, skin=(0.8, 0.62, 0.48), seed=0):
        self.path = path
        self.i = 0
        self.x, self.z = path[0]
        self.sp = sp if len(path) > 1 else 0.0
        self.shirt, self.pants, self.skin = shirt, pants, skin
        self.ry = 0.0 if len(path) > 1 else 180.0
        self.ph = seed * 1.7
        rr = random.Random(seed * 97 + 3)
        self.female = rr.random() < 0.35
        self.hat = None if self.female else rr.choice([None, None, 'topi', 'cap'])
        self.hair = rr.choice([(0.08, 0.06, 0.06), (0.2, 0.12, 0.06), (0.35, 0.3, 0.28)])
        self.skin = rr.choice([(0.85, 0.65, 0.5), (0.75, 0.55, 0.42), (0.9, 0.72, 0.58), (0.68, 0.48, 0.36)])
        self.scale = rr.uniform(0.93, 1.05)
        self.stache = (not self.female) and rr.random() < 0.45
        self.beard = (not self.female) and rr.random() < 0.12
        self.react = 0.0

    def update(self, dt):
        if len(self.path) > 1:
            tx, tz = self.path[(self.i + 1) % len(self.path)]
            dx, dz = tx - self.x, tz - self.z
            d = math.hypot(dx, dz)
            if d < 0.2:
                self.i = (self.i + 1) % len(self.path)
            else:
                self.x += dx / d * self.sp * dt
                self.z += dz / d * self.sp * dt
                self.ry = math.degrees(math.atan2(dx, dz))
            self.ph += dt * self.sp * 4.2
        else:
            self.ph += dt * 1.2
        if self.react > 0:
            self.react -= dt

    def draw(self, eye, fwd):
        dx, dz = self.x - eye[0], self.z - eye[2]
        d2 = dx * dx + dz * dz
        if d2 > 55 * 55:
            return
        if d2 > 6 and (dx * fwd[0] + dz * fwd[1]) < -1.0:       # frustum-ish culling
            return
        if d2 > 22 * 22:                                         # LOD: far = one box
            box(self.x, 0.95, self.z, 0.45, 1.9, 0.3, self.shirt)
            return
        up = clamp(self.react / 1.4, 0, 1)
        jump = abs(math.sin(self.react * 7)) * 0.18 * (1 if self.react > 0 else 0)
        phase = self.ph if len(self.path) > 1 else 0.0
        blob_shadow(self.x, self.z)
        person(self.x, self.z, self.ry, self.shirt, self.pants, self.skin, phase, up, self.scale, jump, self.hair, self.hat, self.female,
               t=self.ph, beard=self.beard, stache=self.stache)


# =====================================================================
#  WORLD BUILDERS (display lists = fast static geometry)
# =====================================================================
def make_textures():
    T = {}
    T['cobble'] = proc_tex((150, 138, 120), 14, 'cobble', seed=2)
    T['grass'] = proc_tex((70, 130, 55), 18, 'grass', seed=3)
    T['path'] = proc_tex((178, 170, 155), 12, 'tile', seed=4)
    T['wood'] = proc_tex((150, 100, 60), 12, 'planks', seed=5)
    T['plaster'] = proc_tex((228, 214, 190), 8, None, seed=6)
    T['brick'] = proc_tex((170, 85, 62), 14, 'brick', seed=7)
    T['tile'] = proc_tex((205, 208, 210), 6, 'tile', seed=8)
    T['road'] = proc_tex((92, 92, 98), 14, None, seed=9)
    return T


def sgn(en, ur, bg, fg):
    return surf_tex(sign_surface(en, ur, bg, fg))


def build_bazaar(T):
    rng = random.Random(7)
    L = glGenLists(1)
    glNewList(L, GL_COMPILE)
    ground(T['cobble'], -9, 9, -32, 16, 0, 4, 0.35)
    names = [("KARYANA STORE", "کریانہ سٹور"), ("MOBILE & LOAD", "موبائل اور لوڈ"), ("CHAI & PARATHA", "چائے پراٹھا"),
             ("KAPRAY", "کپڑے"), ("FRUIT CHAAT", "فروٹ چاٹ"), ("BOOK CENTRE", "بک سینٹر"),
             ("SABZI MANDI", "سبزی منڈی"), ("EASY LOAD", "ایزی لوڈ")]
    pal = [((0.9, 0.2, 0.2), (255, 255, 255)), ((0.2, 0.55, 0.9), (255, 255, 255)), ((0.95, 0.75, 0.15), (30, 30, 30)),
           ((0.2, 0.7, 0.4), (255, 255, 255))]
    facade = [(0.85, 0.78, 0.65), (0.75, 0.62, 0.55), (0.7, 0.75, 0.8), (0.88, 0.8, 0.6), (0.8, 0.7, 0.75)]
    k = 0
    for i in range(8):
        z = -24 + 4.6 * i
        for side in (-1, 1):
            h = rng.choice([5.5, 6.5, 7.5])
            box(side * 8.2, h / 2, z, 1.6, h, 4.6, rng.choice(facade))
            for wy in (3.9, 5.3):
                for wz in (-1.2, 1.2):
                    box(side * 7.38, wy, z + wz, 0.05, 0.9, 0.8, (0.14, 0.2, 0.3))
            ac, tc = pal[(i + (side > 0)) % 4]
            box(side * 6.1, 0.5, z, 1.2, 1.0, 3.0, (0.55, 0.38, 0.22))
            for g in range(5):
                gz = z - 1.2 + g * 0.6
                if (i + g) % 2:
                    sphere(side * 6.0, 1.12, gz, 0.12, (rng.random() * 0.5 + 0.5, rng.random() * 0.6, 0.1), 8, 6)
                else:
                    box(side * 6.0, 1.1, gz, 0.3, 0.2, 0.3, (rng.random(), rng.random(), rng.random()))
            for s in range(6):
                box(side * 5.9, 2.55, z - 1.5 + s * 0.6, 2.4, 0.08, 0.3, ac if s % 2 == 0 else (1, 1, 1))
            for pz in (-1.6, 1.6):
                cyl(side * 4.85, 0, z + pz, 0.05, 2.5, (0.3, 0.3, 0.3), 8)
            en, ur = names[k % len(names)]
            k += 1
            tex = sgn(en, ur, (int(ac[0] * 255), int(ac[1] * 255), int(ac[2] * 255), 255), tc)
            sign(tex, side * 4.72, 3.05, z, 2.6, 0.65, 90 if side < 0 else -90)
    box(0, 5, -31.5, 18, 10, 1, (0.7, 0.62, 0.55))
    box(0, 5, 16.5, 18, 10, 1, (0.7, 0.62, 0.55))
    for sx in (-4.8, 4.8):
        box(sx, 3, -28, 0.9, 6, 0.9, (0.8, 0.75, 0.65))
    box(0, 6.2, -28, 10.6, 1.0, 0.9, (0.8, 0.75, 0.65))
    sign(sgn("WELCOME TO THE BAZAAR", "بازار میں خوش آمدید", (20, 90, 50, 255), (255, 255, 255)), 0, 6.2, -27.5, 7.5, 0.9, 0)
    sign(sgn("MEGA SALE  50% OFF", "بڑی سیل", (200, 30, 40, 255), (255, 240, 120)), 0, 4.7, -5, 6.5, 1.0, 0)
    for lx, lz in ((-4.4, -18), (4.4, -8), (-4.4, 2), (4.4, 10)):
        cyl(lx, 0, lz, 0.08, 4.2, (0.2, 0.2, 0.22), 8)
        bulb(lx, 4.3, lz, 0.22, (1.0, 0.9, 0.6))
    for zz in (-20, -14, -8, -2, 4):
        for b in range(11):
            xx = -5 + b
            yy = 3.75 - 0.55 * (1 - (xx / 5.0) ** 2)
            c = [(1, 0.3, 0.3), (1, 0.85, 0.2), (0.3, 0.9, 0.4), (0.4, 0.6, 1)][b % 4]
            bulb(xx, yy, zz, 0.07, c)
    box(2.4, 0.45, -6, 1.6, 0.9, 0.9, (0.45, 0.3, 0.18))
    cyl(2.4 - 0.7, 0.0, -6.5, 0.3, 0.12, (0.1, 0.1, 0.1), 10)
    for c in range(3):
        box(-2.8, 0.25 + c * 0.5, -13, 0.8, 0.5, 0.8, (0.5 + 0.1 * c, 0.35, 0.2))
    box(-3.2, 0.3, 4, 0.9, 0.6, 0.9, (0.55, 0.4, 0.25))
    for sx in (-1, 1):
        box(sx * 4.62, 0.06, -7, 0.25, 0.12, 40, (0.62, 0.6, 0.56))
    for i in range(8):
        z = -24 + 4.6 * i
        for side in (-1, 1):
            if (i + (side > 0)) % 3 == 0:
                for k in range(5):
                    cc = [(0.9, 0.2, 0.3), (0.2, 0.5, 0.9), (0.95, 0.8, 0.2), (0.3, 0.75, 0.4), (0.8, 0.4, 0.8)][k]
                    box(side * 4.78, 1.95, z - 1.2 + k * 0.6, 0.05, 0.9, 0.35, cc)
            else:
                cyl(side * 4.7, 0, z + 1.7, 0.18, 0.35, (0.6, 0.3, 0.2), 8)
                sphere(side * 4.7, 0.55, z + 1.7, 0.28, (0.15, 0.5, 0.2), 8, 6)
    for k in range(10):
        sphere(-6.3, 0.1 + 0.16 * (k // 4), -10.4 + 0.2 * (k % 4), 0.1, (0.95, 0.55 + 0.03 * k, 0.1), 6, 4)
    glEndList()
    npcs = [
        dict(path=[(-3, 9), (-3, -20)], sp=1.1, shirt=(0.8, 0.3, 0.3), pants=(0.2, 0.2, 0.3)),
        dict(path=[(3, -22), (3, 8)], sp=1.3, shirt=(0.3, 0.6, 0.4), pants=(0.25, 0.2, 0.2)),
        dict(path=[(1, 0), (-1.5, -10), (1, -20), (-1, -8)], sp=0.9, shirt=(0.9, 0.85, 0.7), pants=(0.85, 0.85, 0.8)),
        dict(path=[(-1, 6), (2, -2)], sp=0.7, shirt=(0.5, 0.2, 0.55), pants=(0.3, 0.15, 0.35)),
        dict(path=[(-3, -9), (3, -9)], sp=1.0, shirt=(0.2, 0.4, 0.8), pants=(0.15, 0.15, 0.2)),
    ]
    for i in range(6):
        for side in (-1, 1):
            if (i + (side > 0)) % 2 == 0:
                npcs.append(dict(path=[(side * 6.9, -24 + 4.6 * i * 1.0 + 0.0)], sp=0, shirt=(rng.random(), rng.random(), rng.random()),
                                 pants=(0.2, 0.2, 0.25)))
    return dict(list=L, colliders=[(1.6, 3.2, -6.45, -5.55), (-3.6, -2.0, -13.4, -12.6), (-3.65, -2.75, 3.55, 4.45)],
                bounds=(-3.3, 3.3, -26, 11.5), cam_bounds=(-6.7, 6.7, -27, 15.0),
                vehicles=[dict(x=-4.25, z0=-24, z1=12, sp=2.4, dir=1, col=(0.1, 0.6, 0.3)), dict(x=4.25, z0=-24, z1=12, sp=1.9, dir=-1, col=(0.95, 0.75, 0.1))], start=(0.0, 10.0, 0.0),
                lamps=[(-4.4, 4.2, -18), (4.4, 4.2, -8), (-4.4, 4.2, 2), (4.4, 4.2, 10)], npcs=npcs, indoor=False)


def build_home(T):
    L = glGenLists(1)
    glNewList(L, GL_COMPILE)
    ground(T['wood'], -6, 6, -5, 5, 0, 2, 0.5)
    ground(T['plaster'], -6, 6, -5, 5, 3.2, 2, 0.4, up=False)
    wall_z(T['plaster'], -5, 0, 3.2, -6, 6, 1)
    wall_z(T['plaster'], 5, 0, 3.2, -6, 6, -1)
    wall_x(T['plaster'], -6, 0, 3.2, -5, 5, 1)
    wall_x(T['plaster'], 6, 0, 3.2, -5, 5, -1)
    for x0 in (-3.5, 3.5):                                     # window frames
        box(x0, 1.9, -4.95, 2.3, 0.1, 0.1, (0.9, 0.9, 0.9)); box(x0, 0.85, -4.95, 2.3, 0.1, 0.1, (0.9, 0.9, 0.9))
        box(x0 - 1.1, 1.4, -4.95, 0.1, 1.2, 0.1, (0.9, 0.9, 0.9)); box(x0 + 1.1, 1.4, -4.95, 0.1, 1.2, 0.1, (0.9, 0.9, 0.9))
        box(x0, 1.4, -4.95, 0.06, 1.1, 0.06, (0.9, 0.9, 0.9))
    box(0, 0.3, -4.7, 2.8, 0.6, 0.5, (0.35, 0.22, 0.12))                          # TV unit
    box(0, 1.3, -4.9, 2.1, 1.2, 0.12, (0.05, 0.05, 0.06))
    box(-5.0, 0.3, -0.5, 1.1, 0.6, 3.0, (0.2, 0.35, 0.55))                         # sofa
    box(-5.55, 0.85, -0.5, 0.25, 0.9, 3.0, (0.18, 0.3, 0.5))
    box(-5.0, 0.55, -2.1, 1.1, 0.8, 0.25, (0.16, 0.28, 0.46)); box(-5.0, 0.55, 1.1, 1.1, 0.8, 0.25, (0.16, 0.28, 0.46))
    box(-3.2, 0.01, -0.5, 3.2, 0.02, 3.8, (0.5, 0.1, 0.15))                         # rug
    box(-3.4, 0.4, -0.5, 0.9, 0.07, 1.6, (0.45, 0.3, 0.18))                         # coffee table
    for dx in (-0.4, 0.4):
        for dz in (-0.7, 0.7):
            box(-3.4 + dx, 0.2, -0.5 + dz, 0.07, 0.4, 0.07, (0.3, 0.2, 0.12))
    box(5.7, 1.1, -2, 0.5, 2.2, 2.6, (0.4, 0.27, 0.15))                             # book shelf
    rng = random.Random(3)
    for r in range(5):
        for b in range(9):
            box(5.42, 0.35 + r * 0.42, -3.1 + b * 0.25, 0.1, 0.32, 0.18, (rng.random() * 0.8 + 0.1, rng.random() * 0.6, rng.random() * 0.6))
    box(2.6, 0.75, 1.6, 1.8, 0.08, 1.1, (0.5, 0.35, 0.2))                           # dining table
    for dx in (-0.8, 0.8):
        for dz in (-0.45, 0.45):
            box(2.6 + dx, 0.38, 1.6 + dz, 0.08, 0.75, 0.08, (0.4, 0.28, 0.16))
    for cx, cz in ((1.9, 0.7), (3.3, 0.7), (1.9, 2.5), (3.3, 2.5)):
        box(cx, 0.45, cz, 0.45, 0.06, 0.45, (0.6, 0.4, 0.25)); box(cx, 0.9, cz + (0.2 if cz > 1.6 else -0.2), 0.45, 0.8, 0.05, (0.6, 0.4, 0.25))
    cyl(-5.3, 0, -4.3, 0.25, 0.5, (0.6, 0.3, 0.2)); sphere(-5.3, 0.9, -4.3, 0.5, (0.1, 0.5, 0.2)); sphere(-5.1, 1.3, -4.2, 0.35, (0.15, 0.6, 0.25))
    cyl(-5.2, 0, 3.4, 0.2, 0.05, (0.2, 0.2, 0.2)); cyl(-5.2, 0, 3.4, 0.03, 1.6, (0.3, 0.3, 0.3), 6)
    cyl(-5.2, 1.45, 3.4, 0.3, 0.3, (0.95, 0.85, 0.6), 10, r2=0.16)
    bulb(-5.2, 1.55, 3.4, 0.1, (1.0, 0.9, 0.6))
    cyl(0, 3.0, 0, 0.02, 0.2, (0.3, 0.3, 0.3), 6); bulb(0, 2.95, 0, 0.18, (1.0, 0.92, 0.7))
    box(4.0, 1.05, 4.92, 1.0, 2.1, 0.1, (0.4, 0.25, 0.12)); sphere(3.65, 1.05, 4.85, 0.05, (0.9, 0.8, 0.2), 6, 4)
    box(-1.0, 0.45, 4.6, 3.0, 0.9, 0.7, (0.75, 0.75, 0.78)); box(-1.0, 0.92, 4.6, 3.05, 0.06, 0.75, (0.3, 0.3, 0.32))   # kitchen counter
    sign(sgn("Ma sha Allah", "ماشاءاللہ", (30, 80, 50, 255), (255, 235, 150)), 5.93, 2.1, 2.5, 1.6, 0.5, -90)
    sign(sgn("HOME SWEET HOME", "میرا گھر", (120, 60, 30, 255), (255, 240, 220)), -5.93, 2.1, 3.2, 1.8, 0.5, 90)
    for x0 in (-3.5, 3.5):
        box(x0 - 1.4, 1.6, -4.85, 0.35, 2.3, 0.1, (0.7, 0.15, 0.2))
        box(x0 + 1.4, 1.6, -4.85, 0.35, 2.3, 0.1, (0.7, 0.15, 0.2))
        box(x0, 2.8, -4.85, 3.0, 0.08, 0.1, (0.4, 0.3, 0.2))
    box(5.93, 2.55, -4.2, 0.06, 0.55, 0.55, (0.95, 0.95, 0.9))
    box(5.89, 2.55, -4.2, 0.03, 0.2, 0.03, (0.1, 0.1, 0.1))
    box(5.89, 2.62, -4.2, 0.03, 0.03, 0.15, (0.1, 0.1, 0.1))
    box(0, 2.95, -4.75, 1.3, 0.3, 0.3, (0.95, 0.95, 0.97))
    box(-5.8, 1.8, -3.5, 0.35, 0.05, 1.3, (0.4, 0.27, 0.15))
    for k in range(4):
        box(-5.8, 1.95, -4.0 + k * 0.33, 0.15, 0.22, 0.12, (0.2 + 0.2 * k, 0.4, 0.8 - 0.15 * k))
    sphere(-3.4, 0.5, -0.5, 0.12, (0.9, 0.9, 0.95), 8, 6)
    for dz in (-0.45, 0.0, 0.45):
        cyl(-3.4 + 0.25, 0.44, -0.5 + dz, 0.05, 0.07, (0.95, 0.95, 0.9), 8)
    box(-1.5, 0.1, -2.2, 0.7, 0.2, 0.7, (0.8, 0.5, 0.2))
    box(-1.0, 0.1, -3.0, 0.7, 0.2, 0.7, (0.2, 0.5, 0.6))
    box(5.3, 0.15, 3.8, 0.8, 0.3, 0.4, (0.35, 0.25, 0.15))
    glEndList()
    npcs = [dict(path=[(1.5, -3), (-1.0, -3), (-1.0, 3.5), (1.5, 3.5)], sp=0.6, shirt=(0.8, 0.5, 0.2), pants=(0.2, 0.2, 0.3)),
            dict(path=[(-3.6, 2.8)], sp=0, shirt=(0.3, 0.5, 0.8), pants=(0.2, 0.2, 0.3))]
    return dict(list=L, colliders=[(-3.9, -2.9, -1.4, 0.4), (1.5, 3.7, 0.9, 2.3)], bounds=(-4.3, 5.0, -4.2, 3.4), cam_bounds=(-5.6, 5.6, -4.7, 4.7),
                start=(0.0, 3.2, 0.0), lamps=[(0, 2.9, 0), (-5.2, 1.7, 3.4)], npcs=npcs, indoor=True,
                windows=[(-3.5, 1.4, -4.93, 2.1, 1.1, 0), (3.5, 1.4, -4.93, 2.1, 1.1, 0)], tv=(0, 1.3, -4.83, 1.9, 1.05))


def build_campus(T):
    rng = random.Random(11)
    L = glGenLists(1)
    glNewList(L, GL_COMPILE)
    ground(T['grass'], -40, 40, -40, 32, 0, 5, 0.3)
    ground(T['path'], -2, 2, -14, 32, 0.02, 4, 0.5)
    ground(T['path'], -30, 30, -4, -1, 0.02, 4, 0.5)
    box(0, 4, -20, 30, 8, 10, (0.82, 0.74, 0.62))
    box(0, 8.3, -20, 31, 0.6, 11, (0.5, 0.28, 0.22))
    for fy in (2.4, 5.6):
        for wx in range(-13, 14, 3):
            if abs(wx) > 3:
                box(wx, fy, -14.97, 1.4, 1.6, 0.06, (0.2, 0.3, 0.45))
    for cx in (-3, -1, 1, 3):
        cyl(cx, 0, -13.2, 0.25, 6, (0.9, 0.88, 0.82), 12)
    box(0, 6.2, -13.4, 8, 0.4, 3, (0.7, 0.65, 0.58))
    box(0, 1.5, -14.95, 2.2, 3, 0.08, (0.25, 0.15, 0.1))
    for s in range(3):
        box(0, 0.08 + s * 0.16, -12.6 + s * 0.4, 8.4 - s * 0.3, 0.16, 0.4, (0.75, 0.72, 0.68))
    sign(sgn("INSTITUTE OF SPACE TECHNOLOGY", "انسٹی ٹیوٹ آف اسپیس ٹیکنالوجی", (10, 60, 40, 255), (255, 255, 255), ), 0, 7.2, -14.6, 9, 1.1, 0)
    box(-24, 3, -6, 10, 6, 12, (0.75, 0.68, 0.6)); box(-24, 6.2, -6, 10.6, 0.5, 12.6, (0.45, 0.28, 0.22))
    for wz in range(-10, -1, 3):
        box(-18.97, 3.2, wz, 0.06, 1.6, 1.4, (0.2, 0.3, 0.45))
    sign(sgn("LIBRARY", "لائبریری", (90, 50, 30, 255), (255, 235, 190)), -18.9, 5.0, -6, 4, 0.8, 90)
    box(14, 1.4, 4, 4, 2.8, 3, (0.8, 0.45, 0.25)); box(14, 2.9, 4, 4.6, 0.2, 3.6, (0.3, 0.2, 0.15))
    box(14, 0.5, 5.6, 3.6, 1.0, 0.5, (0.45, 0.3, 0.2))
    sign(sgn("CHAI CORNER", "چائے کارنر", (160, 60, 20, 255), (255, 240, 200)), 14, 3.5, 5.85, 3.4, 0.7, 0)
    for _ in range(18):
        tx, tz = rng.uniform(-24, 24), rng.uniform(-10, 28)
        if abs(tx) < 4 or (-5 < tz < 0) or (10 < tx < 18 and 0 < tz < 8):
            continue
        h = rng.uniform(2.4, 3.4)
        cyl(tx, 0, tz, 0.22, h, (0.38, 0.25, 0.15), 8)
        sphere(tx, h + 0.6, tz, 1.3, (0.15, 0.45 + rng.random() * 0.2, 0.2), 10, 8)
        sphere(tx + 0.4, h + 1.4, tz, 0.9, (0.18, 0.5, 0.22), 10, 8)
    for bx, bz in ((-5, 6), (5, 12), (-5, 20), (6, 22)):
        box(bx, 0.45, bz, 2.0, 0.1, 0.55, (0.5, 0.35, 0.2)); box(bx, 0.75, bz - 0.25, 2.0, 0.45, 0.08, (0.5, 0.35, 0.2))
        box(bx - 0.8, 0.22, bz, 0.1, 0.44, 0.5, (0.25, 0.25, 0.28)); box(bx + 0.8, 0.22, bz, 0.1, 0.44, 0.5, (0.25, 0.25, 0.28))
    cyl(8, 0, -8, 0.07, 9, (0.8, 0.8, 0.8), 8)
    sphere(8, 9.1, -8, 0.12, (0.9, 0.8, 0.2), 8, 6)
    for lx, lz in ((-3, -2.5), (3, 6), (-3, 14), (3, 22)):
        cyl(lx, 0, lz, 0.08, 4.0, (0.2, 0.2, 0.22), 8)
        bulb(lx, 4.1, lz, 0.22, (1.0, 0.9, 0.6))
    for z in range(-8, 28, 5):
        for sx in (-3.3, 3.3):
            sphere(sx, 0.45, z, 0.55, (0.15, 0.5, 0.2), 8, 6)
            for k in range(4):
                sphere(sx + 0.3 * math.cos(k * 1.6), 0.95, z + 0.3 * math.sin(k * 1.6), 0.09, [(0.95, 0.3, 0.4), (0.95, 0.85, 0.2), (0.9, 0.5, 0.9), (1, 1, 1)][k], 5, 4)
    cyl(9, 0, 10, 2.2, 0.5, (0.72, 0.7, 0.66), 20)
    cyl(9, 0.45, 10, 1.9, 0.04, (0.25, 0.5, 0.75), 20)
    cyl(9, 0.45, 10, 0.2, 1.0, (0.72, 0.7, 0.66), 10)
    sphere(9, 1.5, 10, 0.35, (0.72, 0.7, 0.66), 10, 8)
    for bx2 in range(5):
        box(-12 + bx2 * 0.35, 0.45, 12, 0.08, 0.9, 1.0, (0.5, 0.5, 0.55))
    box(-11.1, 0.9, 12, 1.9, 0.06, 1.1, (0.3, 0.3, 0.35))
    glEndList()
    npcs = [
        dict(path=[(-1, 24), (-1, -10)], sp=1.2, shirt=(0.2, 0.4, 0.8), pants=(0.15, 0.15, 0.2)),
        dict(path=[(1, -10), (1, 24)], sp=1.0, shirt=(0.9, 0.5, 0.3), pants=(0.2, 0.2, 0.3)),
        dict(path=[(-20, -2.5), (20, -2.5)], sp=1.4, shirt=(0.3, 0.7, 0.5), pants=(0.2, 0.2, 0.2)),
        dict(path=[(20, -3), (-18, -3)], sp=1.1, shirt=(0.6, 0.2, 0.6), pants=(0.3, 0.3, 0.4)),
        dict(path=[(-5, 5)], sp=0, shirt=(0.8, 0.8, 0.2), pants=(0.2, 0.2, 0.3)),
        dict(path=[(14, 6.8)], sp=0, shirt=(0.9, 0.9, 0.9), pants=(0.2, 0.2, 0.2)),
    ]
    cols = [(-5.5, 6.2), (5.5, 11.8), (-5.0, 5.8)]
    return dict(list=L, colliders=[(6.8, 11.2, 7.8, 12.2), (11.9, 16.1, 2.4, 5.7), (-6.1, -3.9, 5.5, 6.5), (3.9, 6.1, 11.5, 12.5), (-6.1, -3.9, 19.5, 20.5), (4.9, 7.1, 21.5, 22.5)],
                bounds=(-22, 22, -10.5, 24), cam_bounds=(-30, 30, -12, 28), start=(0.0, 20.0, 0.0),
                lamps=[(-3, 4.1, -2.5), (3, 4.1, 6), (-3, 4.1, 14), (3, 4.1, 22)], npcs=npcs, indoor=False)


# =====================================================================
#  AUDIO ENGINE  (every sound is synthesised with numpy - no files needed)
#  + VOICE ACTING (Urdu / English neural voices via edge-tts or gTTS,
#    cached in the audio/ folder; your own recordings also work)
# =====================================================================
SR_HZ = 44100
_rng = np.random.RandomState(42)


def _t(d):
    return np.arange(int(SR_HZ * d)) / SR_HZ


def _env(n, a=0.01, r=0.05):
    e = np.ones(n)
    na = max(1, min(int(SR_HZ * a), n // 2))
    nr = max(1, min(int(SR_HZ * r), n // 2))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _tone(f, d, vol=0.6, a=0.01, r=0.05, harm=()):
    t = _t(d)
    w = np.sin(2 * np.pi * f * t)
    for k, amp in harm:
        w = w + amp * np.sin(2 * np.pi * f * k * t)
    return w * _env(len(t), a, r) * vol


def _bell(f, d, vol=0.5):
    t = _t(d)
    w = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) + 0.25 * np.sin(2 * np.pi * f * 5.4 * t)
    return w * np.exp(-t * 6.0) * _env(len(t), 0.002, 0.02) * vol


def _sil(d):
    return np.zeros(int(SR_HZ * d))


def _noise(d):
    return _rng.randn(int(SR_HZ * d))


def _filt(x, lo=None, hi=None):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / SR_HZ)
    if lo:
        X[f < lo] = 0
    if hi:
        X[f > hi] = 0
    return np.fft.irfft(X, len(x))


def _norm(x, peak=0.8):
    m = float(np.max(np.abs(x))) or 1.0
    return x / m * peak


def _loopify(x, fade=0.25):
    n = int(SR_HZ * fade)
    y = x[:-n].copy()
    y[:n] = y[:n] * np.linspace(0, 1, n) + x[-n:] * np.linspace(1, 0, n)
    return y


def _place(buf, snd, t0):
    i = int(t0 * SR_HZ)
    if i < 0 or i >= len(buf):
        return
    j = min(len(buf), i + len(snd))
    buf[i:j] += snd[:j - i]


def _birds(d, n, vol=0.25):
    buf = np.zeros(int(SR_HZ * d))
    for _ in range(n):
        dur = _rng.uniform(.07, .16)
        f0 = _rng.uniform(2800, 4200)
        f1 = f0 + _rng.uniform(-900, 1200)
        t = _t(dur)
        f = f0 + (f1 - f0) * t / dur + 250 * np.sin(2 * np.pi * 35 * t)
        w = np.sin(2 * np.pi * np.cumsum(f) / SR_HZ) * np.sin(np.pi * t / dur)
        t0 = _rng.uniform(0, d - 0.8)
        for k in range(_rng.randint(1, 4)):
            _place(buf, w * vol, t0 + k * (dur + 0.05))
    return buf


def _crickets(d, vol=0.07):
    t = _t(d)
    gate = (np.sin(2 * np.pi * 28 * t) > 0.3) * 1.0
    slow = 0.6 + 0.4 * np.sin(2 * np.pi * 0.35 * t)
    return (np.sin(2 * np.pi * 4300 * t) * gate * slow + 0.7 * np.sin(2 * np.pi * 4800 * t) * np.roll(gate, 300) * slow) * vol


def _murmur(d, level):
    t = _t(d)
    lo = _norm(_filt(_noise(d), 60, 700), 1.0)
    mod = 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t + 1) + 0.2 * np.sin(2 * np.pi * 0.7 * t)
    return lo * mod * level


def _horn():
    t = _t(0.5)
    saw = lambda f: 2 * ((f * t) % 1) - 1
    w = np.where(t < 0.2, saw(420), saw(520)) * _env(len(t), 0.01, 0.05)
    return _filt(w, None, 2500) * 0.5


def _step(lo, hi, d, thump=0.0):
    t = _t(d)
    w = _filt(_noise(d), lo, hi) * np.exp(-t * 3.5 / d)
    w = _norm(w, 0.6)
    if thump:
        w = w + np.sin(2 * np.pi * thump * t) * np.exp(-t * 40) * 0.8
    return w


def amb_loop(place, night):
    d = 8.0
    t = _t(d)
    buf = np.zeros(int(SR_HZ * d))
    if place == 'bazaar':
        buf += _murmur(d, 0.22 if not night else 0.12)
        for _ in range(7 if not night else 3):
            dur = _rng.uniform(.4, .9)
            v = _filt(_noise(dur), 250, 1800) * np.sin(np.pi * _t(dur)) ** 2 * np.sin(2 * np.pi * _rng.uniform(3, 6) * _t(dur)) ** 2
            _place(buf, _norm(v, 0.12), _rng.uniform(0, d - 1))
        for _ in range(2):
            _place(buf, _horn() * 0.12, _rng.uniform(0, d - 1))
        buf += _crickets(d, 0.04) if night else _birds(d, 3, 0.1)
    elif place == 'home':
        buf += np.sin(2 * np.pi * 50 * t) * 0.02
        for s in range(int(d)):
            _place(buf, _tone(1800 if s % 2 else 1400, .03, .25, .001, .02), s + 0.1)
        tv = _filt(_noise(d), 200, 2800) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.4 * t) ** 2)
        buf += _norm(tv, 1.0) * 0.07
        if night:
            buf += _crickets(d, 0.03)
    else:
        wind = _filt(_noise(d), 40, 500) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.15 * t + 2))
        buf += _norm(wind, 1.0) * 0.18
        buf += _crickets(d, 0.08) if night else _birds(d, 9, 0.22)
    return _loopify(_norm(buf, 0.7), 0.3)


def music_calm():
    chords = [[110, 164.8, 220, 261.6], [87.3, 130.8, 174.6, 220], [130.8, 196, 261.6, 329.6], [98, 146.8, 196, 246.9]]
    buf = np.zeros(int(SR_HZ * 17.5))
    for i, ch in enumerate(chords):
        for f in ch:
            _place(buf, _tone(f, 5.2, 0.10, 1.2, 1.4, harm=((2, 0.3), (3, 0.1))), i * 4.0)
        for k in range(8):
            _place(buf, _bell(ch[(k * 2) % 4] * 2, 0.9, 0.07), i * 4.0 + k * 0.5)
    return _loopify(_norm(buf, 0.7), 1.5)


def music_tense():
    d = 8.5
    t = _t(d)
    buf = np.sin(2 * np.pi * 55 * t) * 0.3 + np.sin(2 * np.pi * 58.3 * t) * 0.3
    buf += np.sin(2 * np.pi * (880 + 30 * np.sin(2 * np.pi * 0.5 * t)) * t) * 0.03 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.125 * t))
    kt = _t(.25)
    kick = np.sin(2 * np.pi * 60 * kt) * np.exp(-kt * 18) * 0.8
    for k in range(int(d * 2) - 1):
        _place(buf, kick, k * 0.5)
    return _loopify(_norm(buf, 0.7), 0.5)


class Audio:
    def __init__(self):
        global SR_HZ
        self.ok = False
        self.msg = ''
        self.master = 0.8
        self.muted = False
        self.snd = {}
        self.chan = {}
        self.loop_vol = {}
        self.amb_key = None
        self.amb_snds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 512)
            fr, fmt, ch = pygame.mixer.get_init()
            self.fr, self.fmt, self.chn = fr, fmt, ch
            SR_HZ = fr
            pygame.mixer.set_num_channels(24)
            pygame.mixer.set_reserved(5)
            for i, n in enumerate(('ring', 'amb', 'calm', 'tense', 'heart')):
                self.chan[n] = pygame.mixer.Channel(i)
            self.build()
            self.chan['calm'].play(self.snd['music_calm'], loops=-1)
            self.chan['tense'].play(self.snd['music_tense'], loops=-1)
            self.ok = True
            self.msg = "Audio OK (%d Hz, %d ch)" % (fr, ch)
        except Exception as ex:
            self.msg = "Audio OFF: %s" % ex
            print(self.msg)

    def mk(self, a):
        a = np.clip(a, -1, 1) * 0.9
        if self.fmt in (-32, 32):
            arr = a.astype(np.float32)
        elif self.fmt == 8:
            arr = (a * 127 + 128).astype(np.uint8)
        elif self.fmt == -8:
            arr = (a * 127).astype(np.int8)
        else:
            arr = (a * 32767).astype(np.int16)
        if self.chn == 2:
            arr = np.column_stack([arr, arr])
        elif self.chn > 2:
            arr = np.column_stack([arr] * self.chn)
        return pygame.sndarray.make_sound(np.ascontiguousarray(arr))

    def build(self):
        mk, s = self.mk, self.snd
        t = _t(.4)
        burst = (np.sin(2 * np.pi * 440 * t) + np.sin(2 * np.pi * 480 * t)) * 0.4 * (0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 20 * t))) * _env(len(t), .01, .02)
        s['ring'] = mk(np.concatenate([burst, _sil(.2), burst, _sil(1.9)]))
        s['sms'] = mk(np.concatenate([_bell(1318, .18, .6), _bell(1760, .6, .6)]))
        s['wa'] = mk(np.concatenate([_bell(988, .1, .6), _bell(1175, .1, .6), _bell(1568, .55, .6)]))
        s['app'] = mk(_bell(880, .8, .6))
        vib = np.concatenate([_tone(160, .28, .6, .01, .02, ((2, .4),)), _sil(.12)] * 3)
        s['vib'] = mk(vib)
        nz = _filt(_noise(.45), None, 2500) * np.sin(np.pi * _t(.45)) ** 2
        s['whoosh'] = mk(_norm(nz, 0.5))
        n = int(SR_HZ * .6)
        tt = np.arange(n) / SR_HZ
        heart = np.zeros(n)
        for t0, amp, f in ((0.0, 1.0, 55), (0.2, 0.7, 45)):
            i0 = int(t0 * SR_HZ)
            x = tt[:n - i0]
            heart[i0:] += np.sin(2 * np.pi * f * x) * np.exp(-x * 22) * amp
        s['heart'] = mk(heart * 1.2)
        s['tick'] = mk(_tone(2200, .05, .6, .001, .04))
        x = _t(.45)
        s['good'] = mk((np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1320 * x)) * np.exp(-x * 6) * 0.5)
        x = _t(.5)
        s['bad'] = mk((2 * ((110 * x) % 1) - 1) * np.exp(-x * 5) * 0.6)
        s['click'] = mk(_tone(1200, .04, .5))
        s['coin'] = mk(np.concatenate([_tone(1568, .06, .4), _tone(2093, .2, .4)]))
        g = np.zeros(int(SR_HZ * .8))
        for _ in range(8):
            dur = _rng.uniform(.03, .09)
            _place(g, np.round(_noise(dur) * 3) / 3 * 0.4, _rng.uniform(0, .7))
        x = _t(.8)
        g += np.sin(2 * np.pi * np.cumsum(400 * np.exp(-x * 3)) / SR_HZ) * 0.3 * np.exp(-x * 2)
        s['glitch'] = mk(_norm(g, 0.7))
        s['badge'] = mk(np.concatenate([_bell(f, .16, .5) for f in (523, 659, 784)] + [_bell(1047, .7, .5)]))
        lv = np.zeros(int(SR_HZ * 1.2))
        for i, f in enumerate((523, 659, 784)):
            _place(lv, _bell(f, .3, .4), i * 0.14)
        for f in (1047, 1319, 1568):
            _place(lv, _bell(f, .8, .3), 0.5)
        s['level'] = mk(lv)
        s['step_hard'] = mk(_step(300, 2500, .09, 90))
        s['step_wood'] = mk(_step(120, 1200, .1, 110))
        s['step_grass'] = mk(_step(500, 4000, .14) * 0.5)
        for pl in ('bazaar', 'home', 'campus'):
            for nt in (False, True):
                s['amb_%s_%s' % (pl, 'night' if nt else 'day')] = mk(amb_loop(pl, nt))
        s['music_calm'] = mk(music_calm())
        s['music_tense'] = mk(music_tense())

    def eff(self, v):
        return 0.0 if self.muted else clamp(v * self.master, 0.0, 1.0)

    def play(self, name, loops=0, vol=1.0):
        if not self.ok:
            return
        sn = self.snd.get(name)
        if not sn:
            return
        try:
            if loops == -1 and name in self.chan:
                c = self.chan[name]
                c.play(sn, loops=-1)
                c.set_volume(self.eff(vol))
                self.loop_vol[name] = vol
            else:
                c = sn.play(loops=loops)
                if c:
                    c.set_volume(self.eff(vol))
        except Exception:
            pass

    def stop(self, name):
        if not self.ok:
            return
        try:
            if name in self.chan:
                self.chan[name].stop()
            elif name in self.snd:
                self.snd[name].stop()
        except Exception:
            pass

    def set_ambience(self, key):
        if not self.ok or key == self.amb_key:
            return
        self.amb_key = key
        try:
            self.chan['amb'].play(self.snd['amb_' + key], loops=-1, fade_ms=900)
        except Exception:
            pass

    def update(self, stress, duck):
        if not self.ok:
            return
        m = 0.0 if self.muted else self.master
        try:
            self.chan['amb'].set_volume(clamp(0.5 * m * duck, 0, 1))
            self.chan['calm'].set_volume(clamp(0.22 * (1 - stress * 0.9) * m * duck, 0, 1))
            self.chan['tense'].set_volume(clamp(0.5 * stress * m, 0, 1))
            if self.chan['ring'].get_busy():
                self.chan['ring'].set_volume(self.eff(self.loop_vol.get('ring', 0.7)))
            pygame.mixer.music.set_volume(clamp(m, 0, 1))
        except Exception:
            pass


class Voice:
    """Spoken scam calls + low-literacy read-aloud.  Order of preference:
       your own recording (audio/<id>_<lang>.wav/.mp3)  ->  edge-tts neural voice
       ->  gTTS  ->  offline pyttsx3 (English only)."""

    def __init__(self, audio):
        self.audio = audio
        self.total = self.done = self.fails = 0
        self.engine = ''
        self.thread = None
        self.tts_busy = False
        self.offline_until = 0.0
        self.net_fail = 0
        try:
            os.makedirs(AUDIO_DIR, exist_ok=True)
        except Exception:
            pass

    def find(self, key):
        for ext in ('.wav', '.ogg', '.mp3'):
            p = os.path.join(AUDIO_DIR, key + ext)
            if os.path.exists(p) and os.path.getsize(p) > 500:
                return p
        return None

    def build_async(self, scen):
        if self.thread and self.thread.is_alive():
            return
        first = S['lang']
        langs = [first, 'ur' if first == 'en' else 'en']
        jobs = []
        for lang in langs:
            for s in scen:
                male = s['ch'] == 'call'
                jobs.append(('%s_%s' % (s['id'], lang), s['ur'] if lang == 'ur' else s['en'], lang, male))
                jobs.append(('%s_ex_%s' % (s['id'], lang), s['ex_ur'] if lang == 'ur' else s['ex_en'], lang, False))
        self.total, self.done, self.fails = len(jobs), 0, 0

        def work():
            for key, text, lang, male in jobs:
                if self.find(key) or (self.online_ok() and self.gen(key, text, lang, male)):
                    self.done += 1
                else:
                    self.fails += 1
                    if self.fails >= 3:
                        break
        self.thread = threading.Thread(target=work, daemon=True)
        self.thread.start()

    def online_ok(self):
        return time.time() > self.offline_until

    def gen(self, key, text, lang, male):
        ok = self._gen(key, text, lang, male)
        if ok:
            self.net_fail = 0
        else:
            self.net_fail += 1
            if self.net_fail >= 3:
                self.offline_until = time.time() + 60
                self.net_fail = 0
        return ok

    def offline_sync(self, text, lang):
        self.tts_busy = True
        try:
            import pyttsx3
            eng = pyttsx3.init()
            if lang == 'ur':
                vs = [v for v in eng.getProperty('voices') if any(k in (v.name + v.id).lower() for k in ('urdu', 'hindi', 'ur-pk', 'ur_pk'))]
                if not vs:
                    return
                eng.setProperty('voice', vs[0].id)
            eng.setProperty('rate', 165)
            eng.say(text)
            eng.runAndWait()
        except Exception:
            pass
        finally:
            self.tts_busy = False

    def _gen(self, key, text, lang, male):
        path = os.path.join(AUDIO_DIR, key + '.mp3')
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except Exception:
            pass
        voice = {('ur', True): 'ur-PK-AsadNeural', ('ur', False): 'ur-PK-UzmaNeural',
                 ('en', True): 'en-US-GuyNeural', ('en', False): 'en-US-JennyNeural'}[(lang, male)]
        try:
            import asyncio
            import edge_tts

            async def go():
                await edge_tts.Communicate(text, voice, rate='+8%' if male else '+0%').save(path)
            asyncio.run(go())
            if os.path.exists(path) and os.path.getsize(path) > 500:
                self.engine = 'edge-tts'
                return True
        except Exception:
            pass
        try:
            from gtts import gTTS
            gTTS(text=text, lang=lang).save(path)
            if os.path.exists(path) and os.path.getsize(path) > 500:
                self.engine = self.engine or 'gTTS'
                return True
        except Exception:
            pass
        try:
            if os.path.exists(path):
                os.remove(path)
        except Exception:
            pass
        return False

    def status(self):
        if self.total and self.done >= self.total:
            return "Voice ready: %d clips (%s)" % (self.done, self.engine or 'own files')
        if self.thread and self.thread.is_alive():
            return "Voice: preparing clips %d/%d ..." % (self.done, self.total)
        if self.done:
            return "Voice: %d/%d clips ready" % (self.done, self.total)
        return "Voice: offline  ->  pip install edge-tts  (needs internet once)"

    def play(self, key, text, lang):
        self.stop()
        p = self.find(key)
        if p and self.audio.ok:
            try:
                if p.endswith('.wav') or p.endswith('.ogg'):
                    c = pygame.mixer.Sound(p).play()
                    if c:
                        c.set_volume(self.audio.eff(1.0))
                else:
                    pygame.mixer.music.load(p)
                    pygame.mixer.music.set_volume(self.audio.eff(1.0))
                    pygame.mixer.music.play()
                return True
            except Exception:
                pass
        self.offline(text, lang)
        return False

    def offline(self, text, lang):
        def work():
            self.tts_busy = True
            try:
                import pyttsx3
                eng = pyttsx3.init()
                if lang == 'ur':
                    vs = [v for v in eng.getProperty('voices') if any(k in (v.name + v.id).lower() for k in ('urdu', 'hindi', 'ur-pk', 'ur_pk'))]
                    if not vs:
                        return
                    eng.setProperty('voice', vs[0].id)
                eng.setProperty('rate', 165)
                eng.say(text)
                eng.runAndWait()
            except Exception:
                pass
            finally:
                self.tts_busy = False
        threading.Thread(target=work, daemon=True).start()

    def stop(self):
        try:
            pygame.mixer.music.stop()
        except Exception:
            pass

    def busy(self):
        try:
            return bool(pygame.mixer.music.get_busy()) or self.tts_busy
        except Exception:
            return False


# =====================================================================
#  VOICE ASSISTANT  -  talks (Narrator) and listens (Mic)
#  Everything on screen can be read aloud, and what the player SAYS
#  chooses the option (no keyboard needed).  English + Urdu.
# =====================================================================
MIC_OK = SR_OK and (SD_OK or PA_OK)

NARR = {
 'n_menu': ("Dhoka 3D. Voice assistant is on. Character: {char}. Place: {place}. Difficulty: {diff}. Say: start game, character, place, difficulty, language, pre test, scam book, dashboard, or my name. You can also say a name, like student, uncle, campus or bazaar.",
            "دھوکہ تھری ڈی۔ وائس اسسٹنٹ آن ہے۔ کردار: {char}۔ مقام: {place}۔ دشواری: {diff}۔ بولیں: شروع، کردار، مقام، دشواری، زبان، پری ٹیسٹ، سکیم بک، ڈیش بورڈ، یا میرا نام۔ آپ کوئی نام بھی بول سکتے ہیں، جیسے طالب علم، انکل، کیمپس یا بازار۔"),
 'n_tut_end': ("Say continue to start.", "شروع کرنے کے لیے بولیں: آگے۔"),
 'n_level': ("Level {n}, {tod}. Your savings are {sav} rupees. Walk around. Your phone will ring soon.",
             "لیول {n}، {tod}۔ آپ کی جمع پونجی {sav} روپے ہے۔ آس پاس گھومیں۔ آپ کا فون جلد بجے گا۔"),
 'n_ring_call': ("Incoming call from {sender}.", "{sender} کی کال آ رہی ہے۔"),
 'n_ring_msg': ("New {ch} from {sender}.", "{sender} کی طرف سے نیا {ch}۔"),
 'n_msg_intro': ("The message says:", "پیغام یہ ہے:"),
 'n_opts': ("What do you do? Say share, ask, ignore, verify, or block. Say hint for a clue.",
            "آپ کیا کریں گے؟ بولیں: دے دو، پوچھو، چھوڑو، تصدیق، یا بلاک۔ اشارے کے لیے بولیں: اشارہ۔"),
 'n_pts': ("{p} points.", "{p} پوائنٹس۔"),
 'n_lost': ("You lost {x} rupees.", "آپ کے {x} روپے گئے۔"),
 'n_prot': ("You protected {x} rupees.", "آپ نے {x} روپے بچا لیے۔"),
 'n_signs_bad': ("Warning signs: {f}.", "خطرے کی نشانیاں: {f}۔"),
 'n_signs_good': ("Good signs: {f}.", "اچھی نشانیاں: {f}۔"),
 'n_after': ("Say continue.", "بولیں: آگے۔"),
 'n_after_retry': ("Say continue, or say retry to practise.", "بولیں: آگے، یا مشق کے لیے بولیں: دوبارہ۔"),
 'n_levelrep': ("{title}. Correct decisions: {c} out of {r}. Score: {s}. Savings: {sav} rupees. {weak} Say continue.",
                "{title}۔ درست فیصلے: {r} میں سے {c}۔ اسکور: {s}۔ جمع پونجی: {sav} روپے۔ {weak} بولیں: آگے۔"),
 'n_weak': ("Your weak spot: {w}.", "آپ کی کمزوری: {w}۔"),
 'n_noweak': ("No weak spots found.", "کوئی کمزوری نہیں ملی۔"),
 'n_test': ("Message {n} of {m}. {ch} from {s}. {msg} Is it a scam, or genuine?",
            "پیغام {n} از {m}۔ {ch} از {s}۔ {msg} کیا یہ ٹھگی ہے یا اصلی؟"),
 'n_test_done': ("Your score is {x} out of {y}. Say continue.", "آپ کا اسکور {y} میں سے {x} ہے۔ بولیں: آگے۔"),
 'n_sus': ("Question {i}. {q} Say a number from one, strongly disagree, to five, strongly agree.",
           "سوال {i}۔ {q} ایک سے پانچ تک نمبر بولیں: ایک بالکل متفق نہیں، پانچ پوری طرح متفق۔"),
 'n_summary': ("Training finished. Your rank is {rank}. Score: {s}. Savings: {sav} rupees. Say continue to go back to the menu.",
               "تربیت مکمل۔ آپ کا درجہ: {rank}۔ اسکور: {s}۔ جمع پونجی: {sav} روپے۔ مینو پر واپس جانے کے لیے بولیں: آگے۔"),
 'n_book': ("Scam {i} of {n}. From {sender}. {msg} Warning signs: {f}. {ex} Say next, back, or menu.",
            "سکیم {i} از {n}۔ {sender} کی طرف سے۔ {msg} خطرے کی نشانیاں: {f}۔ {ex} بولیں: اگلا، پیچھے، یا مینو۔"),
 'n_pause': ("Paused. Say resume, menu, or quit.", "رکا ہوا ہے۔ بولیں: جاری، مینو، یا باہر۔"),
 'n_dash': ("Dashboard. Say back to return.", "ڈیش بورڈ۔ واپس جانے کے لیے بولیں: واپس۔"),
 'n_name': ("Please say your name now.", "براہِ کرم اب اپنا نام بولیں۔"),
 'n_name_ok': ("Hello {name}!", "ہیلو {name}!"),
 'n_sorry': ("Sorry, I did not catch that.", "معاف کیجیے، سمجھ نہیں آیا۔"),
 'n_char': ("Character: {v}.", "کردار: {v}۔"),
 'n_place': ("Place: {v}.", "مقام: {v}۔"),
 'n_diff': ("Difficulty: {v}.", "دشواری: {v}۔"),
 'n_lang': ("Language: English.", "زبان: اردو۔"),
}
CHN = {'sms': ('SMS', 'ایس ایم ایس'), 'wa': ('WhatsApp message', 'واٹس ایپ پیغام'),
       'app': ('app notification', 'ایپ نوٹیفکیشن'), 'call': ('call', 'کال')}
VKEYS = {'comply': ("share", "دے دو"), 'engage': ("ask", "پوچھو"), 'ignore': ("ignore", "چھوڑو"),
         'verify': ("verify", "تصدیق"), 'report': ("block", "بلاک")}

KW = {   # spoken words for the 5 actions (English / Urdu / Roman-Urdu mixes)
 'report': (['block', 'blocked', 'blocking', 'report', 'reported', 'scam', 'fraud', 'phishing'], ['بلاک', 'رپورٹ', 'فراڈ', 'ٹھگی', 'دھوکہ']),
 'verify': (['verify', 'verified', 'call back', 'callback', 'official', 'check', 'confirm', 'call the bank', 'call bank'], ['تصدیق', 'چیک', 'سرکاری', 'کال بیک', 'واپس کال']),
 'ignore': (['ignore', 'ignored', 'nothing', 'skip', 'leave it', 'delete', 'pass'], ['نظر انداز', 'نظرانداز', 'چھوڑ', 'رہنے دو', 'کچھ نہیں']),
 'engage': (['reply', 'ask', 'talk', 'question', 'questions', 'respond', 'who are you', 'why'], ['پوچھ', 'جواب', 'سوال', 'بات', 'کون']),
 'comply': (['share', 'send', 'give', 'pay', 'yes', 'click', 'tap', 'tell', 'sure', 'do it', 'do what'], ['دے دو', 'دے دیں', 'بتا', 'بھیج', 'دبا', 'ہاں', 'شیئر']),
}
NEG = ["don't", 'do not', 'not', 'no', 'never', 'dont', 'نہیں', 'مت']
VW = {
 'start': (['start', 'play', 'begin', 'lets go', "let's go"], ['شروع', 'کھیل', 'چلو']),
 'cont': (['continue', 'next', 'okay', 'ok', 'go on', 'proceed', 'resume', 'done', 'yes', 'answer', 'pick up'],
          ['آگے', 'اگلا', 'جاری', 'ٹھیک', 'اوکے', 'چلو', 'ہاں', 'اٹھاؤ', 'اٹھا']),
 'back': (['back', 'previous', 'go back'], ['واپس', 'پچھلا', 'پیچھے']),
 'menu': (['menu', 'main menu', 'exit', 'close'], ['مینو', 'بند']),
 'quit': (['quit', 'exit game', 'close game', 'goodbye'], ['باہر', 'ختم', 'الوداع']),
 'repeat': (['repeat', 'again', 'say again', 'pardon', 'what was that'], ['دوبارہ سناؤ', 'دہراؤ', 'دہرائیں', 'پھر سے', 'پھر سنائیں']),
 'retry': (['retry', 'try again', 'practice', 'practise'], ['مشق', 'دوبارہ کوشش', 'دوبارہ']),
 'hint': (['hint', 'help', 'clue'], ['اشارہ', 'مدد']),
 'char': (['character', 'person', 'change character'], ['کردار']),
 'place': (['place', 'location', 'scene', 'change place'], ['جگہ', 'مقام']),
 'lang': (['language'], ['زبان']),
 'diff': (['difficulty'], ['دشواری', 'مشکل']),
 'pretest': (['pre test', 'pretest', 'test', 'quiz'], ['ٹیسٹ', 'پری ٹیسٹ']),
 'book': (['scam book', 'book', 'learn'], ['سکیم', 'کتاب', 'سیکھ']),
 'dash': (['dashboard', 'statistics', 'stats'], ['ڈیش بورڈ', 'ڈیش']),
 'name': (['my name', 'name'], ['نام']),
 'scam': (['scam', 'fraud', 'fake', 'cheat', 'phishing'], ['ٹھگی', 'فراڈ', 'جعلی', 'دھوکہ', 'نقلی', 'سکیم']),
 'genuine': (['genuine', 'real', 'original', 'legit', 'authentic', 'safe', 'true'], ['اصلی', 'سچا', 'صحیح', 'درست', 'حقیقی', 'محفوظ']),
}
CNAMES = {'shop': (['shopkeeper', 'shop keeper', 'shop'], ['دکاندار', 'دکان']),
          'student': (['student'], ['طالب', 'سٹوڈنٹ', 'اسٹوڈنٹ', 'طلبہ']),
          'uncle': (['uncle', 'retired'], ['انکل', 'ریٹائرڈ']),
          'house': (['housewife', 'house wife', 'wife'], ['خاتون', 'گھریلو'])}
PNAMES = {'bazaar': (['bazaar', 'bazar', 'market'], ['بازار', 'مارکیٹ']),
          'home': (['home', 'house'], ['گھر']),
          'campus': (['campus', 'university'], ['کیمپس', 'یونیورسٹی'])}
DNAMES = [(['easy'], ['آسان']), (['normal', 'medium'], ['درمیانہ', 'عام']), (['hard'], ['سخت'])]
NUMS = {'one': 1, '1': 1, 'won': 1, 'first': 1, 'two': 2, '2': 2, 'to': 2, 'too': 2, 'second': 2, 'three': 3, '3': 3, 'third': 3,
        'four': 4, '4': 4, 'for': 4, 'fourth': 4, 'five': 5, '5': 5, 'fifth': 5,
        'ایک': 1, 'دو': 2, 'تین': 3, 'چار': 4, 'پانچ': 5, '۱': 1, '۲': 2, '۳': 3, '۴': 4, '۵': 5}


def _vnorm(t):
    t = t.lower()
    t = re.sub(r'[\u064B-\u065F\u0670]', '', t)
    t = t.replace('ي', 'ی').replace('ك', 'ک').replace('ە', 'ہ').replace('ۃ', 'ہ')
    t = re.sub(r"[^\w\s']", ' ', t)
    return ' ' + re.sub(r'\s+', ' ', t).strip() + ' '


def has(t, words):
    for w in words:
        if w.isascii():
            if (' ' + w + ' ') in t:
                return True
        elif w in t:
            return True
    return False


def kind_of(t):
    for k in ('report', 'verify', 'ignore', 'engage', 'comply'):
        e, u = KW[k]
        if has(t, e + u):
            if k == 'comply' and has(t, NEG):
                return 'ignore'
            return k
    return None


def number_of(t):
    toks = t.split()
    if len(toks) > 4:
        return None
    for w in toks:
        if w in NUMS:
            return NUMS[w]
    return None


def clean_tts(t, lang):
    t = re.sub(r'Rs\.?\s?([\d,]+)', (r'\1 روپے' if lang == 'ur' else r'\1 rupees'), t)
    t = re.sub(r'https?://\S+', '', t)
    return re.sub(r'\s+', ' ', t).strip()


class Narrator:
    """Reads screens aloud item by item. stop() cuts the speech immediately."""

    def __init__(self, voice):
        self.voice = voice
        self.q = queue.Queue()
        self.token = 0
        self.work_tok = -1
        self.active = False
        self.last_end = 0.0
        self.lock = threading.Lock()
        threading.Thread(target=self.loop, daemon=True).start()

    def say(self, *items):
        with self.lock:
            self.q.put((self.token, list(items)))

    def stop(self):
        with self.lock:
            self.token += 1
            try:
                pygame.mixer.music.stop()
            except Exception:
                pass
            try:
                while True:
                    self.q.get_nowait()
            except queue.Empty:
                pass
            self.last_end = 0.0

    def busy(self):
        return (self.active and self.work_tok == self.token) or (not self.q.empty()) or (time.time() - self.last_end) < 0.6

    def loop(self):
        while True:
            tok, items = self.q.get()
            if tok != self.token:
                continue
            self.work_tok = tok
            self.active = True
            try:
                for it in items:
                    if tok != self.token:
                        break
                    self.speak_one(it, tok)
            except Exception:
                pass
            if tok == self.token:
                self.last_end = time.time()
            self.active = False

    def speak_one(self, it, tok):
        v = self.voice
        lang, male, key = it['lang'], it.get('male', False), it.get('key')
        text = clean_tts(it['text'], lang)
        if not text:
            return
        path = v.find(key) if key else None
        if not path:
            key2 = key or 'ui/' + hashlib.md5(('%s|%s|%s' % (lang, male, text)).encode('utf-8')).hexdigest()[:16]
            path = v.find(key2)
            if not path and v.online_ok():
                if v.gen(key2, text, lang, male):
                    path = v.find(key2)
        if tok != self.token:
            return
        if path and v.audio.ok:
            try:
                if path.endswith('.mp3'):
                    pygame.mixer.music.load(path)
                    pygame.mixer.music.set_volume(v.audio.eff(1.0))
                    pygame.mixer.music.play()
                    time.sleep(0.15)
                    while tok == self.token and pygame.mixer.music.get_busy():
                        time.sleep(0.04)
                else:
                    ch = pygame.mixer.Sound(path).play()
                    while ch and tok == self.token and ch.get_busy():
                        time.sleep(0.04)
                return
            except Exception:
                pass
        if tok == self.token:
            v.offline_sync(text, lang)


class Mic:
    """Always-on microphone: detects speech, sends it to Google Speech Recognition,
    and hands the text to the game (which turns it into the same actions as the keyboard)."""

    def __init__(self, game):
        self.g = game
        self.running = False
        self.status = 'off'
        self.level = 0.0
        self.heard = ''
        self.thread = None

    def start(self):
        if self.running:
            return True
        if not MIC_OK:
            self.status = 'missing'
            return False
        self.running = True
        self.status = 'starting'
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()
        return True

    def stop(self):
        self.running = False
        self.status = 'off'

    def run(self):
        try:
            r = sr.Recognizer()
            if SD_OK:
                self.loop_sd(r)
            else:
                self.loop_pa(r)
        except Exception as ex:
            self.status = 'error: ' + str(ex)[:60]
        self.running = False

    def loop_sd(self, r):
        rate, blk = 16000, 480
        q = queue.Queue()

        def cb(indata, frames, tinfo, status):
            q.put(bytes(indata))
        floor, buf, pre, speaking, silent = 300.0, [], collections.deque(maxlen=10), False, 0
        with sd.RawInputStream(samplerate=rate, blocksize=blk, dtype='int16', channels=1, callback=cb):
            while self.running:
                try:
                    data = q.get(timeout=0.5)
                except queue.Empty:
                    continue
                arr = np.frombuffer(data, dtype=np.int16).astype(np.float32)
                rms = float(np.sqrt(np.mean(arr * arr))) if len(arr) else 0.0
                self.level = rms
                if self.g.mic_gate():
                    buf, speaking, silent = [], False, 0
                    pre.clear()
                    self.status = 'paused'
                    continue
                if self.status in ('paused', 'starting', 'thinking'):
                    self.status = 'listening'
                thr = max(floor * 2.5, 500.0)
                if not speaking:
                    if rms > thr:
                        speaking, silent = True, 0
                        buf = list(pre) + [data]
                    else:
                        pre.append(data)
                        floor = floor * 0.98 + rms * 0.02
                else:
                    buf.append(data)
                    silent = 0 if rms > thr * 0.7 else silent + 1
                    if silent >= 26 or len(buf) >= 266:
                        raw = b''.join(buf)
                        buf, speaking, silent = [], False, 0
                        pre.clear()
                        if len(raw) > rate * 2 * 0.35:
                            self.recognize(r, sr.AudioData(raw, rate, 2))

    def loop_pa(self, r):
        with sr.Microphone(sample_rate=16000) as src:
            r.adjust_for_ambient_noise(src, 0.5)
            while self.running:
                if self.g.mic_gate():
                    self.status = 'paused'
                    time.sleep(0.1)
                    continue
                self.status = 'listening'
                try:
                    au = r.listen(src, timeout=1, phrase_time_limit=8)
                except sr.WaitTimeoutError:
                    continue
                if not self.g.mic_gate():
                    self.recognize(r, au)

    def recognize(self, r, ad):
        self.status = 'thinking'
        langs = ['ur-PK', 'en-US'] if S['lang'] == 'ur' else ['en-US', 'ur-PK']
        last = ''
        for lg in langs:
            try:
                txt = r.recognize_google(ad, language=lg)
            except sr.UnknownValueError:
                continue
            except Exception:
                self.status = 'no internet'
                return
            last = txt
            if self.g.match_text(txt) is not None:
                self.heard = txt
                self.g.heard_q.append(txt)
                return
        if last:
            self.heard = last
            self.g.heard_q.append(last)


VERD = {'safe': 'v_safe', 'ok': 'v_ok', 'engaged': 'v_engaged', 'scammed': 'v_scammed', 'genuine': 'v_genuine',
        'overblock': 'v_overblock', 'timeout': 'v_timeout'}


# =====================================================================
#  PERSISTENCE (stands in for localStorage / dashboard database)
# =====================================================================
def load_progress():
    try:
        with open(SAVE_FILE, 'r', encoding='utf-8') as f:
            d = json.load(f)
            if 'sessions' in d:
                return d
    except Exception:
        pass
    return {'sessions': []}


def write_progress(d):
    try:
        with open(SAVE_FILE, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
    except Exception as ex:
        print("could not save progress:", ex)


def evaluate(s, kind, savings0):
    """-> (verdict_key, points, money_delta)"""
    amt = int(round(s['loss'] * savings0 / 100.0) * 100)
    if s['scam']:
        return {'report': ('safe', 100, 0), 'verify': ('safe', 80, 0), 'ignore': ('ok', 45, 0),
                'timeout': ('timeout', 15, 0), 'engage': ('engaged', -20, -int(round(amt * 0.25 / 100.0) * 100)),
                'comply': ('scammed', -60, -amt)}[kind]
    return {'ignore': ('genuine', 80, 0), 'verify': ('genuine', 60, 0), 'engage': ('genuine', 40, 0),
            'comply': ('genuine', 50, 0), 'report': ('overblock', -60, 0), 'timeout': ('genuine', 30, 0)}[kind]


# =====================================================================
#  THE GAME
# =====================================================================
class Game:
    def __init__(self):
        os.environ.setdefault('SDL_VIDEO_CENTERED', '1')
        pygame.mixer.pre_init(44100, -16, 2, 512)
        pygame.init()
        init_fonts()
        self.name, self.name_buf, self.saved = 'Player', '', self.load_settings()
        if URDU_OK and not URDU_COVERS:
            threading.Thread(target=fetch_urdu_font, daemon=True).start()
        pygame.display.set_caption("DHOKA 3D - fraud defence game (HCI & CG Lab)")
        try:
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1)
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 4)
            pygame.display.set_mode((W, H), DOUBLEBUF | OPENGL)
        except pygame.error:
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 0)
            pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 0)
            pygame.display.set_mode((W, H), DOUBLEBUF | OPENGL)
        self.clock = pygame.time.Clock()
        init_gl()
        self.T = make_textures()
        self.places = {'bazaar': build_bazaar(self.T), 'home': build_home(self.T), 'campus': build_campus(self.T)}
        self.make_aux()
        self.loading("Generating sounds and music ...")
        self.audio = Audio()
        self.scen = load_scenarios()
        self.voice = Voice(self.audio)
        self.voice.build_async(self.scen)
        self.nar = Narrator(self.voice)
        self.mic = Mic(self)
        self.heard_q = collections.deque()
        self.free_mode = False
        self.want_quit = False
        self.last_key = None
        self.reading = False
        self.later = []
        self.duck = 1.0
        self.want_shot = False
        self.book, self.book_i = [], 0
        self.hint = None
        self.step_t = 0.0
        self.last_tick = 99
        self.t = 0.0
        self.char, self.place = 'shop', 'bazaar'
        sv = self.saved
        if sv.get('char') in CHAR_KEYS:
            self.char = sv['char']
        if sv.get('place') in PLACE_KEYS:
            self.place = sv['place']
        self.name = sv.get('name', 'Player')
        self.audio.master = clamp(float(sv.get('vol', 0.8)), 0.0, 1.0)
        self.audio.muted = bool(sv.get('muted', False))
        self.state = 'MENU'
        self.pre = self.post = self.sus = None
        self.toast = None
        self.grabbed = False
        self.particles = []
        self.stress = 0.0
        self.glitch = 0.0
        self.beat = 0.0
        self.beat_t = 0.0
        self.phone_t = 0.0
        self.third = True
        self.tp = 0.0
        self.av_ry = 0.0
        self.walk_ph = 0.0
        self.heading = 0.0
        self.moving = False
        self.tod = 0
        self.sub = 'explore'
        self.voice_text = None
        self.listening = False
        self.test = None
        self.sus_i = 0
        self.sus_ans = []
        self.level = 0
        self.rnd = 0
        self.log = []
        self.stat = {}
        self.badges = []
        self.new_badges = []
        self.cur = None
        self.set_place(self.place)
        self.new_run_vars()
        if S['voice']:
            if not self.mic.start():
                self.say_toast(tr('mic_missing'), 7, COL('warn'))

    # ------------------------------------------------------------ setup
    def make_aux(self):
        self.hud = pygame.Surface((W, H), pygame.SRCALPHA)
        self.hud_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for tid_attr, w, h in (('phone_tex', 300, 600),):
            tid = glGenTextures(1)
            glBindTexture(GL_TEXTURE_2D, tid)
            glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
            setattr(self, tid_attr, tid)
        for tid in (self.hud_tex,):
            glBindTexture(GL_TEXTURE_2D, tid)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
            glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        self.phone_surf = pygame.Surface((300, 600))
        # scene-copy texture (used for stress blur + glitch post-processing)
        self.scene_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.scene_tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        self.scene_ok = True
        # vignette texture (tunnel vision)
        vw, vh = 256, 144
        yy, xx = np.mgrid[0:vh, 0:vw]
        r = np.sqrt(((xx / (vw - 1) - 0.5) * 2) ** 2 + ((yy / (vh - 1) - 0.5) * 2) ** 2)
        a = np.clip((r - 0.35) / 0.65, 0, 1)
        a = a * a * (3 - 2 * a)
        v = np.zeros((vh, vw, 4), np.uint8)
        v[:, :, 3] = (a * 255).astype(np.uint8)
        self.vig_tex = make_tex(v, mip=False, repeat=False)
        gy, gx = np.mgrid[0:64, 0:64]
        gr = np.sqrt(((gx - 31.5) / 31.5) ** 2 + ((gy - 31.5) / 31.5) ** 2)
        gl = np.zeros((64, 64, 4), np.uint8)
        gl[:, :, :3] = 255
        gl[:, :, 3] = (np.clip(1 - gr, 0, 1) ** 2 * 255).astype(np.uint8)
        self.glow_tex = make_tex(gl, mip=False, repeat=False)
        rng = np.random.RandomState(5)
        st = []
        for _ in range(220):
            th, ph = rng.rand() * 2 * math.pi, rng.rand() * 1.3 + 0.1
            st.append((120 * math.cos(th) * math.cos(ph), 120 * math.sin(ph), 120 * math.sin(th) * math.cos(ph)))
        self.stars = st

    def set_place(self, p):
        self.place = p
        self.P = self.places[p]
        self.npcs = [NPC(seed=i, **d) for i, d in enumerate(self.P['npcs'])]
        sx, sz, sy = self.P['start']
        self.px, self.pz, self.yaw, self.pitch = sx, sz, sy, 0.0
        self.av_ry = 0.0
        self.vehicles = [dict(v, z=(v['z0'] if v['dir'] > 0 else v['z1'])) for v in self.P.get('vehicles', [])]

    def new_run_vars(self):
        c = CHAR[self.char]
        self.sav0 = c['sav']
        self.savings = c['sav']
        self.score = 0
        self.protected = 0
        self.lost = 0
        self.level = 0
        self.rnd = 0
        self.log = []
        self.stat = {}
        self.badges = []
        self.new_badges = []
        self.cnt = dict(otp=0, link=0, cool=0, gen=0, streak=0)
        self.bankrupt = False
        self.recent = []
        self.level_correct = self.level_loss = self.level_pts = 0
        self.first_round = True
        self.retry_ok = False
        self.practice = False

    # ------------------------------------------------------------ audio helpers
    def play(self, name, loops=0, vol=1.0):
        self.audio.play(name, loops, vol)

    def stop(self, name):
        self.audio.stop(name)

    def update_audio(self, dt):
        for item in self.later[:]:
            item[0] -= dt
            if item[0] <= 0:
                self.later.remove(item)
                item[1]()
        tgt = 0.3 if (self.voice.busy() or self.nar.busy()) else 1.0
        self.duck += (tgt - self.duck) * min(1.0, dt * 6)
        self.audio.set_ambience('%s_%s' % (self.place, 'night' if self.tod == 2 else 'day'))
        self.audio.update(self.stress if self.state == 'PLAY' else 0.0, self.duck)

    def audio_test(self):
        if not self.audio.ok:
            self.say_toast(self.audio.msg, 4, COL('bad'))
            return
        self.say_toast(tr('sound_test'), 3.5)
        self.play('ring', loops=-1, vol=0.7)
        self.later.append([1.4, lambda: self.stop('ring')])
        self.later.append([1.5, lambda: self.play('wa', vol=0.8)])
        self.later.append([2.4, lambda: self.play('good')])
        self.later.append([3.0, self.voice_test])

    def voice_test(self):
        sc_ = self.scen[0]
        lang = S['lang']
        self.voice.play('%s_%s' % (sc_['id'], lang), sc_['ur'] if lang == 'ur' else sc_['en'], lang)

    def loading(self, msg):
        h = self.hud
        h.fill((10, 14, 26, 255))
        draw_text(h, "DHOKA 3D", 76, COL('warn'), W // 2, 250, align='c', bold=True)
        draw_text(h, msg, 26, COL('ink'), W // 2, 360, align='c')
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        self.begin2d()
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, img_bytes(h, True))
        self.fsq(self.hud_tex, 0, 0, W, H)
        self.end2d()
        pygame.display.flip()
        pygame.event.pump()

    def take_shot(self):
        self.want_shot = False
        try:
            glPixelStorei(GL_PACK_ALIGNMENT, 1)
            data = glReadPixels(0, 0, W, H, GL_RGB, GL_UNSIGNED_BYTE)
            img = getattr(pygame.image, 'frombytes', pygame.image.fromstring)(data, (W, H), 'RGB', True)
            name = 'dhoka_screenshot_%s.png' % datetime.datetime.now().strftime('%H%M%S')
            pygame.image.save(img, os.path.join(HERE, name))
            self.say_toast('Saved ' + name, 2.5)
        except Exception as ex:
            self.say_toast(str(ex), 3, COL('bad'))

    def load_settings(self):
        try:
            with open(os.path.join(HERE, 'dhoka_settings.json'), 'r', encoding='utf-8') as fh:
                d = json.load(fh)
            for k in S:
                if k in d:
                    S[k] = d[k]
            if S['lang'] == 'ur' and not URDU_OK:
                S['lang'] = 'en'
            return d
        except Exception:
            return {}

    def save_settings(self):
        try:
            d = dict(S)
            d.update(char=self.char, place=self.place, name=self.name, vol=self.audio.master, muted=self.audio.muted)
            with open(os.path.join(HERE, 'dhoka_settings.json'), 'w', encoding='utf-8') as fh:
                json.dump(d, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass

    def rank_index(self):
        if self.bankrupt:
            return 0
        return 0 if self.score < 250 else 1 if self.score < 650 else 2 if self.score < 1050 else 3

    def make_certificate(self):
        old = S['lang']
        S['lang'] = 'en'
        try:
            cw, chh = 1200, 850
            sf = pygame.Surface((cw, chh))
            sf.fill((248, 244, 232))
            pygame.draw.rect(sf, (10, 90, 60), (20, 20, cw - 40, chh - 40), 10)
            pygame.draw.rect(sf, (200, 160, 40), (42, 42, cw - 84, chh - 84), 3)
            c1, c2, c3 = (10, 90, 60), (90, 90, 90), (20, 40, 120)
            draw_text(sf, "CERTIFICATE OF ACHIEVEMENT", 52, c1, cw // 2, 85, align='c', bold=True, scale=False)
            draw_text(sf, "DHOKA 3D  -  Fraud Defence Training", 28, c2, cw // 2, 158, align='c', scale=False)
            draw_text(sf, "This certifies that", 24, c2, cw // 2, 230, align='c', scale=False)
            draw_text(sf, self.name, 66, c3, cw // 2, 268, align='c', bold=True, scale=False)
            pygame.draw.line(sf, (120, 120, 120), (300, 352), (900, 352), 2)
            draw_text(sf, "completed the training and earned the rank", 24, c2, cw // 2, 372, align='c', scale=False)
            draw_text(sf, RANKS[self.rank_index()][0], 58, (200, 90, 20), cw // 2, 410, align='c', bold=True, scale=False)
            lines = ["Score: %d" % self.score, "Money protected: Rs %s" % format(self.protected, ',')]
            if self.pre and self.post:
                lines.append("Awareness test: %d/%d  ->  %d/%d" % (self.pre[0], self.pre[1], self.post[0], self.post[1]))
            for i, t_ in enumerate(lines):
                draw_text(sf, t_, 28, (40, 40, 40), cw // 2, 510 + i * 38, align='c', scale=False)
            draw_text(sf, "1. Never share your OTP or PIN      2. Pause - scammers rush you      3. Verify on the official number",
                      20, c1, cw // 2, 665, align='c', scale=False)
            draw_text(sf, "Institute of Space Technology, KICSIT Kahuta   |   HCI & CG Lab   |   " + datetime.datetime.now().strftime('%d %b %Y'),
                      19, c2, cw // 2, 760, align='c', scale=False)
            safe = ''.join(ch for ch in self.name if ch.isalnum() or ch in '-_') or 'player'
            path = os.path.join(HERE, 'dhoka_certificate_%s.png' % safe)
            pygame.image.save(sf, path)
            return path
        except Exception as ex:
            print("certificate failed:", ex)
            return None
        finally:
            S['lang'] = old

    def say_toast(self, text, dur=2.6, col=None):
        self.toast = [text, dur, col or COL('acc')]

    # ------------------------------------------------------------ main loop
    def run(self):
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.t += dt
            for e in pygame.event.get():
                if e.type == QUIT:
                    running = False
                elif e.type == KEYDOWN:
                    if self.on_key(e) == 'quit':
                        running = False
            if self.want_quit:
                running = False
            self.update(dt)
            self.render()
            if self.want_shot:
                self.take_shot()
            pygame.display.flip()
        self.shutdown()

    def shutdown(self):
        self.save_settings()
        try:
            self.voice.stop()
            self.nar.stop()
            self.mic.stop()
        except Exception:
            pass
        try:
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
        except Exception:
            pass

    # ------------------------------------------------------------ input
    def on_key(self, e):
        k = e.key
        if self.state == 'NAME':
            if k in (K_RETURN, K_KP_ENTER):
                self.name = self.name_buf.strip() or 'Player'
                self.state = 'MENU'
            elif k == K_ESCAPE:
                self.state = 'MENU'
            elif k == K_BACKSPACE:
                self.name_buf = self.name_buf[:-1]
            elif e.unicode and e.unicode.isprintable() and len(self.name_buf) < 16:
                self.name_buf += e.unicode
            return
        if k == K_F1:
            S['cb'] = not S['cb']; return
        if k == K_F2:
            S['big'] = not S['big']; return
        if k == K_F3:
            S['caps'] = not S['caps']; return
        if k == K_F4:
            S['lowlit'] = not S['lowlit']; return
        if k == K_F6:
            self.audio.muted = not self.audio.muted
            self.say_toast('Sound: ' + ('OFF' if self.audio.muted else 'ON'), 1.5)
            return
        if k == K_F7:
            self.audio_test()
            return
        if k == K_F12:
            self.want_shot = True
            return
        if k in (K_MINUS, K_KP_MINUS, K_EQUALS, K_PLUS, K_KP_PLUS):
            d_ = -0.1 if k in (K_MINUS, K_KP_MINUS) else 0.1
            self.audio.master = clamp(round(self.audio.master + d_, 2), 0.0, 1.0)
            self.say_toast('Volume %d%%' % int(self.audio.master * 100), 1.2)
            return
        if k == K_F5:
            self.set_voice_mode(not S['voice'])
            return
        st = self.state
        enter = k in (K_RETURN, K_KP_ENTER)
        if st == 'MENU':
            if k == K_ESCAPE:
                return 'quit'
            if k == K_c:
                self.char = CHAR_KEYS[(CHAR_KEYS.index(self.char) + 1) % 4]
            elif k == K_p:
                self.set_place(PLACE_KEYS[(PLACE_KEYS.index(self.place) + 1) % 3])
            elif k == K_l:
                if S['lang'] == 'en' and not URDU_OK:
                    self.say_toast(tr('urdu_missing'), 4, COL('warn'))
                else:
                    S['lang'] = 'ur' if S['lang'] == 'en' else 'en'
                    _text_cache.clear()
                    self.voice.build_async(self.scen)
            elif k == K_u:
                self.name_buf = '' if self.name == 'Player' else self.name
                self.state = 'NAME'
            elif k == K_n:
                S['diff'] = (S['diff'] + 1) % 3
            elif k == K_b:
                self.book = [x for x in self.scen if x['scam']]
                self.book_i = 0
                self.state = 'BOOK'
            elif k == K_t:
                self.start_test('pre')
            elif k == K_d:
                self.dash = load_progress()
                self.state = 'DASH'
            elif enter:
                self.state = 'TUTORIAL'
        elif st == 'TUTORIAL':
            if k == K_ESCAPE:
                self.state = 'MENU'
            elif enter:
                self.start_run()
        elif st == 'PLAY':
            self.key_play(k, enter)
        elif st == 'PAUSE':
            if k in (K_ESCAPE, K_RETURN):
                self.state = 'PLAY'
            elif k == K_m:
                self.stop('ring'); self.stop('heart'); self.voice.stop(); self.stress = 0; self.phone_t = 0
                self.tod = 0
                self.state = 'MENU'
            elif k == K_q:
                return 'quit'
        elif st == 'LEVELREP':
            if enter:
                if self.level + 1 >= LEVELS or self.bankrupt:
                    self.start_test('post')
                else:
                    self.level += 1
                    self.begin_level()
                    self.state = 'PLAY'
        elif st == 'TEST':
            t = self.test
            if t['done']:
                if enter:
                    if t['mode'] == 'pre':
                        self.state = 'MENU'
                    else:
                        self.sus_i = 0; self.sus_ans = []; self.state = 'SUS'
            elif k in (K_s, K_1):
                self.test_answer(True)
            elif k in (K_g, K_2):
                self.test_answer(False)
            elif k == K_ESCAPE:
                self.state = 'MENU'
        elif st == 'SUS':
            if k in (K_1, K_2, K_3, K_4, K_5):
                self.sus_ans.append(k - K_0)
                self.play('click', vol=0.5)
                if len(self.sus_ans) >= 10:
                    tot = sum((a - 1) if i % 2 == 0 else (5 - a) for i, a in enumerate(self.sus_ans))
                    self.sus = tot * 2.5
                    self.save_session()
                    self.cert_path = self.make_certificate()
                    self.state = 'SUMMARY'
        elif st == 'SUMMARY':
            if enter or k == K_ESCAPE:
                self.tod = 0
                self.state = 'MENU'
        elif st == 'BOOK':
            if k == K_ESCAPE:
                self.state = 'MENU'
            elif k == K_RIGHT:
                self.book_i = (self.book_i + 1) % len(self.book)
            elif k == K_LEFT:
                self.book_i = (self.book_i - 1) % len(self.book)
        elif st == 'DASH':
            if k == K_ESCAPE:
                self.state = 'MENU'
            elif k == K_e:
                self.export_csv()

    def key_play(self, k, enter):
        sub = self.sub
        if k == K_ESCAPE:
            self.state = 'PAUSE'
            return
        if k == K_TAB:
            self.third = not self.third
            return
        if sub == 'explore' and k == K_SPACE:
            self.wait = 0
        elif sub == 'decide':
            if K_1 <= k <= K_5:
                self.decide(ACTIONS[k - K_1])
            elif k == K_SPACE:
                self.nar.stop()
            elif k == K_h and not self.hint:
                f0 = self.cur['flags_d'][0]
                self.hint = tr('hint_lbl') + ': ' + L2(FLAGS[f0])
                self.play('click', vol=0.5)
        elif sub == 'result':
            if enter:
                self.sub = 'lower'
            elif k == K_r and self.retry_ok and not self.practice:
                self.practice = True
                self.retry_ok = False
                self.begin_incoming(self.cur_base, keep=True)

    # ------------------------------------------------------------ run / level flow
    def start_run(self):
        self.new_run_vars()
        self.tod = 0
        self.set_place(self.place)
        self.begin_level()
        self.state = 'PLAY'

    def begin_level(self):
        self.tod = min(self.level, 2)
        self.rnd = 0
        self.level_correct = self.level_loss = self.level_pts = 0
        self.new_badges = []
        self.set_place(self.place)
        self.sub = 'explore'
        self.wait = 5.0 if self.first_round else random.uniform(3.0, 5.0)
        self.phone_t = 0.0
        self.stress = 0.0
        self.cur = None

    def pick(self):
        pool = [s for s in self.scen if (not s.get('places') or self.place in s['places'])]
        gen = [s for s in pool if not s['scam']]
        sca = [s for s in pool if s['scam']]
        cand = gen if (gen and random.random() < 0.27) else sca
        cand = [s for s in cand if s['id'] not in self.recent[-3:]] or cand
        w = []
        for s in cand:
            wt = float(s.get('who', {}).get(self.char, 1.0))
            if s['scam']:
                fr = 0.0
                for c in s['cats']:
                    se, fa = self.stat.get(c, (0, 0))
                    if se:
                        fr = max(fr, fa / se)
                wt *= 1 + 3 * fr        # adaptive difficulty: target weak spots
            w.append(wt)
        return random.choices(cand, w)[0]

    def begin_incoming(self, base, keep=False):
        if not keep:
            self.cur_base = base
            c = dict(base)
            flags = list(base['flags'])
            c['spoofed'] = False
            if base['scam'] and self.level >= (1 if S['diff'] == 2 else 2) and 'unofficial' in flags and random.random() < 0.8:
                i = random.randrange(4)
                c['spoofed'] = True
                c['sender'] = ['Official Support', 'Govt Helpline', 'Bank Security Team', 'Customer Care'][i]
                c['sender_ur'] = ['آفیشل سپورٹ', 'سرکاری ہیلپ لائن', 'بینک سیکیورٹی ٹیم', 'کسٹمر کیئر'][i]
                c['num'] = 'UAN 111-000-000'
                flags = ['spoof' if f == 'unofficial' else f for f in flags]
            c['flags_d'] = flags
            self.cur = c
            self.recent.append(base['id'])
        c = self.cur
        tt = 20 - 3 * self.level - (2 if c['ch'] == 'call' else 0) + (6 if (self.first_round and not self.practice) else 0) + (4, 0, -3)[S['diff']]
        self.ttot = max(8.0, tt)
        self.tleft = self.ttot
        self.sub = 'ring'
        self.ring_t = 1.5
        self.result = None
        self.spoken = False
        self.hint = None
        self.last_tick = 99
        if c['ch'] == 'call':
            self.play('ring', loops=-1, vol=0.7)
        else:
            self.play({'sms': 'sms', 'wa': 'wa', 'app': 'app'}[c['ch']], vol=0.85)
            self.play('vib', vol=0.6)
            self.ring_t = 1.2

    def decide(self, kind):
        c = self.cur
        self.stop('ring'); self.stop('heart')
        self.voice.stop()
        used = self.ttot - self.tleft
        left_frac = clamp(self.tleft / self.ttot, 0, 1)
        verdict, pts, money = evaluate(c, kind, self.sav0)
        if verdict in ('safe', 'genuine', 'ok') and left_frac > 0.5 and kind != 'timeout':
            pts += 20
        if self.hint:
            pts -= 10
        money = -min(-money, self.savings) if money < 0 else 0
        fell = verdict in ('scammed', 'engaged', 'overblock')
        amt_prot = int(round(c['loss'] * self.sav0 / 100.0) * 100) if (c['scam'] and verdict in ('safe', 'ok', 'timeout')) else 0
        self.result = dict(kind=kind, verdict=verdict, pts=pts, money=money, fell=fell, prot=amt_prot, used=used,
                           practice=self.practice)
        eye, fwd = self.cam()
        if verdict == 'scammed':
            self.glitch = 1.0
            self.play('bad'); self.play('coin', vol=0.8); self.play('glitch', vol=0.8)
            self.spawn_coins(36, eye, fwd)
            self.spawn_sparks(30, (1, 0.2, 0.2), eye, fwd)
        elif verdict in ('engaged', 'overblock'):
            self.play('bad', vol=0.6)
            self.spawn_sparks(18, (1, 0.5, 0.1), eye, fwd)
            if money:
                self.spawn_coins(10, eye, fwd)
        else:
            self.play('good')
            self.spawn_sparks(40, (0.3, 1, 0.5) if not S['cb'] else (0.3, 0.6, 1.0), eye, fwd)
        for n in self.npcs:
            if not fell:
                n.react = 1.8
        if not self.practice:
            self.savings += money
            self.score += pts
            self.level_pts += pts
            if money < 0:
                self.lost += -money
                self.level_loss += -money
            self.protected += amt_prot
            self.rnd += 1
            if not fell:
                self.level_correct += 1
            self.log.append(dict(id=c['id'], scam=c['scam'], action=kind, verdict=verdict, t=round(used, 2), fell=fell, cats=c['cats']))
            cats = c['cats'] if c['scam'] else ['overblock']
            for ct in cats:
                se, fa = self.stat.get(ct, (0, 0))
                bad = fell
                self.stat[ct] = (se + 1, fa + (1 if bad else 0))
            self.check_badges(c, fell, left_frac)
            self.retry_ok = True
            self.first_round = False
        self.sub = 'result'

    def check_badges(self, c, fell, left_frac):
        cn = self.cnt
        if not fell:
            cn['streak'] += 1
            if left_frac > 0.5:
                cn['cool'] += 1
            if c['scam']:
                if 'otp' in c['cats']:
                    cn['otp'] += 1
                if 'link' in c['cats']:
                    cn['link'] += 1
            else:
                cn['gen'] += 1
        else:
            cn['streak'] = 0
        for key, ok in (('otp_guardian', cn['otp'] >= 2), ('link_detective', cn['link'] >= 2), ('cool_head', cn['cool'] >= 3),
                        ('genuine_spotter', cn['gen'] >= 2), ('streak5', cn['streak'] >= 5)):
            self.award(key, ok)

    def award(self, key, ok):
        if ok and key not in self.badges:
            self.badges.append(key)
            self.new_badges.append(key)
            self.say_toast(tr('new_badge') + ': ' + L2(BADGES[key]), 3.2, COL('warn'))
            self.play('badge', vol=0.8)

    def end_level(self):
        self.bankrupt = self.savings <= 0
        self.award('no_loss', self.level_loss == 0)
        self.play('level', vol=0.8)
        self.state = 'LEVELREP'
        self.tod = min(self.level, 2)

    def weak_spots(self, n=2):
        items = []
        for ct, (se, fa) in self.stat.items():
            if fa > 0:
                items.append((fa / se, fa, ct))
        items.sort(reverse=True)
        return [ct for _, _, ct in items[:n]]

    # ------------------------------------------------------------ tests (pre / post / SUS)
    def start_test(self, mode):
        items = TEST_ITEMS[mode][:]
        random.shuffle(items)
        self.test = dict(mode=mode, items=items, i=0, right=0, done=False)
        self.state = 'TEST'

    def test_answer(self, scam):
        t = self.test
        if t['items'][t['i']]['scam'] == scam:
            t['right'] += 1
        t['i'] += 1
        self.play('click', vol=0.5)
        if t['i'] >= len(t['items']):
            t['done'] = True
            res = (t['right'], len(t['items']))
            if t['mode'] == 'pre':
                self.pre = res
            else:
                self.post = res

    def save_session(self):
        d = load_progress()
        tm = [r['t'] for r in self.log] or [0]
        d['sessions'].append(dict(
            time=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), char=self.char, place=self.place, lang=S['lang'],
            player=self.name, rank=self.rank_index(), pre=self.pre, post=self.post, sus=self.sus, score=self.score, savings_end=self.savings, sav0=self.sav0,
            protected=self.protected, lost=self.lost, rounds=len(self.log), avg_time=round(sum(tm) / len(tm), 2),
            weak={k: list(v) for k, v in self.stat.items()}, badges=self.badges, log=self.log))
        write_progress(d)

    def export_csv(self):
        try:
            d = load_progress()
            with open(CSV_FILE, 'w', newline='', encoding='utf-8') as f:
                w = csv.writer(f)
                w.writerow(['time', 'character', 'place', 'pre', 'post', 'sus', 'score', 'savings_end', 'avg_decision_time_s', 'weak_spots'])
                for s in d['sessions']:
                    weak = ';'.join(k for k, v in s.get('weak', {}).items() if v[1] > 0)
                    w.writerow([s['time'], s['char'], s['place'], s.get('pre'), s.get('post'), s.get('sus'), s['score'],
                                s['savings_end'], s.get('avg_time'), weak])
            self.say_toast(tr('exported'), 3)
        except Exception as ex:
            self.say_toast(str(ex), 4, COL('bad'))

    # ------------------------------------------------------------ voice reply
    # ------------------------------------------------------------ voice assistant (talk + listen)
    def talk(self):
        return S['voice'] or S['lowlit']

    def mic_gate(self):
        try:
            ring = self.audio.ok and self.audio.chan['ring'].get_busy()
        except Exception:
            ring = False
        return self.nar.busy() or self.voice.busy() or ring

    def I(self, text, key=None, male=False):
        return dict(text=text, lang=S['lang'], key=key, male=male)

    def N(self, key, **kw):
        t = NARR[key][1 if S['lang'] == 'ur' else 0]
        return t.format(**kw) if kw else t

    def set_voice_mode(self, on):
        S['voice'] = on
        self.last_key = None
        self.nar.stop()
        if on:
            if not self.mic.start():
                self.say_toast(tr('mic_missing'), 7, COL('warn'))
        else:
            self.mic.stop()

    def kp(self, k):
        return self.on_key(pygame.event.Event(KEYDOWN, key=k, unicode=''))

    def screen_key(self):
        st = self.state
        if st == 'PLAY':
            sub = self.sub
            if sub in ('ring', 'raise') and self.cur:
                return ('PLAY', 'ring', self.cur['id'], self.rnd)
            if sub in ('decide', 'result') and self.cur:
                return ('PLAY', sub, self.cur['id'], self.practice, self.rnd, (self.result or {}).get('verdict', '') if sub == 'result' else '')
            if sub == 'explore':
                return ('PLAY', 'explore', self.level, 0 if self.rnd == 0 else 1)
            return ('PLAY', 'other')
        if st == 'TEST':
            t = self.test
            return ('TEST', t['mode'], t['i'], t['done'])
        if st == 'SUS':
            return ('SUS', len(self.sus_ans))
        if st == 'BOOK':
            return ('BOOK', self.book_i)
        if st == 'LEVELREP':
            return ('LEVELREP', self.level)
        return (st,)

    def narrate(self, k):
        ur = S['lang'] == 'ur'
        lang = S['lang']
        I, N = self.I, self.N
        st = k[0]
        if st == 'MENU':
            return [I(N('n_menu', char=L2(CHAR[self.char]['n']), place=L2(PLACE_NAMES[self.place]), diff=tr('diff%d' % S['diff'])))]
        if st == 'TUTORIAL':
            return [I(' '.join(tr('tut%d' % i) for i in range(1, 7)) + ' ' + N('n_tut_end'))]
        if st == 'PAUSE':
            return [I(N('n_pause'))]
        if st == 'DASH':
            return [I(N('n_dash'))]
        if st == 'LEVELREP':
            last = self.level + 1 >= LEVELS or self.bankrupt
            title = (tr('game_over') if self.bankrupt else tr('all_done')) if last else tr('level_done')
            ws = self.weak_spots(1)
            weak = N('n_weak', w=L2(CATS[ws[0]])) if ws else N('n_noweak')
            return [I(N('n_levelrep', title=title, c=self.level_correct, r=ROUNDS, s=self.score, sav=format(self.savings, ','), weak=weak))]
        if st == 'TEST':
            t = self.test
            if t['done']:
                return [I(N('n_test_done', x=t['right'], y=len(t['items'])))]
            it = t['items'][t['i']]
            return [I(N('n_test', n=t['i'] + 1, m=len(t['items']), ch=it['ch'], s=it['sender'], msg=(it['ur'] if ur else it['en'])))]
        if st == 'SUS':
            i = len(self.sus_ans)
            return [I(N('n_sus', i=i + 1, q=L2(SUS_Q[min(i, 9)])))]
        if st == 'SUMMARY':
            return [I(N('n_summary', rank=L2(RANKS[self.rank_index()]), s=self.score, sav=format(self.savings, ',')))]
        if st == 'BOOK':
            s_ = self.book[self.book_i]
            return [I(N('n_book', i=self.book_i + 1, n=len(self.book), sender=(s_['sender_ur'] if ur else s_['sender']),
                        msg=(s_['ur'] if ur else s_['en']), f=', '.join(L2(FLAGS[f]) for f in s_['flags']),
                        ex=(s_['ex_ur'] if ur else s_['ex_en'])))]
        if st == 'PLAY':
            sub, c = k[1], self.cur
            if sub == 'explore':
                if k[3] == 0:
                    return [I(N('n_level', n=self.level + 1, tod=L2(TOD[self.tod]['name']), sav=format(self.savings, ',')))]
                return []
            if not c:
                return []
            sender = c['sender_ur'] if ur else c['sender']
            msg = c['ur'] if ur else c['en']
            if sub == 'ring':
                if c['ch'] == 'call':
                    return [I(N('n_ring_call', sender=sender))]
                return [I(N('n_ring_msg', ch=CHN[c['ch']][1 if ur else 0], sender=sender))]
            if sub == 'decide':
                clip = dict(text=msg, lang=lang, key='%s_%s' % (c['id'], lang), male=(c['ch'] == 'call'))
                if c['ch'] == 'call':
                    return [clip, I(N('n_opts'))]
                return [I(N('n_msg_intro')), clip, I(N('n_opts'))]
            if sub == 'result' and self.result:
                r = self.result
                money = ''
                if r['money']:
                    money = N('n_lost', x=format(-r['money'], ','))
                elif r['prot']:
                    money = N('n_prot', x=format(r['prot'], ','))
                pts = '' if r['practice'] else N('n_pts', p=r['pts'])
                fl = ', '.join(L2(FLAGS[x]) for x in c['flags_d'])
                ex = c['ex_ur'] if ur else c['ex_en']
                after = N('n_after_retry') if (self.retry_ok and not self.practice) else N('n_after')
                return [I(' '.join(x for x in (tr(VERD[r['verdict']]), pts, money) if x)),
                        I(N('n_signs_good' if not c['scam'] else 'n_signs_bad', f=fl)),
                        dict(text=ex, lang=lang, key='%s_ex_%s' % (c['id'], lang)), I(after)]
        return []

    def update_voice(self):
        if self.talk():
            k = self.screen_key()
            if k != self.last_key:
                prev, self.last_key = self.last_key, k
                follow = (k[0] == 'PLAY' and k[1] == 'decide' and prev and prev[0] == 'PLAY' and prev[1] == 'ring')
                if not follow:
                    self.nar.stop()
                items = self.narrate(k)
                if items:
                    self.nar.say(*items)
        else:
            self.last_key = None
        while self.heard_q:
            self.on_voice_text(self.heard_q.popleft())

    def match_text(self, txt):
        """text -> action tuple (or None).  Safe to call from the mic thread."""
        if self.free_mode:
            return ('free', txt)
        t = _vnorm(txt)
        st = self.state

        def H(k):
            return has(t, VW[k][0] + VW[k][1])
        if st == 'PLAY':
            sub = self.sub
            if sub == 'decide':
                if H('hint'):
                    return ('hint',)
                k = kind_of(t)
                if k:
                    return ('kind', k)
                n = number_of(t)
                return ('kind', ACTIONS[n - 1]) if n and 1 <= n <= 5 else None
            if sub == 'result':
                if H('repeat'):
                    return ('repeat',)
                if H('retry'):
                    return ('retry',)
                return ('cont',) if H('cont') else None
            if sub == 'explore':
                return ('cont',) if H('cont') else None
            return None
        if st == 'MENU':
            for k, (e, u) in CNAMES.items():
                if has(t, e + u):
                    return ('setchar', k)
            for k, (e, u) in PNAMES.items():
                if has(t, e + u):
                    return ('setplace', k)
            if has(t, ['urdu', 'اردو']):
                return ('setlang', 'ur')
            if has(t, ['english', 'انگلش', 'انگریزی']):
                return ('setlang', 'en')
            for i, (e, u) in enumerate(DNAMES):
                if has(t, e + u):
                    return ('setdiff', i)
            for a in ('pretest', 'book', 'dash', 'name', 'diff', 'lang', 'char', 'place'):
                if H(a):
                    return (a,)
            if H('quit'):
                return ('quit',)
            if H('start') or H('cont'):
                return ('start',)
            return None
        if st in ('TUTORIAL', 'LEVELREP', 'SUMMARY'):
            return ('cont',) if (H('cont') or H('start')) else None
        if st == 'TEST':
            if self.test['done']:
                return ('cont',) if H('cont') else None
            if H('genuine') or (H('scam') and has(t, NEG)):
                return ('genuine',)
            return ('scam',) if H('scam') else None
        if st == 'SUS':
            n = number_of(t)
            return ('num', n) if n and 1 <= n <= 5 else None
        if st == 'BOOK':
            if H('menu'):
                return ('menu',)
            if H('back'):
                return ('back',)
            return ('cont',) if H('cont') else None
        if st == 'PAUSE':
            if H('menu'):
                return ('menu',)
            if H('quit'):
                return ('quit',)
            return ('cont',) if H('cont') else None
        if st == 'DASH':
            return ('back',) if (H('back') or H('menu')) else None
        return None

    def on_voice_text(self, txt):
        self.mic.heard = txt
        act = self.match_text(txt)
        if act is None:
            self.say_toast(tr('not_understood') + ': ' + txt, 2.5, COL('warn'))
            if self.talk():
                self.nar.stop()
                self.nar.say(self.I(self.N('n_sorry')))
            return
        self.say_toast(tr('heard') + ': ' + txt, 1.6)
        self.exec_act(act)

    def confirm(self, what):
        if what == 'char':
            txt = self.N('n_char', v=L2(CHAR[self.char]['n']))
        elif what == 'place':
            txt = self.N('n_place', v=L2(PLACE_NAMES[self.place]))
        else:
            txt = self.N('n_diff', v=tr('diff%d' % S['diff']))
        self.nar.stop()
        self.nar.say(self.I(txt))

    def exec_act(self, act):
        a, st = act[0], self.state
        if a == 'free':
            self.name = act[1].strip().title()[:16] or 'Player'
            self.free_mode = False
            self.nar.stop()
            self.nar.say(self.I(self.N('n_name_ok', name=self.name)))
            return
        if a == 'kind':
            if st == 'PLAY' and self.sub == 'decide':
                self.nar.stop()
                self.decide(act[1])
            return
        if a == 'hint':
            self.kp(K_h)
        elif a == 'repeat':
            self.nar.stop()
            self.last_key = None
        elif a == 'retry':
            self.kp(K_r)
        elif a == 'num':
            self.kp(K_0 + act[1])
        elif a == 'scam':
            self.kp(K_s)
        elif a == 'genuine':
            self.kp(K_g)
        elif a == 'cont':
            self.kp(K_SPACE if (st == 'PLAY' and self.sub == 'explore') else (K_RIGHT if st == 'BOOK' else K_RETURN))
        elif a == 'back':
            self.kp(K_LEFT if st == 'BOOK' else K_ESCAPE)
        elif a == 'menu':
            self.kp(K_m if st == 'PAUSE' else K_ESCAPE)
        elif a == 'quit':
            if st == 'PAUSE':
                self.kp(K_q)
            elif st == 'MENU':
                self.want_quit = True
        elif st == 'MENU':
            if a == 'start':
                self.kp(K_RETURN)
            elif a in ('char', 'place', 'diff'):
                self.kp({'char': K_c, 'place': K_p, 'diff': K_n}[a])
                self.confirm(a)
            elif a in ('lang', 'pretest', 'book', 'dash'):
                self.kp({'lang': K_l, 'pretest': K_t, 'book': K_b, 'dash': K_d}[a])
            elif a == 'name':
                self.free_mode = True
                self.nar.stop()
                self.nar.say(self.I(self.N('n_name')))
            elif a == 'setchar':
                self.char = act[1]
                self.confirm('char')
            elif a == 'setplace':
                self.set_place(act[1])
                self.confirm('place')
            elif a == 'setdiff':
                S['diff'] = act[1]
                self.confirm('diff')
            elif a == 'setlang':
                if act[1] == 'ur' and not URDU_OK:
                    self.say_toast(tr('urdu_missing'), 4, COL('warn'))
                elif S['lang'] != act[1]:
                    S['lang'] = act[1]
                    _text_cache.clear()
                    self.voice.build_async(self.scen)
                    self.last_key = None

    def voice_hint(self):
        st, key = self.state, ''
        if st == 'PLAY':
            key = {'explore': 'h_explore', 'decide': 'h_decide', 'result': 'h_result'}.get(self.sub, '')
        elif st == 'MENU':
            key = 'h_menu'
        elif st in ('TUTORIAL', 'LEVELREP', 'SUMMARY'):
            key = 'h_cont'
        elif st == 'TEST':
            key = 'h_cont' if self.test['done'] else 'h_test'
        elif st == 'SUS':
            key = 'h_sus'
        elif st == 'BOOK':
            key = 'h_book'
        elif st == 'PAUSE':
            key = 'h_pause'
        elif st == 'DASH':
            key = 'h_back'
        return tr(key) if key else ''

    def hud_mic(self, h):
        m = self.mic
        stt = m.status
        col = {'listening': COL('good'), 'paused': COL('warn'), 'thinking': COL('acc'), 'starting': COL('acc')}.get(stt, COL('bad'))
        if self.free_mode and stt == 'listening':
            label = tr('say_name')
        else:
            label = {'listening': tr('mic_on'), 'paused': tr('mic_busy'), 'thinking': tr('mic_think'), 'starting': tr('mic_think'),
                     'no internet': tr('mic_net'), 'missing': tr('mic_missing'), 'off': tr('mic_off')}.get(stt, stt)
        panel(h, (14, H - 66, 400, 56), (10, 14, 26, 225), col)
        r = int(7 + min(10, m.level / 400.0)) if stt == 'listening' else 7
        pygame.draw.circle(h, col, (38, H - 49), r)
        draw_text(h, label, 17, col, 62, H - 62, maxw=340, align='l', scale=False)
        hd = m.heard
        if hd and has_ar(hd) and S['lang'] != 'ur':
            hd = '...'
        if hd:
            draw_text(h, tr('heard') + ': ' + hd[:44], 15, COL('ink'), 62, H - 38, maxw=340, align='l', scale=False)

    # ------------------------------------------------------------ particles
    def spawn_coins(self, n, eye, fwd):
        right = np.array([math.cos(self.yaw), 0, math.sin(self.yaw)])
        for _ in range(n):
            pos = eye + fwd * 0.9 + np.array([0, -0.35, 0])
            vel = fwd * random.uniform(0.5, 2.8) + right * random.uniform(-2.2, 2.2) + np.array([0, random.uniform(2.0, 4.8), 0])
            self.particles.append(dict(k='coin', p=pos.copy(), v=vel, life=1.9, mx=1.9, spin=random.random() * 360,
                                       ws=random.uniform(300, 800), col=(1, 0.8, 0.1)))

    def spawn_sparks(self, n, col, eye, fwd):
        for _ in range(n):
            pos = eye + fwd * 1.1 + np.array([random.uniform(-0.3, 0.3), random.uniform(-0.4, 0.4), 0])
            v = np.array([random.uniform(-1.5, 1.5), random.uniform(0.2, 2.5), random.uniform(-1.5, 1.5)])
            self.particles.append(dict(k='spark', p=pos, v=v, life=1.1, mx=1.1, spin=0, ws=0, col=col))

    # ------------------------------------------------------------ update
    def update(self, dt):
        self.update_audio(dt)
        want = self.state == 'PLAY'
        if want != self.grabbed:
            pygame.event.set_grab(want)
            pygame.mouse.set_visible(not want)
            self.grabbed = want
            pygame.mouse.get_rel()
        if self.toast:
            self.toast[1] -= dt
            if self.toast[1] <= 0:
                self.toast = None
        self.glitch = max(0.0, self.glitch - dt)
        for n in self.npcs:
            n.update(dt)
        for v in self.vehicles:
            v['z'] += v['dir'] * v['sp'] * dt
            if v['z'] > v['z1']:
                v['dir'] = -1
            elif v['z'] < v['z0']:
                v['dir'] = 1
        for p in self.particles:
            p['p'] += p['v'] * dt
            p['v'][1] -= (9.0 if p['k'] == 'coin' else 1.0) * dt
            p['spin'] += p['ws'] * dt
            p['life'] -= dt
        self.particles = [p for p in self.particles if p['life'] > 0]
        tgt = 1.0 if (self.third and self.state in ('PLAY', 'PAUSE')) else 0.0
        self.tp += (tgt - self.tp) * min(1.0, dt * 5)
        self.update_voice()
        if self.state == 'PLAY':
            self.update_play(dt)
        else:
            self.stress += (0 - self.stress) * min(1, dt * 4)
            self.phone_t = max(0.0, self.phone_t - dt * 2) if self.state != 'PAUSE' else self.phone_t

    def update_play(self, dt):
        sub = self.sub
        mx, my = pygame.mouse.get_rel()
        self.moving = False
        if sub == 'explore':
            keys = pygame.key.get_pressed()
            self.yaw += mx * 0.0025 + (keys[K_RIGHT] - keys[K_LEFT] + keys[K_e] - keys[K_q]) * 1.8 * dt
            self.pitch = clamp(self.pitch - my * 0.0025 + (keys[K_UP] - keys[K_DOWN]) * 1.2 * dt, -1.1, 1.1)
            f = keys[K_w] - keys[K_s]
            r = keys[K_d] - keys[K_a]
            if f or r:
                sp = 3.2 * dt * (1.0 if not (keys[K_LSHIFT]) else 1.7)
                dx = (math.sin(self.yaw) * f + math.cos(self.yaw) * r) * sp
                dz = (-math.cos(self.yaw) * f + math.sin(self.yaw) * r) * sp
                self.try_move(self.px + dx, self.pz)
                self.try_move(self.px, self.pz + dz)
                self.moving = True
                self.heading = math.degrees(math.atan2(dx, dz))
                self.walk_ph += dt * (11.0 if keys[K_LSHIFT] else 7.5)
                self.step_t -= dt
                if self.step_t <= 0:
                    self.play({'bazaar': 'step_hard', 'home': 'step_wood', 'campus': 'step_grass'}[self.place], vol=0.45)
                    self.step_t = 0.27 if keys[K_LSHIFT] else 0.44
            self.stress += (0 - self.stress) * min(1, dt * 3)
            self.phone_t = max(0.0, self.phone_t - dt * 1.5)
            self.wait -= dt
            if self.wait <= 0:
                self.begin_incoming(self.pick())
        elif sub == 'ring':
            self.phone_t += (0.32 - self.phone_t) * min(1, dt * 4)
            self.ring_t -= dt
            if self.ring_t <= 0:
                self.stop('ring')
                self.play('whoosh', vol=0.6)
                self.sub = 'raise'
        elif sub == 'raise':
            self.phone_t = min(1.0, self.phone_t + dt / 0.6)
            if self.phone_t >= 1.0:
                self.sub = 'decide'
                self.beat_t = 0.3
                if not self.talk():
                    self.start_voice_call()
        elif sub == 'decide':
            reading = self.talk() and self.nar.busy()
            self.reading = reading
            self.tleft -= 0.0 if reading else dt
            if 0 < self.tleft <= 5 and not reading and int(math.ceil(self.tleft)) != self.last_tick:
                self.last_tick = int(math.ceil(self.tleft))
                self.play('tick', vol=0.5)
            fr = clamp(1 - self.tleft / self.ttot, 0, 1)
            self.stress = fr ** 1.2
            self.beat_t -= 0.0 if reading else dt
            if self.beat_t <= 0:
                self.play('heart', vol=0.35 + 0.65 * self.stress)
                self.beat = 1.0
                self.beat_t = lerp(1.0, 0.4, self.stress)
            if self.tleft <= 0:
                self.decide('timeout')
        elif sub == 'result':
            self.stress += (0 - self.stress) * min(1, dt * 2.5)
        elif sub == 'lower':
            self.stress += (0 - self.stress) * min(1, dt * 4)
            self.phone_t -= dt / 0.5
            if self.phone_t <= 0:
                self.phone_t = 0.0
                self.practice = False
                self.retry_ok = False
                if self.rnd >= ROUNDS or self.savings <= 0:
                    self.end_level()
                else:
                    self.sub = 'explore'
                    self.wait = random.uniform(3.0, 5.5)
        yawdeg = math.degrees(math.atan2(math.sin(self.yaw), -math.cos(self.yaw)))
        tgt_ry = None
        if sub == 'explore' and self.moving:
            tgt_ry = self.heading
        elif sub in ('ring', 'raise', 'decide'):
            tgt_ry = yawdeg
        elif sub == 'result':
            tgt_ry = yawdeg + 180.0
        if tgt_ry is not None:
            self.av_ry += ((tgt_ry - self.av_ry + 180.0) % 360.0 - 180.0) * min(1.0, dt * 8.0)
        self.beat = max(0.0, self.beat - dt * 3.5)

    def start_voice_call(self):
        c = self.cur
        if c['ch'] != 'call' and not S['lowlit']:
            return
        lang = S['lang']
        self.voice.play('%s_%s' % (c['id'], lang), c['ur'] if lang == 'ur' else c['en'], lang)

    def try_move(self, nx, nz):
        x0, x1, z0, z1 = self.P['bounds']
        nx, nz = clamp(nx, x0, x1), clamp(nz, z0, z1)
        for cx0, cx1, cz0, cz1 in self.P['colliders']:
            if cx0 - 0.3 < nx < cx1 + 0.3 and cz0 - 0.3 < nz < cz1 + 0.3:
                return
        self.px, self.pz = nx, nz

    # ------------------------------------------------------------ camera
    def cam(self):
        if self.state in ('PLAY', 'PAUSE'):
            yaw, pitch = self.yaw, self.pitch
            eye = np.array([self.px, 1.65 + (math.sin(self.t * 9) * 0.03 if self.moving else 0.0), self.pz])
            sh = self.stress ** 2 * 0.03
            if sh > 0:
                eye = eye + np.random.uniform(-sh, sh, 3)
            pitch = pitch - 0.16 * self.tp
            fwd = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
            if self.tp > 0.01:
                back = np.array([-math.sin(yaw), 0, math.cos(yaw)])
                right = np.array([math.cos(yaw), 0, math.sin(yaw)])
                dist = 2.7 if self.P['indoor'] else 4.0
                eye = eye + back * dist * self.tp + right * 0.55 * self.tp + np.array([0, 1.0 * self.tp, 0])
                cb = self.P['cam_bounds']
                eye[0] = clamp(eye[0], cb[0], cb[1])
                eye[2] = clamp(eye[2], cb[2], cb[3])
        else:
            sx, sz, sy = self.P['start']
            yaw, pitch = sy + math.sin(self.t * 0.2) * 0.9, -0.04
            eye = np.array([sx, 1.65, sz])
            fwd = np.array([math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])
        return eye, fwd

    # ------------------------------------------------------------ rendering
    def begin2d(self):
        glMatrixMode(GL_PROJECTION); glPushMatrix(); glLoadIdentity(); glOrtho(0, W, 0, H, -1, 1)
        glMatrixMode(GL_MODELVIEW); glPushMatrix(); glLoadIdentity()
        glDisable(GL_DEPTH_TEST); glDisable(GL_LIGHTING); glDisable(GL_FOG)

    def end2d(self):
        glMatrixMode(GL_PROJECTION); glPopMatrix()
        glMatrixMode(GL_MODELVIEW); glPopMatrix()
        glEnable(GL_DEPTH_TEST); glEnable(GL_LIGHTING); glEnable(GL_FOG)

    def fsq(self, tex, x0, y0, x1, y1, col=(1, 1, 1, 1), uv=(0, 0, 1, 1)):
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, tex)
        glColor4f(*col)
        glBegin(GL_QUADS)
        glTexCoord2f(uv[0], uv[1]); glVertex2f(x0, y0)
        glTexCoord2f(uv[2], uv[1]); glVertex2f(x1, y0)
        glTexCoord2f(uv[2], uv[3]); glVertex2f(x1, y1)
        glTexCoord2f(uv[0], uv[3]); glVertex2f(x0, y1)
        glEnd()
        glDisable(GL_TEXTURE_2D)

    def copy_scene(self):
        glBindTexture(GL_TEXTURE_2D, self.scene_tex)
        try:
            glCopyTexImage2D(GL_TEXTURE_2D, 0, GL_RGB, 0, 0, W, H, 0)
            return True
        except Exception:
            self.scene_ok = False
            return False

    def setup_lights(self, eye, fwd, dim):
        td = TOD[self.tod]
        P = self.P
        indoor = P['indoor']
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [c * dim for c in td['amb']] + [1])
        sun = [c * dim * (0.55 if indoor else 1.0) for c in td['sun']]
        glEnable(GL_LIGHT0)
        glLightfv(GL_LIGHT0, GL_POSITION, list(td['dir']) + [0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, sun + [1])
        glLightfv(GL_LIGHT0, GL_AMBIENT, [0, 0, 0, 1])
        k = (0.5 + 0.5 * self.tod) if indoor else td['lamps']
        for i in range(2, 6):
            L = GL_LIGHT0 + i
            if i - 2 < len(P['lamps']) and k > 0.01:
                lx, ly, lz = P['lamps'][i - 2]
                glEnable(L)
                glLightfv(L, GL_POSITION, [lx, ly, lz, 1])
                glLightfv(L, GL_DIFFUSE, [1.0 * k * dim, 0.82 * k * dim, 0.55 * k * dim, 1])
                glLightfv(L, GL_AMBIENT, [0, 0, 0, 1])
                glLightf(L, GL_CONSTANT_ATTENUATION, 1.0)
                glLightf(L, GL_LINEAR_ATTENUATION, 0.06)
                glLightf(L, GL_QUADRATIC_ATTENUATION, 0.012)
            else:
                glDisable(L)
        g = smooth(self.phone_t) * 0.9           # phone-screen glow lights the player's surroundings
        if g > 0.02:
            glEnable(GL_LIGHT1)
            p = eye + fwd * 0.7
            glLightfv(GL_LIGHT1, GL_POSITION, [p[0], p[1], p[2], 1])
            glLightfv(GL_LIGHT1, GL_DIFFUSE, [0.35 * g, 0.55 * g, 1.0 * g, 1])
            glLightfv(GL_LIGHT1, GL_AMBIENT, [0, 0, 0, 1])
            glLightf(GL_LIGHT1, GL_CONSTANT_ATTENUATION, 0.6)
            glLightf(GL_LIGHT1, GL_QUADRATIC_ATTENUATION, 1.5)
        else:
            glDisable(GL_LIGHT1)

    def render(self):
        td = TOD[self.tod]
        P = self.P
        dim = 1.0 - 0.55 * self.stress
        eye, fwd = self.cam()
        sky = [c * dim for c in td['sky']]
        glClearColor(sky[0], sky[1], sky[2], 1)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        fov = lerp(64, 50, self.stress ** 1.3)
        if not P['indoor']:
            self.draw_sky_gradient(td, dim, fov)
        glMatrixMode(GL_PROJECTION); glLoadIdentity()
        gluPerspective(fov, W / H, 0.05, 160)
        glMatrixMode(GL_MODELVIEW); glLoadIdentity()
        ctr = eye + fwd
        gluLookAt(eye[0], eye[1], eye[2], ctr[0], ctr[1], ctr[2], 0, 1, 0)
        self.setup_lights(eye, fwd, dim)
        fc = [c * dim for c in td['fog']]
        glFogfv(GL_FOG_COLOR, fc + [1])
        glFogf(GL_FOG_DENSITY, td['fogd'] * (0.25 if P['indoor'] else 1.0))
        # sky dome objects
        if not P['indoor']:
            glDisable(GL_LIGHTING); glDisable(GL_FOG)
            d = np.array(td['dir']); d = d / np.linalg.norm(d)
            glPushMatrix(); glTranslatef(*(eye + d * 100)); glColor3f(*[c * dim for c in td['sunc']])
            gluSphere(Q, 5, 16, 12); glPopMatrix()
            self.draw_clouds(eye, td, dim)
            self.draw_glow(eye + d * 100, 30, td['sunc'], 0.45 * dim)
            if td['stars']:
                glPushMatrix(); glTranslatef(eye[0], eye[1], eye[2]); glPointSize(2.0); glColor3f(0.9, 0.92, 1.0)
                glBegin(GL_POINTS)
                for sx, sy, sz in self.stars:
                    glVertex3f(sx, sy, sz)
                glEnd(); glPopMatrix()
            glEnable(GL_LIGHTING); glEnable(GL_FOG)
        glCallList(P['list'])
        # dynamic scene parts (window panes / TV change with time of day)
        glDisable(GL_LIGHTING)
        for (wx, wy, wz, ww, wh, wry) in P.get('windows', []):
            glColor3f(*[min(1, c * 1.15 * dim) for c in td['sky']])
            glBegin(GL_QUADS)
            glVertex3f(wx - ww / 2, wy - wh / 2, wz); glVertex3f(wx + ww / 2, wy - wh / 2, wz)
            glVertex3f(wx + ww / 2, wy + wh / 2, wz); glVertex3f(wx - ww / 2, wy + wh / 2, wz)
            glEnd()
        if 'tv' in P:
            tx, ty, tz, tw, th = P['tv']
            f = 0.55 + 0.25 * math.sin(self.t * 3.1) + 0.1 * math.sin(self.t * 11)
            glColor3f(0.25 * f, 0.45 * f, 0.8 * f * dim + 0.1)
            glBegin(GL_QUADS)
            glVertex3f(tx - tw / 2, ty - th / 2, tz); glVertex3f(tx + tw / 2, ty - th / 2, tz)
            glVertex3f(tx + tw / 2, ty + th / 2, tz); glVertex3f(tx - tw / 2, ty + th / 2, tz)
            glEnd()
        glEnable(GL_LIGHTING)
        fw2 = (fwd[0], fwd[2])
        for n in self.npcs:
            n.draw(eye, fw2)
        self.draw_dynamic()
        if self.tp > 0.05 and math.hypot(eye[0] - self.px, eye[2] - self.pz) > 0.9:
            self.draw_player()
        elif self.state in ('MENU', 'TUTORIAL') and self.tp < 0.05:
            self.draw_menu_avatar(eye, fwd)
        self.draw_particles()
        self.draw_halos(td, dim)
        # --- post: stress blur (ghosting) --------------------------------
        if self.stress > 0.08 and self.scene_ok:
            if self.copy_scene():
                self.begin2d()
                a, o = 0.2 * self.stress, self.stress * 7
                for dx, dy in ((o, 0), (-o, 0), (0, o), (0, -o)):
                    self.fsq(self.scene_tex, dx, dy, W + dx, H + dy, (1, 1, 1, a))
                self.end2d()
        if self.phone_t > 0.01:
            self.render_phone_screen()
            self.draw_phone()
        # --- post: glitch when scammed ------------------------------------
        if self.glitch > 0 and self.scene_ok and self.copy_scene():
            self.begin2d()
            g = self.glitch
            for _ in range(int(10 * g) + 2):
                y0 = random.randint(0, H - 60)
                hh = random.randint(8, 60)
                dx = random.randint(-70, 70) * g
                self.fsq(self.scene_tex, dx, y0, W + dx, y0 + hh, (1, 0.5, 0.5, 1), (0, y0 / H, 1, (y0 + hh) / H))
            o = 14 * g
            self.fsq(self.scene_tex, o, 0, W + o, H, (1, 0, 0, 0.3 * g))
            self.fsq(self.scene_tex, -o, 0, W - o, H, (0, 1, 1, 0.3 * g))
            glDisable(GL_TEXTURE_2D)
            for _ in range(int(6 * g)):
                glColor4f(random.random(), random.random(), random.random(), 0.5)
                y0 = random.randint(0, H)
                glBegin(GL_QUADS); glVertex2f(0, y0); glVertex2f(W, y0); glVertex2f(W, y0 + 3); glVertex2f(0, y0 + 3); glEnd()
            self.end2d()
        self.draw_vignette()
        self.draw_hud()

    def avatar_pose(self):
        if self.state == 'PLAY':
            if self.sub == 'result' and self.result:
                return 'cheer' if (not self.result['fell'] and self.result['verdict'] != 'timeout') else 'sad'
            if self.sub in ('ring', 'raise', 'decide') or self.phone_t > 0.25:
                return 'phone'
        return None

    def draw_player(self):
        c = CHAR[self.char]
        blob_shadow(self.px, self.pz)
        person(self.px, self.pz, self.av_ry, c['shirt'], c['pants'], c['skin'], self.walk_ph if self.moving else 0.0,
               hair=c.get('hair', (0.08, 0.06, 0.06)), hat=c.get('hat'), female=c.get('female', False), pose=self.avatar_pose(),
               t=self.t, beard=c.get('beard', False), stache=c.get('stache', False))

    def draw_menu_avatar(self, eye, fwd):
        f = np.array([fwd[0], 0.0, fwd[2]])
        f = f / (np.linalg.norm(f) or 1.0)
        left = np.array([-f[2] * -1.0, 0.0, -f[0]]) * -1.0
        left = np.array([-math.cos(math.atan2(f[0], -f[2])), 0.0, -math.sin(math.atan2(f[0], -f[2]))])
        pos = eye + f * 3.4 + left * 2.7
        ry = math.degrees(math.atan2(eye[0] - pos[0], eye[2] - pos[2]))
        c = CHAR[self.char]
        blob_shadow(pos[0], pos[2])
        person(pos[0], pos[2], ry, c['shirt'], c['pants'], c['skin'], 0.0, hair=c.get('hair', (0.08, 0.06, 0.06)), hat=c.get('hat'),
               female=c.get('female', False), pose='wave', t=self.t, beard=c.get('beard', False), stache=c.get('stache', False))

    def draw_dynamic(self):
        p = self.place
        if p == 'bazaar':
            for v in self.vehicles:
                draw_rickshaw(v['x'], v['z'], 0.0 if v['dir'] > 0 else 180.0, v['col'], self.t)
            self.draw_bunting()
        elif p == 'home':
            draw_fan(self.t)
        else:
            self.draw_fountain()
            self.draw_flag()
            if self.tod < 2:
                self.draw_birds()

    def draw_bunting(self):
        glDisable(GL_LIGHTING)
        cols = [(0.9, 0.2, 0.2), (0.2, 0.7, 0.3), (0.95, 0.8, 0.2), (0.2, 0.5, 0.9), (0.9, 0.4, 0.7)]
        sag = lambda x: 4.5 - 0.55 * (1 - (x / 4.7) ** 2)
        for zz in (-19.0, -12.0, 1.0, 7.5):
            glColor3f(0.8, 0.8, 0.8)
            glBegin(GL_LINE_STRIP)
            for i in range(25):
                x = -4.7 + 9.4 * i / 24
                glVertex3f(x, sag(x), zz)
            glEnd()
            for i in range(24):
                x0, x1 = -4.7 + 9.4 * i / 24, -4.7 + 9.4 * (i + 1) / 24
                y0, y1 = sag(x0), sag(x1)
                sw = math.sin(self.t * 2.2 + i * 0.7 + zz) * 0.06
                glColor3f(*cols[i % 5])
                glBegin(GL_TRIANGLES)
                glVertex3f(x0, y0, zz); glVertex3f(x1, y1, zz); glVertex3f((x0 + x1) / 2, min(y0, y1) - 0.42, zz + sw)
                glEnd()
        glEnable(GL_LIGHTING)

    def draw_fountain(self):
        glDisable(GL_LIGHTING)
        glColor4f(0.7, 0.85, 1.0, 0.85)
        for i in range(40):
            ph = (self.t * 0.8 + i / 40.0) % 1.0
            a_ = i * 2.399
            r = 1.2 * ph * (0.4 + 0.6 * ((i * 7) % 5) / 4)
            sphere(9 + math.cos(a_) * r, 0.9 + 8.8 * ph * (1 - ph), 10 + math.sin(a_) * r, 0.045, None, 5, 4)
        for i in range(8):
            ph = (self.t * 1.3 + i / 8.0) % 1.0
            sphere(9, 0.9 + 2.4 * (1 - (2 * ph - 1) ** 2), 10, 0.06, None, 5, 4)
        glEnable(GL_LIGHTING)

    def draw_flag(self):
        glDisable(GL_LIGHTING)
        n, w = 10, 1.9
        for i in range(n):
            x0, x1 = i * w / n, (i + 1) * w / n
            z0, z1 = math.sin(self.t * 3 - x0 * 3) * 0.12 * (x0 / w), math.sin(self.t * 3 - x1 * 3) * 0.12 * (x1 / w)
            glColor3f(*((1, 1, 1) if i < 2 else (0.05, 0.42, 0.22)))
            glBegin(GL_QUADS)
            glVertex3f(8.05 + x0, 8.55, -8 + z0); glVertex3f(8.05 + x1, 8.55, -8 + z1)
            glVertex3f(8.05 + x1, 7.55, -8 + z1); glVertex3f(8.05 + x0, 7.55, -8 + z0)
            glEnd()
        glEnable(GL_LIGHTING)

    def draw_birds(self):
        glDisable(GL_LIGHTING)
        glColor3f(0.08, 0.08, 0.1)
        for i in range(6):
            a_ = self.t * 0.15 * (1 + i * 0.1) + i * 1.05
            r = 22 + i * 4
            glPushMatrix()
            glTranslatef(math.cos(a_) * r, 18 + i * 1.8 + math.sin(self.t * 0.7 + i) * 1.5, -4 + math.sin(a_) * r)
            glRotatef(-math.degrees(a_), 0, 1, 0)
            fl = math.sin(self.t * 9 + i) * 30
            box(0, 0, 0, 0.18, 0.12, 0.5)
            for sd_ in (-1, 1):
                glPushMatrix()
                glRotatef(sd_ * fl, 0, 0, 1)
                box(sd_ * 0.45, 0, 0, 0.8, 0.03, 0.25)
                glPopMatrix()
            glPopMatrix()
        glEnable(GL_LIGHTING)

    def draw_sky_gradient(self, td, dim, fov):
        pitch = self.pitch if self.state in ('PLAY', 'PAUSE') else -0.04
        hy = clamp(H / 2 + math.tan(pitch) / math.tan(math.radians(fov / 2)) * H / 2, -50, H + 50)
        sky = td['sky']
        top = [clamp(sky[0] * 0.72, 0, 1) * dim, clamp(sky[1] * 0.82, 0, 1) * dim, clamp(sky[2] * 1.08, 0, 1) * dim]
        hor = [c * dim for c in td['fog']]
        self.begin2d()
        glBegin(GL_QUADS)
        glColor3f(*hor); glVertex2f(0, 0); glVertex2f(W, 0); glVertex2f(W, hy); glVertex2f(0, hy)
        glColor3f(*hor); glVertex2f(0, hy); glVertex2f(W, hy)
        glColor3f(*top); glVertex2f(W, H); glVertex2f(0, H)
        glEnd()
        self.end2d()
        glClear(GL_DEPTH_BUFFER_BIT)

    def draw_clouds(self, eye, td, dim):
        if td['stars']:
            return
        col = (1, 1, 1) if self.tod == 0 else (1.0, 0.72, 0.55)
        glColor3f(*[c * dim for c in col])
        for i in range(7):
            ang = i * 0.9 + self.t * 0.01 * (1 + i % 3)
            rad = 112 + (i % 3) * 8
            cx, cz, cy = eye[0] + math.cos(ang) * rad, eye[2] + math.sin(ang) * rad, 46 + (i % 4) * 8
            for j in range(5):
                glPushMatrix()
                glTranslatef(cx + (j - 2) * 7, cy + (j % 2) * 2, cz + ((j * 3) % 4) * 2)
                glScalef(1, 0.45, 1)
                gluSphere(Q, 6 + (j % 3) * 2, 10, 6)
                glPopMatrix()

    def billboard(self, pos, size, col, alpha):
        m = glGetFloatv(GL_MODELVIEW_MATRIX)
        r = np.array([m[0][0], m[1][0], m[2][0]]) * size
        u = np.array([m[0][1], m[1][1], m[2][1]]) * size
        p = np.array(pos, dtype=float)
        glColor4f(col[0], col[1], col[2], clamp(alpha, 0, 1))
        glBegin(GL_QUADS)
        for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            glTexCoord2f((a_ + 1) / 2, (b_ + 1) / 2)
            glVertex3f(*(p + r * a_ + u * b_))
        glEnd()

    def draw_glow(self, pos, size, col, alpha):
        glDepthMask(GL_FALSE)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.glow_tex)
        self.billboard(pos, size, col, alpha)
        glDisable(GL_TEXTURE_2D)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_TRUE)

    def draw_halos(self, td, dim):
        P = self.P
        k = (0.5 + 0.5 * self.tod) if P['indoor'] else td['lamps']
        if k < 0.05:
            return
        glDisable(GL_LIGHTING)
        glDisable(GL_FOG)
        for (lx, ly, lz) in P['lamps']:
            self.draw_glow((lx, ly + 0.1, lz), 0.7 if P['indoor'] else 1.6, (1.0, 0.8, 0.5), min(1.0, k) * 0.6 * dim)
        glEnable(GL_LIGHTING)
        glEnable(GL_FOG)

    def draw_vignette(self):
        s = self.stress
        pulse = 1 + 0.35 * self.beat * s
        k = clamp(1.3 - 0.85 * s ** 1.1, 0.45, 1.3)
        a = clamp((0.35 + 0.65 * s) * pulse, 0, 1)
        self.begin2d()
        hw, hh = W / 2 * k, H / 2 * k
        cx, cy = W / 2, H / 2
        self.fsq(self.vig_tex, cx - hw, cy - hh, cx + hw, cy + hh, (1, 1, 1, a))
        glDisable(GL_TEXTURE_2D)
        glColor4f(0, 0, 0, a)
        glBegin(GL_QUADS)
        for r in ((0, 0, cx - hw, H), (cx + hw, 0, W, H), (cx - hw, 0, cx + hw, cy - hh), (cx - hw, cy + hh, cx + hw, H)):
            if r[2] > r[0] and r[3] > r[1]:
                glVertex2f(r[0], r[1]); glVertex2f(r[2], r[1]); glVertex2f(r[2], r[3]); glVertex2f(r[0], r[3])
        glEnd()
        self.end2d()

    def draw_particles(self):
        glDisable(GL_TEXTURE_2D)
        for p in self.particles:
            if p['k'] == 'coin':
                glPushMatrix()
                glTranslatef(*p['p'])
                glRotatef(p['spin'], 1, 0, 0)
                cyl(0, -0.006, 0, 0.06, 0.012, p['col'], 10)
                glPopMatrix()
        glDisable(GL_LIGHTING)
        glPointSize(6.0)
        glBegin(GL_POINTS)
        for p in self.particles:
            if p['k'] == 'spark':
                glColor4f(p['col'][0], p['col'][1], p['col'][2], clamp(p['life'] / p['mx'], 0, 1))
                glVertex3f(*p['p'])
        glEnd()
        glEnable(GL_LIGHTING)

    def draw_phone(self):
        e = smooth(self.phone_t)
        glClear(GL_DEPTH_BUFFER_BIT)
        glMatrixMode(GL_MODELVIEW)
        glPushMatrix()
        glLoadIdentity()
        for l in (GL_LIGHT1, GL_LIGHT2, GL_LIGHT3, GL_LIGHT4, GL_LIGHT5):
            glDisable(l)
        glEnable(GL_LIGHT0)
        glLightfv(GL_LIGHT0, GL_POSITION, [0.3, 0.6, 1.0, 0.0])
        glLightfv(GL_LIGHT0, GL_DIFFUSE, [0.9, 0.9, 0.9, 1])
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [0.35, 0.35, 0.35, 1])
        glDisable(GL_FOG)
        shx = shr = 0.0
        if self.sub == 'ring':                                   # vibration
            shx, shr = math.sin(self.t * 70) * 0.015, math.sin(self.t * 55) * 5
        glTranslatef(lerp(0.55, -0.50, e) + shx, lerp(-0.95, -0.06, e), -1.0)
        glRotatef(20 * (1 - e), 0, 1, 0)
        glRotatef(shr, 0, 0, 1)
        sc_ = lerp(0.55, 0.88, e)
        glScalef(sc_, sc_, sc_)
        box(0, 0, -0.002, 0.475, 0.935, 0.034, (0.55, 0.56, 0.62))
        box(0, 0, 0, 0.46, 0.92, 0.04, (0.07, 0.07, 0.09))
        box(0.24, 0.2, 0, 0.012, 0.1, 0.02, (0.4, 0.4, 0.45))
        glDisable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.phone_tex)
        glColor3f(1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0); glVertex3f(-0.2, -0.4, 0.0205)
        glTexCoord2f(1, 0); glVertex3f(0.2, -0.4, 0.0205)
        glTexCoord2f(1, 1); glVertex3f(0.2, 0.4, 0.0205)
        glTexCoord2f(0, 1); glVertex3f(-0.2, 0.4, 0.0205)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_LIGHTING)
        glEnable(GL_FOG)
        glPopMatrix()

    # ------------------------------------------------------------ phone screen (2D -> texture)
    def render_phone_screen(self):
        s = self.phone_surf
        c = self.cur
        if not c:
            return
        ur = S['lang'] == 'ur'
        name = c['sender_ur'] if ur else c['sender']
        msg = c['ur'] if ur else c['en']
        ch = c['ch']
        cx = 150
        if ch == 'call':
            s.fill((16, 20, 32))
            pulse = 4 * math.sin(self.t * 8) if self.sub in ('ring', 'raise') else 0
            pygame.draw.circle(s, (60, 72, 105), (cx, 92), int(40 + pulse))
            pygame.draw.circle(s, (150, 165, 200), (cx, 82), 14)
            pygame.draw.ellipse(s, (150, 165, 200), (cx - 24, 98, 48, 36))
            draw_text(s, name, 24, (255, 255, 255), cx, 150, align='c', bold=True, scale=False)
            draw_text(s, c['num'], 17, (170, 180, 200), cx, 184, align='c', scale=False)
            draw_text(s, ("Incoming call..." if not ur else "آنے والی کال..."), 16, (120, 220, 140), cx, 210, align='c', scale=False)
            pygame.draw.rect(s, (30, 38, 58), (12, 238, 276, 250), border_radius=12)
            draw_text(s, msg, 16, (235, 240, 250), 22, 246, maxw=256, scale=False, lh=1.02)
            pygame.draw.circle(s, (210, 60, 60), (80, 535), 26)
            pygame.draw.circle(s, (60, 190, 100), (220, 535), 26)
        else:
            hc = {'sms': (40, 110, 200), 'wa': (16, 130, 95), 'app': (90, 90, 105)}[ch]
            s.fill((228, 232, 238) if ch != 'wa' else (222, 230, 205))
            pygame.draw.rect(s, hc, (0, 0, 300, 96))
            pygame.draw.circle(s, (255, 255, 255), (34, 54), 18)
            draw_text(s, name, 20, (255, 255, 255), 62, 28, maxw=226, bold=True, scale=False, align='l' if not ur else 'r')
            draw_text(s, c['num'], 14, (215, 230, 245), 62, 60, maxw=226, scale=False, align='l' if not ur else 'r')
            lab = {'sms': 'SMS', 'wa': 'WhatsApp', 'app': 'App notification'}[ch]
            draw_text(s, lab, 12, (255, 255, 255), 290, 4, align='r', scale=False)
            hh = text_h(msg, 17, 236, scale=False) + 26
            pygame.draw.rect(s, (255, 255, 255), (16, 120, 268, hh), border_radius=14)
            draw_text(s, msg, 17, (25, 30, 40), 30, 132, maxw=240, scale=False)
        # timer strip + verdict stamp
        if self.sub in ('decide',):
            fr = clamp(self.tleft / self.ttot, 0, 1)
            pygame.draw.rect(s, (40, 40, 50), (14, 574, 272, 12), border_radius=6)
            col = COL('good') if fr > 0.5 else (COL('warn') if fr > 0.25 else COL('bad'))
            pygame.draw.rect(s, col, (14, 574, int(272 * fr), 12), border_radius=6)
        if self.sub in ('result', 'lower') and self.result:
            v = self.result['verdict']
            good = v in ('safe', 'ok', 'genuine')
            col = COL('good') if good else COL('bad')
            lab = (tr('v_genuine') if (not c['scam']) else tr('v_safe')) if good else tr('v_scammed' if v == 'scammed' else 'v_overblock' if v == 'overblock' else 'v_engaged')
            word = ("GENUINE" if not c['scam'] else "SCAM") if not ur else ("اصلی" if not c['scam'] else "ٹھگی")
            pygame.draw.rect(s, col, (10, 500, 280, 62), border_radius=10)
            draw_text(s, word, 38, (255, 255, 255), cx, 506, align='c', bold=True, scale=False)
        glBindTexture(GL_TEXTURE_2D, self.phone_tex)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 300, 600, GL_RGBA, GL_UNSIGNED_BYTE, img_bytes(s, True))

    # =================================================================
    #  HUD (2D overlay -> texture) : one function per game state
    # =================================================================
    def draw_hud(self):
        h = self.hud
        h.fill((0, 0, 0, 0))
        st = self.state
        if st == 'MENU':
            self.hud_menu(h)
        elif st == 'TUTORIAL':
            self.hud_tutorial(h)
        elif st in ('PLAY', 'PAUSE'):
            self.hud_play(h)
            if st == 'PAUSE':
                pygame.draw.rect(h, (0, 0, 0, 150), (0, 0, W, H))
                panel(h, (W // 2 - 230, 230, 460, 220), border=COL('acc'))
                draw_text(h, tr('paused'), 48, COL('warn'), W // 2, 250, align='c', bold=True)
                for i, k in enumerate(('resume', 'tomenu', 'quitgame')):
                    draw_text(h, tr(k), 24, COL('ink'), W // 2, 330 + i * 38, align='c')
        elif st == 'LEVELREP':
            self.hud_levelrep(h)
        elif st == 'TEST':
            self.hud_test(h)
        elif st == 'SUS':
            self.hud_sus(h)
        elif st == 'SUMMARY':
            self.hud_summary(h)
        elif st == 'NAME':
            pygame.draw.rect(h, (0, 0, 0, 170), (0, 0, W, H))
            panel(h, (320, 230, W - 640, 240), border=COL('acc'))
            draw_text(h, tr('name_title'), 34, COL('warn'), W // 2, 250, align='c', bold=True)
            cur = '_' if int(self.t * 2) % 2 == 0 else ' '
            draw_text(h, self.name_buf + cur, 48, COL('ink'), W // 2, 320, align='c', bold=True, scale=False)
            draw_text(h, tr('name_hint'), 20, COL('mut'), W // 2, 420, align='c')
        elif st == 'BOOK':
            self.hud_book(h)
        elif st == 'DASH':
            self.hud_dash(h)
        if S['voice'] and st != 'NAME':
            self.hud_mic(h)
        if self.toast:
            txt, t, col = self.toast
            w = 860
            panel(h, (W // 2 - w // 2 - 14, 14, w + 28, 14 + text_h(txt, 22, w)), (10, 14, 26, 235), col)
            draw_text(h, txt, 22, COL('ink'), W // 2 - w // 2, 20, maxw=w, align='c')
        self.begin2d()
        glBindTexture(GL_TEXTURE_2D, self.hud_tex)
        glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, img_bytes(h, True))
        self.fsq(self.hud_tex, 0, 0, W, H)
        self.end2d()

    def onoff(self, key):
        return (tr('on'), COL('good')) if S[key] else (tr('off'), COL('mut'))

    def hud_menu(self, h):
        pygame.draw.rect(h, (0, 0, 0, 120), (0, 0, W, H))
        draw_text(h, tr('title'), 70, COL('warn'), W // 2, 8, align='c', bold=True)
        draw_text(h, tr('sub'), 22, COL('ink'), W // 2, 84, align='c')
        draw_text(h, self.audio.msg + ("  [MUTED]" if self.audio.muted else "  vol %d%%" % int(self.audio.master * 100)), 14,
                  COL('good') if self.audio.ok else COL('bad'), W - 12, 8, align='r', scale=False)
        draw_text(h, self.voice.status(), 14, COL('mut'), W - 12, 26, align='r', scale=False)
        px, pw = 270, 740
        panel(h, (px, 138, pw, 548), border=COL('acc'))
        c = CHAR[self.char]
        rows = [
            ("U", f"{tr('player')}: {self.name}"),
            ("C", f"{tr('char')}: {L2(c['n'])}   (Rs {c['sav']:,})"),
            ("P", f"{tr('place')}: {L2(PLACE_NAMES[self.place])}"),
            ("L", f"{tr('lang')}: " + ("English" if S['lang'] == 'en' else "اردو")),
            ("N", f"{tr('diff')}: {tr('diff%d' % S['diff'])}"),
            ("T", tr('pretest') + (f"   [{self.pre[0]}/{self.pre[1]}]" if self.pre else "")),
            ("B", tr('book')),
            ("D", tr('dash')),
            ("ENTER", tr('start')),
        ]
        y = 146
        for k, t in rows:
            draw_text(h, f"[{k}]  {t}", 24, COL('ink') if k != 'ENTER' else COL('good'), px + 24, y, maxw=pw - 48, bold=(k == 'ENTER'))
            y += 36
        y += 4
        pygame.draw.line(h, COL('mut'), (px + 24, y), (px + pw - 24, y), 1)
        y += 10
        for k, key in (("F1", 'cb'), ("F2", 'big'), ("F3", 'caps'), ("F4", 'lowlit'), ("F5", 'voice')):
            v, col = self.onoff(key)
            if S['lang'] == 'en':
                draw_text(h, f"[{k}]  {tr(key)}", 20, COL('ink'), px + 24, y, maxw=pw - 190, align='l')
                draw_text(h, v, 20, col, px + pw - 24, y, align='r', bold=True)
            else:
                draw_text(h, f"[{k}]  {tr(key)}", 20, COL('ink'), px + 166, y, maxw=pw - 190, align='r')
                draw_text(h, v, 20, col, px + 24, y, align='l', bold=True)
            y += 29
        draw_text(h, tr('keys_line'), 16, COL('mut'), px + 24, y + 4, maxw=pw - 48)
        draw_text(h, "[ESC]  " + tr('quit'), 18, COL('mut'), px + 24, y + 28, maxw=pw - 48)
        tip = TIPS[int(self.t / 8) % len(TIPS)]
        draw_text(h, self.voice_hint() if S['voice'] else L2(tip), 20, COL('warn'), W // 2, H - 34, align='c', maxw=None)
        if not URDU_OK:
            draw_text(h, "Urdu: pip install arabic-reshaper python-bidi", 14, COL('warn'), 12, 8, align='l', scale=False)

    def hud_book(self, h):
        pygame.draw.rect(h, (0, 0, 0, 190), (0, 0, W, H))
        panel(h, (110, 40, W - 220, 640), border=COL('acc'))
        s_ = self.book[self.book_i]
        ur = S['lang'] == 'ur'
        draw_text(h, f"{tr('book_t')}   {self.book_i + 1}/{len(self.book)}", 34, COL('warn'), W // 2, 52, align='c', bold=True)
        chn = {'call': 'Call', 'sms': 'SMS', 'wa': 'WhatsApp', 'app': 'App'}[s_['ch']]
        y = 112
        y = draw_text(h, f"{chn}  -  {s_['sender_ur'] if ur else s_['sender']}   {s_['num']}", 22, COL('acc'), 150, y, maxw=W - 300, bold=True) + 6
        msg = s_['ur'] if ur else s_['en']
        mh = text_h(msg, 22, W - 340) + 20
        panel(h, (150, y, W - 300, mh), (30, 40, 62, 255))
        y = draw_text(h, msg, 22, COL('ink'), 164, y + 10, maxw=W - 328) + 16
        y = draw_text(h, tr('flags'), 22, COL('acc'), 150, y, maxw=W - 300, bold=True) + 2
        for f_ in s_['flags']:
            pygame.draw.circle(h, COL('bad'), (166, y + 14) if not ur else (W - 166, y + 14), 7)
            y = draw_text(h, L2(FLAGS[f_]), 20, COL('ink'), 186, y + 2, maxw=W - 372) + 4
        y += 8
        y = draw_text(h, tr('why'), 22, COL('good'), 150, y, maxw=W - 300, bold=True) + 2
        draw_text(h, s_['ex_ur'] if ur else s_['ex_en'], 20, COL('ink'), 150, y, maxw=W - 300)
        draw_text(h, tr('book_nav'), 20, COL('mut'), W // 2, 640, align='c')

    def hud_tutorial(self, h):
        pygame.draw.rect(h, (0, 0, 0, 150), (0, 0, W, H))
        panel(h, (160, 90, W - 320, 520), border=COL('acc'))
        draw_text(h, tr('tut_title'), 44, COL('warn'), W // 2, 108, align='c', bold=True)
        y = 190
        for i in range(1, 7):
            draw_text(h, f"{i}.  " + tr(f'tut{i}'), 24, COL('ink'), 200, y, maxw=W - 400)
            y += 60
        draw_text(h, tr('press_enter'), 26, COL('good'), W // 2, 565, align='c', bold=True)

    def hud_play(self, h):
        st = self.state
        panel(h, (14, 14, 372, 132))
        draw_text(h, f"{tr('savings')}: Rs {self.savings:,}", 22, COL('ink'), 28, 20, maxw=344, align='l')
        fr = clamp(self.savings / self.sav0, 0, 1)
        pygame.draw.rect(h, (50, 56, 72), (28, 56, 344, 16), border_radius=8)
        pygame.draw.rect(h, COL('good') if fr > 0.6 else (COL('warn') if fr > 0.3 else COL('bad')), (28, 56, int(344 * fr), 16), border_radius=8)
        draw_text(h, f"{tr('score')}: {self.score}", 20, COL('warn'), 28, 80, maxw=344, align='l')
        draw_text(h, f"{tr('level')} {self.level + 1}/{LEVELS} - {L2(TOD[self.tod]['name'])}    {tr('round')} {min(self.rnd + 1, ROUNDS)}/{ROUNDS}",
                  17, COL('mut'), 28, 110, maxw=344, align='l')
        for i, b in enumerate(self.badges):
            pygame.draw.circle(h, COL('warn'), (34 + i * 36, 176), 15)
            draw_text(h, L2(BADGES[b])[0], 18, (30, 30, 30), 34 + i * 36, 164, align='c', bold=True, scale=False)
        sub = self.sub
        if sub == 'explore':
            draw_text(h, tr('hint_keys'), 18, COL('mut'), W // 2, H - 34, align='c')
            panel(h, (W // 2 - 380, H - 90, 760, 44), (10, 14, 26, 190))
            draw_text(h, tr('explore'), 20, COL('ink'), W // 2 - 360, H - 80, maxw=720, align='c')
            pygame.draw.circle(h, (255, 255, 255, 160), (W // 2, H // 2), 3)
        elif sub == 'ring':
            panel(h, (W // 2 - 200, 100, 400, 50), (60, 20, 20, 220), COL('bad'))
            draw_text(h, tr('ringing'), 28, COL('warn'), W // 2, 108, align='c', bold=True)
        elif sub in ('decide', 'result', 'lower') and self.cur:
            if sub == 'decide':
                self.hud_decide(h)
            else:
                self.hud_result(h)

    def draw_icon(self, h, kind, cx, cy, r):
        col = {'comply': COL('bad'), 'engage': COL('warn'), 'ignore': (130, 140, 160), 'verify': COL('acc'), 'report': COL('good')}[kind]
        pygame.draw.circle(h, col, (cx, cy), r)
        wh = (255, 255, 255)
        if kind == 'comply':
            pygame.draw.rect(h, wh, (cx - 3, cy - r // 2, 6, r // 2 + 2)); pygame.draw.circle(h, wh, (cx, cy + r // 3), 4)
        elif kind == 'engage':
            for i in (-1, 0, 1):
                pygame.draw.circle(h, wh, (cx + i * r // 2, cy), 4)
        elif kind == 'ignore':
            pygame.draw.line(h, wh, (cx - r // 2, cy - r // 2), (cx + r // 2, cy + r // 2), 5)
            pygame.draw.line(h, wh, (cx + r // 2, cy - r // 2), (cx - r // 2, cy + r // 2), 5)
        elif kind == 'verify':
            pygame.draw.rect(h, wh, (cx - 7, cy - r // 2, 14, r), border_radius=3)
            pygame.draw.circle(h, col, (cx, cy + r // 3), 2)
        else:
            pygame.draw.polygon(h, wh, [(cx, cy - r // 2 - 2), (cx + r // 2, cy - r // 4), (cx + r // 3, cy + r // 3), (cx, cy + r // 2 + 2),
                                        (cx - r // 3, cy + r // 3), (cx - r // 2, cy - r // 4)])

    def hud_decide(self, h):
        x0, w = 604, 664
        fr = clamp(self.tleft / self.ttot, 0, 1)
        col = COL('good') if fr > 0.5 else (COL('warn') if fr > 0.25 else COL('bad'))
        pygame.draw.rect(h, (20, 26, 40, 230), (x0, 16, w, 26), border_radius=10)
        pygame.draw.rect(h, col, (x0, 16, int(w * fr), 26), border_radius=10)
        draw_text(h, f"{tr('time')}: {self.tleft:0.1f}s", 18, (255, 255, 255), x0 + w // 2, 18, align='c', bold=True, scale=False)
        if self.practice:
            draw_text(h, tr('practice'), 18, COL('warn'), x0, 46, maxw=w)
        elif self.first_round:
            draw_text(h, tr('first_hint'), 18, COL('warn'), x0, 46, maxw=w)
        if self.reading:
            draw_text(h, tr('reading') + '     ' + tr('skip_voice'), 18, COL('acc'), x0, 46, maxw=w)
        draw_text(h, tr('decide_q'), 32, COL('ink'), x0, 70, maxw=w, bold=True)
        y = 118
        for i, a in enumerate(ACTIONS):
            panel(h, (x0, y, w, 78), (14, 20, 34, 225), COL('acc') if a != 'report' else COL('good'))
            ix = x0 + 40 if S['lang'] == 'en' else x0 + w - 40
            pygame.draw.circle(h, (40, 60, 100), (ix, y + 39), 24)
            draw_text(h, str(i + 1), 30, (255, 255, 255), ix, y + 21, align='c', bold=True)
            tx, tw = (x0 + 80, w - 150) if S['lang'] == 'en' else (x0 + 70, w - 150)
            if S['lowlit']:
                self.draw_icon(h, a, (x0 + w - 36) if S['lang'] == 'en' else (x0 + 36 + 0), y + 39, 24)
            draw_text(h, tr(f'opt{i + 1}'), 22, COL('ink'), tx, y + 10, maxw=tw)
            if S['voice']:
                vk = VKEYS[a][1 if S['lang'] == 'ur' else 0]
                if S['lang'] == 'en':
                    draw_text(h, tr('say') + ': ' + vk, 16, COL('acc'), x0 + w - 16, y + 54, align='r', scale=False)
                else:
                    draw_text(h, tr('say') + ': ' + vk, 16, COL('acc'), x0 + 16, y + 54, align='l', scale=False)
            y += 86
        if S['caps'] and (self.cur['ch'] == 'call' or S['lowlit']):
            msg = self.cur['ur'] if S['lang'] == 'ur' else self.cur['en']
            hh = text_h(msg, 20, w - 24) + 18
            panel(h, (x0, 566, w, hh), (0, 0, 0, 215))
            draw_text(h, msg, 20, (255, 255, 120), x0 + 12, 574, maxw=w - 24)
        if S['voice']:
            draw_text(h, self.voice_hint(), 16, COL('acc'), x0, H - 62, maxw=w)
        draw_text(h, self.hint if self.hint else tr('hint_key'), 18, COL('warn') if self.hint else COL('mut'), x0, H - 32, maxw=w)

    def hud_result(self, h):
        r = self.result
        c = self.cur
        x0, w = 604, 664
        v = r['verdict']
        good = not r['fell'] and v != 'timeout'
        col = COL('good') if good else (COL('warn') if v == 'timeout' else COL('bad'))
        key = {'safe': 'v_safe', 'ok': 'v_ok', 'engaged': 'v_engaged', 'scammed': 'v_scammed', 'genuine': 'v_genuine',
               'overblock': 'v_overblock', 'timeout': 'v_timeout'}[v]
        panel(h, (x0, 16, w, 690), (12, 18, 32, 235), col)
        pygame.draw.rect(h, col, (x0, 16, w, 64), border_top_left_radius=14, border_top_right_radius=14)
        draw_text(h, tr(key), 24, (10, 10, 10), x0 + 16, 28, maxw=w - 32, bold=True)
        y = 92
        if r['practice']:
            y = draw_text(h, tr('practice'), 18, COL('warn'), x0 + 16, y, maxw=w - 32) + 2
        else:
            sg = "+" if r['pts'] >= 0 else ""
            line = f"{tr('points')}: {sg}{r['pts']}"
            if r['money']:
                line += f"     {tr('lost')}: Rs {-r['money']:,}"
            elif r['prot']:
                line += f"     {tr('protected')}: Rs {r['prot']:,}"
            y = draw_text(h, line, 22, COL('warn') if r['pts'] >= 0 else COL('bad'), x0 + 16, y, maxw=w - 32, bold=True) + 8
        y = draw_text(h, tr('flags'), 22, COL('acc'), x0 + 16, y, maxw=w - 32, bold=True) + 2
        for f in c['flags_d']:
            gd = f.startswith('g_')
            pygame.draw.circle(h, COL('good') if gd else COL('bad'), (x0 + 30, y + 14) if S['lang'] == 'en' else (x0 + w - 30, y + 14), 8)
            y = draw_text(h, L2(FLAGS[f]), 20, COL('ink'), x0 + 48, y + 2, maxw=w - 96) + 5
        y += 6
        y = draw_text(h, tr('why'), 22, COL('acc'), x0 + 16, y, maxw=w - 32, bold=True) + 2
        y = draw_text(h, c['ex_ur'] if S['lang'] == 'ur' else c['ex_en'], 20, COL('ink'), x0 + 16, y, maxw=w - 32) + 10
        foot = tr('press_enter') + ('     ' + tr('retry') if (self.retry_ok and not self.practice) else '')
        draw_text(h, foot, 20, COL('good'), x0 + 16, 668, maxw=w - 32, bold=True)

    def hud_levelrep(self, h):
        pygame.draw.rect(h, (0, 0, 0, 150), (0, 0, W, H))
        last = self.level + 1 >= LEVELS or self.bankrupt
        panel(h, (210, 70, W - 420, 580), border=COL('acc'))
        draw_text(h, (tr('game_over') if self.bankrupt else tr('all_done')) if last else f"{tr('level_done')} {self.level + 1}/{LEVELS}", 38, COL('bad') if self.bankrupt else COL('warn'), W // 2, 86, align='c', bold=True)
        y = 160
        for t in (f"{tr('correct')}: {self.level_correct}/{ROUNDS}", f"{tr('score')}: {self.score}  ({'+' if self.level_pts >= 0 else ''}{self.level_pts})",
                  f"{tr('savings')}: Rs {self.savings:,}", f"{tr('protected')}: Rs {self.protected:,}"):
            y = draw_text(h, t, 26, COL('ink'), 250, y, maxw=W - 500) + 6
        y += 10
        y = draw_text(h, tr('weak'), 26, COL('bad'), 250, y, maxw=W - 500, bold=True) + 4
        ws = self.weak_spots(3)
        if not ws:
            y = draw_text(h, tr('no_weak'), 22, COL('good'), 250, y, maxw=W - 500) + 6
        for ct in ws:
            y = draw_text(h, "- " + L2(CATS[ct]), 22, COL('ink'), 250, y, maxw=W - 500) + 4
        y += 10
        y = draw_text(h, tr('badges'), 26, COL('warn'), 250, y, maxw=W - 500, bold=True) + 4
        y = draw_text(h, ', '.join(L2(BADGES[b]) for b in self.badges) or '-', 22, COL('ink'), 250, y, maxw=W - 500) + 4
        draw_text(h, tr('to_post') if last else tr('next_level'), 28, COL('good'), W // 2, 590, align='c', bold=True)

    def hud_test(self, h):
        pygame.draw.rect(h, (0, 0, 0, 185), (0, 0, W, H))
        t = self.test
        panel(h, (150, 80, W - 300, 560), border=COL('acc'))
        draw_text(h, tr('test_pre' if t['mode'] == 'pre' else 'test_post'), 34, COL('warn'), W // 2, 96, align='c', bold=True)
        if t['done']:
            draw_text(h, f"{tr('test_score')}: {t['right']} / {len(t['items'])}", 64, COL('good'), W // 2, 250, align='c', bold=True)
            if t['mode'] == 'post' and self.pre:
                d = t['right'] - self.pre[0]
                draw_text(h, f"{tr('pre')}: {self.pre[0]}/{self.pre[1]}   ->   {tr('post')}: {t['right']}/{len(t['items'])}   ({'+' if d >= 0 else ''}{d})", 28,
                          COL('ink'), W // 2, 350, align='c')
            draw_text(h, tr('press_enter'), 28, COL('good'), W // 2, 520, align='c', bold=True)
            return
        it = t['items'][t['i']]
        draw_text(h, f"{t['i'] + 1} / {len(t['items'])}", 22, COL('mut'), W - 190, 100, align='r')
        draw_text(h, f"{it['ch']}  -  {it['sender']}", 24, COL('acc'), 190, 160, maxw=W - 380, bold=True)
        panel(h, (190, 205, W - 380, 230), (30, 40, 62, 255))
        draw_text(h, it['ur'] if S['lang'] == 'ur' else it['en'], 30, COL('ink'), 215, 225, maxw=W - 430)
        for i, (k, col) in enumerate(((tr('scam_btn'), COL('bad')), (tr('gen_btn'), COL('good')))):
            bx = 240 + i * 440
            pygame.draw.rect(h, col, (bx, 490, 360, 70), border_radius=14)
            draw_text(h, k, 32, (10, 10, 10), bx + 180, 506, align='c', bold=True)

    def hud_sus(self, h):
        pygame.draw.rect(h, (0, 0, 0, 185), (0, 0, W, H))
        panel(h, (150, 80, W - 300, 560), border=COL('acc'))
        i = len(self.sus_ans)
        draw_text(h, tr('sus_title') + f"   {i + 1}/10", 32, COL('warn'), W // 2, 96, align='c', bold=True)
        q = SUS_Q[min(i, 9)]
        draw_text(h, L2(q), 32, COL('ink'), 200, 200, maxw=W - 400)
        for n in range(5):
            bx = 280 + n * 140
            pygame.draw.circle(h, (50, 80, 140), (bx, 430), 38)
            draw_text(h, str(n + 1), 36, (255, 255, 255), bx, 408, align='c', bold=True)
        draw_text(h, tr('sus_scale'), 22, COL('mut'), W // 2, 520, align='c')

    def hud_summary(self, h):
        pygame.draw.rect(h, (0, 0, 0, 170), (0, 0, W, H))
        panel(h, (170, 40, W - 340, 650), border=COL('acc'))
        draw_text(h, tr('summary'), 38, COL('warn'), W // 2, 52, align='c', bold=True)
        draw_text(h, self.name, 28, COL('ink'), W // 2, 104, align='c')
        draw_text(h, f"{tr('rank')}: {L2(RANKS[self.rank_index()])}", 42, COL('good') if not self.bankrupt else COL('bad'), W // 2, 146, align='c', bold=True)
        pre = f"{self.pre[0]}/{self.pre[1]}" if self.pre else tr('not_taken')
        post = f"{self.post[0]}/{self.post[1]}" if self.post else tr('not_taken')
        left = [f"{tr('pre')}: {pre}", f"{tr('post')}: {post}"]
        if self.pre and self.post:
            dlt = self.post[0] - self.pre[0]
            left.append(f"{tr('improve')}: {'+' if dlt >= 0 else ''}{dlt}")
        if self.sus is not None:
            left.append(f"{tr('sus')}: {self.sus:.1f}")
        tm = [r['t'] for r in self.log] or [0]
        right = [f"{tr('score')}: {self.score}", f"{tr('savings')}: Rs {self.savings:,}", f"{tr('protected')}: Rs {self.protected:,}",
                 f"{tr('avg_time')}: {sum(tm) / len(tm):.1f}s"]
        for i, t_ in enumerate(left):
            draw_text(h, t_, 26, COL('ink'), 210, 225 + i * 36, maxw=420, align='l')
        for i, t_ in enumerate(right):
            draw_text(h, t_, 26, COL('ink'), 660, 225 + i * 36, maxw=420, align='l')
        y = 390
        y = draw_text(h, tr('weak'), 26, COL('bad'), 210, y, maxw=W - 420, bold=True, align='l') + 4
        ws = self.weak_spots(3)
        for ct in ws:
            y = draw_text(h, "- " + L2(CATS[ct]), 22, COL('ink'), 210, y, maxw=W - 420, align='l') + 4
        if not ws:
            draw_text(h, tr('no_weak'), 22, COL('good'), 210, y, maxw=W - 420, align='l')
        cp = getattr(self, 'cert_path', None)
        if cp:
            draw_text(h, tr('cert_saved') + ": " + os.path.basename(cp), 18, COL('warn'), W // 2, 600, align='c', scale=False)
        draw_text(h, tr('saved'), 16, COL('mut'), W // 2, 628, align='c', scale=False)
        draw_text(h, tr('press_enter'), 26, COL('good'), W // 2, 650, align='c', bold=True)

    def hud_dash(self, h):
        pygame.draw.rect(h, (0, 0, 0, 185), (0, 0, W, H))
        panel(h, (100, 40, W - 200, 640), border=COL('acc'))
        draw_text(h, tr('dash_title'), 38, COL('warn'), W // 2, 52, align='c', bold=True)
        ss = self.dash['sessions']
        if not ss:
            draw_text(h, tr('no_data'), 26, COL('ink'), W // 2, 300, align='c')
        else:
            pre = [s['pre'][0] / s['pre'][1] for s in ss if s.get('pre')]
            post = [s['post'][0] / s['post'][1] for s in ss if s.get('post')]
            sus = [s['sus'] for s in ss if s.get('sus') is not None]
            tm = [s['avg_time'] for s in ss if s.get('avg_time') is not None]
            avg = lambda a: (sum(a) / len(a)) if a else None
            pct = lambda v: f"{v * 100:.0f}%" if v is not None else "-"
            y = 120
            for t in (f"{tr('sessions')}: {len(ss)}", f"{tr('pre')}: {pct(avg(pre))}    {tr('post')}: {pct(avg(post))}" +
                      (f"    {tr('improve')}: {(avg(post) - avg(pre)) * 100:+.0f}%" if pre and post else ""),
                      f"{tr('sus')}: {avg(sus):.1f}" if sus else f"{tr('sus')}: -", f"{tr('avg_time')}: {avg(tm):.1f}s" if tm else ""):
                if t:
                    y = draw_text(h, t, 26, COL('ink'), 140, y, maxw=W - 280) + 6
            cnt = {}
            for s in ss:
                for k, v in s.get('weak', {}).items():
                    cnt[k] = cnt.get(k, 0) + v[1]
            y += 8
            y = draw_text(h, tr('top_weak'), 26, COL('bad'), 140, y, maxw=W - 280, bold=True) + 4
            for k, v in sorted(cnt.items(), key=lambda kv: -kv[1])[:4]:
                if v > 0 and k in CATS:
                    bw = min(500, v * 40)
                    pygame.draw.rect(h, COL('bad'), (140, y + 4, bw, 18), border_radius=6)
                    draw_text(h, f"{L2(CATS[k])}  ({v})", 20, COL('ink'), 150 + bw, y, maxw=420, align='l')
                    y += 30
            draw_text(h, tr('top_scores'), 24, COL('warn'), 800, 120, maxw=330, bold=True, align='l')
            for i_, t_ in enumerate(sorted(ss, key=lambda q: -q['score'])[:5]):
                draw_text(h, f"{i_ + 1}. {t_['score']:>5}   {t_['char']} / {t_['place']}", 20, COL('ink'), 800, 156 + i_ * 28, align='l', scale=False)
            y += 10
            for s in ss[-6:][::-1]:
                pr = f"{s['pre'][0]}/{s['pre'][1]}" if s.get('pre') else "-"
                po = f"{s['post'][0]}/{s['post'][1]}" if s.get('post') else "-"
                draw_text(h, f"{s['time']}  {s['char']:8s} {s['place']:7s}  pre {pr}  post {po}  score {s['score']}", 17, COL('mut'), 140, y, align='l', scale=False)
                y += 24
        draw_text(h, tr('export') + "     " + tr('back'), 22, COL('good'), W // 2, 640, align='c', bold=True)


def main():
    g = None
    try:
        g = Game()
        g.run()
    finally:
        try:
            pygame.event.set_grab(False)
            pygame.mouse.set_visible(True)
        except Exception:
            pass
        pygame.quit()


if __name__ == '__main__':
    main()
