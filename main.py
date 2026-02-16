import os
import yt_dlp
import asyncio
from fastapi import FastAPI, Request
from telegram import Update, Bot
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from telegram.request import HTTPXRequest

# ==========================
# CONFIG
# ==========================

import os

BOT_TOKEN = os.getenv("BOT_TOKEN")
WEBHOOK_URL = os.getenv("WEBHOOK_URL")

DOWNLOAD_FOLDER = "downloads"
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

# ==========================
# FASTAPI APP
# ==========================

app = FastAPI()

# Telegram Application
request = HTTPXRequest()
telegram_app = Application.builder().token(BOT_TOKEN).request(request).build()


# ==========================
# DOWNLOAD FUNCTION
# ==========================

async def download_video(url: str) -> str:
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, sync_download, url)


def sync_download(url: str) -> str:
    ydl_opts = {
        "format": "bv*+ba/b",
        "outtmpl": f"{DOWNLOAD_FOLDER}/%(title)s.%(ext)s",
        "noplaylist": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        filename = ydl.prepare_filename(info)

    return filename


# ==========================
# MESSAGE HANDLER
# ==========================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text

    if "youtube.com" not in text and "youtu.be" not in text:
        await update.message.reply_text("Please send a valid YouTube link.")
        return

    await update.message.reply_text("Downloading... Please wait.")

    try:
        file_path = await download_video(text)

        await update.message.reply_document(
            document=open(file_path, "rb"),
            caption="Here is your video 🎬"
        )

        os.remove(file_path)

    except Exception as e:
        await update.message.reply_text(f"Error: {str(e)}")


telegram_app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))


# ==========================
# WEBHOOK ROUTE
# ==========================

@app.post("/webhook")
async def webhook(request: Request):
    data = await request.json()
    update = Update.de_json(data, telegram_app.bot)
    await telegram_app.process_update(update)
    return {"status": "ok"}


# ==========================
# STARTUP EVENT
# ==========================

@app.on_event("startup")
async def on_startup():
    await telegram_app.bot.set_webhook(WEBHOOK_URL)
