from rubka import Robot
import re
import sqlite3
import random
from datetime import datetime
import time

# ⚠️ تنظیمات اصلی
TOKEN = "DAHGDI0YLPBDHJGTCIYNXNWQGTRCSVYZUSQBIZRPYSKUWJYCNAMLHFQRFBHGRSEP"
ADMIN_ID = "u0K7zBm017f7a9c9d9062aa708e43664" 
MY_GROUP_ID = "g0II8FU0c0ffded62d6ced58fdd3bf33" 

bot = Robot(token=TOKEN)

# ==========================================
# 🗄️ راه‌اندازی دیتابیس
# ==========================================
conn = sqlite3.connect('bot_data.db', check_same_thread=False)
cursor = conn.cursor()
cursor.execute("CREATE TABLE IF NOT EXISTS users (user_id TEXT PRIMARY KEY, msg_count INTEGER DEFAULT 0, coins INTEGER DEFAULT 0, is_muted INTEGER DEFAULT 0)")
cursor.execute("CREATE TABLE IF NOT EXISTS group_settings (chat_id TEXT PRIMARY KEY, is_locked INTEGER, anti_link INTEGER, anti_forward INTEGER)")
cursor.execute("INSERT OR IGNORE INTO group_settings (chat_id, is_locked, anti_link, anti_forward) VALUES (?, 0, 1, 1)", (MY_GROUP_ID,))
conn.commit()

# کلمات ممنوعه
BAD_WORDS = ["فحش1", "فحش2", "کلمه_زشت"]

# فکت‌های تصادفی
FACTS = [
    "آیا می‌دانستید که عسل هرگز فاسد نمی‌شود؟",
    "آیا می‌دانستید که قلب میگو در سر آن قرار دارد؟",
    "آیا می‌دانستید که یک روز در زهره از یک سال در زمین طولانی‌تر است؟",
    "آیا می‌دانستید که حلزون می‌تواند تا ۳ سال بخوابد؟"
]

last_msg_time = {}

def is_admin(user_id):
    return str(user_id) == ADMIN_ID

def get_user_data(user_id):
    # ۱۰ سکه هدیه برای کاربر جدید
    cursor.execute("INSERT OR IGNORE INTO users (user_id, coins) VALUES (?, 10)", (str(user_id),))
    conn.commit()
    cursor.execute("SELECT msg_count, coins, is_muted FROM users WHERE user_id=?", (str(user_id),))
    return cursor.fetchone()

def get_setting(chat_id, setting_name):
    cursor.execute(f"SELECT {setting_name} FROM group_settings WHERE chat_id=?", (str(chat_id),))
    result = cursor.fetchone()
    return result[0] if result else 0

