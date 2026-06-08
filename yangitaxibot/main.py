"""
Taxi Bot - Main application module.
Handles Telegram bot commands and message processing for taxi ride sharing.
"""
import asyncio
import logging
import tempfile
from datetime import datetime
from typing import Optional, Dict, Any

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ContextTypes,
)
from telegram.constants import ChatType

from config import Config
from database import Database
from ai_parser import AIParser

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

db = Database()
parser = AIParser(Config.LOCATIONS_FILE)


async def detect_group_location(chat_id: int, chat_title: str, chat_description: str) -> str:
    cached = await db.get_group_location(chat_id)
    if cached:
        return cached

    text_to_check = f"{chat_title} {chat_description}".lower()

    for location_name, aliases in parser.locations.items():
        all_variants = [location_name.lower()] + aliases
        for variant in all_variants:
            if variant in text_to_check:
                await db.set_group_location(chat_id, location_name)
                return location_name

    await db.set_group_location(chat_id, parser.default_location)
    return parser.default_location


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    await db.add_user(user.id, user.username or "", user.first_name or "")

    if chat.type == ChatType.PRIVATE:
        welcome_text = (
            f"Assalomu alaykum, {user.first_name}! 🚖\n\n"
            "Taxi haydovchisi sifatida ro'yxatdan o'tish uchun quyidagi ma'lumotlarni yuboring:\n"
            "1. Telefon raqamingiz\n"
            "2. Davlat raqami (mashina nomeri)\n\n"
            "Masalan: +998901234567 01A123BC\n\n"
            "Buyurtmalar: /buyruqlar\n"
            "Balans: /balans\n"
            "Yordam: /help"
        )
        await update.message.reply_text(welcome_text)
    else:
        group_location = await detect_group_location(
            chat.id, chat.title, chat.description or ""
        )
        await update.message.reply_text(
            f"🚖 Taxi Bot ishga tushdi!\n"
            f"Guruh joylashuvi: {group_location}\n\n"
            "Yo'lovchi va taxi e'lonlari avtomatik aniqlanadi."
        )


async def register_driver_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    if chat.type != ChatType.PRIVATE:
        return

    text = update.message.text or ""
    parts = text.split()

    if len(parts) >= 2:
        phone = parts[0]
        car_number = parts[1].upper()

        if phone.startswith("+") and len(phone) >= 12:
            await db.register_driver(user.id, phone, car_number)
            await update.message.reply_text(
                f"✅ Haydovchi sifatida ro'yxatdan o'tdingiz!\n"
                f"Telefon: {phone}\n"
                "Mashina: {car_number}\n\n"
                "Sizga 10000 so'm bonus berildi.\n"
                "Endi guruhda e'lon qoldirishingiz mumkin."
            )
        else:
            await update.message.reply_text(
                "❌ Telefon raqami noto'g'ri formatda.\n"
                "Masalan: +998901234567 01A123BC"
            )
    else:
        await update.message.reply_text(
            "Iltimos, telefon raqam va davlat raqamini yozing.\n"
            "Masalan: +998901234567 01A123BC"
        )


async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    if chat.type != ChatType.PRIVATE:
        await update.message.reply_text("Bu buyruq faqat private chatda ishlaydi.")
        return

    stats = await db.get_user_stats(user.id)
    balance = stats.get("balance", 0)
    passengers = stats.get("passengers_count", 0)
    total_spent = stats.get("total_spent", 0)

    text = (
        f"💰 Balans: {balance} so'm\n"
        f"🚕 Olingan yo'lovchilar: {passengers}\n"
        f"💸 Jami yechilgan: {total_spent} so'm"
    )
    await update.message.reply_text(text)


