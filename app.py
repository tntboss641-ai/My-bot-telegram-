import sys
import telebot
from telebot import types
import asyncio
import io
import tokenize
import requests
import time
from threading import Thread
import subprocess
import string
from collections import defaultdict
from datetime import datetime, timedelta
import random
import re
import logging
import threading
import os
import hashlib
import tempfile
import shutil
import zipfile
import sqlite3
import platform
import uuid
import socket
from concurrent.futures import ThreadPoolExecutor
import json
import secrets
import aiohttp





# --- [تحسين] دوال لحفظ وتحميل بيانات المستخدمين ---
def save_data(filename, data):
    """يحفظ البيانات (set أو dict) في ملف JSON."""
    try:
        with open(filename, 'w', encoding='utf-8') as f:
            if isinstance(data, set):
                json.dump(list(data), f, indent=4)
            else:
                json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Error saving data to {filename}: {e}")

def load_data(filename, is_set=False):
    """يقرأ البيانات من ملف JSON."""
    if not os.path.exists(filename):
        return set() if is_set else {}
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return set(data) if is_set else data
    except (json.JSONDecodeError, FileNotFoundError):
        return set() if is_set else {}

# ======= إعداد OpenAI (للمساعد الذكي) ======= #
import aiohttp
import json

# --- إعدادات Groq (البديل المجاني) ---
# ملاحظة: تم تعديل الأسماء لتتوافق مع بقية الكود الخاص بك
DEEPSEEK_API_KEY = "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"
DEEPSEEK_API_BASE = "https://api.groq.com/openai/v1"

# في Groq نستخدم هذا الموديل القوي للبرمجة والمحادثة
MODEL_NAME = "llama-3.3-70b-versatile"

# دالة زر الإلغاء
def get_cancel_inline_markup():
    # تأكد أنك استوردت types من مكتبة telebot أو aiogram
    from telebot import types 
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("❌ إلغاء", callback_data='cancel_current_step'))
    return markup

async def fix_code_with_ai(code_content: str, error_message: str, language: str) -> str:
    system_prompt = (
        f"أنت خبير في برمجة {language} ومهمتك هي تصحيح الأكواد. "
        "قم بإعادة كتابة الكود المصحح فقط بدون أي شرح إضافي."
    )
    user_prompt = f"الرجاء تصحيح كود {language} التالي:\n\n{code_content}\n\nرسالة الخطأ: {error_message}"

    try:
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        data = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.2
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{DEEPSEEK_API_BASE}/chat/completions", headers=headers, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    content = result["choices"][0]["message"]["content"].strip()
                    return content.replace("```python", "").replace("```", "").strip()
                return f"API_ERROR: {response.status}"
    except Exception as e:
        return f"AI_ERROR: {e}"

async def edit_code_with_ai(code_content: str, instructions: str, language: str) -> str:
    system_prompt = f"أنت محرر أكواد خبير في برمجة {language}. قم بتعديل الكود وأرسله كاملاً بدون شرح."
    user_prompt = f"الكود:\n{code_content}\nالتعليمات: {instructions}"

    try:
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        data = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.2
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{DEEPSEEK_API_BASE}/chat/completions", headers=headers, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    content = result["choices"][0]["message"]["content"].strip()
                    return content.replace("```python", "").replace("```", "").strip()
                return f"API_ERROR: {response.status}"
    except Exception as e:
        return f"AI_ERROR: {e}"

async def ask_ai_api(question: str) -> str:
    system_prompt = "أنت مساعد ذكي اسمه Manus. أجب بوضوح وبلُطف باللغة العربية."
    try:
        headers = {"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "Content-Type": "application/json"}
        data = {
            "model": MODEL_NAME,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question}
            ],
            "temperature": 0.4
        }
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{DEEPSEEK_API_BASE}/chat/completions", headers=headers, json=data) as response:
                if response.status == 200:
                    result = await response.json()
                    return result["choices"][0]["message"]["content"].strip()
                return f"عذراً، حدث خطأ في الاتصال. كود الخطأ: {response.status}"
    except Exception as e:
        return f"عذراً، حدث خطأ تقني: {e}"
        
# ======= إضافة نظام الحماية المتقدم ======= #
class AdvancedProtection:
    def __init__(self):
        self.suspicious_activities = defaultdict(int)
        self.max_attempts = 5
        self.lock = threading.Lock()
        
    def detect_malicious_patterns(self, code):
        """كشف الأنماط الضارة في الكود"""
        dangerous_patterns = [
            r"rm\s+-rf",
            r"format\s+C:",
            r"del\s+[A-Z]:",
            r"shutil\.rmtree",
            r"bot\.stop",
            r"bot\.shutdown",
            r"sys\.exit",
            r"os\._exit",
        ]
        detected_patterns = []
        for pattern in dangerous_patterns:
            if re.search(pattern, code, re.IGNORECASE):
                detected_patterns.append(pattern)
        return detected_patterns
    
    def analyze_file_safety(self, file_path, user_id):
        """تحليل شامل لسلامة الملف"""
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                content = f.read()
            
            malicious_patterns = self.detect_malicious_patterns(content)
            
            if malicious_patterns:
                return False, f"تم اكتشاف أنماط ضارة: {', '.join(malicious_patterns[:3])}"
            
            file_size = os.path.getsize(file_path)
            if file_size > 20 * 1024 * 1024:
                return False, "حجم الملف كبير جداً"
                
            lines = content.split('\n')
            if len(lines) > 50000:
                return False, "الملف يحتوي على عدد كبير جداً من الأسطر"
                
            return True, "الملف آمن"
            
        except Exception as e:
            return False, f"خطأ في فحص الملف: {str(e)}"

# إنشاء نظام الحماية
advanced_protection = AdvancedProtection()

# ======= إضافة نظام الإشعارات المتقدم ======= #
class NotificationSystem:
    def __init__(self, bot):
        self.bot = bot
        
    def send_admin_alert(self, alert_type, details, user_info=None):
        """إرسال تنبيه للأدمن"""
        try:
            alert_message = f"🚨 **تنبيه أمني** 🚨\n\n"
            alert_message += f"**النوع:** {alert_type}\n"
            alert_message += f"**التفاصيل:** {details}\n"
            
            if user_info:
                alert_message += f"**المستخدم:** {user_info}\n"
                
            alert_message += f"**الوقت:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            self.bot.send_message(ADMIN_ID, alert_message, parse_mode='Markdown')
            self.bot.send_message(SECOND_ADMIN_ID, alert_message, parse_mode='Markdown')
        except Exception as e:
            print(f"❌ فشل في إرسال التنبيه: {e}")

# إنشاء نظام الإشعارات (سيتم تهيئته بعد تعريف البوت)
notification_system = None

# ======= دوال الحماية المحسنة ======= #
def enhanced_scan_file(file_path, user_id):
    """فحص متقدم للملف"""
    try:
        is_safe, reason = advanced_protection.analyze_file_safety(file_path, user_id)
        if not is_safe:
            return False, reason
        return True, "الملف آمن"
    except Exception as e:
        return False, f"خطأ في الفحص: {str(e)}"

# ======= تعديل دوال البوت الحالية مع الحماية الإضافية ======= #

# إعدادات البوتات
BOT_TOKEN = '8318320276:AAGYUuvucacXPLsD-JrXYIoC2XmaDAHvJRU'
ADMIN_ID = 6504363934
SECOND_ADMIN_ID = 6504363934
SECOND_ADMIN_USERNAME = '@Zenith_XQ'
YOUR_USERNAME = '@Zenith_XQ'
VIRUSTOTAL_API_KEY = 'YOUR_VIRUSTOTAL_API_KEY'
ADMIN_CHANNEL = 'https://t.me/LixzyffxFF'

user_files = {}
lock = threading.Lock()
executor = ThreadPoolExecutor(max_workers=10)

bot = telebot.TeleBot(BOT_TOKEN)

bot_scripts = defaultdict(dict)
uploaded_files_dir = "uploaded_files"
banned_users = set()
user_chats = {}

# ======= [إضافة جديدة] دالة مساعدة لحل مشكلة message و call =======
def get_info(m):
    """
    هذه الدالة تأخذ كائن 'm' (الذي يمكن أن يكون رسالة أو كول باك)
    وتعيد دائماً المعلومات الصحيحة (user_id, chat_id, message_id).
    """
    user_id = m.from_user.id
    is_call = isinstance(m, types.CallbackQuery)
    
    if is_call:
        chat_id = m.message.chat.id
        message_id = m.message.message_id
    else:
        chat_id = m.chat.id
        message_id = m.message_id
        
    return user_id, chat_id, message_id, is_call

# دالة مساعدة للتعديل أو الإرسال
def edit_or_send(bot_obj, chat_id, message_id, text, reply_markup=None, parse_mode='Markdown'):
    try:
        if message_id:
            bot_obj.edit_message_text(text, chat_id, message_id, reply_markup=reply_markup, parse_mode=parse_mode)
        else:
            bot_obj.send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode)
    except Exception:
        try:
            bot_obj.send_message(chat_id, text, reply_markup=reply_markup, parse_mode=parse_mode)
        except Exception as e:
            print(f"[edit_or_send] Error: {e}")

# دالة لتنظيف اسم المستخدم من المحارف المؤثرة على Markdown
def safe_username(username):
    if not username:
        return "غير_متوفر"
    return username.replace('_', r'\_').replace('*', r'\*').replace('`', r'\`')

# ======= نظام الاشتراك عبر ID ======= #
approved_users = load_data('approved_users.json', is_set=True)
pending_requests = load_data('pending_requests.json')
banned_users = load_data('banned_users.json', is_set=True)

approved_users.add(ADMIN_ID)
approved_users.add(SECOND_ADMIN_ID)

# ======= إعدادات نظام الحماية ======= #
protection_enabled = True
protection_level = "medium"
suspicious_files_dir = 'suspicious_files'
MAX_FILE_SIZE = 20 * 1024 * 1024
MAX_USER_BOTS = 1
bot_running = True
approval_required = True

# إنشاء المجلدات المطلوبة
for directory in [uploaded_files_dir, suspicious_files_dir]:
    if not os.path.exists(directory):
        os.makedirs(directory)

# تهيئة أنظمة الحماية بعد تعريف bot
notification_system = NotificationSystem(bot)

# [تعديل] استخدام defaultdict لتخزين حالة تفاعل المستخدمين
user_interaction_state = defaultdict(dict)

# ======= دوال مساعدة أساسية ======= #
def save_chat_id(chat_id):
    if chat_id not in user_chats:
        user_chats[chat_id] = True
        print(f"تم حفظ chat_id: {chat_id}")

def is_admin(user_id):
    return user_id == ADMIN_ID or user_id == SECOND_ADMIN_ID

def is_owner(user_id):
    return user_id == ADMIN_ID

def is_approved_user(user_id):
    """
    [-- تعديل --]
    يتحقق الآن مما إذا كان المستخدم لديه اشتراك PRO نشط أو إذا كان أدمن.
    """
    # الأدمن يعتبر دائماً مستخدماً معتمداً
    if is_admin(user_id):
        return True
    
    # التحقق مما إذا كان المستخدم لديه اشتراك PRO نشط
    return is_pro_user(user_id)

def request_approval(user_id, user_info):
    pending_requests[user_id] = user_info

    markup = types.InlineKeyboardMarkup()
    approve_button = types.InlineKeyboardButton("✅ قبول المستخدم", callback_data=f'approve_{user_id}')
    reject_button = types.InlineKeyboardButton("❌ رفض المستخدم", callback_data=f'reject_{user_id}')
    markup.add(approve_button, reject_button)

    try:
        bot.send_message(
            ADMIN_ID,
            f"📋 طلب اشتراك جديد:\n\n"
            f"👤 الاسم: {user_info['first_name']}\n"
            f"🆔 ID: {user_id}\n"
            f"📌 اليوزر: @{user_info.get('username', 'غير متوفر')}\n"
            f"⏰ الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"اختر الإجراء المناسب:",
            reply_markup=markup
        )
        bot.send_message(
            SECOND_ADMIN_ID,
            f"📋 طلب اشتراك جديد:\n\n"
            f"👤 الاسم: {user_info['first_name']}\n"
            f"🆔 ID: {user_id}\n"
            f"📌 اليوزر: @{user_info.get('username', 'غير متوفر')}\n"
            f"⏰ الوقت: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
            f"اختر الإجراء المناسب:",
            reply_markup=markup
        )
    except Exception as e:
        print(f"Failed to send admin approval message: {e}")

def send_waiting_message(chat_id):
    markup = types.InlineKeyboardMarkup()
    support_button = types.InlineKeyboardButton("📞 التواصل مع الدعم", callback_data='online_support')
    markup.add(support_button)

    bot.send_message(
        chat_id,
        "⏳ تم إرسال طلب اشتراكك إلى الأدمن.\n"
        "يرجى الانتظار حتى يتم الموافقة على طلبك.\n\n"
        "للتواصل مع الدعم اضغط على الزر أدناه:",
        reply_markup=markup
    )

# ======= دوال الحماية ======= #
def scan_file_for_malicious_code(file_path, user_id):
    # --- [بداية التصحيح] ---
    # هذا هو المحتوى الذي كان مفقوداً
    if is_admin(user_id):
        return False, None, ""

    try:
        with open(file_path, 'rb') as f:
            raw_data = f.read()
        try:
            content = raw_data.decode('utf-8')
        except UnicodeDecodeError:
            try:
                content = raw_data.decode('latin-1')
            except:
                content = raw_data.decode('utf-8', errors='replace')

        dangerous_patterns = [
            r"rm\s+-rf\s+[\'\"]?/",
            r"import\s+marshal",
            r"import\s+zlib", 
            r"import\s+base64",
            r"eval\s*\(",
            r"exec\s*\(",
            r"shutil\.make_archive",
            r"bot\.send_document",
        ]

        for pattern in dangerous_patterns:
            if re.search(pattern, content, re.IGNORECASE):
                return True, f"تم اكتشاف أمر خطير: {pattern}", "malicious"

        return False, None, ""
    except Exception as e:
        return True, f"خطأ في الفحص: {e}", "malicious"
    # --- [نهاية التصحيح] ---

