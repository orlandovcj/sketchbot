# Changelog

All notable changes to the **SketchBot** project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).

## [v0.4.0] - 2026-05-30

This major update introduces critical architectural and performance improvements to SketchBot, focusing on security, database scalability, and resolving bottlenecks caused by synchronous blockchain requests.

### Added 🌟
- **Modular Clean Architecture (Phase 1):** Extracted logic from the monolithic `SketchBot0.03.py` into semantic modules within a new `handlers/` directory (`economy.py`, `minigames.py`, and `marketplace.py`).
- **Database Connection Pool:** Implemented a MySQL connection pool architecture via the new `db.py` module. The bot now manages pre-established database connections, resolving timeout and login overload issues.
- **Professional Error Monitoring (Phase 4):** Centralized unhandled exceptions logging into `sketchbot_errors.log` and created a global error handler that automatically sends a `🚨 CRITICAL ERROR ALARM` with the full traceback via DM to the administrator.
- **`.env` Support:** Integrated the `python-dotenv` library to load private credentials and API keys via environment variables securely.
- **Requirements File (`requirements.txt`):** Centralized all Python dependencies to facilitate cloning and deployment by other developers.

### Changed 🚀
- **Native Async Web Requests (Phase 3):** Replaced the blocking `requests` library with `httpx.AsyncClient` across all 34+ functions in `sketchbotlib.py`. This completely eliminates bot freezes while waiting for WAX Blockchain API responses, dramatically improving concurrent performance.
- **Native Async Database Execution (Phase 2):** Upgraded `mysql.connector` integration to `aiomysql`. The bot now uses native `await` for all database interactions instead of relying on `asyncio.to_thread()`, solving coroutine serialization issues and thread-pool overhead.
- **Native Minigame Commands:** Replaced raw HTTP calls (`requests.post`) for sending dice/slots/dart animations to the Telegram API with the elegant, native asynchronous method `await context.bot.send_dice(...)`.
- **Group Configuration Refactoring (`/skhelp`):** Replaced over 150 lines containing heavy `if/elif` blocks used to map and release functions based on group IDs. The structure now utilizes a clean and scalable dictionary (`GROUPS_HELP`).
- **`constants.py` Update:** Refactored to load sensitive data and credentials directly from `.env`, eliminating the leakage of private keys in the source code.
- **Python 3.13 Compatibility:** Resolved "invalid escape sequence" warnings in regular expression variables (e.g., replaced `\w` with `\\w`) to comply with the latest Python standards.
- **Dependency Updates:** Upgraded `APScheduler` to resolve Timezone (pytz) incompatibility errors.

### Fixed 🐛
- Fixed a bug in the NFT drops listing routine (`TypeError: can only concatenate str (not 'NoneType') to str`) that crashed the bot when attempting to append null images.
- Removed the flood of background debugging logs generated silently by the `httpx` library.

### Removed 🗑️
- Cleaned the root directory by removing dozens of obsolete `.py` files, old tests, unused images, and deprecated scripts to create a focused and clean workspace.