@bot.on_message()
async def handle_messages(bot, message):
    chat_id = message.chat_id
    user_id = message.sender_id
    text = message.text.strip() if message.text else ""

    if not text:
        return

    # ۱. گرفتن اطلاعات کاربر (و هدیه ۱۰ سکه)
    user_data = get_user_data(user_id)
    
    # اگر کاربر سکوت بود
    if user_data[2] == 1 and not is_admin(user_id):
        try: await bot.delete_message(chat_id, message.message_id)
        except: pass
        return

    # ۲. سیستم ضد اسپم (فقط برای ادمین اجرا نشه)
    if not is_admin(user_id):
        current_time = time.time()
        if user_id in last_msg_time:
            if current_time - last_msg_time[user_id] < 1.5: # اگر در ۱.۵ ثانیه پیام پشت سر هم بفرسته
                try:
                    await bot.delete_message(chat_id, message.message_id)
                    await message.reply("⚠️ لطفاً آرام‌تر! از اسپم خودداری کنید.")
                except: pass
                return
        last_msg_time[user_id] = current_time

    # ۳. ثبت آمار و افزایش سکه (به ازای هر پیام ۱ سکه)
    # این کار برای همه (حتی ادمین) انجام میشه تا سکه‌هاشون زیاد بشه
    cursor.execute("UPDATE users SET msg_count = msg_count + 1, coins = coins + 1 WHERE user_id=?", (str(user_id),))
    conn.commit()
    
    # آپدیت کردن موجودی در متغیر
    user_data = get_user_data(user_id)

    # ۴. دستورات کاربران
    if text in ["/start", "منو", "راهنما"]:
        menu_text = (
            "🤖 **منوی اصلی ربات**\n\n"
            "🎮 **بخش سرگرمی:**\n"
            "تاس، جک، فال، فکت، هوا، تاریخ، حدس\n\n"
            "💰 **بخش اقتصاد:**\n"
            "سکه‌هام، آمار\n\n"
            "👑 **دستورات ادمین:**\n"
            "قفل، بازکردن، حذف، سکوت، رفع سکوت"
        )
        await message.reply(menu_text)
        return

    if text in ["آمار", "آمار من"]:
        await message.reply(f"📊 آمار شما:\nپیام‌ها: {user_data[0]}\nسکه‌ها: {user_data[1]}")
        return

    if text in ["سکه‌هام", "موجودی"]:
        await message.reply(f"💰 شما {user_data[1]} سکه دارید.")
        return

    if text == "تاس":
        await message.reply(f"🎲 {random.randint(1, 6)}")
        return
    if text in ["جک", "جوک"]:
        await message.reply(random.choice(["جوک ۱ 😂", "جوک ۲ 🤓", "جوک ۳ 🥲"]))
        return
    if text == "فال":
        if user_data[1] >= 1:
            cursor.execute("UPDATE users SET coins = coins - 1 WHERE user_id=?", (str(user_id),))
            conn.commit()
            await message.reply(f"🔮 فالت: {random.choice(['خوب ✨', 'صبور باش ⏳', 'خبر خوش 🌟'])}\n(۱ سکه کسر شد)")
        else:
            await message.reply("❌ سکه کافی نداری! (با ارسال پیام سکه جمع کن)")
        return
    if text == "فکت":
        await message.reply(f"💡 {random.choice(FACTS)}")
        return
    if text in ["تاریخ", "ساعت"]:
        now = datetime.now()
        await message.reply(f"📅 {now.strftime('%Y/%m/%d')} - ⏰ {now.strftime('%H:%M')}")
        return
    if text == "هوا":
        await message.reply("☀️ هوای امروز: آفتابی و معتدل.")
        return

    if text == "حدس":
        global current_guess_num
        current_guess_num = random.randint(1, 10)
        await message.reply("🎲 یک عدد بین ۱ تا ۱۰ انتخاب کردم. حدس بزن چیه؟")
        return
    if 'current_guess_num' in globals() and text.isdigit():
        guess = int(text)
        if guess == current_guess_num:
            cursor.execute("UPDATE users SET coins = coins + 5 WHERE user_id=?", (str(user_id),))
            conn.commit()
            await message.reply("🎉 آفرین! ۵ سکه بردی.")
            del globals()['current_guess_num']
        else:
            await message.reply("⬇️ کمتر!" if guess > current_guess_num else "⬆️ بیشتر!")
        return

    # ۷. دستورات ادمین
    if is_admin(user_id):
        if text == "قفل":
            cursor.execute("UPDATE group_settings SET is_locked=1 WHERE chat_id=?", (str(chat_id),))
            conn.commit()
            await message.reply("🔒 گروه قفل شد.")
            return
        elif text == "بازکردن":
            cursor.execute("UPDATE group_settings SET is_locked=0 WHERE chat_id=?", (str(chat_id),))
            conn.commit()
            await message.reply("🔓 گروه باز شد.")
            return
        elif text == "حذف" and hasattr(message, 'reply_to_message') and message.reply_to_message:
            try:
                await bot.delete_message(chat_id, message.reply_to_message.message_id)
                await bot.delete_message(chat_id, message.message_id)
            except: pass
            return
        elif text.startswith("سکوت ") and hasattr(message, 'reply_to_message') and message.reply_to_message:
            target_id = message.reply_to_message.sender_id
            cursor.execute("UPDATE users SET is_muted=1 WHERE user_id=?", (str(target_id),))
            conn.commit()
            await message.reply("🔇 کاربر سکوت شد.")
            return
        elif text == "رفع سکوت" and hasattr(message, 'reply_to_message') and message.reply_to_message:
            target_id = message.reply_to_message.sender_id
            cursor.execute("UPDATE users SET is_muted=0 WHERE user_id=?", (str(target_id),))
            conn.commit()
            await message.reply("🔊 سکوت کاربر برداشته شد.")
            return

    # ۸. سیستم امنیتی
    if not is_admin(user_id):
        if get_setting(chat_id, "is_locked") == 1:
            try: await bot.delete_message(chat_id, message.message_id)
            except: pass
            return
        if get_setting(chat_id, "anti_link") == 1 and re.search(r'(https?://|t\.me/|rubika\.ir/)', text):
            try:
                await bot.delete_message(chat_id, message.message_id)
                await message.reply("⚠️ ارسال لینک ممنوع است.")
            except: pass
            return
        if any(word in text for word in BAD_WORDS):
            try:
                await bot.delete_message(chat_id, message.message_id)
                await message.reply("⚠️ کلمات نامناسب ممنوع!")
            except: pass
            return

if __name__ == "__main__":
    print("ربات روشن شد...")
    bot.run()
