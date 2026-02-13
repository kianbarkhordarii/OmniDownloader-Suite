import logging
import pandas as pd
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, ConversationHandler
import os

# تنظیمات لاگ
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# حالت‌های مکالمه
PREMIUM_USER = range(1)
class AdminBot:
    def __init__(self, token):
        self.token = token
        self.application = Application.builder().token(token).build()
        self.excel_file = "users.xlsx"  # نام فایل اکسل
        
        # مقداردهی اولیه فایل اکسل
        self.initialize_excel_file()
        
        # هندلرها
        self.application.add_handler(CommandHandler("start", self.start))
        self.application.add_handler(CommandHandler("premium", self.premium))
        
        # هندلر برای پردازش دکمه‌های کیبورد
        self.application.add_handler(MessageHandler(filters.TEXT & filters.Regex('^(👥 مشاهده کاربران|⭐ پریمیوم کردن کاربر|📊 آمار ربات)$'), self.handle_menu_buttons))
        
        # هندلرهای مکالمه برای پریمیوم
        conv_handler = ConversationHandler(
            entry_points=[CommandHandler('premium', self.premium)],
            states={
                PREMIUM_USER: [MessageHandler(filters.TEXT & ~filters.COMMAND, self.premium_user)],
            },
            fallbacks=[CommandHandler('cancel', self.cancel)],
        )
        self.application.add_handler(conv_handler)

    def initialize_excel_file(self):
        """مقداردهی اولیه فایل اکسل و تنظیم همه is_premium به False"""
        try:
            if os.path.exists(self.excel_file):
                df = pd.read_excel(self.excel_file)
                if 'is_premium' not in df.columns:
                    df['is_premium'] = False
                else:
                    df['is_premium'] = False
            
                df.to_excel(self.excel_file, index=False)
                logger.info("فایل اکسل با مقادیر پیش‌فرض مقداردهی شد")
            else:
                logger.warning("فایل اکسل وجود ندارد، هنگام اولین استفاده ایجاد خواهد شد")
                
        except Exception as e:
            logger.error(f"خطا در مقداردهی اولیه فایل اکسل: {e}")

    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """نمایش منوی شروع به ادمین"""
        user = update.effective_user
        
        if not await self.is_admin(user.id):
            await update.message.reply_text("❌ شما دسترسی ادمین ندارید.")
            return

        keyboard = [
            ["👥 مشاهده کاربران"],
            ["⭐ پریمیوم کردن کاربر"],
            ["📊 آمار ربات"]
        ]
        reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

        await update.message.reply_text(
            "👋 ادمین عزیز به پنل مدیریت خوش آمدید!\n"
            "لطفاً یکی از گزینه‌ها را انتخاب کنید:",
            reply_markup=reply_markup
        )

    async def handle_menu_buttons(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """پردازش دکمه‌های منوی اصلی"""
        user_choice = update.message.text
        
        if not await self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ شما دسترسی ادمین ندارید.")
            return

        if user_choice == "👥 مشاهده کاربران":
            await self.show_users(update)
        elif user_choice == "⭐ پریمیوم کردن کاربر":
            await self.premium(update, context)
        elif user_choice == "📊 آمار ربات":
            await self.show_stats(update)

    async def show_users(self, update: Update):
        """نمایش اطلاعات کاربران از فایل اکسل"""
        try:
            df = pd.read_excel(self.excel_file)
            
            if df.empty:
                await update.message.reply_text("📭 هیچ کاربری ثبت نشده است.")
                return
            
            users_info = "👥 لیست کاربران:\n\n"
            for index, row in df.iterrows():
                user_id = row.get('user_id', 'نامشخص')
                username = row.get('username', 'نامشخص')
                first_name = row.get('first_name', 'نامشخص')
                last_name = row.get('last_name', '')
                is_premium = "✅" if row.get('is_premium') else "❌"
                timestamp = row.get('timestamp', 'نامشخص')
                
                users_info += f"🆔 ID: {user_id}\n"
                users_info += f"👤 نام کاربری: @{username}\n"
                users_info += f"📛 نام: {first_name}"
                if last_name:
                    users_info += f" {last_name}"
                users_info += f"\n⭐ پریمیوم: {is_premium}\n"
                users_info += f"🕒 زمان: {timestamp}\n"
                users_info += "─" * 20 + "\n"
            
            if len(users_info) > 4096:
                for x in range(0, len(users_info), 4096):
                    await update.message.reply_text(users_info[x:x+4096])
            else:
                await update.message.reply_text(users_info)
                
        except FileNotFoundError:
            await update.message.reply_text("❌ فایل کاربران یافت نشد.")
        except Exception as e:
            logger.error(f"Error reading Excel file: {e}")
            await update.message.reply_text("❌ خطا در خواندن فایل کاربران.")

    async def show_stats(self, update: Update):
        """نمایش آمار ربات از فایل اکسل"""
        try:
            df = pd.read_excel(self.excel_file)
            
            total_users = len(df)
            premium_users = len(df[df['is_premium'] == True])
            regular_users = total_users - premium_users
            
            if not df.empty:
                last_user = df.iloc[-1]
                last_user_time = last_user.get('timestamp', 'نامشخص')
            else:
                last_user_time = 'هیچ کاربری'
            
            stats_message = (
                "📊 آمار ربات:\n\n"
                f"👥 کل کاربران: {total_users}\n"
                f"⭐ کاربران پریمیوم: {premium_users}\n"
                f"🔹 کاربران معمولی: {regular_users}\n"
                f"🕒 آخرین ثبت نام: {last_user_time}\n\n"
                "📈 آمار به روزرسانی شد."
            )
            
            await update.message.reply_text(stats_message)
            
        except FileNotFoundError:
            await update.message.reply_text("❌ فایل کاربران یافت نشد.")
        except Exception as e:
            logger.error(f"Error calculating stats: {e}")
            await update.message.reply_text("❌ خطا در محاسبه آمار.")

    async def is_admin(self, user_id: int) -> bool:
        """بررسی اینکه کاربر ادمین است یا نه"""
        ADMINS = []  # ID ادمین‌ها
        return user_id in ADMINS

    async def premium(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """شروع فرآیند پریمیوم کردن کاربر"""
        if not await self.is_admin(update.effective_user.id):
            await update.message.reply_text("❌ شما دسترسی ادمین ندارید.")
            return ConversationHandler.END

        await update.message.reply_text(
            "لطفاً ID عددی کاربری که می‌خواهید پریمیوم کنید را ارسال کنید:\n\n"
            "برای لغو دستور /cancel را وارد کنید."
        )
        return PREMIUM_USER

    async def premium_user(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """پریمیوم کردن کاربر و به روزرسانی فایل اکسل"""
        try:
            user_id = int(update.message.text.strip())
            
            # خواندن فایل اکسل
            df = pd.read_excel(self.excel_file)
            
            # پیدا کردن کاربر با ID داده شده
            user_index = df[df['user_id'] == user_id].index
            
            if not user_index.empty:
                # به روزرسانی وضعیت پریمیوم کاربر
                df.at[user_index[0], 'is_premium'] = True
                
                # ذخیره تغییرات در فایل اکسل
                df.to_excel(self.excel_file, index=False)
                
                await update.message.reply_text(
                    f"✅ کاربر با ID {user_id} با موفقیت پریمیوم شد.\n"
                    "تغییرات در فایل اکسل اعمال شد."
                )
            else:
                await update.message.reply_text(
                    f"❌ کاربر با ID {user_id} یافت نشد.\n"
                    "لطفاً از صحت ID اطمینان حاصل کنید."
                )

        except ValueError:
            await update.message.reply_text("❌ لطفاً یک ID عددی معتبر وارد کنید.")
            return PREMIUM_USER
        except Exception as e:
            logger.error(f"Error: {e}")
            await update.message.reply_text("❌ خطا در پردازش درخواست.")
        
        return ConversationHandler.END

    async def cancel(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """لغو عملیات"""
        await update.message.reply_text("❌ عملیات لغو شد.")
        return ConversationHandler.END

    def run(self):
        print("🤖 ربات ادمین در حال اجراست...")
        self.application.run_polling()

if __name__ == "__main__":
    BOT_TOKEN = ""
    bot = AdminBot(BOT_TOKEN)
    bot.run()