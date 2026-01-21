import json
from datetime import datetime
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, CommandHandler
from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")  # better name: TELEGRAM_BOT_TOKEN
CHAT_ID = int(os.getenv("CHAT_ID"))
FILE = "birthday.json"


def load_birthdays():
    if not os.path.exists(FILE):
        return {}
    try:
        with open(FILE, "r") as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        print("Error reading birthday file.")
        return {}


def save_birthdays(data):
    try:
        with open(FILE, "w") as f:
            json.dump(data, f, indent=4)
    except IOError:
        print("Error saving birthday file.")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎉 Birthday Reminder Bot 🎉\n"
        "Commands:\n"
        "/add <name> <DD-MM>\n"
        "/list\n"
        "/delete <name>"
    )

async def add_birthday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) != 2:
        await update.effective_chat.send_message("Usage: /add Name DD-MM")
        return

    name, date_str = context.args
    try:
        datetime.strptime(date_str, "%d-%m")
    except ValueError:
        await update.effective_chat.send_message("Invalid date format. Use DD-MM.")
        return

    birthdays = load_birthdays()
    birthdays[name] = date_str
    save_birthdays(birthdays)

    await update.effective_chat.send_message(f"✅ Birthday for {name} added: {date_str}")

async def delete_birthday(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if(len(context.args) != 1):
        await update.effective_chat.send_message("Usage: /delete Name")
        return

    name = context.args[0]
    birthdays = load_birthdays()
    if name in birthdays:
        del birthdays[name]
        save_birthdays(birthdays)
        await update.effective_chat.send_message(f"✅ Birthday for {name} deleted.")
    else:
        await update.effective_chat.send_message(f"❌ No birthday found for {name}.")


async def list_birthdays(update: Update, context: ContextTypes.DEFAULT_TYPE):
    birthdays = load_birthdays()
    if not birthdays:
        await update.effective_chat.send_message("No birthdays saved yet.")
        return
    msg = "🎂 Saved Birthdays:\n" + "\n".join(f"{n}: {d}" for n, d in birthdays.items())
    await update.message.reply_text(msg)


async def birthday_job(context: ContextTypes.DEFAULT_TYPE):
    today = datetime.now().strftime("%d-%m")
    birthdays = load_birthdays()

    for name, date_str in birthdays.items():
        if date_str == today:
            await context.bot.send_message(
                chat_id=CHAT_ID,
                text=f"🎉 Today is {name}'s birthday! 🎂"
            )


def main():

    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_birthday))
    app.add_handler(CommandHandler("list", list_birthdays))
    app.add_handler(CommandHandler("delete", delete_birthday))

    # run once at startup, then every 24h
    app.job_queue.run_once(birthday_job, when=1)
    app.job_queue.run_repeating(birthday_job, interval=86400, first=86400)

    app.run_polling()


if __name__ == "__main__":
    main()
