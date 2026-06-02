import asyncio
import logging
import time
import html
import mysql.connector

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update, InputMediaPhoto, InlineQueryResultArticle, InputTextMessageContent
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, MessageHandler, ContextTypes, filters, InlineQueryHandler

#from telegram import Update, InlineQueryResultArticle, InputTextMessageContent, InlineKeyboardButton, InlineKeyboardMarkup
#from telegram.ext import Application, MessageHandler, ApplicationBuilder, ContextTypes, CallbackQueryHandler, CommandHandler, InlineQueryHandler, filters
from textblob import TextBlob

from csv import writer
from daltonapi.api import Atom
from waxNFTdispatcher import AssetSender
from datetime import datetime, timedelta

import json, os, re
import requests
import constants, responses, sync, random, templates, myassets, mypasses, mymagic, sketchbotlib, db
from handlers.economy import *
from handlers.minigames import *
from handlers.marketplace import *


atom = Atom()

# Imagens da Galeria de Drops
images = ["https://resizer2.neftyblocks.com/?ipfs=QmQxzFYzDT3SYm5CyXQiwYFX8eSsg3JwY2HPPDbn9fQYkf&width=300&static=false",
          "https://resizer2.neftyblocks.com/?ipfs=QmdKJDsvu2oZc4o6eyyBPePSpnbqye9SPsQSQdqEdiPXn4&width=300&static=false",
          "https://resizer2.neftyblocks.com/?ipfs=QmZTm24FJQocLtgYAJsXxxcPqhuQaKGabDi9HDDGzevEVf&width=300&static=false",
          "https://resizer2.neftyblocks.com/?ipfs=Qmc2uZx3rRvQ2Ahcc2gvah6GFcC7ArhMeBcxZsxZ5JaR5u&width=300&static=false",
          "https://resizer2.neftyblocks.com/?ipfs=QmXPRdcqWdxVR54dANCxinpLqHQmdPNEBotv4bSUnEzANe&width=300&static=false"]

# Links para os drops
drops = ["https://neftyblocks.com/collection/brsketchart1/drops/237606",
         "https://neftyblocks.com/collection/brsketchart1/drops/237583",
         "https://neftyblocks.com/collection/brsketchart1/drops/237528",
         "https://neftyblocks.com/collection/brsketchart1/drops/237483",
         "https://neftyblocks.com/collection/brsketchart1/drops/237445"]

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('sketchbot_errors.log'),
        logging.StreamHandler()
    ]
)
logging.getLogger("httpx").setLevel(logging.WARNING)


# Inicia o SketchBot
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await context.bot.send_message(chat_id=update.effective_chat.id, text=f"Hello {update.message.from_user['first_name']}! I'm the SketchBot, the Sketch Art bot. I'm still learning. Thank you for your patience. Type /skhelp to see the valid commands")
    chat_id = update.effective_chat.id
    user_id = update.message.from_user['id']
    user_firstname = update.message.from_user['first_name']
    username = "@" + update.message.from_user['username']
    print(chat_id)
    #print(await asyncio.to_thread(sketchbotlib.getCollectionStats))
    #print(await asyncio.to_thread(sketchbotlib.getTotalMessages))
    #status = await sketchbotlib.getData(username)
    #print(status)

# Envia perguntas para Ollama.
async def guru_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = str(update.message.text).lower()
    usuario = "@" + update.message.from_user['username']
    #if usuario=="@orlandovcj":
    status = await sketchbotlib.askguru(txt)
    #else:
    #    status="This command is for administrator only."
    await context.bot.send_message(chat_id=update.effective_chat.id, text=status)

# Inicia o Duck Hunt bot
#

# Envia mensagem para todos usuários
async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = "Good morning"
    connection = db.get_connection()
    cursor = connection.cursor()
    sql = "SELECT chat_id FROM userinfo"
    cursor.execute(sql)
    chats = cursor.fetchall()
    # Fecha conexão com banco de dados
    cursor.close()
    connection.close()

    if len(chats)>0:
        #await context.bot.send_message(chat_id="392483976",text= message)
        for chat in chats:
            try:
                print("Sent message to ",chat)
                #await context.bot.send_message(chat_id=chat,text= message, parse_mode="HTML")
            except Exception as e:
                print(f"Error: {e}")

    #await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=f"Hello {update.message.from_user['first_name']}! I'm the SketchBot, the Sketch Art bot. I'm still learning. Thank you for your patience. Type /skhelp to see the valid commands")
    chat_id = update.effective_chat.id
    user_id = update.message.from_user['id']
    user_firstname = update.message.from_user['first_name']
    username = "@" + update.message.from_user['username']

