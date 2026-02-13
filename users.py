import logging
import os
import asyncio
import yt_dlp
import tempfile
import time
import pandas as pd
from datetime import datetime
from typing import Optional
from telegram import Update, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (Application,CommandHandler,MessageHandler,CallbackQueryHandler,ContextTypes,ConversationHandler,filters)
# ---------------- Config ----------------
TOKEN = "توکن گرفته شده از بات فادر رو اینجا بزارید "
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)
# ----------------namayesh----------------
CHOOSING = 1
keyboard_options = [['اینستاگرام', 'یوتیوب'], ['پشتیبانی', 'بازگشت به منوی اصلی']]
reply_markup = ReplyKeyboardMarkup(keyboard_options, resize_keyboard=True, one_time_keyboard=True)
SUPPORT_URL = "ایدی کسی که میخواد به عنوان ادمین به کاربر نشون بده اینجا بزارید "
user_data = {}
last_update_time = {}
current_mode = {}
progress_messages = {}
# ---------------- excel ----------------
def save_user_to_excel(user_id, username, first_name, last_name, is_premium=False):
    try:
        new_data = {
            'user_id': [user_id],
            'username': [username],
            'first_name': [first_name],
            'last_name': [last_name] if last_name else [''],
            'is_premium': [is_premium],
            'timestamp': [datetime.now().strftime("%Y-%m-%d %H:%M:%S")]
        } 
        df_new = pd.DataFrame(new_data)    
        try:
            df_existing = pd.read_excel('users.xlsx')
            df_combined = pd.concat([df_existing, df_new], ignore_index=True)
        except FileNotFoundError:
            df_combined = df_new     
        df_combined.to_excel('users.xlsx', index=False)
        logger.info(f"User {user_id} saved to Excel")     
    except Exception as e:
        logger.error(f"Error saving user to Excel: {e}")
# --------------- dowanload IG video----------------
def _download_instagram_video(url: str, cookiefile: Optional[str] = None):
    ydl_opts = {
        "format": "mp4",
        "outtmpl": "downloads/%(title)s.%(ext)s",
        "quiet": True,
        "no_warnings": True,
    }
    if cookiefile and os.path.exists(cookiefile):
        ydl_opts["cookiefile"] = cookiefile

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        video_path = ydl.prepare_filename(info)
        caption = info.get("caption") or info.get("description") or "🎬 ویدیو بدون کپشن"
    return video_path, caption
# ---------------- Handlers ----------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """شروع ربات و ذخیره کاربر"""
    user = update.effective_user    
    is_premium = user.is_premium if hasattr(user, 'is_premium') else False  
    save_user_to_excel(
        user_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
        is_premium=is_premium
    ) 
    if user.id in current_mode:
        del current_mode[user.id]
    message = (
        f"سلام {user.first_name} عزیز خوش اومدی!\n\n"
        f"میخوای از کدوم برنامه دانلود رو انجام بدی؟"
    ) 
    await update.message.reply_text(message, reply_markup=reply_markup)
    return CHOOSING
