# SketchBot 🤖🎨

**SketchBot** is a feature-rich, high-performance Telegram Bot built in Python that acts as a bridge between Telegram communities and the **WAX Blockchain**. It allows users to play minigames, earn/mine tokens, buy NFTs, swap currencies, and manage their WAX wallets directly from Telegram.

The bot is designed to handle multiple communities simultaneously with a robust asynchronous architecture and a high-performance MySQL connection pool.

## 🌟 Key Features

- **WAX Wallet Integration**: Users can link their WAX (`.wam`) wallets directly to their Telegram accounts.
- **Token Economy (SKART & LOVE)**: Users can mine tokens, claim daily rewards, tip friends, and swap between internal tokens (`/skart2love` / `/love2skart`).
- **NFT Marketplace**: Browse the latest drops (`/drops`), list available NFTs (`/list`), and buy them directly using in-game tokens (`/skbuy`).
- **Interactive Minigames**: Engage the community with interactive Telegram native games (Dice 🎲, Slot Machine 🎰, Darts 🎯) and Tic-Tac-Toe.
- **Cross-Group Support**: Centralized command management with customizable features for different partner communities (e.g., *Exotic Kittys*, *Doctor Doom’s Lair*, *Valerio's House*).

---

## 🎮 Bot Commands & Functionality

The SketchBot comes packed with commands tailored for economy management, NFT trading, and group engagement. Below is a detailed list of the main commands:

### 💼 Account & Wallet Management

- **`/wax <wallet.wam>`**: Link your WAX wallet to your Telegram account. Required for receiving NFTs and withdrawing tokens.
- **`/user`**: View your complete user profile, including internal balances and statistics.
- **`/bal`**: Check your current SKArt and LOVE token balances.

### 💰 Economy & Tokens

- **`/reward`**: Claim your daily SKArt token reward.
- **`/claim`**: Claim occasional drops or community gifts.
- **`/deposit`**: Deposit SKART from Skart Coin NFTs into your bot balance.
- **`/withdraw <amount>`**: Withdraw your internal SKArt balance directly to your linked WAX wallet (Minimum: 2 SKART).
- **`/sktip <amount> @username`**: Tip another user in the group with SKArt tokens.
- **`/skart2love <amount>`**: Swap SKART tokens for LOVE tokens.
- **`/love2skart <amount>`**: Swap LOVE tokens for SKART tokens.
- **`/sendlove <amount> @username`**: Send LOVE tokens to a friend in the group.
- **`/love2wallet <amount>`**: Withdraw LOVE tokens to your WAX wallet.

### 🖼️ NFT Marketplace

- **`/list`**: Display the list of NFTs currently available for purchase in the internal marketplace.
- **`/skbuy <template_id>`**: Purchase an NFT using your SKArt token balance. The NFT is minted/sent to your WAX wallet.
- **`/drops`**: View the latest Sketch Art NFT drops and news.

### 🎲 Minigames & Fun

*Note: Minigames use native Telegram dice animations and may have entry fees or cooldowns depending on the group.*

- **`/roll <bet>`**: Play the Dice game (🎲) against the bot.
- **`/slot`**: Spin the Slot Machine (🎰) for a chance to win the Jackpot.
- **`/dart <bet>`**: Test your aim with the Dart game (🎯).

---

## 🛠️ Requirements

- Python 3.13+
- MySQL Server (Local or Remote)
- A Telegram Bot Token (from [@BotFather](https://t.me/botfather))
- A WAX Account with Private Keys (for sending NFTs/Tokens)

---

## 🚀 Setup & Installation

### 1. Clone the Repository

```bash
git clone https://github.com/your-username/SketchBot.git
cd SketchBot
```

### 2. Install Dependencies

Create a virtual environment (recommended) and install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. Environment Variables Configuration (`.env`)

The bot uses a `.env` file to keep your private keys and database credentials secure. Create a file named `.env` in the root folder with the following structure:

```env
# Telegram Bot Token (Obtained from @BotFather)
API_KEY=YOUR_TELEGRAM_BOT_TOKEN_HERE

# Database Credentials
DB_HOST=localhost
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=sketchbot

# WAX Blockchain Wallets & Private Keys
COLLECTION_WALLET=your_collection_wallet.wam
COLLECTION_PK=your_private_key_here
PAYOUT_WALLET=your_payout_wallet.wam
PAYOUT_PK=your_payout_private_key_here
MINT_PK=your_mint_private_key_here
```

---

## 🗄️ Database Configuration (MySQL)

The SketchBot relies on a MySQL database to manage user balances, stats, and configurations. It uses a **Connection Pool** (`db.py`) to handle thousands of messages concurrently without blocking the event loop.

### 1. Create the Database

Open your MySQL console or a tool like phpMyAdmin/DBeaver and run:

```sql
CREATE DATABASE sketchbot;
USE sketchbot;
```

### 2. Required Tables

You must create the following tables to ensure all modules work correctly:

- **`userinfo`**: Stores the Telegram `chat_id`, Username, and Linked WAX Wallet.
- **`templates`**: Catalogs the NFT templates available for purchase.
- **`passholders`**: Stores VIP users or pass holders who get special daily rewards.
- **`parameters`**: A single-row table storing global variables (e.g., current Jackpot amount).
- **Group Data Tables** (`whitelist`, `exotickittyz`, `doctordoom`, etc.): Stores the internal balances (SKART, LOVE), user stats, and minigame cooldowns specific to each community.

*(Note: Ensure your `db.py` matches your database host and port if you are not running MySQL locally on port 3306).*

---

## 🤖 Telegram Bot Configuration (@BotFather)

To get the bot running on Telegram, you need to register it:

1. Open Telegram and search for **@BotFather**.
2. Send the command `/newbot`.
3. Follow the instructions to give your bot a **Name** and a **Username** (must end in `bot`).
4. BotFather will give you an **HTTP API Token**. Copy this token and paste it into your `.env` file under `API_KEY`.

### Enabling Inline Queries & Group Privacy

For the best experience, configure the following settings in @BotFather:

1. Send `/mybots` ➡️ Select your bot ➡️ **Bot Settings**.
2. **Inline Mode**: Turn this **ON** (allows the bot to be called via `@yourbotname`).
3. **Group Privacy**: Turn this **OFF** (allows the bot to read messages like "❤️" to trigger the mining/love mechanics in groups).

---

## 🏃‍♂️ Running the Bot

Once the database is created and the `.env` file is ready, you can start the bot:

```bash
python SketchBot_1.0.py
```

You should see logs indicating the Database Connection Pool was initialized successfully and the bot is listening to Telegram. 

Try sending `/skhelp` to the bot in Telegram to see the list of available commands!

---

## 🏗️ Architecture Notes

- **Asynchronous Execution**: External API calls to the WAX blockchain (via `requests`) and heavy Database Queries are offloaded to background threads using `asyncio.to_thread()`. This prevents the Telegram event loop from blocking when the bot is under heavy load.
- **Connection Pooling**: `db.py` initializes a MySQL connection pool of size 10 at startup, drastically reducing TCP handshake overhead.

## 📄 License

This project is open-source. Feel free to modify and adapt it to your own Web3 communities!