async def admin_add_balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if user.id not in Config.ADMIN_IDS:
        return

    if len(context.args) < 2:
        await update.message.reply_text(
            "Foydalanish: /toldir user_id summa\nMasalan: /toldir 123456789 50000"
        )
        return

    try:
        target_user_id = int(context.args[0])
        amount = int(context.args[1])
    except ValueError:
        await update.message.reply_text("user_id va summa raqam bo'lishi kerak.")
        return

    await db.update_balance(target_user_id, amount)
    await db.add_transaction(
        target_user_id, amount, "admin_topup", f"Admin tomonidan to'ldirildi: {amount}"
    )

    await update.message.reply_text(
        f"✅ {target_user_id} foydalanuvchiga {amount} so'm qo'shildi."
    )

    try:
        await context.bot.send_message(
            target_user_id, f"💰 Balansingizga {amount} so'm qo'shildi."
        )
    except Exception:
        pass


async def admin_panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if user.id not in Config.ADMIN_IDS:
        await update.message.reply_text("Faqat adminlar uchun.")
        return

    stats = await db.get_all_stats()

    text = (
        f"📊 Admin Panel\n\n"
        f"👤 Foydalanuvchilar: {stats['users']}\n"
        f"🚖 Taxi soni: {stats['drivers']}\n"
        f"📦 Aktiv e'lonlar: {stats['active_orders']}\n"
        f"💰 Jami tushum: {stats['total_revenue']} so'm\n"
        f"📊 Bugungi tranzaksiyalar: {stats['today_transactions']}"
    )
    await update.message.reply_text(text)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    help_text = (
        "🚖 Taxi Bot - Foydalanish qo'llanmasi\n\n"
        "📍 Yo'lovchi uchun:\n"
        "Guruhda shunchaki yozing:\n"
        "- 'Ishtxondaman, Qizilqoshga boraman'\n"
        "- 'taxi kerak, Andoqdan uyga qaytaman'\n"
        "- 'joy kerak, qishloqqa ketaman'\n\n"
        "🚕 Taxi uchun:\n"
        "1. /start orqali ro'yxatdan o'ting\n"
        "2. Guruhda yozing:\n"
        "- 'Qizilqoshdan Ishtxonga 2 kishiga joy bor'\n"
        "- '05:30 ketaman, Andoq tomonga'\n"
        "- 'ertaga olib ketaman, 3 kishilik joy'\n\n"
        "📍 Joylarni ko'rish: @t1\n"
        "🔍 Qidiruv: @t1 isht\n"
        "📋 Buyurtmalar: /buyruqlar\n"
        "💰 Balans: /balans\n"
        "📊 Admin: /admin"
    )
    await update.message.reply_text(help_text)


async def locations_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat

    if chat.type == ChatType.PRIVATE:
        locations_list = list(parser.locations.keys())
        text = "📍 Mavjud joylar:\n" + "\n".join(f"• {loc}" for loc in locations_list)
        await update.message.reply_text(text)
        return

    group_location = await detect_group_location(chat.id, chat.title, chat.description or "")
    await update.message.reply_text(f"📍 Guruh joylashuvi: {group_location}")