async def handle_choice(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    """پردازش انتخاب کاربر"""
    user_choice = update.message.text
    user = update.effective_user
    if user_choice == 'اینستاگرام':
        current_mode[user.id] = 'instagram'
        await update.message.reply_text(
            "✅ حالت دانلود از اینستاگرام فعال شد!\n"
            "لینک اینستاگرام را ارسال کنید.",
            reply_markup=ReplyKeyboardMarkup([['بازگشت به منوی اصلی']], resize_keyboard=True)
        )
    elif user_choice == 'یوتیوب':
        current_mode[user.id] = 'youtube'
        await update.message.reply_text(
            "✅ حالت دانلود از یوتیوب فعال شد!\n"
            "لینک یوتیوب را ارسال کنید.",
            reply_markup=ReplyKeyboardMarkup([['بازگشت به منوی اصلی']], resize_keyboard=True)
        )
    elif user_choice == 'پشتیبانی':
        support_message = (
            f"👨‍💼 {user.first_name} عزیز برای ارتباط با پشتیبانی:\n\n"
            f"🔗 {SUPPORT_URL}\n\n"
            f"✅ در اسرع وقت پاسخگوی شما هستیم"
        )
        await update.message.reply_text(support_message)
        await update.message.reply_text("🤖 انتخاب بعدی:", reply_markup=reply_markup)
        return CHOOSING     
    elif user_choice == 'بازگشت به منوی اصلی':
        if user.id in current_mode:
            del current_mode[user.id]
        await start(update, context)
        return CHOOSING
    else:
        await update.message.reply_text("⚠️ لطفاً یکی از گزینه‌های بالا را انتخاب کنید:", reply_markup=reply_markup)
        return CHOOSING
    return CHOOSING
# ---------------- Handlers Instagram----------------
async def handle_instagram(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if user_id not in current_mode or current_mode[user_id] != 'instagram':
        await update.message.reply_text("لطفاً ابتدا از منوی اصلی اینستاگرام را انتخاب کنید.")
        await start(update, context)
        return CHOOSING
    url = update.message.text.strip()
    if "instagram.com" not in url:
        await update.message.reply_text("❌ لطفاً فقط لینک اینستاگرام بفرست.")
        return
    status_msg = await update.message.reply_text("🔎 در حال آماده‌سازی ویدیو...")
    cookiefile = "cookies.txt" if os.path.exists("cookies.txt") else None
    try:
        video_path, caption = await asyncio.to_thread(_download_instagram_video, url, cookiefile)
        with open(video_path, "rb") as video_file:
            await update.message.reply_video(
                video=video_file,
                caption=caption[:1000],
                reply_to_message_id=update.message.message_id
            )
        await status_msg.delete()
        os.remove(video_path)
    except Exception as e:
        logger.error(f"Error: {e}")
        await status_msg.edit_text(f"⚠️ خطا در گرفتن ویدیو: {e}")
# ---------------- manag Youtube----------------
async def handle_youtube(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    
    if user_id not in current_mode or current_mode[user_id] != 'youtube':
        await update.message.reply_text("لطفاً ابتدا از منوی اصلی یوتیوب را انتخاب کنید.")
        await start(update, context)
        return CHOOSING
    message_text = update.message.text
    if "youtube.com" in message_text or "youtu.be" in message_text:
        try:
            search_message = await update.message.reply_text("🔍 در حال جستجوی کیفیت‌های موجود...")
            ydl_opts = {
                'quiet': True,
                'no_warnings': True,
                'extract_flat': False,
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(message_text, download=False)
                title = info.get('title', 'ویدیو')
                description = info.get('description', '')
                upload_date = info.get('upload_date', '')
                uploader = info.get('uploader', '')
                duration = info.get('duration', 0)
                view_count = info.get('view_count', 0)
                like_count = info.get('like_count', 0)   
                if duration:
                    minutes, seconds = divmod(duration, 60)
                    hours, minutes = divmod(minutes, 60)
                    if hours > 0:
                        duration_str = f"{hours}:{minutes:02d}:{seconds:02d}"
                    else:
                        duration_str = f"{minutes}:{seconds:02d}"
                else:
                    duration_str = "نامعلوم"
                
                if upload_date:
                    try:
                        upload_date = datetime.strptime(upload_date, '%Y%m%d').strftime('%Y/%m/%d')
                    except:
                        upload_date = 'نامعلوم'   
                formats = info.get('formats', [])    
                available_formats = []
                for f in formats:
                    if f.get('filesize') is not None and f.get('resolution') is not None:
                        ext = f.get('ext', 'unknown')
                        filesize = f.get('filesize', 0)
                        resolution = f.get('resolution', 'unknown')
                        format_note = f.get('format_note', 'unknown')
                        format_id = f.get('format_id')
                        has_audio = f.get('acodec') != 'none'
                        has_video = f.get('vcodec') != 'none'
                        has_both = has_audio and has_video
                        if filesize > 0:
                            size_mb = filesize / (1024 * 1024)
                            available_formats.append({
                                'format_id': format_id,
                                'resolution': resolution,
                                'ext': ext,
                                'filesize_mb': round(size_mb, 2),
                                'format_note': format_note,
                                'has_audio': has_audio,
                                'has_video': has_video,
                                'has_both': has_both
                            })
                unique_formats = []
                seen = set()
                for f in available_formats:
                    key = (f['resolution'], f['ext'], f['filesize_mb'])
                    if key not in seen:
                        seen.add(key)
                        unique_formats.append(f)
                user_data[user_id] = {
                    'url': message_text,
                    'formats': unique_formats,
                    'title': title,
                    'description': description,
                    'upload_date': upload_date,
                    'uploader': uploader,
                    'duration': duration_str,
                    'view_count': view_count,
                    'like_count': like_count
                }
                await search_message.delete()
                keyboard = []
                row = []
                for i, fmt in enumerate(unique_formats):
                    checkmark = " ✔️" if fmt['has_both'] else ""
                    btn_text = f"{fmt['resolution']} ({fmt['filesize_mb']}MB){checkmark}"
                    row.append(InlineKeyboardButton(btn_text, callback_data=fmt['format_id']))
                    if len(row) == 2 or i == len(unique_formats) - 1:
                        keyboard.append(row)
                        row = []
                reply_markup = InlineKeyboardMarkup(keyboard)
                await update.message.reply_text(
                    "لطفاً کیفیت مورد نظر را انتخاب کنید:\n\n",
                    reply_markup=reply_markup
                )
        except Exception as e:
            logger.error(f"Error getting video info: {e}")
            try:
                await search_message.delete()
            except:
                pass
            await update.message.reply_text("خطا در دریافت اطلاعات ویدیو. لطفاً لینک را بررسی کنید.")
    else:
        await update.message.reply_text("لطفاً یک لینک معتبر YouTube ارسال کنید.")
# ---------------- modiriat ----------------
class ProgressHook:
    """کلاس برای مدیریت هوک پیشرفت"""
    def __init__(self, user_id, status_message, last_update_time):
        self.user_id = user_id
        self.status_message = status_message
        self.last_update_time = last_update_time
        self.last_update = 0
# ---------------- download ----------------
    def __call__(self, d):
        if d['status'] == 'downloading':
            current_time = time.time()
            if current_time - self.last_update >= 2:
                self.last_update = current_time
                percent = d.get('_percent_str', '0%').strip()
                speed = d.get('_speed_str', '0 KiB/s').strip()
                elapsed = d.get('_elapsed_str', '00:00').strip()
                total_size = d.get('_total_bytes_str', '0 MiB').strip()
                downloaded = d.get('_downloaded_bytes_str', '0 MiB').strip()
                message = (
                    f"⏳ **در حال دانلود...**\n\n"
                    f"📊 **سرعت:** {speed}\n"
                    f"💾 **دانلود شده:** {downloaded} / {total_size}\n"
                    f"⏱️ **زمان سپری شده:** {elapsed}\n"
                    f"📈 **پیشرفت:** {percent}"
                )
                try:
                    loop = asyncio.get_event_loop()
                    future = asyncio.run_coroutine_threadsafe(
                        self.status_message.edit_text(message, parse_mode='Markdown'),
                        loop
                    )
                    future.result(timeout=5)
                except Exception as e:
                    logger.error(f"Error updating progress message: {e}")
# ----------------kafaiat----------------
async def handle_quality_selection(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    format_id = query.data
    await query.answer()
    if user_id not in user_data:
        await query.edit_message_text("اطلاعات پیدا نشد. لطفاً دوباره لینک را ارسال کنید.")
        return
    url = user_data[user_id]['url']
    title = user_data[user_id].get('title', 'ویدیو')
    description = user_data[user_id].get('description', '')
    upload_date = user_data[user_id].get('upload_date', '')
    uploader = user_data[user_id].get('uploader', '')
    duration = user_data[user_id].get('duration', '')
    view_count = user_data[user_id].get('view_count', 0)
    like_count = user_data[user_id].get('like_count', 0)
    selected_format = None
    for fmt in user_data[user_id]['formats']:
        if fmt['format_id'] == format_id:
            selected_format = fmt
            break
    if not selected_format:
        await query.edit_message_text("فرمت انتخاب شده معتبر نیست.")
        return
    status_message = await query.edit_message_text(
        "⏳ در حال دانلود...\n"
        "سرعت دانلود: 0 KiB/s\n"
        "حجم کل: 0 MiB\n"
        "زمان سپری شده: 00:00\n"
        "درصد دانلود: 0%"
    )
    last_update_time[user_id] = time.time()
    temp_dir = tempfile.mkdtemp()
    output_template = os.path.join(temp_dir, '%(title)s.%(ext)s')
    progress_hook_instance = ProgressHook(user_id, status_message, last_update_time)
    ydl_opts = {
        'format': format_id,
        'outtmpl': output_template,
        'progress_hooks': [progress_hook_instance],
        'quiet': True,
    }
    try:
        loop = asyncio.get_event_loop()
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
        downloaded_files = [f for f in os.listdir(temp_dir) if os.path.isfile(os.path.join(temp_dir, f))]
        if downloaded_files:
            video_path = os.path.join(temp_dir, downloaded_files[0])
            caption = f"🎬 **{title}**\n\n"
            if uploader:
                caption += f"📺 **کانال:** {uploader}\n"
            if upload_date:
                caption += f"📅 **تاریخ آپلود:** {upload_date}\n"
            if duration:
                caption += f"⏱️ **مدت زمان:** {duration}\n"
            if view_count > 0:
                caption += f"👁️ **تعداد بازدید:** {view_count:,}\n"
            if like_count > 0:
                caption += f"👍 **لایک‌ها:** {like_count:,}\n\n"
            if description:
                desc = description[:800] + "..." if len(description) > 800 else description
                caption += f"📝 **توضیحات:**\n{desc}"
            await status_message.edit_text("📤 در حال آپلود...")
            with open(video_path, 'rb') as video_file:
                await context.bot.send_video(
                    chat_id=user_id,
                    video=video_file,
                    caption=caption[:1024],
                    parse_mode='Markdown',
                    supports_streaming=True,
                    read_timeout=120,
                    write_timeout=120,
                    connect_timeout=120
                )
            os.remove(video_path)
            os.rmdir(temp_dir)
            await status_message.delete()
            if user_id in user_data:
                del user_data[user_id]
            if user_id in last_update_time:
                del last_update_time[user_id]     
        else:
            await status_message.edit_text("خطا در پیدا کردن فایل دانلود شده.")
    except Exception as e:
        logger.error(f"Download error: {e}")
        await status_message.edit_text(f"خطا در دانلود: {str(e)}")
        if user_id in user_data:
            del user_data[user_id]
        if user_id in last_update_time:
            del last_update_time[user_id]
# ---------------- laqv ----------------
async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.message.from_user.id
    if user_id in current_mode:
        del current_mode[user_id]
    await start(update, context)
    return CHOOSING
# ---------------- modiriat khata  ----------------
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(msg="Exception while handling an update:", exc_info=context.error)
# ---------------- Main ----------------
def main() -> None:
    os.makedirs("downloads", exist_ok=True)
    application = Application.builder().token(TOKEN).build()
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler('start', start)],
        states={
            CHOOSING: [
                MessageHandler(filters.Regex('^(اینستاگرام|یوتیوب|پشتیبانی|بازگشت به منوی اصلی)$'), handle_choice),
                MessageHandler(filters.TEXT & filters.Regex(r'instagram\.com'), handle_instagram),
                MessageHandler(filters.TEXT & (filters.Regex(r'youtube\.com') | filters.Regex(r'youtu\.be')), handle_youtube),
                MessageHandler(filters.TEXT & filters.Regex('^بازگشت به منوی اصلی$'), cancel)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    application.add_handler(conv_handler)
    application.add_handler(CallbackQueryHandler(handle_quality_selection))
    application.add_error_handler(error_handler)
    print("🤖 ربات در حال اجراست...")
    application.run_polling()
    print("✅ ربات فعال شد!")
if __name__ == '__main__':
    main()