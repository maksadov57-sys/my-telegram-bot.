import telebot, time, threading, re, os
from flask import Flask
from telebot import types

# --- SOZLAMALAR ---
TOKEN = "8639157744:AAHsWkKxtZKurqStoFl_x3N7PPj7llWcJpE"
bot = telebot.TeleBot(TOKEN)
OWNER_ID = 6385063814 
KANAL_USER = "NegaFizika2011" 

app = Flask(__name__)
user_data = {}

# --- FLASK SERVER (RENDER UCHUN) ---
@app.route('/')
def home():
    return "Bot is running perfectly!"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

# --- FUNKSIYALAR ---
def check_sub(user_id):
    """Kanalga obunani tekshirish"""
    try:
        member = bot.get_chat_member(f"@{KANAL_USER}", user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception:
        return True 

# --- START BUYRUG'I ---
@bot.message_handler(commands=['start'])
def start_command(message):
    if message.chat.type != 'private':
        return

    # Majburiy obuna tekshiruvi
    if not check_sub(message.from_user.id):
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("📢 Kanalga a'zo bo'lish", url=f"https://t.me/{KANAL_USER}"))
        markup.add(types.InlineKeyboardButton("✅ Tekshirish", callback_data="check_subscription"))
        bot.send_message(
            message.chat.id, 
            f"Botdan foydalanish uchun @{KANAL_USER} kanaliga a'zo bo'ling!", 
            reply_markup=markup
        )
        return

    # Asosiy menyu
    markup = types.InlineKeyboardMarkup(row_width=1)
    add_group_url = f"https://t.me/{bot.get_me().username}?startgroup=true"
    markup.add(types.InlineKeyboardButton("➕ Botni guruhga qo'shish", url=add_group_url))
    
    if message.from_user.id == OWNER_ID:
        markup.add(types.InlineKeyboardButton("⚙️ Admin Panel (E'lon)", callback_data="admin_panel"))
    
    bot.send_message(
        message.chat.id, 
        "Assalomu alaykum! Men guruhlarni reklama va so'kinishdan himoya qiluvchi botman.\n\n"
        "Botni guruhga qo'shing va admin huquqini bering!", 
        reply_markup=markup
    )

# --- CALLBACK (TUGMALAR) MANTIQI ---
@bot.callback_query_handler(func=lambda call: True)
def handle_callbacks(call):
    if call.data == "check_subscription":
        if check_sub(call.from_user.id):
            bot.delete_message(call.message.chat.id, call.message.message_id)
            start_command(call.message)
        else:
            bot.answer_callback_query(call.id, "Siz hali a'zo bo'lmadingiz!", show_alert=True)
            
    elif call.data == "admin_panel" and call.from_user.id == OWNER_ID:
        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("👤 Bitta odamga xabar", callback_data="send_to_one"))
        markup.add(types.InlineKeyboardButton("🏠 Bosh menyu", callback_data="back_home"))
        bot.edit_message_text("Admin paneliga xush kelibsiz:", call.message.chat.id, call.message.message_id, reply_markup=markup)
        
    elif call.data == "send_to_one":
        bot.send_message(call.message.chat.id, "Xabar yubormoqchi bo'lgan foydalanuvchining ID raqamini kiriting:")
        user_data[call.message.chat.id] = {'step': 'waiting_id'}

    elif call.data == "back_home":
        bot.delete_message(call.message.chat.id, call.message.message_id)
        start_command(call.message)

# --- ADMIN XABAR YUBORISH JARAYONI ---
@bot.message_handler(func=lambda m: m.chat.id in user_data)
def admin_process(message):
    current_step = user_data[message.chat.id]['step']
    
    if current_step == 'waiting_id':
        if message.text.isdigit():
            user_data[message.chat.id]['target_id'] = message.text
            user_data[message.chat.id]['step'] = 'waiting_message'
            bot.send_message(message.chat.id, "Endi yuboriladigan xabarni yozing (matn, rasm yoki reklama):")
        else:
            bot.send_message(message.chat.id, "Faqat raqamlardan iborat ID kiriting!")
            
    elif current_step == 'waiting_message':
        target = user_data[message.chat.id]['target_id']
        try:
            bot.send_message(target, f"📩 **Admin xabari:**\n\n{message.text}", parse_mode="Markdown")
            bot.send_message(message.chat.id, "✅ Xabar muvaffaqiyatli yuborildi!")
        except Exception as e:
            bot.send_message(message.chat.id, f"❌ Xatolik: Foydalanuvchi botni bloklagan bo'lishi mumkin.")
        del user_data[message.chat.id]

# --- GURUH FILTRI (ASOSIY QISM) ---
@bot.message_handler(func=lambda m: m.chat.type in ['group', 'supergroup'])
def group_filter(message):
    if not message.text and not message.caption:
        return

    content = (message.text or message.caption).lower()
    
    # Reklama va so'kinish filtri
    forbidden_words = ["sotiladi", "qotoq", "ko't", "am", "sikaman", "jalap", "t.me/", "http", "@"]
    
    if any(word in content for word in forbidden_words):
        # Adminlarni tekshirish (Adminlar reklama tashlay oladi)
        status = bot.get_chat_member(message.chat.id, message.from_user.id).status
        if status not in ['administrator', 'creator']:
            try:
                bot.delete_message(message.chat.id, message.message_id)
                # Foydalanuvchini ogohlantirish (ixtiyoriy)
                # bot.send_message(message.chat.id, f"@{message.from_user.username} reklama/so'kinish taqiqlangan!")
            except Exception:
                pass

# --- BOTNI ISHGA TUSHIRISH ---
if __name__ == "__main__":
    # Flaskni alohida oqimda ishga tushirish
    threading.Thread(target=run_flask, daemon=True).start()
    
    print("Bot ishga tushdi...")
    while True:
        try:
            bot.polling(none_stop=True, interval=2, timeout=20)
        except Exception as e:
            print(f"Polling error: {e}")
            time.sleep(5)