async def handle_voice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    if chat.type == ChatType.PRIVATE:
        return

    voice = update.message.voice
    file = await context.bot.get_file(voice.file_id)

    with tempfile.NamedTemporaryFile(suffix=".ogg", delete=False) as tmp:
        await file.download_to_drive(tmp.name)
        audio_path = tmp.name

    try:
        from faster_whisper import WhisperModel

        model = WhisperModel("tiny", compute_type="int8")
        segments, _ = model.transcribe(audio_path, language="uz")
        transcribed_text = " ".join([segment.text for segment in segments])

        if transcribed_text.strip():
            update.message.text = transcribed_text
            await handle_message(update, context)
        else:
            await update.message.reply_text("🎤 Ovoz aniqlanmadi.")
    except Exception as e:
        logger.error(f"Voice transcription error: {e}")
        await update.message.reply_text("❌ Ovozni matnga aylantirishda xatolik.")
    finally:
        if os.path.exists(audio_path):
            os.unlink(audio_path)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    chat = update.effective_chat

    if chat.type == ChatType.PRIVATE:
        if not await db.get_driver(user.id):
            await register_driver_handler(update, context)
        return

    if not update.message.text:
        return

    text = update.message.text

    if text.startswith("@t1"):
        await handle_t1_command(update, context)
        return

    await db.add_user(user.id, user.username or "", user.first_name or "")

    group_location = await detect_group_location(chat.id, chat.title, chat.description or "")

    parsed = parser.parse(text, group_location)

    if not parsed:
        return

    if parsed["confidence"] < Config.CONFIDENCE_THRESHOLD:
        return

    if not await db.check_spam(user.id):
        msg = await update.message.reply_text("❌ Juda ko'p e'lon yuboryapsiz.")
        await asyncio.sleep(5)
        await msg.delete()
        await update.message.delete()
        return

    order_type = parsed["type"]

    if await db.has_active_order(user.id, order_type):
        msg = await update.message.reply_text(
            "❌ Sizda allaqachon aktiv e'lon bor."
        )
        await asyncio.sleep(5)
        await msg.delete()
        await update.message.delete()
        return

    if order_type == "driver":
        driver = await db.get_driver(user.id)
        if not driver:
            msg = await update.message.reply_text(
                "❌ Taxi haydovchisi sifatida ro'yxatdan o'tishingiz kerak.\n/start buyrug'ini bosing."
            )
            await asyncio.sleep(5)
            await msg.delete()
            await update.message.delete()
            return

        balance = await db.get_balance(user.id)
        if balance < Config.MIN_BALANCE_FOR_DRIVER:
            msg = await update.message.reply_text(
                f"❌ Balans yetarli emas. Minimal {Config.MIN_BALANCE_FOR_DRIVER} so'm bo'lishi kerak."
            )
            await asyncio.sleep(5)
            await msg.delete()
            await update.message.delete()
            return

    await db.log_spam(user.id, f"create_{order_type}")

    from_loc = parsed["from"]
    to_loc = parsed["to"]
    seats = parsed.get("seats", 4)

    order_msg = await post_order_message(
        context.bot, chat.id, user, order_type, from_loc, to_loc, seats
    )

    order_id = await db.create_order(
        user.id, chat.id, order_msg.message_id, order_type, from_loc, to_loc, seats
    )

    await update.message.delete()

    await asyncio.sleep(Config.ORDER_EXPIRY_MINUTES * 60)
    await db.close_order(order_id)


