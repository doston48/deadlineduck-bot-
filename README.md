# Deadline Duck 🦆

A feature-rich Telegram bot built with Python and `aiogram 3` to track your homework and project deadlines.

---

## Features

- 🦆 **Interactive /start Menu**: Clean inline keyboard interface.
- ➕ **Step-by-Step Task Adding**: Asks for Subject, Task description, and Due Date (`DD.MM`) one question at a time with a cancel button.
- ❌ **Date Validation**: Refuses invalid date formats and non-existent calendar dates.
- 🗄️ **SQLite Storage**: Saves homework separately for each user securely.
- 📋 **My List**: Displays tasks sorted chronologically by due date.
- ✅ **Task Completion**: "✅ Done" button under each item to mark tasks as completed with a celebratory notification.
- 🗑️ **Deletion with Confirmation**: "🗑 Delete" button asks for confirmation ("Yes, delete" / "No, keep") before deleting any task.
- ⏰ **Custom Daily Reminders**: Let users choose a reminder time (`HH:MM`). Operates on **Server Local Time** and automatically sends out tasks due **today** and **tomorrow**.

---

## Setup & Installation

### 1. Prerequisites
- Python 3.9+
- A Telegram Bot Token from [@BotFather](https://t.me/BotFather)

### 2. Clone & Setup Virtual Environment
```bash
git clone https://github.com/YOUR_USERNAME/deadline-duck.git
cd deadline_duck

python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Configure Secrets
Create a file named `config.env` (or `.env`) in the root directory and add your bot token:
```env
BOT_TOKEN=your_telegram_bot_token_here
```

### 4. Run the Bot
```bash
python bot.py
```

---

## How to Push to GitHub

Follow these steps to push your code to GitHub:

1. **Initialize Git Repository** (if not already initialized):
   ```bash
   git init
   ```

2. **Add Files to Staging**:
   ```bash
   git add .
   ```
   *(Note: Your `.env` and `config.env` are automatically ignored by `.gitignore` and will never be committed).*

3. **Commit Changes**:
   ```bash
   git commit -m "Initial commit: Deadline Duck bot with aiogram 3, SQLite, sorting, and reminders"
   ```

4. **Create a New Repository on GitHub**:
   - Go to [GitHub](https://github.com) and create a new public or private repository named `deadline-duck`.
   - Do **not** initialize it with a README or .gitignore (since you already have them locally).

5. **Link and Push to GitHub**:
   ```bash
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/deadline-duck.git
   git push -u origin main
   ```
