import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, WebAppInfo
from telegram.ext import ContextTypes
import sketchbotlib
import templates

async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        status = await sketchbotlib.list_NFT(usuario)
        await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id=update.message.message_thread_id if update.message else None, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in list_command: {e}")

async def buy_NFT_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        txt = str(update.message.text).lower()
        datatable = "whitelist"
        status = await sketchbotlib.buy_NFT(usuario, datatable, txt)
        await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id=update.message.message_thread_id if update.message else None, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in buy_NFT_command: {e}")

async def mynfts(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        button = InlineKeyboardButton(
            text="NFT Manager",
            url="https://brsketch.art/skm/"
        )
        keyboard = [[button]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        await update.message.reply_text(
            "Click on the button below to manage your NFTs:",
            reply_markup=reply_markup
        )
    except Exception as e:
        print(f"Error in mynfts: {e}")

async def my_templates(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        txt = str(update.message.text).lower()
        status = await templates.list_templates(usuario, txt) if asyncio.iscoroutinefunction(templates.list_templates) else templates.list_templates(usuario, txt)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in my_templates: {e}")

async def gallery(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pass

async def button_gallery(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pass