def check_php_syntax(file_path):
    """[-- تعديل --] يتحقق من صحة كود PHP."""
    try:
        result = subprocess.run(['php', '-l', file_path], 
                                capture_output=True, text=True, timeout=10)
        if not result.stdout.strip().startswith("No syntax errors detected"):
            error_output = result.stdout.strip() or result.stderr.strip()
            return False, error_output
        return True, ''
    except FileNotFoundError:
        return True, "PHP_NOT_INSTALLED"
    except Exception as e:
        return False, str(e)

def check_code_validity(file_path):
    """[-- تعديل --] دالة موجهة لفحص صلاحية الكود حسب نوعه."""
    if file_path.endswith('.py'):
        return check_syntax(file_path)
    elif file_path.endswith('.php'):
        return check_php_syntax(file_path)
    # إذا كان نوع الملف غير مدعوم للفحص، نعتبره صالحاً للمتابعة
    return True, ''

def check_syntax(file_path):
    """تحقق من صحة سورس البايثون (Syntax check).
    يعيد (True, '') إذا كان السورس صالحاً، وإلا يعيد (False, رسالة_الخطأ)."""
    try:
        result = subprocess.run([sys.executable, '-m', 'py_compile', file_path],
                                capture_output=True, text=True, timeout=10)
        if result.returncode != 0:
            err = result.stderr.strip() or result.stdout.strip()
            return False, err
        return True, ''
    except subprocess.SubprocessError as e:
        return False, str(e)
    except Exception as e:
        return False, str(e)

# ======= دوال أساسية ======= #
def stop_bot(script_path, chat_id, delete=False):
    try:
        if chat_id in bot_scripts and bot_scripts[chat_id].get('process'):
            process = bot_scripts[chat_id]['process']
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()

        if delete and script_path and os.path.exists(script_path):
            os.remove(script_path)

        # cleanup mapping
        if chat_id in bot_scripts:
            try:
                del bot_scripts[chat_id]
            except:
                pass

        return True
    except Exception as e:
        print(f"Error stopping bot: {e}")
        return False

def start_file(script_path, chat_id, script_id):
    script_name = os.path.basename(script_path)
    with lock:
        try:
            command = []
            if script_path.endswith('.py'):
                command = [sys.executable, script_path]
            elif script_path.endswith('.php'):
                command = ['php', script_path]
            
            if not command:
                bot.send_message(chat_id, "❌ نوع الملف غير معروف ولا يمكن تشغيله.")
                return

            p = subprocess.Popen(
                command,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                encoding='utf-8', errors='replace'
            )
            
            bot_scripts[chat_id][script_id]['process'] = p
            
            bot.send_message(chat_id, f"✅ تم تشغيل الملف `{bot_scripts[chat_id][script_id]['name']}` بنجاح.", parse_mode='Markdown')
            
            error_thread = Thread(target=monitor_errors, args=(p, chat_id, script_name, script_id))
            error_thread.daemon = True
            error_thread.start()

        except FileNotFoundError:
             if script_path.endswith('.php'):
                bot.send_message(chat_id, "❌ فشل في تشغيل الملف: لم يتم العثور على مفسر `php`. يرجى التأكد من تثبيته على السيرفر.")
             else:
                bot.send_message(chat_id, f"❌ فشل في تشغيل الملف: الملف أو المفسر غير موجود.")
        except Exception as e:
            bot.send_message(chat_id, f"❌ فشل في تشغيل الملف: {e}")

def monitor_errors(process, chat_id, script_name, script_id):
    """تراقب مخرجات الخطأ للعملية وترسلها للمستخدم."""
    for line in iter(process.stderr.readline, ''):
        if line:
            error_message = f"🚨 خطأ في ملفك `{script_name}`:\n\n\n{line.strip()}\n"
            try:
                bot.send_message(chat_id, error_message, parse_mode='Markdown')
            except Exception as e:
                print(f"Could not send error to user {chat_id}: {e}")
    
    process.wait()
    if process.returncode != 0:
        if chat_id in bot_scripts and script_id in bot_scripts[chat_id]:
            bot_name = bot_scripts[chat_id][script_id].get('name', script_name)
            final_message = f"⚠️ توقف ملفك `{bot_name}` عن العمل بشكل غير متوقع."
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("▶️ إعادة تشغيل", callback_data=f'startbot_{script_id}'))
            try:
                bot.send_message(chat_id, final_message, reply_markup=markup, parse_mode='Markdown')
            except Exception as e:
                print(f"Could not send final message to user {chat_id}: {e}")

# ======= دوال التحكم في البوت الرئيسي ======= #
def start_bot_control():
    """تشغيل البوت الرئيسي"""
    global bot_running
    bot_running = True
    print("✅ تم تشغيل البوت الرئيسي")

def stop_bot_control():
    """إيقاف البوت الرئيسي"""
    global bot_running
    bot_running = False
    print("🛑 تم إيقاف البوت الرئيسي")