COMMAND_DESCRIPTIONS = {
    "wax": "<b>/wax</b> <i>wallet.wam</i> - Register your wax wallet.\n",
    "user": "<b>/user</b> - Check your user stats.\n",
    "bal": "<b>/bal</b> - Check your SkArt tokens balance.\n",
    "deposit": "<b>/deposit</b> - Deposit SKART from Skart Coin NFTs.\n",
    "withdraw": "<b>/withdraw</b> - Withdraw SKART tokens to your wax wallet (<i>Minimum 2 SKArt</i>).\n",
    "sktip": "<b>/sktip</b> - You can tip your friends with: \n <b>/sktip <i>value @username</i></b> command (replace <i>value</i> with the quantity of SKArt tokens and <i>@username</i> with the username you want to gift).\n",
    "list": "<b>/list</b> - List the NFTs avalilable for purchase.\n",
    "skbuy": "<b>/skbuy</b> <i>template.ID</i> - Use your SkArt tokens balance to buy NFTs.\n",
    "drops": "<b>/drops</b> - Browse the latest Sketch Art NFT drops.\n",
    "reward": "<b>/reward</b> - Claim your daiy SKArt token reward 💰.\n",
    "claim": "<b>/claim</b> - Sometimes you can get some gifts 😜.\n",
    "skart2love": "<b>/skart2love</b> - Swap SKART to LOVE tokens.\n",
    "love2skart": "<b>/love2skart</b> - Swap LOVE to SKART tokens.\n",
    "sendlove": "<b>/sendlove</b> - Send some LOVE to your friends.\n",
    "love2wallet": "<b>/love2wallet</b> - Send LOVE to your Wax wallet.\n",
    "roll": "<b>/roll</b> - Play a dice game.\n",
    "dart": "<b>/dart</b> - Play a dart game.\n",
    "slot": "<b>/slot</b> - Play the slot machine.\n"
}