async def post_order_message(
    bot,
    chat_id: int,
    user,
    order_type: str,
    from_loc: str,
    to_loc: str,
    seats: int,
):
    if order_type == "passenger":
        text = (
            f"🚕 YO'LOVCHI\n"
            f"👤 {user.first_name}"
            f"{' @' + user.username if user.username else ''}\n"
            f"📍 {from_loc} → {to_loc}\n"
        )
        keyboard = [[InlineKeyboardButton("🧍 MEN OLIB KETAMAN", callback_data=f"take_{user.id}")]]
    else:
        text = (
            f"🚖 TAXI\n"
            f"👤 {user.first_name}"
            f"{' @' + user.username if user.username else ''}\n"
            f"📍 {from_loc} → {to_loc}\n"
            f"🚕 Bo'sh joylar: {seats}\n"
        )
        keyboard = [[InlineKeyboardButton("🚕 MEN KETAMAN", callback_data=f"ride_{user.id}")]]

    reply_markup = InlineKeyboardMarkup(keyboard)
    return await bot.send_message(chat_id, text, reply_markup=reply_markup)


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    data = query.data
    chat = update.effective_chat

    if chat.type != ChatType.PRIVATE:
        return

    parts = data.split("_")
    action = parts[0]
    target_user_id = int(parts[1])

    current_user = update.effective_user

    if action == "take":
        passenger_id = target_user_id
        driver_id = current_user.id

        driver = await db.get_driver(driver_id)
        if not driver:
            await query.edit_message_text("❌ Siz taxi haydovchisi emassiz.")
            return

        balance = await db.get_balance(driver_id)
        if balance < 1000:
            await query.edit_message_text("❌ Balans yetarli emas.")
            return

        passenger = await db.get_user(passenger_id)

        username_val = ""
        if passenger and passenger.get("username"):
            username_val = f"@{passenger.get('username')}"
        else:
            username_val = "yoq"

        contact_info = (
            f"🚕 Yangi yo'lovchi!\n\n"
            f"👤 Yo'lovchi: {passenger.get('first_name', '') if passenger else ''}\n"
            f"📱 Username: {username_val}\n"
            f"📞 Telefon: {passenger.get('phone', 'berilmagan') if passenger else 'berilmagan'}\n\n"
            f"💰 1000 so'm balansdan yechildi."
        )

        await db.deduct_for_passenger(driver_id)

        order_id = None
        async with __import__("aiosqlite").connect(db.db_path) as db_conn:
            db_conn.row_factory = __import__("aiosqlite").Row
            cursor = await db_conn.execute(
                """
                SELECT order_id FROM orders 
                WHERE user_id = ? AND order_type = 'passenger' AND status = 'active'
                ORDER BY created_at DESC LIMIT 1
            """,
                (passenger_id,),
            )
            row = await cursor.fetchone()
            if row:
                order_id = row["order_id"]

        if order_id:
            remaining = await db.decrease_seats(order_id)
            if remaining <= 0:
                await db.close_order(order_id)

        await query.edit_message_text(contact_info)

        try:
            driver_info = (
                f"🚖 Taxi topildi!\n\n"
                f"👤 Haydovchi: {driver.get('first_name', current_user.first_name)}\n"
                f"📞 Telefon: {driver.get('phone', 'berilmagan')}\n"
                f"🚗 Mashina: {driver.get('car_number', 'berilmagan')}\n\n"
                "Haydovchi siz bilan bog'lanadi."
            )
            await context.bot.send_message(passenger_id, driver_info)
        except Exception:
            pass

    elif action == "ride":
        driver_id = target_user_id
        passenger_id = current_user.id

        driver = await db.get_driver(driver_id)
        passenger = await db.get_user(passenger_id)

        username_val = ""
        if passenger and passenger.get("username"):
            username_val = f"@{passenger.get('username')}"
        else:
            username_val = "yoq"

        contact_info = (
            f"🚕 Yo'lovchi rozilik bildirdi!\n\n"
            f"👤 Yo'lovchi: {passenger.get('first_name', '') if passenger else ''}\n"
            f"📱 Username: {username_val}\n"
            f"📞 Telefon: {passenger.get('phone', 'berilmagan') if passenger else 'berilmagan'}\n\n"
            "Yo'lovchi bilan bog'laning."
        )

        await query.edit_message_text(contact_info)

        try:
            driver_first = driver.get("first_name", "") if driver else ""
            driver_phone = driver.get("phone", "berilmagan") if driver else "berilmagan"
            driver_car = driver.get("car_number", "berilmagan") if driver else "berilmagan"

            passenger_info = (
                f"🚖 Taxi tasdiqlandi!\n\n"
                f"👤 Haydovchi: {driver_first}\n"
                f"📞 Telefon: {driver_phone}\n"
                f"🚗 Mashina: {driver_car}\n\n"
                "Haydovchi siz bilan bog'lanadi."
            )
            await context.bot.send_message(driver_id, passenger_info)
        except Exception:
            pass


