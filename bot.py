import time
from telegram import (
    Update, ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton
)
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    ContextTypes, filters, CallbackQueryHandler
)
import database

TOKEN = "8203448440:AAGrWM2IluQ_MomVb6NYfw9fdAETNdQAv5Q"

database.init_db()


def main_menu():
    return ReplyKeyboardMarkup(
        [
            ["➕ Vazifa qo‘shish", "📋 Vazifalarni ko‘rish"],
            ["📊 Statistika", "🧠 AI reja tuzish"]
        ],
        resize_keyboard=True
    )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    name = database.get_user(user_id)

    if not name:
        await update.message.reply_text("👤 Ism va familiyangni yoz:")
        context.user_data["await_name"] = True
        return

    await update.message.reply_text(
        f"Salom {name} 👋\nDavom etamizmi?",
        reply_markup=main_menu()
    )


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if context.user_data.get("await_name"):
        database.save_user(user_id, text)
        context.user_data.clear()
        await update.message.reply_text(
            f"Xush kelibsan {text} 😊",
            reply_markup=main_menu()
        )
        return

    if text == "➕ Vazifa qo‘shish":
        await update.message.reply_text("✍️ Vazifani yoz:")
        context.user_data["task"] = {}
        return

    if "task" in context.user_data and "text" not in context.user_data["task"]:
        context.user_data["task"]["text"] = text
        await update.message.reply_text("⏰ Necha daqiqadan keyin eslatsin?")
        return

    if "task" in context.user_data and "time" not in context.user_data["task"]:
        minutes = int(text)
        remind_at = int(time.time()) + minutes * 60
        context.user_data["task"]["time"] = remind_at

        await update.message.reply_text(
            f"💾 Saqlaymizmi?\n\n{context.user_data['task']['text']}",
            reply_markup=ReplyKeyboardMarkup(
                [["💾 Saqlash", "❌ Bekor"]],
                resize_keyboard=True
            )
        )
        return

    if text == "💾 Saqlash":
        t = context.user_data.pop("task")
        database.add_task(user_id, t["text"], t["time"])
        await update.message.reply_text("✅ Saqlandi", reply_markup=main_menu())
        return

    if text == "📋 Vazifalarni ko‘rish":
        tasks = database.get_tasks(user_id)
        if not tasks:
            await update.message.reply_text("📭 Vazifa yo‘q")
            return
        msg = "\n".join([f"{i}. {t} [{s}]" for i, t, s in tasks])
        await update.message.reply_text(msg)
        return

    if text == "📊 Statistika":
        total, done = database.stats(user_id)
        percent = int((done / total) * 100) if total else 0
        await update.message.reply_text(
            f"📊 Jami: {total}\n✅ Bajarilgan: {done}\n📈 {percent}%"
        )
        return

    if text == "🧠 AI reja tuzish":
        await update.message.reply_text(
            "🧠 AI tavsiyasi:\n"
            "1️⃣ Muhim ish\n2️⃣ O‘rtacha ish\n3️⃣ Yengil ish\n\n"
            "Xohlasang vazifa sifatida qo‘sh"
        )


async def reminder_job(context: ContextTypes.DEFAULT_TYPE):
    now = int(time.time())
    tasks = database.get_due_tasks(now)

    for task_id, user_id, text in tasks:
        buttons = InlineKeyboardMarkup(
            [[InlineKeyboardButton("✅ Bajarildi", callback_data=str(task_id))]]
        )
        await context.bot.send_message(
            chat_id=user_id,
            text=f"⏰ Eslatma:\n{text}",
            reply_markup=buttons
        )


async def callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    task_id = int(query.data)
    database.mark_done(task_id)
    await query.answer("Bajarildi")
    await query.edit_message_text("✅ Bajarildi deb belgilandi")


def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CallbackQueryHandler(callback))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))

    app.job_queue.run_repeating(reminder_job, interval=30, first=10)

    print("🤖 Bot ishga tushdi")
    app.run_polling()


if __name__ == "__main__":
    main()