GROUPS_HELP = {
    -1001880100499: {"name": "Smelly Koala Clan friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "list", "skbuy", "drops", "skart2love", "love2skart", "sendlove", "love2wallet", "roll", "dart", "slot"]},
    -1002055578788: {"name": "Sugar Queen Janice SQJ friends", "commands": ["wax", "reward", "bal", "withdraw", "sktip", "list", "skbuy", "drops", "skart2love", "love2skart", "sendlove", "love2wallet", "roll", "dart", "slot"]},
    -1001892372324: {"name": "Byjurassicfx friends", "commands": ["wax", "claim", "skart2love", "love2skart", "sendlove", "love2wallet", "drops", "roll", "dart", "slot"]},
    -1001841042583: {"name": "Valerio's House friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "list", "skbuy", "drops", "skart2love", "love2skart", "sendlove", "love2wallet", "roll", "dart", "slot"]},
    -1002042362821: {"name": "Exotic Kittys friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "skart2love", "love2skart", "sendlove", "love2wallet", "roll", "dart", "slot"]},
    -1002121221223: {"name": "Doctor Doom’s Lair friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "skart2love", "love2skart", "sendlove", "love2wallet", "drops", "roll", "dart", "slot"]},
    -1001891655145: {"name": "Rich Rage Edge friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "skart2love", "love2skart", "sendlove", "love2wallet", "drops", "roll", "dart", "slot"]},
    -1002139114045: {"name": "UNDERGROUND UPRISING 👁 friends", "commands": ["wax", "user", "claim", "reward", "bal", "withdraw", "sktip", "skart2love", "love2skart", "sendlove", "love2wallet", "drops", "roll", "dart", "slot"]}
}

# Mostra opções do SketchBot
async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    try:
        group = GROUPS_HELP.get(chat_id, {
            "name": "",
            "commands": ["wax", "user", "bal", "deposit", "withdraw", "sktip", "list", "skbuy", "drops", "reward", "claim", "skart2love", "love2skart", "sendlove", "love2wallet", "roll", "dart", "slot"]
        })
        
        greeting = f"🤖 <b><i>Hello, {group['name']}!! I'm the SketchBot! I am always learning new things to help you. \nHere is a list of things I can do so far:</i></b>\n \n" if group['name'] else "🤖 <b><i>Hello!! I'm the SketchBot! I am always learning new things to help you. \nHere is a list of things I can do so far:</i></b>\n \n"
        
        help_text = greeting
        for cmd in group["commands"]:
            help_text += COMMAND_DESCRIPTIONS.get(cmd, "")
            
        help_text += "\n🤖 <b><i>Other functions will be available soon.</i></b>"
        
        await context.bot.send_message(chat_id=chat_id, message_thread_id=update.message.message_thread_id, text=help_text, parse_mode="HTML")
    except Exception as e:
        print(f"Help Error: {e}")


# Jogo de dados

# Jogo de Slot Machine


# Jogo de Dardos

# Analisa o texto digitado e envia para a função de minerar
#

# Converte a mensagem em texto maiúsculo
async def caps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text_caps = ' '.join(context.args).upper()
    await context.bot.send_message(chat_id=update.effective_chat.id, text=text_caps)

# Gera uma lista dos Pass Holders e salva em um arquivo
async def list_passholders_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if (update.effective_chat.id==(-1001593656398)) or (update.effective_chat.id==(-1001721457241)):
        status = "🤖 To keep our chat room clean, please send this command directly to me: @Mr_SketchBot ."
    else:
        txt = str(update.message.text).lower()
        usuario = "@" + update.message.from_user['username']
        status = await sketchbotlib.passholders(usuario, txt)
        #print(status)
    await context.bot.send_message(chat_id=update.effective_chat.id, text=status)

# Informa os templates da coleção


# Registra as wax wallets informadas pelos usuários

# Shows the current price of some Cryptos.
async def price_crypto_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    # Defining Binance API URL
    key = "https://api.binance.com/api/v3/ticker/price?symbol="
    # Making list for multiple crypto's
    currencies = ["BTCUSDT", "ETHUSDT", "WAXPUSDT"]
    j = 0
    cotacao_texto = "Today's prices for cryptos: " + "\n"

    # running loop to print all crypto prices
    for i in currencies:
    # completing API for request
        url = key+currencies[j]
        data = requests.get(url)
        data = data.json()
        j = j+1
        cotacao_texto = cotacao_texto + f"{data['symbol']} price is {data['price']}" + "\n"

    await context.bot.send_message(chat_id=update.effective_chat.id, text=cotacao_texto)

# Send an NFT Prize to a Wax wallet.
async def send_Prize(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = str(update.message.text).lower()
    usuario = "@" + update.message.from_user['username']
    print("Send prize",usuario, txt)

    try:
        if (update.effective_chat.id==(-1001880100499)) or (update.effective_chat.id==(-1002055578788)):
            if usuario=="@justjanice1968" or usuario=="@orlandovcj":
                status = await sketchbotlib.send_smellykoalaclan(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1002055578788)):
            if usuario=="@justjanice1968" or usuario=="@orlandovcj":
                status = await sketchbotlib.send_smellykoalaclan(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1001841042583)):
            if usuario=="@RedaNasiad" or usuario=="@orlandovcj":
                status = await sketchbotlib.send_valerios(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1002042362821)):
            if usuario=="@Iskill2much1" or usuario=="@orlandovcj":
                status = await sketchbotlib.send_exotickittyz(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1002121221223)):
            if usuario=="@DRDoom279" or usuario=="@orlandovcj":
                status = await sketchbotlib.send_doctordoom(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")


        elif (update.effective_chat.id==(-1001593656398)) or (update.effective_chat.id==(-1001721457241)) or (update.effective_chat.id==(-1001892372324)):
            if usuario=="@orlandovcj" or usuario=="@AlessCastro" or usuario=="@Fingers25" or usuario=="@justjanice1968" or usuario=="@Martin_brander":
                status = await sketchbotlib.send_NFT(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1001568057335)):
            if usuario=="@orlandovcj" or usuario=="@AlessCastro":
                status = await sketchbotlib.send_NFT(usuario,txt)
            else:
                status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        else:
            status="This command is for administrators only."
            await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

    except Exception as e:
        error = e
        print("Send_prize ", f"Error: {e}")
        if error == "The request did not succeed.":
            status = "The destination user is not whitelisted."
            await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")


# Envia por airdrop os NFT para todos os pass holders.
async def airdrop_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = str(update.message.text).lower()
    usuario = "@" + update.message.from_user['username']
    if usuario=="@orlandovcj":
        status = await sketchbotlib.airdrop_NFT(usuario,txt)
    else:
        status="This command is for administrator only."
    await context.bot.send_message(chat_id=update.effective_chat.id, text=status)


# Recebe o prêmio (o usuário deve usar o comando /claim e receberá seu prêmio na wallet registrada)
async def claim_prize_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    txt = str(update.message.text).lower()
    usuario = "@" + update.message.from_user['username']
    enabled_SketchArt = True
    enabled_Janice = True
    enabled_ByJurassic = False
    enabled_ValeriosHouse = False
    enabled_ExoticKittyz = False
    enabled_DoctorDoom = False

    try:
        if (update.effective_chat.id==(-1001880100499)) or (update.effective_chat.id==(-1002055578788)):
            if enabled_Janice == True:
                #status = await sketchbotlib.claim_smellykoalaclan(usuario, "whitelist")
            #elif enabled_SketchArt == True:
                status = await sketchbotlib.claim(usuario, "whitelist")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
            await context.bot.send_message(chat_id=update.effective_chat.id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1001892372324)):

            if enabled_ByJurassic == True:
                status = await sketchbotlib.claim_byjurassic(usuario, "whitelist")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
                await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1001841042583)):

            if enabled_ValeriosHouse == True:
                status = await sketchbotlib.claim_valerios(usuario, "whitelist")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
                await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1002042362821)):

            if enabled_ExoticKittyz == True:
                status = await sketchbotlib.claim_exotickittyz(usuario, "exotickittyz")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
                await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        elif (update.effective_chat.id==(-1002121221223)):

            if enabled_DoctorDoom == True:
                status = await sketchbotlib.claim_doctordoom(usuario, "doctordoom")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
                await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")


        elif (update.effective_chat.id==(-1001593656398)) or (update.effective_chat.id==(-1001721457241)) or (update.effective_chat.id==(-1001568057335)) or (update.effective_chat.id==(392483976)):
            if enabled_SketchArt == True:
                status = await sketchbotlib.claim(usuario, "whitelist")
            else:
                status = "😌 It's very quiet around here... we'll have more gifts soon."
            await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        #messageID = update.message.message_id
        #time.sleep(5)
        #await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=messageID)
        #await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=messageID+1)

    except Exception as e:
        error = e
        print("Claim_prize ", f"Error: {e}")


