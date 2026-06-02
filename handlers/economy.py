import asyncio
import time
from telegram import Update
from telegram.ext import ContextTypes
import sketchbotlib

async def _generic_economy(update: Update, context: ContextTypes.DEFAULT_TYPE, func, *args):
    try:
        msg = update.message or update.edited_message
        if not msg:
            return
        usuario = "@" + msg.from_user['username']
        status = await func(usuario, "whitelist", *args)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error: {e}")

async def wax_wallet_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        msg = update.message or update.edited_message
        if not msg:
            return
        txt = str(msg.text).lower()
        usuario = "@" + msg.from_user['username']
        user_id = str(msg.from_user['id'])
        status = await sketchbotlib.mywax(user_id, usuario, "whitelist", txt)
        await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")
    except Exception as e:
        print(f"Error in wax_wallet: {e}")

async def balance_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _generic_economy(update, context, sketchbotlib.balance_token)

async def user_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await _generic_economy(update, context, sketchbotlib.user_stats)

async def send_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.tip_tokens, txt)

async def send_love_tokens(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.send_love, txt)

async def skart_to_love(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.swap_skart2love, txt)

async def love_to_skart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.swap_love2skart, txt)

async def withdraw_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.withdrawn_tokens, txt)

async def withdraw_love_token(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.withdraw_love, txt)

async def deposit_skart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.deposit_skart, txt)

async def deposit_love(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = update.message or update.edited_message
    if not msg: return
    txt = str(msg.text).lower()
    await _generic_economy(update, context, sketchbotlib.deposit_love, txt)
