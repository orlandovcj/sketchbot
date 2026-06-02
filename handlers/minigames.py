import asyncio
import time
from telegram import Update
from telegram.ext import ContextTypes
import sketchbotlib

async def roll_dice(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        txt = str(update.message.text).lower()
        parts = txt.split(); bet = parts[1] if len(parts) > 1 else "0.25"
        message = await context.bot.send_dice(chat_id=update.effective_chat.id, emoji="🎲")
        await asyncio.sleep(3)
        status = await sketchbotlib.roll(usuario, "whitelist", message.dice.value, bet)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in roll_dice: {e}")

async def slot_machine(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        message = await context.bot.send_dice(chat_id=update.effective_chat.id, emoji="🎰")
        await asyncio.sleep(3)
        status = await sketchbotlib.slot(usuario, "whitelist", message.dice.value)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in slot_machine: {e}")

async def throw_dart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        txt = str(update.message.text).lower()
        parts = txt.split(); bet = parts[1] if len(parts) > 1 else "1.0"
        message = await context.bot.send_dice(chat_id=update.effective_chat.id, emoji="🎯")
        await asyncio.sleep(3)
        status = await sketchbotlib.dart(usuario, "whitelist", message.dice.value, bet)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in throw_dart: {e}")

async def echo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        if update.message and update.message.reply_to_message and update.message.text == '❤️':
            usuario = "@" + update.message.from_user['username']
            status = await sketchbotlib.mine_token(usuario, "whitelist", "1")
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in echo: {e}")

async def play_jokenpo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pass
async def play_password(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        usuario = "@" + update.message.from_user['username']
        txt = str(update.message.text).lower()
        parts = txt.split()
        if len(parts) > 1:
            password = parts[1]
            status = await sketchbotlib.senha(usuario, "whitelist", password)
        else:
            status = "Please provide a password! Example: /pass mysecretpassword"
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in play_password: {e}")
async def tictactoe(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pass