# Recebe SKArt token como reward (o pass holder deve usar o comando /reward )
async def claim_reward_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    txt = str(update.message.text).lower()
    usuario = "@" + update.message.from_user['username']

    try:
        if (update.effective_chat.id==(-1002042362821)):
            group="exotickittyz"
            status = await sketchbotlib.claim_reward(usuario,group)

        elif (update.effective_chat.id==(-1002121221223)):
            group="sketchart"
            status = await sketchbotlib.claim_reward(usuario,group)

        elif (update.effective_chat.id==(-1002055578788)):
            group="SQJanice"
            status = await sketchbotlib.claim_reward(usuario,group)

        elif (update.effective_chat.id==(-1001593656398)) or (update.effective_chat.id==(-1001721457241)) or (update.effective_chat.id==(-1001568057335)) or (update.effective_chat.id==(392483976)) or (update.effective_chat.id==(-1001880100499)) or (update.effective_chat.id==(-1001841042583)) or (update.effective_chat.id==(-1002139114045)) or (update.effective_chat.id==(-1001891655145)):
            group="sketchart"
            status = await sketchbotlib.claim_reward(usuario,group)
        else:
            status = "Command is not valid in this group."

        await context.bot.send_message(chat_id=update.effective_chat.id, message_thread_id = update.message.message_thread_id, text=status, parse_mode="HTML")

        messageID = update.message.message_id
        time.sleep(5)
        await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=messageID)
        await context.bot.delete_message(chat_id=update.effective_chat.id, message_id=messageID+1)

    except Exception as e:
        error = e
        print("Reward ",f"Error: {e}")


# Informa o saldo de tokens recebidos pelo usuário no chat mining

# Informa as estatísiticas do usuário

# Compra NFT (o usuário deve usar o comando /skbuy <template_ID> e receberá seu NFT na wallet registrada)

# Send some tokens to a Wax wallet.

# Send some LOVE to a friend.

# Swap SKART to LOVE.

# Swap LOVE to SKART.

# Withdraw tokens to a Wax wallet.

# Withdraw tokens to a Wax wallet.

# Lista os NFT disponíveis para compra

# Play JoKenPO

