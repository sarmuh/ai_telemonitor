# AI Telegram Channel Monitor

**AI Telegram Channel Monitor** is a powerful Telegram bot system that tracks Telegram channels of interest to users. When new posts are published, it filters them according to user preferences using Artificial Intelligence (AI), translates them, and explains them clearly.

The system consists of two main parts:
1. **User Client (Telethon)**: Continuously monitors selected channels and captures new posts.
2. **Telegram Bot (aiogram)**: Interacts with users, manages channels, and sends analyzed posts to them.

## ✨ Key Features

- **Channel Monitoring**: Ability to add any public or private channel to the system and monitor them continuously.
- **Artificial Intelligence (AI) Analysis**:
  - High-quality automatic translation and processing of new posts.
  - Explanation of complex terms and topics using simple, real-life examples.
  - Supports **Gemini** (Google) and **Groq** (LLaMA, Qwen, etc.) AI models.
- **Smart Filtering**: Each user can set their own "filter" condition for a specific channel (e.g., *only sports news* or *only about AI*). The AI system will only analyze and send posts that match the condition.
- **Multi-User System**: A single channel can be monitored by multiple users with different filters. The system captures the post and sends an individually analyzed version to each user based on their needs.
- **Admin Panel**:
  - View statistics on users and channels.
  - Send messages to all users (Broadcast).
  - Approve or reject channel join requests.
  - Completely remove channels from the system.
  - Dynamically change the system's AI model (Gemini, Groq) from within the bot.
  - Add new admins.
- **OCR (Optical Character Recognition)**: Reads text from images using Tesseract and sends it to the AI for analysis (made optional in the code for optimization).

## 🛠 Technology Stack

- **Programming Language**: Python 3.10+
- **Bot Framework**: aiogram 3.x
- **User Client (Telegram API)**: Telethon
- **Database**: SQLite (`aiosqlite` for asynchronous operations)
- **ORM**: SQLAlchemy 2.0
- **AI Integration**: `google-generativeai` (Gemini), `groq`
- **Configuration**: `pydantic-settings`, `python-dotenv`
- **OCR**: `pytesseract`, `Pillow`

## 📂 Project Structure

```text
ai_telemonitor/
├── app/
│   ├── core/              # Core settings (config) and logger.
│   ├── db/                # Database models (SQLAlchemy) and connection setup.
│   ├── services/          # Business logic:
│   │   ├── ai_service.py  # Interacting with Gemini and Groq APIs, analyzing text.
│   │   ├── bot_service.py # All bot commands, buttons, and admin panel.
│   │   ├── ocr_service.py # Reading text from images (Tesseract).
│   │   └── user_client.py # Capturing new messages from channels via Telethon.
│   ├── utils/             # Helper functions (splitting text, etc.).
│   ├── __init__.py
│   └── main.py            # Main entry point to run the application.
├── downloads/             # Folder for temporarily downloaded files.
├── .env                   # Secret keys and settings (needs to be created).
├── .gitignore
├── README.md
└── requirements.txt       # List of required Python libraries.
```

## ⚙️ Installation and Setup

### 1. Clone the repository
```bash
git clone <repository_url>
cd ai_telemonitor
```

### 2. Create and activate a Virtual Environment
```bash
python -m venv venv
# For Windows:
venv\Scripts\activate
# For Linux/macOS:
source venv/bin/activate
```

### 3. Install required libraries
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the root directory of the project and replace the values with your own:

```ini
TELEGRAM_API_ID=12345678                  # Get from my.telegram.org
TELEGRAM_API_HASH=your_api_hash_here      # Get from my.telegram.org
TELEGRAM_BOT_TOKEN=your_bot_token_here    # Bot token from @BotFather
AI_API_KEY=your_gemini_api_key_here       # Gemini key from Google AI Studio
ADMIN_USER_ID=123456789                   # Your Telegram User ID
GROQ_API_KEY=your_groq_api_key_here       # (Optional) API key from Groq platform
# DATABASE_URL=sqlite+aiosqlite:///./telegram_monitor.db  # (Optional)
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe # (Optional) Path to Tesseract for Windows
```

> **Note:** For the system to work, you must create a bot (via BotFather) and obtain the API ID and HASH keys of your personal Telegram account from `my.telegram.org`.

### 5. Install Tesseract-OCR (Optional - for image analysis)
If you need to read text from images (OCR):
- **Windows**: Download and install the [Tesseract installer](https://github.com/UB-Mannheim/tesseract/wiki) and set its path in the `.env` file.
- **Linux**: `sudo apt install tesseract-ocr`
- **macOS**: `brew install tesseract`

### 6. Run the application
```bash
python app/main.py
```
When running for the first time, the terminal will ask for your **phone number** and the **verification code** sent to that number (and a 2FA password if enabled) to log in to your Telegram account. This is required to start the Telethon User Client.

---

## 👨‍💻 User Guide

### For Users:
1. Open the bot and send the `/start` command.
2. Click the **"➕ Add Channel"** (Kanal qo'shish) button and send the name (e.g., `@kunuzofficial`) or link of the channel you want to monitor.
3. When prompted, enter a filter (e.g., *"Only IT-related news"*). If you want all messages, type *"All"* (Hammasi).
4. The request for the channel will be sent to the admin. Once approved, the system will start sending you new messages from that channel.

### For Admins:
As the owner of `ADMIN_USER_ID` or an added admin, you have additional capabilities:
- You will receive a notification whenever someone requests to monitor a new channel.
- **IMPORTANT:** Before clicking the approve button, you must **subscribe to the channel** from your personal Telegram account (the one where the User Client is running) if it is a private channel. The bot can automatically read public channels (but it's still better to subscribe to avoid hitting limits).
- You can manage the bot directly via Telegram using buttons like **"📊 Statistics"**, **"🤖 Change Model"**, and **"📢 Send Broadcast"**.

## ⚠️ Warning
- Monitoring too many channels through the bot may cause you to hit Telegram (Telethon) API limits. Be careful about connecting hundreds of channels via a single account.
- AI services (Gemini/Groq) have a certain amount of free request limits. If your bot scales up, you may need to upgrade to paid plans.