async def handle_t1_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    text = update.message.text if update.message else ""

    args = text.split()[1:] if text else []

    if not args:
        locations_list = list(parser.locations.keys())
        page = 0
        per_page = 20
        total_pages = (len(locations_list) + per_page - 1) // per_page

        start_idx = page * per_page
        end_idx = min(start_idx + per_page, len(locations_list))
        page_items = locations_list[start_idx:end_idx]

        text_out = "📍 Mavjud joylar:\n" + "\n".join(f"• {loc}" for loc in page_items)

        if total_pages > 1:
            keyboard = []
            row = []
            if page > 0:
                row.append(InlineKeyboardButton("⬅️ Oldingi", callback_data=f"loc_page_{page-1}"))
            if page < total_pages - 1:
                row.append(InlineKeyboardButton("➡️ Keyingi", callback_data=f"loc_page_{page+1}"))
            if row:
                keyboard.append(row)
            reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
        else:
            reply_markup = None

        await update.message.reply_text(text_out, reply_markup=reply_markup)
        return

    query = " ".join(args).lower()

    if query == "help":
        await help_command(update, context)
        return

    if query == "route":
        route_text = (
            "📋 Namunaviy e'lonlar:\n\n"
            "🚕 Yo'lovchi:\n"
            "- 'Ishtxondaman, Qizilqoshga boraman'\n"
            "- 'taxi kerak, Andoqdan uyga qaytaman'\n\n"
            "🚖 Taxi:\n"
            "- 'Qizilqoshdan Ishtxonga 2 kishiga joy bor'\n"
            "- '05:30 ketaman, Andoq tomonga'"
        )
        await update.message.reply_text(route_text)
        return

    results = []
    for loc_name, aliases in parser.locations.items():
        if query in loc_name.lower():
            results.append(loc_name)
        else:
            for alias in aliases:
                if query in alias.lower():
                    results.append(loc_name)
                    break

    if results:
        text_out = "📍 Topildi:\n" + "\n".join(f"• {r}" for r in results[:20])
        await update.message.reply_text(text_out)
    else:
        await update.message.reply_text("❌ Joy topilmadi.")


async def handle_location_page(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    page = int(query.data.split("_")[-1])
    locations_list = list(parser.locations.keys())
    per_page = 20
    total_pages = (len(locations_list) + per_page - 1) // per_page

    start_idx = page * per_page
    end_idx = min(start_idx + per_page, len(locations_list))
    page_items = locations_list[start_idx:end_idx]

    text_out = "📍 Mavjud joylar:\n" + "\n".join(f"• {loc}" for loc in page_items)

    keyboard = []
    row = []
    if page > 0:
        row.append(InlineKeyboardButton("⬅️ Oldingi", callback_data=f"loc_page_{page-1}"))
    if page < total_pages - 1:
        row.append(InlineKeyboardButton("➡️ Keyingi", callback_data=f"loc_page_{page+1}"))
    if row:
        keyboard.append(row)

    reply_markup = InlineKeyboardMarkup(keyboard) if keyboard else None
    await query.edit_message_text(text_out, reply_markup=reply_markup)


async def cleanup_task(application: Application):
    while True:
        await asyncio.sleep(Config.CLEANUP_INTERVAL_SECONDS)
        await db.cleanup_expired_orders()
        logger.info("Cleanup task completed.")


async def delete_non_order_messages(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    message = update.message

    if chat.type != ChatType.GROUP and chat.type != ChatType.SUPERGROUP:
        return

    if message.from_user.id == context.bot.id:
        return

    if message.text and message.text.startswith("@t1"):
        return

    text = message.text or ""
    parsed = parser.parse(text, await detect_group_location(chat.id, chat.title, chat.description or ""))

    if parsed and parsed.get("confidence", 0) >= 0.60:
        return

    try:
        await message.delete()
    except Exception:
        pass


def main():
    application = Application.builder().token(Config.TOKEN).build()

    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("balans", balance_command))
    application.add_handler(CommandHandler("admin", admin_panel))
    application.add_handler(CommandHandler("toldir", admin_add_balance))
    application.add_handler(CommandHandler("locations", locations_command))
    application.add_handler(CommandHandler("buyruqlar", help_command))

    application.add_handler(
        MessageHandler(filters.VOICE & ~filters.COMMAND, handle_voice)
    )

    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    application.add_handler(CallbackQueryHandler(handle_callback))
    application.add_handler(CallbackQueryHandler(handle_location_page, pattern="^loc_page_"))

    application.add_handler(
        MessageHandler(filters.ALL & ~filters.COMMAND, delete_non_order_messages)
    )

    application.job_queue.run_once(cleanup_task, when=0)

    logger.info("Bot polling mode da ishga tushdi...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