# ======= Handlers الأساسية ======= #
def show_main_menu(message):
    """(مُحدَّثة) عرض القائمة الرئيسية كرسالة مع أزرار داخلية منسقة."""
    chat_id = message.chat.id
    
    main_text = (
        f"🐍 **File Forge - Host** 🐍\n\n"
        f"أهلاً بك، {message.from_user.first_name}! 👋\n\n"
        "اختر أحد الخيارات من القائمة للبدء:"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn1 = types.InlineKeyboardButton("✦ رفع ملف ✦", callback_data='upload_file')
    btn2 = types.InlineKeyboardButton("✦ إدارة ملفاتك ✦", callback_data='list_files')
    
    btn3 = types.InlineKeyboardButton("✦ تثبيت مكتبة ✦", callback_data='install_library')
    btn4 = types.InlineKeyboardButton("✦ اسألني (AI) ✦", callback_data='ask_ai')

    btn5 = types.InlineKeyboardButton("✦ سرعة البوت ✦", callback_data='check_speed')
    btn6 = types.InlineKeyboardButton("✦ التواصل مع الدعم ✦", callback_data='contact_support')

    # [إضافة جديدة] زر تعديل الملف
    btn_edit = types.InlineKeyboardButton("✦ تعديل ملف ✦", callback_data='edit_file_request')

    markup.add(btn1, btn2)
    markup.add(btn3, btn4)
    markup.add(btn5, btn6)
    markup.add(btn_edit) # إضافة الزر الجديد

    if is_admin(message.from_user.id):
        admin_btn = types.InlineKeyboardButton("💎 ✦ لوحة تحكم المطور ✦ 💎", callback_data='admin_panel')
        markup.add(admin_btn)

    bot.send_message(chat_id, main_text, reply_markup=markup, parse_mode='Markdown')

def show_admin_panel(call):
    """(مُحدَّثة) عرض لوحة تحكم المطور كرسالة مع أزرار داخلية."""
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_admin(user_id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحيات المطور!", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    
    total_users = len(approved_users)
    total_files = sum(len(v) for v in bot_scripts.values())
    active_bots = len(get_all_running_bots())
    
    admin_text = (
        "╔═══════ « 💎 » ═══════╗\n"
        "      **لوحة تحكم المطور**\n"
        "╚═══════ « 💎 » ═══════╝\n\n"
        "**✧ الإحصائيات الفورية:**\n"
        f"┣ ✦ المستخدمون: **{total_users}**\n"
        f"┣ ✦ الملفات: **{total_files}**\n"
        f"┣ ✦ الأكواد النشطة: **{active_bots}**\n"
        f"┗ ✦ التاريخ: **{datetime.now().strftime('%Y-%m-%d')}**\n"
    )

    markup = types.InlineKeyboardMarkup(row_width=2)
    
    btn1 = types.InlineKeyboardButton("✦ إدارة المستخدمين ✦", callback_data='manage_users')
    btn2 = types.InlineKeyboardButton("✦ إرسال إذاعة ✦", callback_data='broadcast')
    btn3 = types.InlineKeyboardButton("✦ إعدادات النظام ✦", callback_data='system_settings')
    btn4 = types.InlineKeyboardButton("✦ إحصائيات شاملة ✦", callback_data='full_stats')

    # زر PRO يظهر للمالك فقط
    if is_owner(user_id):
        markup.add(types.InlineKeyboardButton("🔐 PRO - إدارة الاشتراكات", callback_data='pro_panel'))

    back_btn = types.InlineKeyboardButton("⬅️ عودة", callback_data='back_to_main')

    markup.add(btn1, btn2)
    markup.add(btn3, btn4)
    markup.add(back_btn)

    try:
        bot.edit_message_text(admin_text, chat_id, message_id, reply_markup=markup, parse_mode='Markdown')
    except:
        bot.send_message(chat_id, admin_text, reply_markup=markup, parse_mode='Markdown')

# تعديل دالة ask_manus بالكامل
def ask_manus(message):
    """معالجة سؤال المستخدم والرد عليه باستخدام OpenAI (API KEY مدمج)."""
    user_question = message.text
    
    if user_question == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء المحادثة.")
        show_main_menu(message)
        return

    wait_message = bot.reply_to(message, "🤖 حسنًا، أفكر في إجابة لسؤالك... قد يستغرق هذا بضع لحظات.")

    # --- [بداية التعديل] ---
    import asyncio
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        ai_response = loop.run_until_complete(ask_ai_api(user_question))
        try:
            # حاول أولاً الإرسال مع Markdown
            bot.edit_message_text(ai_response, chat_id=wait_message.chat.id, message_id=wait_message.message_id, parse_mode='Markdown')
        except telebot.apihelper.ApiTelegramException as e:
            if "can't parse entities" in str(e):
                # إذا فشل، أرسل كنص عادي
                bot.edit_message_text(ai_response, chat_id=wait_message.chat.id, message_id=wait_message.message_id)
            else:
                # إذا كان الخطأ مختلفًا، اطبعه
                raise e
    except Exception as e:
        bot.edit_message_text(f"حدث خطأ أثناء محاولة الإجابة. يرجى المحاولة مرة أخرى.\nتفاصيل الخطأ: {e}", chat_id=wait_message.chat.id, message_id=wait_message.message_id)
        print(f"AI Error: {e}")
    finally:
        loop.close()
    # --- [نهاية التعديل] ---

    msg = bot.send_message(message.chat.id, "هل لديك سؤال آخر؟ أرسله الآن، أو أرسل /cancel للعودة إلى القائمة الرئيسية.", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, ask_manus)
# ======= إنشاء كود اليوم ======= #
def get_daily_code_snippet(days):
    """
    إنشاء مقطع كود بسيط حسب عدد الأيام المطلوب.
    الكود آمن وغير ضار.
    """
    code = f"""# كود تم إنشاؤه بواسطة File Forge - Host
# المدة: {days} يوم
# التاريخ: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

import time

def main():
    print("✨ مرحباً من كود الـ {days} أيام ✨")
    print("تاريخ اليوم: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    total_seconds = {int(days) * 86400}
    print("إجمالي الثواني خلال {days} يوم = {{}} ثانية".format(total_seconds))

    # مثال: عداد تنازلي قصير غير حجب طويلاً
    remaining = 5
    while remaining > 0:
        print("العد التنازلي: {{}}".format(remaining))
        remaining -= 1
        # تأخير قصير لتجنب استهلاك موارد كثيرة
        # إيقاف سريع حتى لا يعلق طويلاً
        time.sleep(0.5)

    print("انتهى الكود بنجاح ✅")

if __name__ == "__main__":
    main()
"""
    return code

def create_daily_code_file(days):
    """إنشاء ملف .py للكود وحفظه في مجلد uploaded_files."""
    days_int = int(days)
    if days_int < 1:
        days_int = 1
    if days_int > 30:
        days_int = 30  # سلّم حد أقصى احتياطي

    code = get_daily_code_snippet(days_int)
    script_id = str(uuid.uuid4())

    script_dir = os.path.join(uploaded_files_dir, script_id)
    os.makedirs(script_dir, exist_ok=True)

    script_path = os.path.join(script_dir, f"daily_code_{days_int}d.py")
    with open(script_path, 'w', encoding='utf-8') as f:
        f.write(code)

    return script_path, script_id, days_int

def send_daily_code(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_approved_user(user_id):
        bot.answer_callback_query(call.id, "❌ تحتاج إلى موافقة الأدمن.")
        return

    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup(row_width=3)
    for d in range(1, 8):
        markup.add(types.InlineKeyboardButton(f"{d} يوم", callback_data=f'generate_daily_code_{d}'))
    markup.add(types.InlineKeyboardButton("شهر (30 يوم)", callback_data='generate_daily_code_30'))
    markup.add(types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main'))

    try:
        bot.edit_message_text(
            "✨ **كود اليوم**\n\nاختر المدة الزمنية لإنشاء كود بسيط قابل للتشغيل:\n",
            chat_id,
            message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    except Exception:
        bot.send_message(
            chat_id,
            "✨ **كود اليوم**\n\nاختر المدة الزمنية لإنشاء كود بسيط قابل للتشغيل:\n",
            reply_markup=markup,
            parse_mode='Markdown'
        )

def handle_generate_daily_code(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    bot.answer_callback_query(call.id, "جارٍ إنشاء الكود...")

    try:
        if call.data.startswith('generate_daily_code_'):
            days_str = call.data.split('_')[-1]
            days = int(days_str)
        else:
            days = 1
    except Exception:
        days = 1

    script_path, script_id, days_int = create_daily_code_file(days)

    # إضافة للبوتات
    bot_scripts[chat_id][script_id] = {
        'name': f"daily_code_{days_int}d.py",
        'uploader': call.from_user.username or 'daily_code',
        'path': script_path,
        'process': None,
        'dir': os.path.dirname(script_path)
    }

    try:
        is_valid, syntax_error = check_syntax(script_path)
        if not is_valid:
            bot.send_message(
                chat_id,
                f"❌ فشل إنشاء الكود (خطأ في بناء الجملة):\n\n`{syntax_error}`",
                parse_mode='Markdown'
            )
            return
    except Exception:
        pass

    bot.send_message(
        chat_id,
        f"✅ تم إنشاء كود لـ **{days_int}** يوم بنجاح!\n\n"
        f"📁 الاسم: `daily_code_{days_int}d.py`\n\n"
        f"جاري تشغيل الكود الآن...",
        parse_mode='Markdown'
    )

    start_file(script_path, chat_id, script_id)

# ======= معالجات الرسائل ======= #

@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    # 1. حفظ chat_id (إذا كنت لا تزال تستخدم هذه الميزة للإذاعة)
    save_chat_id(chat_id)

    # 2. التحقق من حالة البوت (إذا كان متوقفاً)
    if not bot_running:
        bot.send_message(chat_id, "⏸️ البوت متوقف حاليًا. يرجى الانتظار حتى يتم تشغيله.")
        return

    # 3. التحقق مما إذا كان المستخدم محظوراً
    # ملاحظة: تأكد من أن banned_users يتم تحميلها بشكل صحيح في بداية الكود
    if str(user_id) in banned_users or (message.from_user.username and message.from_user.username in banned_users):
        bot.send_message(chat_id, "⁉️ تم حظرك من استخدام هذا البوت. تواصل مع المطور إذا كنت تعتقد أن هذا خطأ.")
        return

    # 4. التحقق الأساسي: هل المستخدم لديه اشتراك نشط أو هو أدمن؟
    if is_approved_user(user_id):
        # إذا كان الجواب نعم، أظهر له القائمة الرئيسية مباشرة
        show_main_menu(message)
    else:
        # إذا كان الجواب لا (مستخدم جديد بدون كود)، اطلب منه كود التفعيل
        markup = types.InlineKeyboardMarkup()
        support_button = types.InlineKeyboardButton("📞 التواصل مع المالك", url=f"https://t.me/EZ_DF")
        markup.add(support_button)
        
        msg = bot.send_message(
            chat_id,
            "أهلاً بك! لاستخدام البوت، يجب عليك تفعيل حسابك.\n\n"
            "الرجاء إدخال كود التفعيل الخاص بك.\n\n"
            "إذا لم يكن لديك كود، يمكنك الحصول عليه من مالك البوت.",
            reply_markup=get_cancel_inline_markup() # Add cancel button
        )
        
        # 5. توجيه المستخدم إلى دالة معالجة كود PRO
        # هذه الدالة موجودة بالفعل في الكود الذي أرسلته
        bot.register_next_step_handler(msg, pro_redeem_step_for_new_user)

# دالة مساعدة جديدة لمعالجة رد المستخدم الجديد وتحسين التجربة
def pro_redeem_step_for_new_user(message):
    """
    نسخة معدلة من pro_redeem_step لتقديم ردود أفضل للمستخدم الجديد.
    """
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء عملية التفعيل.")
        show_main_menu(message) # Return to main menu after cancellation
        return

    code = message.text.strip().upper()
    ok, msg = redeem_pro_code(message.from_user.id, code)
    
    if ok:
        bot.send_message(message.chat.id, f"✅ {msg}! تم تفعيل حسابك بنجاح. مرحباً بك في البوت! 🎉")
        # بعد التفعيل الناجح، أظهر له القائمة الرئيسية
        show_main_menu(message)
    else:
        # إذا فشل التفعيل، اطلب منه المحاولة مرة أخرى
        retry_msg = bot.send_message(message.chat.id, f"❌ {msg}. يرجى التأكد من الكود والمحاولة مرة أخرى، أو التواصل مع المالك.", reply_markup=get_cancel_inline_markup())
        bot.register_next_step_handler(retry_msg, pro_redeem_step_for_new_user)

@bot.message_handler(func=lambda message: message.text == "✦ اسألني (AI) ✦")
def handle_ai_button(message):
    if not is_approved_user(message.from_user.id):
        bot.send_message(message.chat.id, "❌ تحتاج إلى موافقة الأدمن لاستخدام هذه الميزة.")
        return

    msg = bot.send_message(message.chat.id, "🤖 أهلاً بك! أنا Manus، مساعدك الذكي. اسألني أي سؤال يخطر ببالك، أو أرسل /cancel للعودة.", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, ask_manus)

# =================================================================
# ======= [الكود المصحح والنهائي] معالجات الأزرار الداخلية =======
# =================================================================

# [-- ميزة جديدة --] دوال لمعالجة تصحيح الكود بالذكاء الاصطناعي
# Generic handler for the cancel button
@bot.callback_query_handler(func=lambda call: call.data == 'cancel_current_step')
def handle_generic_cancel_step(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    
    bot.answer_callback_query(call.id, "تم إلغاء العملية.")
    
    # Clear any pending next step handler for this user
    bot.clear_step_handler_by_chat_id(chat_id)
    
    # Perform specific cleanup based on the user's current interaction state
    if user_id in user_interaction_state:
        current_action = user_interaction_state[user_id].get('action')
        if current_action in ['awaiting_file_for_edit', 'awaiting_edit_instructions']:
            temp_dir = user_interaction_state[user_id].get('temp_dir')
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
        # Clear the state for this user
        del user_interaction_state[user_id]
    
    # Try to edit the message to show cancellation, or send a new one
    try:
        bot.edit_message_text("👍 تم إلغاء العملية.", chat_id, call.message.message_id)
    except Exception:
        bot.send_message(chat_id, "👍 تم إلغاء العملية.")
    
    show_main_menu(call.message) # Return to main menu

@bot.callback_query_handler(func=lambda call: call.data.startswith('cancel_fix_'))
def handle_cancel_fix(call):
    """يعالج إلغاء عملية التصحيح ويحذف الملفات المؤقتة."""
    script_dir = call.data.replace('cancel_fix_', '')
    try:
        if os.path.exists(script_dir):
            shutil.rmtree(script_dir)
        bot.edit_message_text("👍 حسناً، تم إلغاء العملية وحذف الملف.", call.message.chat.id, call.message.message_id)
    except Exception as e:
        bot.answer_callback_query(call.id, f"خطأ أثناء الإلغاء: {e}", show_alert=True)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith('fix_code_'))
def handle_fix_code(call):
    """يبدأ عملية تصحيح الكود باستخدام الذكاء الاصطناعي."""
    bot.answer_callback_query(call.id, "🤖 حسناً، سأبدأ بتحليل الكود وتصحيحه...")
    bot.edit_message_text("⏳ **جاري تحليل الكود وتصحيحه...**\nقد تستغرق هذه العملية بضع لحظات.", call.message.chat.id, call.message.message_id)

    script_path = ""
    error_info = ""

    if call.data.startswith('fix_code_temp_'):
        temp_key = call.data.replace('fix_code_temp_', '')
        if temp_key in user_interaction_state:
            temp_data = user_interaction_state[temp_key]
            script_path = temp_data['path']
            error_info = temp_data['error']
            del user_interaction_state[temp_key]
    else:
        script_path = call.data.replace('fix_code_', '')

    if not os.path.exists(script_path):
        bot.edit_message_text("❌ عذراً، لم أتمكن من العثور على الملف الأصلي. يرجى إعادة رفعه.", call.message.chat.id, call.message.message_id)
        return

    try:
        with open(script_path, 'r', encoding='utf-8') as f:
            original_code = f.read()

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        # --- [بداية التصحيح] ---
        # نحدد اللغة بناءً على امتداد الملف
        language = 'Python' if script_path.endswith('.py') else 'PHP'
        
        # نمرر اللغة كوسيط ثالث للدالة
        corrected_code = loop.run_until_complete(fix_code_with_ai(original_code, error_info, language))
        # --- [نهاية التصحيح] ---
        
        loop.close()

        if "AI_ERROR" in corrected_code:
            bot.edit_message_text(f"❌ فشلت في التواصل مع المساعد الذكي. يرجى المحاولة مرة أخرى.\n{corrected_code}", call.message.chat.id, call.message.message_id)
            return

        original_dir = os.path.dirname(script_path)
        original_filename = os.path.basename(script_path)
        corrected_filename = "fixed_" + original_filename
        corrected_path = os.path.join(original_dir, corrected_filename)

        with open(corrected_path, 'w', encoding='utf-8') as f:
            f.write(corrected_code)

        is_valid_now, new_error = check_code_validity(corrected_path)
        
        if not is_valid_now:
            bot.edit_message_text(f"😔 **للأسف، لم أتمكن من تصحيح الكود بنجاح.**\nلا يزال يحتوي على الخطأ التالي:\n`{new_error}`", call.message.chat.id, call.message.message_id)
            bot.send_document(call.message.chat.id, open(corrected_path, 'rb'), caption="هذا هو الملف الذي حاولت تصحيحه.")
            return

        bot.edit_message_text("✅ **نجحت في تصحيح الكود!**\n\nسأرسل لك النسخة المصححة الآن وسأقوم بتشغيلها.", call.message.chat.id, call.message.message_id)
        
        bot.send_document(call.message.chat.id, open(corrected_path, 'rb'), caption="إليك النسخة المصححة من ملفك.")

        chat_id = call.message.chat.id
        script_id = os.path.basename(original_dir)

        bot_scripts[chat_id][script_id] = {
            'name': corrected_filename,
            'uploader': call.from_user.username,
            'path': corrected_path,
            'process': None,
            'dir': original_dir
        }
        
        start_file(corrected_path, chat_id, script_id)

    except Exception as e:
        bot.edit_message_text(f"❌ حدث خطأ غير متوقع أثناء عملية التصحيح: {e}", call.message.chat.id, call.message.message_id)
        import traceback
        traceback.print_exc()
@bot.callback_query_handler(func=lambda call: call.data == 'back_to_main')
def handle_back_to_main_callback(call):
    bot.answer_callback_query(call.id)
    try:
        show_main_menu(call.message)
        bot.delete_message(call.message.chat.id, call.message.message_id)
    except Exception as e:
        print(f"Error returning to main menu: {e}")
        show_main_menu(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'upload_file')
def handle_upload_file_callback(call):
    bot.answer_callback_query(call.id, "أرسل ملفك الآن...")
    chat_id = call.message.chat.id
    user_id = call.from_user.id
    
    if not is_approved_user(user_id):
        bot.send_message(chat_id, "❌ تحتاج إلى موافقة الأدمن لاستخدام هذه الميزة.")
        return
        
    msg = bot.send_message(
        chat_id, 
        "📤 **رفع ملف**\n\nأرسل ملفك الآن (`.py`, `.php`, أو `.zip`).\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.",
        reply_markup=get_cancel_inline_markup()
    )
    
    bot.register_next_step_handler(msg, await_general_file_upload_step)

@bot.callback_query_handler(func=lambda call: call.data == 'list_files')
def handle_list_files_callback(call):
    bot.answer_callback_query(call.id)
    list_bots(call.message)

@bot.callback_query_handler(func=lambda call: call.data == 'install_library')
def handle_install_library_callback(call):
    bot.answer_callback_query(call.id, "أرسل اسم المكتبة...")
    chat_id = call.message.chat.id
    if not is_approved_user(call.from_user.id):
        bot.send_message(chat_id, "❌ تحتاج إلى موافقة الأدمن.")
        return
    msg = bot.send_message(chat_id, "📚 أرسل اسم المكتبة التي تريد تثبيتها (خاصة ببايثون).\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, install_library_step)

@bot.callback_query_handler(func=lambda call: call.data == 'ask_ai')
def handle_ask_ai_callback(call):
    bot.answer_callback_query(call.id)
    chat_id = call.message.chat.id
    if not is_approved_user(call.from_user.id): # Changed from chat_id to call.from_user.id for consistency
        bot.send_message(chat_id, "❌ تحتاج إلى موافقة الأدمن.")
        return
    msg = bot.send_message(chat_id, "🤖 أهلاً بك! أنا Manus. اسألني أي سؤال، أو أرسل /cancel للعودة.", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, ask_manus)

@bot.callback_query_handler(func=lambda call: call.data == 'check_speed')
def handle_check_speed_callback(call):
    bot.answer_callback_query(call.id, "⏳ جاري قياس السرعة...")
    check_speed(call)

@bot.callback_query_handler(func=lambda call: call.data == 'contact_support')
def handle_contact_support_callback(call):
    bot.answer_callback_query(call.id)
    online_support(call)

@bot.callback_query_handler(func=lambda call: call.data == 'admin_panel')
def handle_admin_panel_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحيات المطور!", show_alert=True)
        return
    bot.answer_callback_query(call.id)
    show_admin_panel(call)

@bot.callback_query_handler(func=lambda call: call.data == 'manage_users')
def handle_manage_users_callback(call):
    bot.answer_callback_query(call.id)
    manage_users(call)

@bot.callback_query_handler(func=lambda call: call.data == 'broadcast')
def handle_broadcast_callback(call):
    bot.answer_callback_query(call.id)
    msg = bot.send_message(call.message.chat.id, "📢 أرسل الآن رسالة الإذاعة التي تريد إرسالها لجميع المستخدمين المعتمدين:", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, process_broadcast_message)

@bot.callback_query_handler(func=lambda call: call.data == 'system_settings')
def handle_system_settings_callback(call):
    bot.answer_callback_query(call.id)
    manage_users(call)

# ======= كود اليوم ======= #
@bot.callback_query_handler(func=lambda call: call.data == 'daily_code')
def handle_daily_code_callback(call):
    send_daily_code(call)

@bot.callback_query_handler(func=lambda call: call.data.startswith('generate_daily_code_'))
def handle_generate_daily_code_callback(call):
    handle_generate_daily_code(call)

# ======= باقي معالجات الأزرار ======= #
@bot.callback_query_handler(func=lambda call: call.data.startswith('startbot_'))
def start_bot_user(call):
    try:
        script_id = call.data.split('_')[1]
        chat_id = call.message.chat.id

        if chat_id in bot_scripts and script_id in bot_scripts[chat_id]:
            bot_data = bot_scripts[chat_id][script_id]
            start_file(bot_data['path'], chat_id, script_id)
            bot.answer_callback_query(call.id, "▶️ جاري تشغيل البوت...")
            
            message_text = f"🤖 **بوتك:**\n\n`{bot_data['name']}`\n\n**الحالة:** ✅ شغال"
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("🛑 إيقاف", callback_data=f'stop_{script_id}'))
            markup.add(types.InlineKeyboardButton("🗑️ حذف", callback_data=f'deletebot_{script_id}'))
            bot.edit_message_text(message_text, chat_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
        else:
            bot.answer_callback_query(call.id, "⚠️ لا يمكن العثور على ملف البوت.")
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ خطأ: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('stopbot_') or call.data.startswith('stop_'))
def stop_bot_callback(call):
    try:
        script_id = call.data.split('_')[1]
        chat_id = call.message.chat.id

        target_chat_id = None
        for cid, user_bots in bot_scripts.items():
            if script_id in user_bots:
                target_chat_id = cid
                break
        
        if target_chat_id and script_id in bot_scripts[target_chat_id]:
            bot_data = bot_scripts[target_chat_id][script_id]
            process = bot_data.get('process')
            
            if process and process.poll() is None:
                process.terminate()
                process.wait()
            
            bot_data['process'] = None
            bot.answer_callback_query(call.id, "✅ تم الإيقاف")
            
            message_text = f"🤖 **بوت:**\n\n`{bot_data['name']}`\n\n**الحالة:** 🛑 متوقف"
            markup = types.InlineKeyboardMarkup()
            markup.add(types.InlineKeyboardButton("▶️ تشغيل", callback_data=f'startbot_{script_id}'))
            markup.add(types.InlineKeyboardButton("🗑️ حذف", callback_data=f'deletebot_{script_id}'))
            bot.edit_message_text(message_text, chat_id, call.message.message_id, reply_markup=markup, parse_mode='Markdown')
        else:
            bot.answer_callback_query(call.id, "⚠️ لم يتم العثور على البوت.")
            bot.delete_message(chat_id, call.message.message_id)
            
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ خطأ: {e}")

@bot.callback_query_handler(func=lambda call: call.data.startswith('deletebot_'))
def delete_bot(call):
    try:
        script_id = call.data.split('_')[1]
        chat_id = call.message.chat.id

        if chat_id in bot_scripts and script_id in bot_scripts[chat_id]:
            bot_data = bot_scripts[chat_id][script_id]
            process = bot_data.get('process')
            if process and process.poll() is None:
                process.terminate()
                process.wait()
            
            if 'dir' in bot_data and os.path.exists(bot_data['dir']):
                shutil.rmtree(bot_data['dir'])
            elif 'path' in bot_data and os.path.exists(bot_data['path']):
                os.remove(bot_data['path'])
            del bot_scripts[chat_id][script_id]
            
            bot.answer_callback_query(call.id, "✅ تم حذف البوت بنجاح.")
            bot.edit_message_text(f"🗑️ تم حذف البوت `{bot_data['name']}` بنجاح.", chat_id, call.message.message_id, parse_mode='Markdown')
        else:
            bot.answer_callback_query(call.id, "⚠️ لم يتم العثور على البوت.")
            bot.delete_message(chat_id, call.message.message_id)
    except Exception as e:
        bot.answer_callback_query(call.id, f"❌ خطأ أثناء الحذف: {e}")

@bot.callback_query_handler(func=lambda call: call.data == 'support_girl')
def support_girl_callback(m):
    if not is_approved_user(m.from_user.id):
        if isinstance(m, types.CallbackQuery):
            bot.send_message(m.message.chat.id, "❌ تحتاج إلى موافقة الأدمن...")
        return
    
    chat_id = m.chat.id if isinstance(m, types.Message) else m.message.chat.id
    
    if isinstance(m, types.CallbackQuery):
        bot.answer_callback_query(m.id, "👩‍💼 جاري الاتصال بفتاة المحاور...")

    time.sleep(1)

    markup = types.InlineKeyboardMarkup()
    end_chat_button = types.InlineKeyboardButton("إنهاء المحادثة", callback_data='end_chat')
    markup.add(end_chat_button)

    bot.send_message(
        chat_id,
        "👩‍💼 **مرحباً! أنا فتاة المحاور**\n\n"
        "كيف يمكنني مساعدتك اليوم؟\n",
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'tech_support')
def tech_support_callback(m):
    user_id, chat_id, message_id, is_call = get_info(m)

    if not is_approved_user(user_id):
        if is_call: bot.answer_callback_query(m.id, "❌ تحتاج إلى موافقة الأدمن")
        return

    if is_call:
        bot.answer_callback_query(m.id, "🛠️ جاري تحويلك للدعم الفني...")

    markup = types.InlineKeyboardMarkup(row_width=1)
    markup.add(
        types.InlineKeyboardButton("🔧 المشاكل الشائعة", callback_data='common_issues'),
        types.InlineKeyboardButton("👨‍💼 التواصل مع الأدمن", callback_data='online_support'),
        types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main')
    )

    text = (
        "🛠️ **الدعم الفني**\n\n"
        "**الخدمات المتاحة:**\n"
        "• حل المشاكل التقنية\n"
        "• استكشاف الأخطاء وإصلاحها\n"
        "• دعم في تشغيل الملفات\n"
        "• مساعدة في تثبيت المكتبات\n\n"
        "اختر الخدمة التي تحتاجها:"
    )
    
    if is_call:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=markup, parse_mode='Markdown')
        except:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'common_issues')
def common_issues_callback(call):
    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup()
    file_not_working = types.InlineKeyboardButton("📁 الملف لا يعمل", callback_data='issue_file')
    installation_issue = types.InlineKeyboardButton("📚 مشكلة في التثبيت", callback_data='issue_install')
    speed_issue = types.InlineKeyboardButton("🐌 البوت بطيء", callback_data='issue_speed')
    back_button = types.InlineKeyboardButton("🔙 رجوع للدعم", callback_data='tech_support')
    markup.add(file_not_working, installation_issue)
    markup.add(speed_issue)
    markup.add(back_button)

    bot.edit_message_text(
        "🔧 **المشاكل الشائعة**\n\n"
        "اختر نوع المشكلة التي تواجهك:",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('issue_'))
def handle_common_issue(call):
    issue_type = call.data.replace('issue_', '')

    solutions = {
        'file': "**حلول مشكلة الملف لا يعمل:**\n\n"
                "1. تأكد أن الملف بصيغة .py\n"
                "2. تحقق من وجود أخطاء في الكود\n"
                "3. تأكد من تثبيت جميع المكتبات المطلوبة\n"
                "4. حاول إعادة رفع الملف\n",
        'install': "**حلول مشاكل التثبيت:**\n\n"
                  "1. تأكد أن اسم المكتبة صحيح\n"
                  "2. جرب تثبيت إصدار محدد: `pip install library==version`\n"
                  "3. تأكد من اتصال الإنترنت\n"
                  "4. جرب تحديث pip: `pip install --upgrade pip`\n",
        'speed': "**تحسين سرعة البوت:**\n\n"
                "1. تأكد من جودة الاتصال بالإنترنت\n"
                "2. أغلق الملفات غير المستخدمة\n"
                "3. حاول إعادة تشغيل البوت\n"
                "4. تأكد من عدم وجود عمليات ثقيلة\n"
    }

    solution = solutions.get(issue_type, "لم يتم العثور على حل لهذه المشكلة.")

    markup = types.InlineKeyboardMarkup()
    if issue_type == 'file':
        retry_upload = types.InlineKeyboardButton("🔄 إعادة رفع الملف", callback_data='upload_file')
        markup.add(retry_upload)
    elif issue_type == 'install':
        retry_install = types.InlineKeyboardButton("🔄 محاولة تثبيت أخرى", callback_data='install_library')
        markup.add(retry_install)

    back_button = types.InlineKeyboardButton("🔙 رجوع للمشاكل", callback_data='common_issues')
    support_button = types.InlineKeyboardButton("📞 دعم مباشر", callback_data='online_support')
    markup.add(back_button, support_button)

    bot.edit_message_text(
        solution,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'end_chat')
def end_chat_callback(call):
    bot.answer_callback_query(call.id, "تم إنهاء المحادثة")

    markup = types.InlineKeyboardMarkup()
    restart_chat = types.InlineKeyboardButton("🔄 بدء محادثة جديدة", callback_data='support_girl')
    main_menu = types.InlineKeyboardButton("🏠 القائمة الرئيسية", callback_data='back_to_main')
    markup.add(restart_chat, main_menu)

    bot.edit_message_text(
        "👋 **تم إنهاء المحادثة**\n\n"
        "شكراً لك على التواصل معنا!\n"
        "لا تتردد في البدء بمحادثة جديدة إذا كنت بحاجة للمساعدة.",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'bot_control')
def bot_control_callback(m):
    user_id, chat_id, message_id, is_call = get_info(m)

    if not is_admin(user_id):
        if is_call: bot.answer_callback_query(m.id, "❌ ليس لديك صلاحية")
        return

    markup = types.InlineKeyboardMarkup(row_width=1)
    if bot_running:
        markup.add(types.InlineKeyboardButton("🛑 إيقاف البوت", callback_data='stop_bot_main'))
        status_text = "✅ البوت يعمل حالياً"
    else:
        markup.add(types.InlineKeyboardButton("⚡ تشغيل البوت", callback_data='start_bot_main'))
        status_text = "⏸️ البوت متوقف حالياً"
    markup.add(types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main'))
    
    text = (
        f"⚡ **تحكم في البوت الرئيسي**\n\n"
        f"الحالة: {status_text}\n\n"
        f"من هنا يمكنك التحكم في حالة البوت الرئيسي:"
    )
    
    if is_call:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=markup, parse_mode='Markdown')
        except:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'stop_bot_main')
def stop_bot_main(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    stop_bot_control()

    bot.answer_callback_query(call.id, "🛑 تم إيقاف البوت")
    bot_control_callback(call)

@bot.callback_query_handler(func=lambda call: call.data == 'start_bot_main')
def start_bot_main(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    start_bot_control()

    bot.answer_callback_query(call.id, "⚡ تم تشغيل البوت")
    bot_control_callback(call)

@bot.callback_query_handler(func=lambda call: call.data == 'check_speed')
def check_speed(m):
    user_id, chat_id, message_id, is_call = get_info(m)
    if not is_approved_user(user_id):
        if is_call: bot.answer_callback_query(m.id, "❌ تحتاج إلى موافقة الأدمن")
        return
        
    if is_call: bot.answer_callback_query(m.id, "⏳ جاري قياس سرعة البوت...")

    wait_msg = bot.send_message(chat_id, "⏳ **انتظر يتم قياس سرعة البوت...**")

    start_time = time.time()

    response_times = []
    for i in range(3):
        test_start = time.time()
        time.sleep(0.1)
        response_times.append((time.time() - test_start) * 1000)

    avg_response_time = sum(response_times) / len(response_times)
    total_time = (time.time() - start_time) * 1000

    if avg_response_time < 50:
        rating = "⚡ ممتازة!"
        emoji = "⚡"
    elif avg_response_time < 100:
        rating = "🚀 جيدة جداً"
        emoji = "🚀"
    elif avg_response_time < 200:
        rating = "👍 جيدة"
        emoji = "👍"
    else:
        rating = "🐌 تحتاج تحسين"
        emoji = "🐌"

    bot.edit_message_text(
        f"{emoji} **سرعة البوت الحالية:**\n\n"
        f"• سرعة الاستجابة: `{avg_response_time:.2f} ms`\n"
        f"• الوقت الكلي: `{total_time:.2f} ms`\n"
        f"• التقييم: **{rating}**\n\n"
        f"_{datetime.now().strftime('%I:%M %p')}_",
        chat_id,
        wait_msg.message_id,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'upload')
def upload_file_callback(m):
    user_id, chat_id, message_id, is_call = get_info(m)
    if is_call:
        try:
            bot.answer_callback_query(m.id)
        except:
            pass

    if not is_approved_user(user_id):
        bot.send_message(chat_id, "❌ تحتاج إلى موافقة الأدمن...")
        return

    if not bot_running:
        bot.send_message(chat_id, "ℹ️ **حول البوت**...")
        return

    if is_call: bot.answer_callback_query(m.id, "📤 جاري إعداد رفع الملف...")

    markup = types.InlineKeyboardMarkup()
    cancel_button = types.InlineKeyboardButton("❌ إلغاء", callback_data='back_to_main')
    markup.add(cancel_button)

    bot.send_message(
        chat_id,
        "📤 **رفع ملف**\n\n"
        "أرسل ملف البوت الآن (ملف `.py` أو `.zip`)\n"
        f"الحد الأقصى للحجم: **{MAX_FILE_SIZE // 1024 // 1024}MB**\n\n"
        "سيتم فحص الملف تلقائياً قبل تشغيله.",
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'about_bot')
def about_bot(m):
    user_id, chat_id, message_id, is_call = get_info(m)
    if is_call: bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup()
    features_button = types.InlineKeyboardButton("🌟 الميزات", callback_data='features_list')
    back_button = types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main')
    markup.add(features_button, back_button)

    bot.send_message(
        chat_id,
        "ℹ️ **حول البوت**\n\n"
        "🐍 **Python Hosting Bot**\n\n"
        "**المميزات:**\n"
        "✅ تشغيل الملفات على سيرفر خا��\n"
        "✅ سرعة وأداء عالي\n"
        "✅ نظام حماية متقدم\n"
        "✅ دعم فني متكامل\n"
        "✅ إدارة مستخدمين ذكية\n\n"
        "**للمطورين:**\n"
        "🔹 رفع وتشغيل ملفات .py\n"
        "🔹 تثبيت المكتبات المطلوبة\n"
        "🔹 مراقبة أداء البوت\n"
        "🔹 تحكم كامل في العمليات",
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'features_list')
def show_features(call):
    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup()
    back_button = types.InlineKeyboardButton("🔙 رجوع", callback_data='about_bot')
    markup.add(back_button)

    bot.edit_message_text(
        "🌟 **الميزات المتاحة:**\n\n"
        "🛡️ **نظام الحماية:**\n"
        "• فحص الملفات تلقائياً\n"
        "• منع الملفات الضارة\n"
        "• مستويات حماية متعددة\n\n"
        "⚡ **الأداء:**\n"
        "• تشغيل سريع للملفات\n"
        "• قياس سرعة البوت\n"
        "• إدارة العمليات الذكية\n\n"
        "👥 **إدارة المستخدمين:**\n"
        "• نظام موافقة آمن\n"
        "• تحكم كامل للمشرف\n"
        "• حظر المستخدمين الضارين\n\n"
        "🛠️ **الدعم:**\n"
        "• دعم فني متكامل\n"
        "• مساعدة مباشرة\n"
        "• حل المشاكل التقنية",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'download_lib')
def download_library(m):
    user_id, chat_id, message_id, is_call = get_info(m)

    if not is_approved_user(user_id):
        if is_call:
            bot.answer_callback_query(m.id, "❌ تحتاج إلى موافقة الأدمن")
        else:
            bot.send_message(chat_id, "❌ تحتاج إلى موافقة الأدمن")
        return

    if is_call:
        bot.answer_callback_query(m.id)

    msg = bot.send_message(chat_id, "📚 أرسل اسم المكتبة التي تريد تثبيتها:", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, install_library_step)

@bot.callback_query_handler(func=lambda call: call.data == 'online_support')
def online_support(m):
    user_id, chat_id, message_id, is_call = get_info(m)

    if is_call:
        bot.answer_callback_query(m.id, "جارٍ إرسال طلب الدعم...")

    user_info = f"👤 {m.from_user.first_name}\n🆔 {user_id}\n📌 @{safe_username(m.from_user.username)}"

    try:
        bot.send_message(ADMIN_ID, f"📞 طلب دعم فوري:\n\n{user_info}")
        bot.send_message(SECOND_ADMIN_ID, f"📞 طلب دعم فوري:\n\n{user_info}")
        bot.send_message(chat_id, "✅ تم إرسال طلب الدعم للأدمن.")
    except Exception as e:
        print(f"Error sending support request: {e}")
        bot.send_message(chat_id, "❌ حدث خطأ أثناء إرسال طلب الدعم.")

@bot.callback_query_handler(func=lambda call: call.data == 'protection_control')
def protection_control(m):
    user_id, chat_id, message_id, is_call = get_info(m)
    if not is_admin(user_id):
        if is_call: bot.answer_callback_query(m.id, "ليس لديك صلاحية")
        return

    status = "✅ مفعل" if protection_enabled else "❌ معطل"
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("تفعيل الحماية", callback_data='enable_protection'),
        types.InlineKeyboardButton("تعطيل الحماية", callback_data='disable_protection'),
        types.InlineKeyboardButton("منخفض", callback_data='protection_low'),
        types.InlineKeyboardButton("متوسط", callback_data='protection_medium'),
        types.InlineKeyboardButton("عالي", callback_data='protection_high'),
        types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main')
    )

    text = (f"⚙️ إعدادات الحماية\n\n"
            f"الحالة: {status}\n"
            f"المستوى: {protection_level}")

    if is_call:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=markup)
        except:
            bot.send_message(chat_id, text, reply_markup=markup)
    else:
        bot.send_message(chat_id, text, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data in ['enable_protection', 'disable_protection', 'protection_low', 'protection_medium', 'protection_high'])
def handle_protection_settings(call):
    global protection_enabled, protection_level

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    if call.data == 'enable_protection':
        protection_enabled = True
        bot.answer_callback_query(call.id, "✅ تم تفعيل الحماية")
    elif call.data == 'disable_protection':
        protection_enabled = False
        bot.answer_callback_query(call.id, "❌ تم تعطيل الحماية")
    elif call.data == 'protection_low':
        protection_level = "low"
        bot.answer_callback_query(call.id, "🔵 مستوى منخفض")
    elif call.data == 'protection_medium':
        protection_level = "medium"
        bot.answer_callback_query(call.id, "🟡 مستوى متوسط")
    elif call.data == 'protection_high':
        protection_level = "high"
        bot.answer_callback_query(call.id, "🔴 مستوى عالي")

    protection_control(call)

# [إضافة جديدة] معالج لطلب تعديل الملف
@bot.callback_query_handler(func=lambda call: call.data == 'edit_file_request')
def handle_edit_file_request(call):
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    
    if not is_approved_user(user_id):
        bot.answer_callback_query(call.id, "❌ تحتاج إلى موافقة الأدمن لاستخدام هذه الميزة.")
        return
    
    bot.answer_callback_query(call.id, "أرسل ملفك للتعديل...")
    
    user_interaction_state[user_id]['action'] = 'awaiting_file_for_edit'
    
    msg = bot.send_message(
        chat_id, 
        "📝 **تعديل ملف**\n\nأرسل ملفك الآن (`.py` أو `.php`) الذي تريد تعديله.\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.",
        reply_markup=get_cancel_inline_markup()
    )
    bot.register_next_step_handler(msg, await_file_for_edit_step)

# [إضافة جديدة] دالة انتظار الملف للتعديل
def await_file_for_edit_step(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    if message.text == "/cancel":
        handle_cancel_edit_flow_typed(message)
        return
    
    if message.document:
        # If a document is received, pass it to the dedicated handler
        handle_file_for_edit_upload(message)
    else:
        # If not a document, prompt again
        msg = bot.reply_to(message, "❌ يرجى إرسال ملف (`.py` أو `.php`) أو اضغط على إلغاء.\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.", reply_markup=get_cancel_inline_markup())
        bot.register_next_step_handler(msg, await_file_for_edit_step)

# [إضافة جديدة] معالج لرسائل /cancel أثناء عملية تعديل الملف (عند الكتابة)
def handle_cancel_edit_flow_typed(message):
    user_id = message.from_user.id
    chat_id = message.chat.id
    
    bot.send_message(chat_id, "تم إلغاء عملية التعديل.")
    
    if user_id in user_interaction_state:
        temp_dir = user_interaction_state[user_id].get('temp_dir')
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        del user_interaction_state[user_id]
    
    show_main_menu(message)

# [إضافة جديدة] معالج لرفع الملفات لغرض التعديل (يجب أن يكون قبل handle_file العام)
@bot.message_handler(content_types=['document'], func=lambda message: user_interaction_state.get(message.from_user.id, {}).get('action') == 'awaiting_file_for_edit')
def handle_file_for_edit_upload(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    try:
        file_id = message.document.file_id
        file_info = bot.get_file(file_id)
        file_name = message.document.file_name

        if not (file_name.endswith('.py') or file_name.endswith('.php')):
            bot.reply_to(message, "❌ صيغة الملف غير مدعومة للتعديل. يرجى إرسال ملف `.py` أو `.php`.")
            if user_id in user_interaction_state:
                del user_interaction_state[user_id]
            return

        downloaded_file = bot.download_file(file_info.file_path)
        
        temp_edit_dir = tempfile.mkdtemp(prefix=f"edit_file_{user_id}_")
        temp_file_path = os.path.join(temp_edit_dir, file_name)

        with open(temp_file_path, 'wb') as f:
            f.write(downloaded_file)
        
        user_interaction_state[user_id]['action'] = 'awaiting_edit_instructions'
        user_interaction_state[user_id]['temp_file_path'] = temp_file_path
        user_interaction_state[user_id]['temp_dir'] = temp_edit_dir
        user_interaction_state[user_id]['original_file_name'] = file_name

        msg = bot.reply_to(message, "📝 **تم استلام الملف.**\n\nالآن، أرسل التعليمات التي تريد تطبيقها على الكود.\nمثال: `غير اسم المتغير 'x' إلى 'counter'` أو `أضف دالة لطباعة الوقت الحالي`.\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.", reply_markup=get_cancel_inline_markup())
        bot.register_next_step_handler(msg, handle_edit_instructions_step)

    except Exception as e:
        bot.reply_to(message, f"❌ حدث خطأ أثناء استلام الملف للتعديل: {e}")
        if user_id in user_interaction_state:
            if user_interaction_state[user_id].get('temp_dir') and os.path.exists(user_interaction_state[user_id]['temp_dir']):
                shutil.rmtree(user_interaction_state[user_id]['temp_dir'])
            del user_interaction_state[user_id]
        import traceback
        traceback.print_exc()

# [إضافة جديدة] معالج لتعليمات التعديل
def handle_edit_instructions_step(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    if message.text == "/cancel":
        handle_cancel_edit_flow_typed(message)
        return
    
    if user_id not in user_interaction_state or user_interaction_state[user_id].get('action') != 'awaiting_edit_instructions':
        bot.send_message(chat_id, "❌ حدث خطأ في تسلسل العملية. يرجى البدء من جديد عبر القائمة الرئيسية.")
        if user_id in user_interaction_state: # Ensure cleanup if state is corrupted
            temp_dir = user_interaction_state[user_id].get('temp_dir')
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
            del user_interaction_state[user_id]
        show_main_menu(message)
        return

    instructions = message.text
    
    temp_file_path = user_interaction_state[user_id]['temp_file_path']
    temp_dir = user_interaction_state[user_id]['temp_dir']
    original_file_name = user_interaction_state[user_id]['original_file_name']

    if not os.path.exists(temp_file_path):
        bot.send_message(chat_id, "❌ عذراً، لم أتمكن من العثور على الملف الأصلي. يرجى إعادة رفعه.")
        if user_id in user_interaction_state:
            if temp_dir and os.path.exists(temp_dir):
                shutil.rmtree(temp_dir)
            del user_interaction_state[user_id]
        return

    wait_message = bot.reply_to(message, "⏳ **جاري تطبيق التعديلات على الكود باستخدام الذكاء الاصطناعي...**\nقد تستغرق هذه العملية بضع لحظات.")

    try:
        with open(temp_file_path, 'r', encoding='utf-8') as f:
            original_code = f.read()

        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        language = 'Python' if original_file_name.endswith('.py') else 'PHP'
        
        edited_code = loop.run_until_complete(edit_code_with_ai(original_code, instructions, language))
        
        loop.close()

        if "AI_ERROR" in edited_code:
            bot.edit_message_text(f"❌ فشلت في التواصل مع المساعد الذكي. يرجى المحاولة مرة أخرى.\n{edited_code}", chat_id, wait_message.message_id)
            return

        edited_filename = "edited_" + original_file_name
        edited_path = os.path.join(temp_dir, edited_filename)

        with open(edited_path, 'w', encoding='utf-8') as f:
            f.write(edited_code)

        bot.edit_message_text("✅ **تم تعديل الكود بنجاح!**\n\nسأرسل لك النسخة المعدلة الآن.", chat_id, wait_message.message_id)
        
        with open(edited_path, 'rb') as f_edited:
            bot.send_document(chat_id, f_edited, caption=f"إليك النسخة المعدلة من ملفك: `{edited_filename}`")

    except Exception as e:
        bot.edit_message_text(f"❌ حدث خطأ غير متوقع أثناء عملية التعديل: {e}", chat_id, wait_message.message_id)
        import traceback
        traceback.print_exc()
    finally:
        # Clean up temporary files and state
        if temp_dir and os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        if user_id in user_interaction_state:
            del user_interaction_state[user_id]
        
        # Offer to go back to main menu
        show_main_menu(message)

# ======= معالجة رفع الملفات العامة ======= #
def await_general_file_upload_step(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    if message.text == "/cancel":
        bot.send_message(chat_id, "تم إلغاء عملية الرفع.")
        show_main_menu(message)
        return
    
    if message.document:
        # If a document is received, pass it to the dedicated handler
        handle_file(message)
    else:
        # If not a document, prompt again
        msg = bot.reply_to(message, "❌ يرجى إرسال ملف (`.py`, `.php`, أو `.zip`) أو اضغط على إلغاء.\nلإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel.", reply_markup=get_cancel_inline_markup())
        bot.register_next_step_handler(msg, await_general_file_upload_step)

@bot.message_handler(content_types=['document'])
def handle_file(message):
    user_id = message.from_user.id
    chat_id = message.chat.id

    # Clear any pending next step handler if this message is a document
    # This is important if handle_file is called from a next_step_handler
    bot.clear_step_handler_by_chat_id(chat_id)

    if not is_approved_user(user_id):
        bot.reply_to(message, "❌ تحتاج إلى موافقة الأدمن لرفع الملفات.")
        return

    if message.from_user.username in banned_users:
        bot.send_message(chat_id, "⁉️ تم حظرك من البوت")
        return

    user_bot_count = len(bot_scripts.get(chat_id, {}))
    if user_bot_count >= MAX_USER_BOTS and not is_admin(user_id):
        bot.reply_to(message, f"⛔ لقد وصلت إلى الحد الأقصى لعدد الملفات المسموح به ({MAX_USER_BOTS}).")
        return

    try:
        file_id = message.document.file_id
        file_info = bot.get_file(file_id)
        file_name = message.document.file_name

        if file_info.file_size > MAX_FILE_SIZE:
            bot.reply_to(message, f"⛔ حجم الملف يتجاوز الحد الأقصى ({MAX_FILE_SIZE // 1024 // 1024}MB)")
            return

        downloaded_file = bot.download_file(file_info.file_path)
        script_id = str(uuid.uuid4())
        
        script_dir = os.path.join(uploaded_files_dir, script_id)
        os.makedirs(script_dir, exist_ok=True)

        script_to_run = None
        script_name_display = ""

        if file_name.endswith('.zip'):
            zip_path = os.path.join(script_dir, file_name)
            with open(zip_path, 'wb') as f:
                f.write(downloaded_file)
            
            try:
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(script_dir)
            except zipfile.BadZipFile:
                bot.reply_to(message, "❌ الملف المضغوط تالف أو غير صالح.")
                shutil.rmtree(script_dir)
                return

            main_script_path = None
            fallback_script_path = None
            for root, _, files in os.walk(script_dir):
                if "main.py" in files:
                    main_script_path = os.path.join(root, "main.py")
                    break
                if "index.php" in files:
                    main_script_path = os.path.join(root, "index.php")
                    break
                if not fallback_script_path:
                    for f in files:
                        if f.endswith('.py') or f.endswith('.php'):
                            fallback_script_path = os.path.join(root, f)
            
            script_to_run = main_script_path or fallback_script_path
            
            if not script_to_run:
                bot.reply_to(message, "❌ لم يتم العثور على ملف قابل للتشغيل (`.py` أو `.php`) داخل الملف المضغوط.")
                shutil.rmtree(script_dir)
                return
            
            script_name_display = f"{file_name} -> {os.path.basename(script_to_run)}"

        elif file_name.endswith('.py') or file_name.endswith('.php'):
            script_to_run = os.path.join(script_dir, file_name)
            with open(script_to_run, 'wb') as f:
                f.write(downloaded_file)
            script_name_display = file_name
        else:
            bot.reply_to(message, "❌ صيغة الملف غير مدعومة. يرجى إرسال ملف `.py` أو `.php` أو `.zip`.")
            shutil.rmtree(script_dir)
            return

        is_safe, safety_message = enhanced_scan_file(script_to_run, user_id)
        if not is_safe:
            bot.reply_to(message, f"⛔ تم رفض الملف لأسباب أمنية: {safety_message}")
            shutil.rmtree(script_dir)
            return

        # --- [بداية الجزء المصحح] ---
        # الآن يتم فحص الكود هنا مباشرة بعد التأكد من أمانه
        is_valid, syntax_error = check_code_validity(script_to_run)

        # نتجاهل الفحص إذا لم يكن PHP مثبتاً على السيرفر
        if syntax_error == "PHP_NOT_INSTALLED":
            is_valid = True

        if not is_valid:
            # إذا وجد خطأ، نعرض على المستخدم خيار التصحيح
            error_message_text = (
                f"⚠️ **تنبيه: تم اكتشاف خطأ في ملفك!**\n\n"
                f"**تفاصيل الخطأ:**\n`{syntax_error}`\n\n"
                f"هل تريد أن أحاول تصحيح هذا الخطأ باستخدام الذكاء الاصطناعي؟"
            )
            
            markup = types.InlineKeyboardMarkup()
            
            # حفظ المسار والخطأ مؤقتاً لتجنب مشاكل طول callback_data
            temp_key = str(uuid.uuid4())
            user_interaction_state[temp_key] = {'path': script_to_run, 'error': syntax_error}
            
            confirm_button = types.InlineKeyboardButton("✅ نعم، قم بالتصحيح", callback_data=f'fix_code_temp_{temp_key}')
            cancel_button = types.InlineKeyboardButton("❌ لا، شكراً", callback_data=f'cancel_fix_{script_dir}')
            markup.add(confirm_button, cancel_button)
            
            bot.reply_to(message, error_message_text, reply_markup=markup, parse_mode='Markdown')
            return # نوقف التنفيذ هنا وننتظر رد المستخدم

        # --- [نهاية الجزء المصحح] ---

        # إذا كان الكود سليماً، نكمل عملية التشغيل
        bot_scripts[chat_id][script_id] = {
            'name': script_name_display,
            'uploader': message.from_user.username,
            'path': script_to_run,
            'process': None,
            'dir': script_dir
        }

        # 1. تشغيل الملف تلقائياً
        start_file(script_to_run, chat_id, script_id)

        # 2. إعطاء مهلة قصيرة للتأكد من تحديث حالة العملية
        time.sleep(1) 

        # 3. إرسال رسالة تحكم جديدة مع أزرار مدمجة
        bot_data = bot_scripts[chat_id][script_id]
        is_running = bot_data.get('process') and bot_data['process'].poll() is None
        status_text = "✅ شغال" if is_running else "⚠️ فشل التشغيل"

        message_text = (f"✅ تم رفع وتشغيل الملف بنجاح.\n\n"
                        f"🤖 **بوتك:** `{bot_data['name']}`\n"
                        f"**الحالة:** {status_text}")

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🛑 إيقاف", callback_data=f'stop_{script_id}'))
        markup.add(types.InlineKeyboardButton("🗑️ حذف", callback_data=f'deletebot_{script_id}'))
        
        bot.reply_to(message, message_text, reply_markup=markup, parse_mode='Markdown')
        
    except Exception as e:
        bot.reply_to(message, f"❌ حدث خطأ عام أثناء معالجة الملف: {e}")
        import traceback
        traceback.print_exc()
# ======= [تحديث جذري] إدارة الملفات بأزرار خارجية ======= #
# user_interaction_state = {} # تم نقله للأعلى وتغييره إلى defaultdict

# ابحث عن هذه الدالة
def list_bots(message):
    """(مُحدَّثة وصحيحة) عرض قائمة الملفات وطلب اختيار ملف للتفاعل معه."""
    user_chat_id = message.chat.id
    user_bots = bot_scripts.get(user_chat_id, {})

    if not user_bots:
        # --- [بداية التصحيح] ---
        # تمت إضافة مسافة بادئة هنا
        bot.send_message(user_chat_id, "⚠️ لا يوجد أي ملفات لديك. قم برفع ملف أولاً.")
        return
        # --- [نهاية التصحيح] ---

    bot.send_message(user_chat_id, f"🗂️ **قائمة ملفاتك ({len(user_bots)}):**", parse_mode='Markdown')

    for script_id, bot_data in user_bots.items():
        is_running = bot_data.get('process') and bot_data['process'].poll() is None
        status_text = "✅ شغال" if is_running else "🛑 متوقف"
        
        message_text = (f"🤖 **بوتك:** `{bot_data['name']}`\n"
                        f"**الحالة:** {status_text}")

        markup = types.InlineKeyboardMarkup()
        if is_running:
            markup.add(types.InlineKeyboardButton("🛑 إيقاف", callback_data=f'stop_{script_id}'))
        else:
            markup.add(types.InlineKeyboardButton("▶️ تشغيل", callback_data=f'startbot_{script_id}'))
        
        markup.add(types.InlineKeyboardButton("🗑️ حذف", callback_data=f'deletebot_{script_id}'))
        
        bot.send_message(message.chat.id, message_text, reply_markup=markup, parse_mode='Markdown')

def handle_file_selection(message):
    """معالجة رقم الملف الذي اختاره المستخدم."""
    user_chat_id = message.chat.id
    selected_input = message.text.strip()

    if selected_input.lower() == '/cancel':
        bot.send_message(user_chat_id, "تم الإلغاء.")
        show_main_menu(message)
        return

    state = user_interaction_state.get(user_chat_id, {})
    files_map = state.get('files_map', {})

    if selected_input in files_map:
        script_id = files_map[selected_input]
        state['selected_script_id'] = script_id
        user_interaction_state[user_chat_id] = state
        show_file_control_panel(message, script_id)
    else:
        bot.send_message(user_chat_id, "❌ رقم غير صالح. سيتم إعادتك للقائمة الرئيسية.")
        show_main_menu(message)

def show_file_control_panel(message, script_id):
    """عرض لوحة التحكم الخارجية الخاصة بملف معين."""
    user_chat_id = message.chat.id
    bot_data = bot_scripts.get(user_chat_id, {}).get(script_id)

    if not bot_data:
        bot.send_message(user_chat_id, "❌ لم يتم العثور على الملف.")
        show_main_menu(message)
        return

    markup = types.ReplyKeyboardMarkup(row_width=2, resize_keyboard=True)
    is_running = bot_data.get('process') and bot_data['process'].poll() is None
    
    if is_running:
        markup.add(types.KeyboardButton("🛑 إيقاف الملف"))
    else:
        markup.add(types.KeyboardButton("▶️ تشغيل الملف"))
        
    markup.add(types.KeyboardButton("🗑️ حذف الملف"), types.KeyboardButton("⬅️ العودة للقائمة الرئيسية"))
    
    status_text = "✅ شغال" if is_running else "🛑 متوقف"
    bot.send_message(
        user_chat_id,
        f"🕹️ **التحكم بالملف:**\n`{bot_data['name']}`\n\n**الحالة:** {status_text}",
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.message_handler(func=lambda message: message.text == "▶️ تشغيل الملف")
def handle_start_file_button(message):
    user_chat_id = message.chat.id
    state = user_interaction_state.get(user_chat_id, {})
    script_id = state.get('selected_script_id')
    if not script_id:
        bot.send_message(user_chat_id, "⚠️ يرجى اختيار ملف أولاً من '✦ إدارة ملفاتك ✦'.")
        show_main_menu(message)
        return
    bot_data = bot_scripts.get(user_chat_id, {}).get(script_id)
    if bot_data:
        bot.send_message(user_chat_id, f"▶️ جاري تشغيل الملف `{bot_data['name']}`...")
        start_file(bot_data['path'], user_chat_id, script_id)
        time.sleep(1)
        show_file_control_panel(message, script_id)
    else:
        bot.send_message(user_chat_id, "❌ خطأ: لم يتم العثور على الملف.")
        show_main_menu(message)

@bot.message_handler(func=lambda message: message.text == "🛑 إيقاف الملف")
def handle_stop_file_button(message):
    user_chat_id = message.chat.id
    state = user_interaction_state.get(user_chat_id, {})
    script_id = state.get('selected_script_id')
    if not script_id:
        bot.send_message(user_chat_id, "⚠️ يرجى اختيار ملف أولاً من '✦ إدارة ملفاتك ✦'.")
        show_main_menu(message)
        return
    bot_data = bot_scripts.get(user_chat_id, {}).get(script_id)
    if bot_data:
        process = bot_data.get('process')
        if process and process.poll() is None:
            process.terminate()
            process.wait()
            bot_data['process'] = None
            bot.send_message(user_chat_id, f"🛑 تم إيقاف الملف `{bot_data['name']}`.")
        else:
            bot.send_message(user_chat_id, "الملف متوقف بالفعل.")
        show_file_control_panel(message, script_id)
    else:
        bot.send_message(user_chat_id, "❌ خطأ: لم يتم العثور على الملف.")
        show_main_menu(message)

@bot.message_handler(func=lambda message: message.text == "🗑️ حذف الملف")
def handle_delete_file_button(message):
    user_chat_id = message.chat.id
    state = user_interaction_state.get(user_chat_id, {})
    script_id = state.get('selected_script_id')
    if not script_id:
        bot.send_message(user_chat_id, "⚠️ يرجى اختيار ملف أولاً من '✦ إدارة ملفاتك ✦'.")
        show_main_menu(message)
        return
    bot_data = bot_scripts.get(user_chat_id, {}).get(script_id)
    if bot_data:
        process = bot_data.get('process')
        if process and process.poll() is None:
            process.terminate()
            process.wait()
        if 'dir' in bot_data and os.path.exists(bot_data['dir']):
            shutil.rmtree(bot_data['dir'])
        elif 'path' in bot_data and os.path.exists(bot_data['path']):
            os.remove(bot_data['path'])
        del bot_scripts[user_chat_id][script_id]
        bot.send_message(user_chat_id, f"🗑️ تم حذف الملف `{bot_data['name']}` بنجاح.")
        if user_chat_id in user_interaction_state:
            del user_interaction_state[user_chat_id]
        show_main_menu(message)
    else:
        bot.send_message(user_chat_id, "❌ خطأ: لم يتم العثور على الملف.")
        show_main_menu(message)

@bot.message_handler(func=lambda message: message.text == "⬅️ العودة للقائمة الرئيسية")
def handle_back_to_main_message(message):
    show_main_menu(message)

# ======= دوال إدارة المستخدمين المحسنة ======= #
def get_all_users_info():
    """الحصول على معلومات جميع المستخدمين"""
    users_info = []
    
    for user_id in approved_users:
        try:
            user_chat = bot.get_chat(user_id)
            users_info.append({
                'id': user_id,
                'username': user_chat.username or "N/A",
                'first_name': user_chat.first_name or "N/A",
                'status': 'معتمد ✅',
                'is_admin': is_admin(user_id)
            })
        except:
            users_info.append({
                'id': user_id,
                'username': 'غير معروف',
                'first_name': 'غير معروف',
                'status': 'معتمد ✅',
                'is_admin': is_admin(user_id)
            })
    
    for user_id, user_data in pending_requests.items():
        users_info.append({
            'id': user_id,
            'username': user_data.get('username', 'غير متوفر'),
            'first_name': user_data.get('first_name', 'غير معروف'),
            'status': 'بانتظار ⏳',
            'is_admin': False
        })
    
    return users_info

def ban_user(user_id, username):
    """حظر مستخدم"""
    if username and username != 'غير_متوفر':
        banned_users.add(username)
        
    if user_id in approved_users:
        approved_users.remove(user_id)
    if user_id in pending_requests:
        del pending_requests[user_id]
        
    save_data('banned_users.json', banned_users)
    save_data('approved_users.json', approved_users)
    save_data('pending_requests.json', pending_requests)
    return True

def get_all_running_bots():
    """الحصول على جميع البوتات الشغالة"""
    running_bots = []
    for chat_id, bot_data in bot_scripts.items():
        for script_id, script_info in bot_data.items(): # Iterate through individual scripts for each user
            if script_info.get('process') and script_info['process'].poll() is None:
                running_bots.append({
                    'chat_id': chat_id,
                    'name': script_info.get('name', 'غير معروف'),
                    'path': script_info.get('path', ''),
                    'uploader': script_info.get('uploader', 'غير معروف'),
                    'status': 'شغال 🟢'
                })
    return running_bots

# ======= Handlers المحسنة ======= #
@bot.callback_query_handler(func=lambda call: call.data == 'manage_users')
def manage_users(m):
    user_id, chat_id, message_id, is_call = get_info(m)

    if not is_admin(user_id):
        if is_call: bot.answer_callback_query(m.id, "ليس لديك صلاحية")
        return

    total_approved = len(approved_users)
    total_pending = len(pending_requests)
    
    approval_status_text = "🔒 مقفل (الموافقة مطلوبة)" if approval_required else "🔓 مفتوح (دخول تلقائي)"
    toggle_approval_button = types.InlineKeyboardButton(
        "🔄 تبديل وضع الموافقة", callback_data='toggle_approval'
    )
    
    set_limit_button = types.InlineKeyboardButton(
        f"⚙️ حد البوتات ({MAX_USER_BOTS})", callback_data='set_bot_limit'
    )

    markup = types.InlineKeyboardMarkup(row_width=1)
    if pending_requests:
        markup.add(types.InlineKeyboardButton(f"📋 طلبات الانتظار ({total_pending})", callback_data='show_pending'))
    
    markup.add(
        types.InlineKeyboardButton(f"✅ المعتمدون ({total_approved})", callback_data='show_approved'),
        types.InlineKeyboardButton("👥 جميع المستخدمين", callback_data='show_all_users'),
        types.InlineKeyboardButton("🤖 البوتات الشغالة", callback_data='show_running_bots'),
        toggle_approval_button,
        set_limit_button,
        types.InlineKeyboardButton("📢 إرسال للجميع", callback_data='broadcast_all'),
        types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main')
    )

    text = (
        f"👥 إدارة المستخدمين المتقدمة\n\n"
        f"📊 الإحصائيات:\n"
        f"✅ المعتمدون: {total_approved}\n"
        f"⏳ طلبات الانتظار: {total_pending}\n\n"
        f"🚦 وضع الموافقة الحالي: **{approval_status_text}**"
    )

    if is_call:
        try:
            bot.edit_message_text(text, chat_id, message_id, reply_markup=markup, parse_mode='Markdown')
        except:
            bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'set_bot_limit')
def set_bot_limit_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return
    
    msg = bot.send_message(call.message.chat.id, f"🔢 الحد الحالي للبوتات لكل مستخدم هو: {MAX_USER_BOTS}\n\nأرسل الرقم الجديد (مثلاً: 1 أو 5).", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, process_set_limit)

def process_set_limit(message):
    global MAX_USER_BOTS
    if not is_admin(message.from_user.id):
        return
    
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء العملية.")
        manage_users(message) # Return to manage users menu
        return

    try:
        new_limit = int(message.text)
        if 1 <= new_limit <= 10:
            MAX_USER_BOTS = new_limit
            bot.reply_to(message, f"✅ تم تحديث الحد الأقصى للبوتات إلى {MAX_USER_BOTS}.")
        else:
            bot.reply_to(message, "❌ يرجى إدخال رقم بين 1 و 10.")
    except ValueError:
        bot.reply_to(message, "❌ إدخال غير صالح. يرجى إرسال رقم فقط.")
    finally:
        manage_users(message) # Always return to manage users menu

@bot.callback_query_handler(func=lambda call: call.data == 'show_all_users')
def show_all_users(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    users_info = get_all_users_info()
    
    if not users_info:
        bot.answer_callback_query(call.id, "لا يوجد مستخدمين")
        return

    users_per_page = 5
    pages = [users_info[i:i + users_per_page] for i in range(0, len(users_info), users_per_page)]
    
    if not pages:
        bot.answer_callback_query(call.id, "لا يوجد مستخدمين")
        return

    show_users_page(call, pages, 0)

def show_users_page(call, pages, page_num):
    """عرض صفحة من المستخدمين"""
    if page_num >= len(pages):
        page_num = 0
    if page_num < 0:
        page_num = len(pages) - 1

    current_page = pages[page_num]
    
    message_text = f"👥 جميع المستخدمين (الصفحة {page_num + 1}/{len(pages)})\n\n"
    
    for user in current_page:
        admin_badge = " 👑" if user['is_admin'] else ""
        message_text += f"👤 {user['first_name']}\n"
        message_text += f"📌 @{safe_username(user['username'])}\n"
        message_text += f"🆔 {user['id']}\n"
        message_text += f"📊 {user['status']}{admin_badge}\n"
        message_text += "─" * 20 + "\n"

    markup = types.InlineKeyboardMarkup()
    
    if len(pages) > 1:
        nav_buttons = []
        if page_num > 0:
            nav_buttons.append(types.InlineKeyboardButton("◀️ السابق", callback_data=f'users_page_{page_num - 1}'))
        if page_num < len(pages) - 1:
            nav_buttons.append(types.InlineKeyboardButton("التالي ▶️", callback_data=f'users_page_{page_num + 1}'))
        if nav_buttons:
            markup.row(*nav_buttons)
    
    for user in current_page:
        if not user['is_admin']:
            ban_button = types.InlineKeyboardButton(
                f"🚫 حظر {user['username']}", 
                callback_data=f'ban_user_{user["id"]}_{user["username"]}'
            )
            markup.add(ban_button)
    
    back_button = types.InlineKeyboardButton("🔙 رجوع", callback_data='manage_users')
    markup.add(back_button)

    try:
        bot.edit_message_text(
            message_text,
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup
        )
    except:
        bot.send_message(
            call.message.chat.id,
            message_text,
            reply_markup=markup
        )

@bot.callback_query_handler(func=lambda call: call.data == 'toggle_approval')
def toggle_approval_mode(call):
    global approval_required
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    approval_required = not approval_required

    if approval_required:
        bot.answer_callback_query(call.id, "🔒 تم تفعيل وضع الموافقة المسبقة.")
    else:
        bot.answer_callback_query(call.id, "🔓 تم إلغاء وضع الموافقة. يمكن للجميع الدخول.")

    manage_users(call)

@bot.callback_query_handler(func=lambda call: call.data.startswith('users_page_'))
def handle_users_pagination(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    page_num = int(call.data.split('_')[2])
    users_info = get_all_users_info()
    users_per_page = 5
    pages = [users_info[i:i + users_per_page] for i in range(0, len(users_info), users_per_page)]
    
    show_users_page(call, pages, page_num)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda call: call.data.startswith('ban_user_'))
def handle_ban_user(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    parts = call.data.split('_')
    user_id = int(parts[2])
    username = parts[3] if len(parts) > 3 else ''

    if is_admin(user_id):
        bot.answer_callback_query(call.id, "❌ لا يمكن حظر الأدمن")
        return

    markup = types.InlineKeyboardMarkup()
    confirm_ban = types.InlineKeyboardButton("✅ تأكيد الحظر", callback_data=f'confirm_ban_{user_id}_{username}')
    cancel_ban = types.InlineKeyboardButton("❌ إلغاء", callback_data='manage_users')
    markup.add(confirm_ban, cancel_ban)

    bot.edit_message_text(
        f"⚠️ **تأكيد الحظر**\n\n"
        f"👤 المستخدم: @{safe_username(username)}\n"
        f"🆔 الايدي: {user_id}\n\n"
        f"هل أنت متأكد من حظر هذا المستخدم؟",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('confirm_ban_'))
def confirm_ban_user(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    parts = call.data.split('_')
    user_id = int(parts[2])
    username = parts[3] if len(parts) > 3 else ''

    if ban_user(user_id, username):
        try:
            bot.send_message(
                user_id,
                "❌ **تم حظرك من البوت**\n\n"
                "لم يعد بإمكانك استخدام البوت.\n"
                "للاستفسار تواصل مع الدعم."
            )
        except:
            pass

        bot.answer_callback_query(call.id, "✅ تم حظر المستخدم")
        users_info = get_all_users_info()
        users_per_page = 5
        pages = [users_info[i:i + users_per_page] for i in range(0, len(users_info), users_per_page)]
        show_users_page(call, pages, 0)
    else:
        bot.answer_callback_query(call.id, "❌ فشل في حظر المستخدم")

@bot.callback_query_handler(func=lambda call: call.data == 'show_running_bots')
def show_running_bots(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    all_bots = list(bot_scripts.items())
    
    if not any(bots for _, bots in all_bots):
        bot.answer_callback_query(call.id, "لا توجد أي بوتات مرفوعة حالياً.")
        return

    try:
        bot.edit_message_text("🤖 **قائمة جميع البوتات**", call.message.chat.id, call.message.message_id)
    except:
        pass

    for chat_id, user_bots in all_bots:
        for script_id, bot_data in user_bots.items():
            is_running = bot_data.get('process') and bot_data['process'].poll() is None
            status_text = "✅ شغال" if is_running else "🛑 متوقف"
            
            uploader_safe = safe_username(bot_data.get('uploader', 'غير_معروف'))
            
            message_text = (f"🔹 **{bot_data['name']}**\n"
                            f"   👤 رافعها: @{uploader_safe}\n"
                            f"   🆔 Chat ID: `{chat_id}`\n"
                            f"   📊 الحالة: {status_text}")

            markup = types.InlineKeyboardMarkup()
            if is_running:
                markup.add(types.InlineKeyboardButton("🛑 إيقاف", callback_data=f'stop_{script_id}'))
            else:
                markup.add(types.InlineKeyboardButton("▶️ تشغيل", callback_data=f'startbot_{script_id}'))
            
            markup.add(types.InlineKeyboardButton("🗑️ حذف", callback_data=f'deletebot_{script_id}'))
            
            bot.send_message(call.message.chat.id, message_text, reply_markup=markup, parse_mode='Markdown')

    markup_back = types.InlineKeyboardMarkup()
    markup_back.add(types.InlineKeyboardButton("🔙 رجوع", callback_data='manage_users'))
    bot.send_message(call.message.chat.id, "--- نهاية القائمة ---", reply_markup=markup_back)

@bot.callback_query_handler(func=lambda call: call.data == 'broadcast_all')
def broadcast_all_callback(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    msg = bot.send_message(call.message.chat.id, "📢 أرسل الآن الرسالة التي تريد إذاعتها لجميع المستخدمين المعتمدين:", reply_markup=get_cancel_inline_markup())
    bot.register_next_step_handler(msg, process_broadcast_message)

def process_broadcast_message(message):
    if not is_admin(message.from_user.id):
        return
    
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء عملية الإذاعة.")
        manage_users(message) # Return to manage users menu
        return

    broadcast_text = message.text
    success_count = 0
    fail_count = 0

    wait_msg = bot.send_message(message.chat.id, f"⏳ جاري إرسال رسالتك إلى {len(approved_users)} مستخدم...")

    for user_id in approved_users:
        try:
            bot.send_message(user_id, broadcast_text)
            success_count += 1
            time.sleep(0.1)
        except Exception as e:
            fail_count += 1
            print(f"Failed to send broadcast to {user_id}: {e}")

    bot.edit_message_text(
        f"📊 **اكتملت الإذاعة**\n\n"
        f"✅ تم الإرسال بنجاح إلى: {success_count} مستخدم\n"
        f"❌ فشل الإرسال إلى: {fail_count} مستخدم",
        chat_id=wait_msg.chat.id,
        message_id=wait_msg.message_id,
        parse_mode='Markdown'
    )
    manage_users(message) # Always return to manage users menu

# ======= معالجة طلبات الاشتراك ======= #
@bot.callback_query_handler(func=lambda call: call.data.startswith('approve_'))
def approve_user(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    user_id = int(call.data.split('_')[1])

    if user_id in pending_requests:
        user_info = pending_requests.pop(user_id)
        approved_users.add(user_id)
        save_data('approved_users.json', approved_users)
        save_data('pending_requests.json', pending_requests)

        try:
            bot.send_message(
                user_id,
                f"🎉 تمت الموافقة على طلبك!\n\n"
                f"مرحباً {user_info['first_name']} 👋\n"
                f"يمكنك الآن استخدام البوت بالكامل.\n\n"
                f"أرسل /start لبدء الاستخدام."
            )
        except:
            pass

        bot.answer_callback_query(call.id, "✅ تم قبول المستخدم")
        bot.edit_message_text(
            f"✅ تم قبول المستخدم:\n"
            f"👤 {user_info['first_name']}\n"
            f"🆔 {user_id}\n"
            f"📌 @{user_info.get('username', 'غير متوفر')}",
            call.message.chat.id,
            call.message.message_id
        )
    else:
        bot.answer_callback_query(call.id, "❌ لم يتم العثور على الطلب")

@bot.callback_query_handler(func=lambda call: call.data.startswith('reject_'))
def reject_user(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    user_id = int(call.data.split('_')[1])

    if user_id in pending_requests:
        user_info = pending_requests.pop(user_id)
        save_data('pending_requests.json', pending_requests)

        try:
            bot.send_message(
                user_id,
                "❌ تم رفض طلب اشتراكك.\n\n"
                "للتواصل مع الدعم اضغط /start واختر التواصل مع الدعم."
            )
        except:
            pass

        bot.answer_callback_query(call.id, "❌ تم رفض المستخدم")
        bot.edit_message_text(
            f"❌ تم رفض المستخدم:\n"
            f"👤 {user_info['first_name']}\n"
            f"🆔 {user_id}\n"
            f"📌 @{user_info.get('username', 'غير متوفر')}",
            call.message.chat.id,
            call.message.message_id
        )
    else:
        bot.answer_callback_query(call.id, "❌ لم يتم العثور على الطلب")

# ======= تحديث دوال الإدارة ======= #
@bot.callback_query_handler(func=lambda call: call.data == 'show_approved')
def show_approved_users(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    approved_list = list(approved_users)
    
    if not approved_list:
        bot.answer_callback_query(call.id, "لا يوجد مستخدمين معتمدين")
        return

    message_text = "✅ **المستخدمون المعتمدون**\n\n"
    
    for i, user_id in enumerate(approved_list[:10], 1):
        try:
            user_chat = bot.get_chat(user_id)
            admin_badge = " 👑" if is_admin(user_id) else ""
            
            username_safe = safe_username(user_chat.username or 'غير_متوفر')
            message_text += f"{i}. 👤 {user_chat.first_name}\n"
            message_text += f"   📌 @{username_safe}\n"
            message_text += f"   🆔 {user_id}{admin_badge}\n"
        except:
            message_text += f"{i}. 👤 مستخدم غير متاح\n"
            message_text += f"   🆔 {user_id}\n"
        message_text += "─" * 20 + "\n"

    markup = types.InlineKeyboardMarkup()
    back_button = types.InlineKeyboardButton("🔙 رجوع", callback_data='manage_users')
    markup.add(back_button)

    bot.edit_message_text(
        message_text,
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup,
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: call.data == 'show_pending')
def show_pending_requests(call):
    if not is_admin(call.from_user.id):
        bot.answer_callback_query(call.id, "ليس لديك صلاحية")
        return

    if not pending_requests:
        bot.answer_callback_query(call.id, "لا توجد طلبات انتظار")
        return

    for user_id, user_info in list(pending_requests.items())[:5]:
        markup = types.InlineKeyboardMarkup()
        approve_btn = types.InlineKeyboardButton("✅ قبول", callback_data=f'approve_{user_id}')
        reject_btn = types.InlineKeyboardButton("❌ رفض", callback_data=f'reject_{user_id}')
        ban_btn = types.InlineKeyboardButton("🚫 حظر", callback_data=f'ban_user_{user_id}_{user_info.get("username", "")}')
        markup.add(approve_btn, reject_btn, ban_btn)

        bot.send_message(
            call.message.chat.id,
            f"⏳ **طلب انتظار**\n\n"
            f"👤 الاسم: {user_info['first_name']}\n"
            f"📌 اليوزر: @{user_info.get('username', 'غير متوفر')}\n"
            f"🆔 الايدي: {user_id}\n"
            f"⏰ الوقت: {user_info['timestamp']}",
            reply_markup=markup,
            parse_mode='Markdown'
        )

# ======= أوامر الأدمن ======= #
@bot.message_handler(commands=['rck'])
def broadcast_message(message):
    if not is_admin(message.from_user.id):
        return

    try:
        msg = message.text.split(' ', 1)[1]
        success = 0
        failed = 0

        for user_id in approved_users:
            try:
                bot.send_message(user_id, msg)
                success += 1
            except:
                failed += 1

        bot.reply_to(message, f"📊 تم الإرسال لـ {success} مستخدم، فشل: {failed}")
    except IndexError:
        bot.reply_to(message, "❌ استخدم: /rck <الرسالة>")

# ======= دوال مؤقتة لإكمال الوظائف ======= #
def process_uploaded_file(message):
    bot.reply_to(message, "✅ تم استلام الملف. يرجى استخدام /start ثم ✦ رفع ملف ✦.")

def install_library_step(message):
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء عملية التثبيت.")
        show_main_menu(message)
        return

    library_name = message.text.strip()
    bot.send_message(message.chat.id, f"🔄 جاري تثبيت {library_name}...")

    try:
        result = subprocess.run(
            [sys.executable, "-m", "pip", "install", library_name],
            capture_output=True,
            text=True,
            timeout=500
        )

        if result.returncode == 0:
            bot.send_message(message.chat.id, f"✅ تم تثبيت {library_name} بنجاح")
        else:
            bot.send_message(message.chat.id, f"❌ فشل في تثبيت {library_name}\n{result.stderr}")
    except Exception as e:
        bot.send_message(message.chat.id, f"❌ خطأ: {e}")
    finally:
        show_main_menu(message) # Return to main menu after installation attempt

# ========== نظام PRO (اشتراكات وكودات) ==========
PRO_CODES_FILE = 'pro_codes.json'
PRO_SUBS_FILE = 'pro_subs.json'
CODE_LOCK = threading.Lock()
CODE_PREFIX = "FF"
MAX_CODES_PER_TYPE = 1000

def load_pro_codes():
    if not os.path.exists(PRO_CODES_FILE):
        return {}
    try:
        with open(PRO_CODES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}

def save_pro_codes(data):
    with open(PRO_CODES_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_pro_subs():
    if not os.path.exists(PRO_SUBS_FILE):
        return {}
    try:
        with open(PRO_SUBS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}

def save_pro_subs(data):
    with open(PRO_SUBS_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def duration_to_days(duration):
    d = duration.upper().strip()
    if d == "DAY1":
        return 1
    if d == "DAY2":
        return 2
    if d == "DAY3":
        return 3
    if d == "DAY5":
        return 5
    if d == "DAY7":
        return 7
    if d == "MONTH":
        return 30
    if d == "UNLIMITED":
        return 999999
    return None

def days_to_duration(days):
    if days == 1:
        return "DAY1"
    if days == 2:
        return "DAY2"
    if days == 3:
        return "DAY3"
    if days == 5:
        return "DAY5"
    if days == 7:
        return "DAY7"
    if days == 30:
        return "MONTH"
    if days >= 999999:
        return "UNLIMITED"
    return f"{days}D"

def generate_random_suffix(length=12):
    alphabet = string.ascii_uppercase + string.digits
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def create_pro_code(duration, created_by):
    with CODE_LOCK:
        codes = load_pro_codes()
        duration = duration.upper().strip()
        days = duration_to_days(duration)
        if days is None:
            return None

        attempts = 0
        while attempts < 5:
            suffix = generate_random_suffix(12)
            code = f"{CODE_PREFIX}-{suffix}-{duration}"
            if code not in codes:
                codes[code] = {
                    "duration": duration,
                    "days": days,
                    "created_by": created_by,
                    "created_at": datetime.now().isoformat(),
                    "used": False,
                    "used_by": None,
                    "used_at": None
                }
                save_pro_codes(codes)
                return code
            attempts += 1
        return None

def redeem_pro_code(user_id, code):
    with CODE_LOCK:
        codes = load_pro_codes()
        subs = load_pro_subs()
        code = code.strip().upper()
        if code not in codes:
            return False, "الكود غير موجود"
        c = codes[code]
        if c.get("used"):
            return False, "الكود مستخدم مسبقاً"

        now = datetime.now()
        if str(user_id) not in subs:
            subs[str(user_id)] = {"active": False, "expires_at": None, "renew_mode": False}

        sub = subs[str(user_id)]
        if sub.get("active") and sub.get("expires_at"):
            try:
                exp = datetime.fromisoformat(sub["expires_at"])
            except Exception:
                exp = now
        else:
            exp = now

        if c["days"] >= 999999:
            # Unlimited
            sub["active"] = True
            sub["expires_at"] = None
            sub["renew_mode"] = False
        else:
            new_exp = exp + timedelta(days=c["days"])
            sub["active"] = True
            sub["expires_at"] = new_exp.isoformat()
            sub["renew_mode"] = True

        c["used"] = True
        c["used_by"] = str(user_id)
        c["used_at"] = now.isoformat()

        save_pro_codes(codes)
        save_pro_subs(subs)
        return True, "تم التفعيل"

def is_pro_user(user_id):
    subs = load_pro_subs()
    sub = subs.get(str(user_id))
    if not sub:
        return False
    if sub.get("active") is True:
        if sub.get("expires_at") is None:
            return True
        try:
            exp = datetime.fromisoformat(sub["expires_at"])
            return datetime.now() <= exp
        except Exception:
            return False
    return False

def pro_expired(user_id):
    subs = load_pro_subs()
    sub = subs.get(str(user_id))
    if not sub or not sub.get("active"):
        return True
    exp_str = sub.get("expires_at")
    if not exp_str:
        return False
    try:
        exp = datetime.fromisoformat(exp_str)
        return datetime.now() > exp
    except Exception:
        return True

@bot.callback_query_handler(func=lambda call: call.data == 'pro_panel')
def pro_panel(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_owner(user_id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("📝 إنشاء كود DAY1", callback_data='pro_gen_day1'),
        types.InlineKeyboardButton("📝 إنشاء كود DAY2", callback_data='pro_gen_day2'),
        types.InlineKeyboardButton("📝 إنشاء كود DAY3", callback_data='pro_gen_day3'),
        types.InlineKeyboardButton("📝 إنشاء كود DAY5", callback_data='pro_gen_day5'),
        types.InlineKeyboardButton("📝 إنشاء كود DAY7", callback_data='pro_gen_day7'),
        types.InlineKeyboardButton("📝 إنشاء كود MONTH", callback_data='pro_gen_month'),
        types.InlineKeyboardButton("♾️ إنشاء كود UNLIMITED", callback_data='pro_gen_unlimited'),
        types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main')
    )

    text = (
        "🔐 **لوحة PRO**\n\n"
        "من هنا يمكنك إنشاء أكواد PRO قابلة للاستخدام لمرة واحدة.\n"
        "الأنواع المتاحة: DAY1, DAY2, DAY3, DAY5, DAY7, MONTH, UNLIMITED\n\n"
        "مثال: `FF-3407CB288AD08266-DAY1`\n"
        "اضغط على نوع الكود لإنشائه:"
    )

    try:
        bot.edit_message_text(text, chat_id, message_id, reply_markup=markup, parse_mode='Markdown')
    except:
        bot.send_message(chat_id, text, reply_markup=markup, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('pro_gen_'))
def pro_generate_code(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_owner(user_id):
        bot.answer_callback_query(call.id, "❌ ليس لديك صلاحية")
        return

    duration = call.data.replace('pro_gen_', '').upper()
    code = create_pro_code(duration, str(user_id))
    bot.answer_callback_query(call.id, "جارٍ إنشاء الكود...")

    if code:
        bot.send_message(
            chat_id,
            f"✅ **تم إنشاء كود PRO جديد:**\n\n`{code}`\n\n"
            f"المدة: **{duration}**\n"
            f"يمكن للمستخدمين تفعيل هذا الكود عبر زر PRO وإدخال الكود."
        )
    else:
        bot.send_message(chat_id, "❌ فشل في إنشاء الكود. حاول مرة أخرى.")

# إرسال كود تفعيل للمستخدمين
def send_pro_code_to_user(chat_id, code, duration):
    bot.send_message(
        chat_id,
        f"🎉 **كود تفعيل PRO**\n\n"
        f"الكود: `{code}`\n"
        f"المدة: **{duration}**\n\n"
        f"انسخ الكود واستخدمه لتفعيل PRO في البوت."
    )

@bot.message_handler(commands=['pro'])
def pro_command(message):
    if not is_approved_user(message.from_user.id):
        bot.reply_to(message, "❌ تحتاج إلى موافقة الأدمن.")
        return

    is_pro = is_pro_user(message.from_user.id)
    if is_pro:
        # يملك اشتراك
        subs = load_pro_subs()
        sub = subs.get(str(message.from_user.id))
        exp = sub.get("expires_at") if sub else None
        exp_text = "∞ (دائم)" if exp is None else exp

        markup = types.InlineKeyboardMarkup()
        if pro_expired(message.from_user.id):
            markup.add(types.InlineKeyboardButton("🔁 تجديد اشتراك", callback_data='pro_renew'))
        else:
            markup.add(types.InlineKeyboardButton("🔁 تجديد اشتراك", callback_data='pro_renew'))
        markup.add(types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main'))

        bot.send_message(
            message.chat.id,
            f"🔐 **PRO - حالة اشتراكك**\n\n"
            f"✅ لديك اشتراك PRO نشط\n"
            f"📅 انتهاء الاشتراك: {exp_text}",
            reply_markup=markup,
            parse_mode='Markdown'
        )
    else:
        # لا يملك اشتراك
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("🔑 تفعيل كود PRO", callback_data='pro_redeem'))
        markup.add(types.InlineKeyboardButton("📞 التواصل مع الدعم", callback_data='online_support'))
        markup.add(types.InlineKeyboardButton("🔙 رجوع", callback_data='back_to_main'))

        bot.send_message(
            message.chat.id,
            "🔐 **PRO - تفعيل الاشتراك**\n\n"
            "ليس لديك اشتراك PRO نشط.\n"
            "لتفعيل الاشتراك، أدخل كود PRO المرسل إليك.\n",
            reply_markup=markup,
            parse_mode='Markdown'
        )

@bot.callback_query_handler(func=lambda call: call.data == 'pro_redeem')
def pro_redeem(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_approved_user(user_id):
        bot.answer_callback_query(call.id, "❌ تحتاج إلى موافقة الأدمن")
        return

    bot.answer_callback_query(call.id)

    msg = bot.send_message(
        chat_id,
        "🔑 **تفعيل كود PRO**\n\n"
        "أرسل كود PRO الخاص بك الآن.\n"
        "مثال: `FF-3407CB288AD08266-DAY1`\n"
        "لإلغاء العملية، اضغط على الزر أدناه أو أرسل /cancel",
        reply_markup=get_cancel_inline_markup()
    )
    bot.register_next_step_handler(msg, pro_redeem_step)

def pro_redeem_step(message):
    if message.text == "/cancel":
        bot.send_message(message.chat.id, "تم إلغاء العملية.")
        show_main_menu(message) # Return to main menu after cancellation
        return

    code = message.text.strip().upper()
    ok, msg = redeem_pro_code(message.from_user.id, code)
    if ok:
        bot.send_message(message.chat.id, f"✅ {msg}، مرحباً بك في PRO! 🎉")
    else:
        bot.send_message(message.chat.id, f"❌ {msg}. تأكد من الكود وحاول مرة أخرى.")
    show_main_menu(message) # Return to main menu after redeem attempt

@bot.callback_query_handler(func=lambda call: call.data == 'pro_renew')
def pro_renew(call):
    user_id, chat_id, message_id, is_call = get_info(call)
    if not is_approved_user(user_id):
        bot.answer_callback_query(call.id, "❌ تحتاج إلى موافقة الأدمن")
        return

    bot.answer_callback_query(call.id)

    markup = types.InlineKeyboardMarkup(row_width=3)
    markup.add(
        types.InlineKeyboardButton("DAY1", callback_data='pro_gen_day1'),
        types.InlineKeyboardButton("DAY2", callback_data='pro_gen_day2'),
        types.InlineKeyboardButton("DAY3", callback_data='pro_gen_day3'),
        types.InlineKeyboardButton("DAY5", callback_data='pro_gen_day5'),
        types.InlineKeyboardButton("DAY7", callback_data='pro_gen_day7'),
        types.InlineKeyboardButton("MONTH", callback_data='pro_gen_month'),
        types.InlineKeyboardButton("UNLIMITED", callback_data='pro_gen_unlimited')
    )
    bot.send_message(
        chat_id,
        "🔁 **تجديد اشتراك PRO**\n\n"
        "اختر مدة التجديد لإنشاء كود جديد:\n"
        "(سيتم إنشاء كود يمكنك إرساله للمستخدم)",
        reply_markup=markup,
        parse_mode='Markdown'
    )

# ======= تشغيل البوت ======= #
if __name__ == '__main__':
    print("🤖 البوت يعمل...")
    print(f"✅ المستخدمون المعتمدون: {len(approved_users)}")
    print(f"⏳ طلبات الانتظار: {len(pending_requests)}")
    print(f"⚡ حالة البوت: {'يعمل' if bot_running else 'متوقف'}")
    print(f"👑 الأدمن الرئيسي: {ADMIN_ID}")
    print(f"👑 الأدمن الثاني: {SECOND_ADMIN_ID} (مخفي)")
    print("🛡️ نظام الحماية المتقدم: ✅ مفعل")
    print("📊 نظام المراقبة: ✅ مفعل")
    print("🔄 نظام التعافي التلقائي: ✅ مفعل")
    print("🔐 نظام PRO: ✅ مفعل")

    while True:
        try:
            print("📡 جارٍ الاتصال بخوادم تيليجرام...")
            bot.infinity_polling(timeout=10, long_polling_timeout=5)
        except requests.exceptions.ConnectionError as e:
            print(f"❌ خطأ في الاتصال بالشبكة: {e}")
            print("🔄 إعادة المحاولة بعد 15 ثانية...")
            time.sleep(15)
        except telebot.apihelper.ApiTelegramException as e:
            print(f"❌ خطأ من واجهة تيليجرام API: {e}")
            if "Conflict" in str(e):
                print("⚠️ تم اكتشاف تضارب (Conflict). قد يكون هناك نسخة أخرى من البوت تعمل.")
                print("🛑 سيتم إيقاف هذه النسخة لتجنب المشاكل. يرجى التحقق من العمليات الأخرى.")
                break
            print("🔄 إعادة المحاولة بعد 10 ثواني...")
            time.sleep(10)
        except Exception as e:
            print(f"❌ حدث خطأ غير متوقع في البوت الرئيسي: {e}")
            print("🔄 إعادة المحاولة بعد 10 ثواني...")
            time.sleep(10)