# Create the buttons of JoKenPo minigame
async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    usuario = "@" + update.callback_query.from_user['username']
    jokenpo_result=""
    """Parses the CallbackQuery and updates the message text."""
    query = update.callback_query

    # CallbackQueries need to be answered, even if no notification to the user is needed
    # Some clients may have trouble otherwise. See https://core.telegram.org/bots/api#callbackquery
    await query.answer()

    # Obtém o índice atual da imagem
    current_index = context.user_data.get('current_index', 0)

    #Player's choices
    if query.data=="1":
        player_choice = "🪨 Rock"
    if query.data=="2":
        player_choice = "📃 Paper"
    if query.data=="3":
        player_choice = "✂️ Scissor"

    if query.data in "1,2,3":
        # Enemy's choices
        enemy = list(range(1,3))
        # Embaralha a lista de números
        random.shuffle(enemy)

        if enemy[1]==1:
            enemy_choice = "🪨 Rock"
        elif enemy[1]==2:
            enemy_choice = "📃 Paper"
        elif enemy[1]==3:
            enemy_choice = "✂️ Scissor"

        # Possible results
        if enemy[1]==1 and query.data=="2":
            result = "<b>🥳 You won!</b>"
            jokenpo_result = "3"
        elif enemy[1]==1 and query.data=="3":
            result = "<b>🧟 Your enemy won!</b>"
            jokenpo_result = "1"
        elif enemy[1]==2 and query.data=="1":
            result = "<b>🧟 Your enemy won!</b>"
            jokenpo_result = "1"
        elif enemy[1]==2 and query.data=="3":
            result = "<b>🥳 You won!</b>"
            jokenpo_result = "3"
        elif enemy[1]==3 and query.data=="1":
            result = "<b>🥳 You won!</b>"
            jokenpo_result = "3"
        elif enemy[1]==3 and query.data=="2":
            result = "<b>🧟 Your enemy won!</b>"
            jokenpo_result = "1"
        else:
            result = "<b>⚖️ It's a draw!</b>"
            jokenpo_result = "2"


        result = result + "\nYour choice: "+player_choice+"\nSketchBot's choice: "+enemy_choice
        await query.edit_message_text(text=result, parse_mode="HTML")

        txt = str(jokenpo_result)
        #status = await sketchbotlib.jokenpo(usuario, txt)


    # Verifica o tipo de botão clicado
    if query.data == 'prev':
        # Volta para a imagem anterior
        current_index = (current_index - 1) % len(images)
    elif query.data == 'link':
        # Envia o link da imagem atual em uma nova mensagem
        # await query.message.reply_text(f"Aqui está o link da imagem atual: {images[current_index]}\nDrop link: {drops[current_index]}")
        await query.message.reply_text(f"Drop link: {drops[current_index]}")
        # Edita a mensagem original para remover os botões
        await query.edit_message_reply_markup(reply_markup=None)
        return
    elif query.data == 'next':
        # Vai para a próxima imagem
        current_index = (current_index + 1) % len(images)

    if query.data in ('prev','link','next'):
        # Atualiza o índice da imagem atual
        context.user_data['current_index'] = current_index

        # Cria novos botões
        keyboard = [
            [
                InlineKeyboardButton("Previous", callback_data='prev'),
                InlineKeyboardButton("Select", callback_data='link'),
                InlineKeyboardButton("Next", callback_data='next')
            ]
        ]
        reply_markup = InlineKeyboardMarkup(keyboard)

        # Edita a mensagem original para mudar a imagem
        media = InputMediaPhoto(media=images[current_index], caption="<b>SKETCH ART DROPS GALLERY</b>", parse_mode="HTML")
        await query.edit_message_media(media=media, reply_markup=reply_markup)


# Minigame Senha

# Deposita SKART tokens

# Deposita LOVE tokens


# Inicializa a Galeria de Drops

# Manipula o clique do botão da Galeria de Drops



# Minigame Tic-Tac_toe


async def inline_caps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.inline_query.query
    if not query:
        return
    results = []
    results.append(
        InlineQueryResultArticle(
            id=query.upper(),
            title='Caps',
            input_message_content=InputTextMessageContent(query.upper())
        )
    )
    await context.bot.answer_inline_query(update.inline_query.id, results)

async def unknown(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.message.from_user['id'])
    if user_id == '392483976':
        #await context.bot.send_message(chat_id=update.effective_chat.id, text="Sorry, I didn't understand that command.")
        print("unknown command")


# Gera mensagem de erro

async def error(update: Update, context: ContextTypes.DEFAULT_TYPE):
    import traceback
    logging.error(msg="Exception while handling an update:", exc_info=context.error)
    try:
        if update and update.message:
            txt = update.message.text
        else:
            txt = "Unknown"
        message = f"🚨 <b>CRITICAL ERROR ALARM</b> 🚨\n\n<b>Update:</b> {txt}\n<b>Error:</b> {context.error}"
        await context.bot.send_message(chat_id='392483976', text=message, parse_mode='HTML')
    except Exception as e:
        print(f"Failed to send error alert to admin: {e}")

async def post_init(application: Application):
    await db.init_pool()

def main() -> None:
    const_Token = constants.API_KEY
    application = Application.builder().token(const_Token).post_init(post_init).build()

    echo_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), echo)
    #caps_handler = CommandHandler('caps', caps)
    #inline_caps_handler = InlineQueryHandler(inline_caps)

    guru_handler = CommandHandler('guru', guru_command)
    broadcast_handler = CommandHandler('broad', broadcast)
    start_handler = CommandHandler('start', start)
    help_handler = CommandHandler('skhelp', help_command)
    holders_handler = CommandHandler('holders', list_passholders_command)
    send_handler = CommandHandler('send',send_Prize)
    airdrop_handler = CommandHandler('airdrop',airdrop_command)
    claim_handler = CommandHandler('claim',claim_prize_command)
    reward_handler = CommandHandler('reward',claim_reward_command)
    balance_handler = CommandHandler('bal',balance_command)
    user_handler = CommandHandler('user',user_command)
    send_token_handler = CommandHandler('sktip',send_token)
    send_love_handler = CommandHandler('sendlove',send_love_tokens)
    withdraw_handler = CommandHandler('withdraw', withdraw_token)
    withdraw_love_handler = CommandHandler('love2wallet', withdraw_love_token)
    buy_NFT_handler = CommandHandler('skbuy',buy_NFT_command)
    list_NFT_handler = CommandHandler('list',list_command)
    play_handler = CommandHandler('play',play_jokenpo)
    gallery_handler = CommandHandler('drops', gallery)
    play_pass_handler = CommandHandler('pass',play_password)
    play_dice_handler = CommandHandler('roll',roll_dice)
    play_slot_handler = CommandHandler('slot',slot_machine)
    play_dart_handler = CommandHandler('dart',throw_dart)
    deposit_skart_handler = CommandHandler('depositskart', deposit_skart)
    deposit_love_handler = CommandHandler('depositlove', deposit_love)
    skart2love_handler = CommandHandler('skart2love', skart_to_love)
    #love2skart_handler = CommandHandler('love2skart', love_to_skart)
    #play_tictactoe = CommandHandler('ttt',tictactoe)
    button_handler = CallbackQueryHandler(button)
    button_gallery_handler = CallbackQueryHandler(button_gallery)
    wax_handler = CommandHandler('wax', wax_wallet_command)

    #price_handler = CommandHandler('price', price_crypto_command)

    application.add_handler(guru_handler)
    application.add_handler(broadcast_handler)
    application.add_handler(start_handler)
    application.add_handler(help_handler)
    application.add_handler(holders_handler)
    application.add_handler(echo_handler)
    # application.add_handler(caps_handler)
    application.add_handler(send_handler)
    application.add_handler(airdrop_handler)
    application.add_handler(claim_handler)
    application.add_handler(reward_handler)
    application.add_handler(balance_handler)
    application.add_handler(user_handler)
    application.add_handler(send_token_handler)
    application.add_handler(send_love_handler)
    application.add_handler(withdraw_handler)
    application.add_handler(withdraw_love_handler)
    application.add_handler(buy_NFT_handler)
    application.add_handler(list_NFT_handler)
    application.add_handler(play_handler)
    application.add_handler(gallery_handler)
    application.add_handler(play_pass_handler)
    application.add_handler(play_dice_handler)
    application.add_handler(play_slot_handler)
    application.add_handler(play_dart_handler)
    application.add_handler(deposit_skart_handler)
    application.add_handler(deposit_love_handler)
    application.add_handler(skart2love_handler)
    #application.add_handler(love2skart_handler)
    #application.add_handler(play_tictactoe)
    application.add_handler(button_handler)
    application.add_handler(button_gallery_handler)
    application.add_handler(wax_handler)
    application.add_handler(CommandHandler("mynfts", mynfts))
    #application.add_handler(MessageHandler(filters.TEXT & (~filters.COMMAND), reaction_handler))

    #application.add_handler(price_handler)
    #application.add_handler(inline_caps_handler)

    # Other handlers
    unknown_handler = MessageHandler(filters.COMMAND, unknown)
    application.add_handler(unknown_handler)
    application.add_error_handler(error)


    application.run_polling()

if __name__ == '__main__':
    main()
