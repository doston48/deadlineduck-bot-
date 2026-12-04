import os
import logging
import re
import asyncio
from datetime import datetime, timedelta
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.exceptions import TelegramBadRequest

from db import (
    init_db,
    add_task,
    get_user_tasks,
    get_task,
    delete_task,
    set_user_reminder,
    get_user_reminder,
    get_all_users_with_reminders,
)

# Load environment variables from config.env (or .env)
load_dotenv("config.env")
if not os.getenv("BOT_TOKEN"):
    load_dotenv(".env")

BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set in config.env or .env file!")

# Enable logging
logging.basicConfig(level=logging.INFO)

# Define FSM states
class AddDeadline(StatesGroup):
    subject = State()
    task = State()
    due_date = State()

class SetReminder(StatesGroup):
    time_input = State()

router = Router()

# Keyboards
def get_main_menu_keyboard(user_id: int) -> InlineKeyboardMarkup:
    reminder_time = get_user_reminder(user_id)
    reminder_label = f"⏰ Reminder ({reminder_time})" if reminder_time else "⏰ Set Reminder"
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Add", callback_data="add_deadline")],
            [InlineKeyboardButton(text="📋 My list", callback_data="list_tasks")],
            [InlineKeyboardButton(text=reminder_label, callback_data="set_reminder")]
        ]
    )
    return keyboard

def get_cancel_keyboard() -> InlineKeyboardMarkup:
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="❌ Cancel", callback_data="cancel")]
        ]
    )
    return keyboard

# /start command handler
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user_id = message.from_user.id
    await message.answer(
        "🦆 **Hello! I am Deadline Duck**, your personal assistant to keep track of your deadlines.\n\n"
        "Choose an option below:",
        reply_markup=get_main_menu_keyboard(user_id),
        parse_mode="Markdown"
    )

# Callback for "Add" button
@router.callback_query(F.data == "add_deadline")
async def process_add_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(AddDeadline.subject)
    try:
        await callback.message.edit_text(
            "📚 **Step 1/3**: Please enter the subject (e.g., *Math*, *History*):",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        pass
    await callback.answer()

# Callback for "Set Reminder" button
@router.callback_query(F.data == "set_reminder")
async def process_set_reminder_callback(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(SetReminder.time_input)
    try:
        await callback.message.edit_text(
            "⏰ **Set Daily Reminder**\n\n"
            "Please enter the time you want to receive your daily reminders in **HH:MM** format (24-hour clock, e.g., *08:30* or *20:00*).\n\n"
            "🌍 *Time Zone Note: Reminders operate on **Server Local Time** (system time where the bot runs).*\n\n"
            "Enter your time below:",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        pass
    await callback.answer()

# Cancel action
@router.callback_query(F.data == "cancel")
async def process_cancel(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    try:
        await callback.message.edit_text(
            "❌ Operation cancelled.\n\nChoose an option:",
            reply_markup=get_main_menu_keyboard(user_id)
        )
    except TelegramBadRequest:
        pass
    await callback.answer()

# Step 1: Receive Subject
@router.message(AddDeadline.subject)
async def process_subject(message: Message, state: FSMContext):
    subject = message.text.strip()
    if not subject:
        await message.answer("⚠️ Subject cannot be empty. Please enter a valid subject:", reply_markup=get_cancel_keyboard())
        return
    
    await state.update_data(subject=subject)
    await state.set_state(AddDeadline.task)
    await message.answer(
        f"📝 **Step 2/3**: Subject: *{subject}*\n\nNow, please enter the task description:",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown"
    )

# Step 2: Receive Task
@router.message(AddDeadline.task)
async def process_task(message: Message, state: FSMContext):
    task = message.text.strip()
    if not task:
        await message.answer("⚠️ Task description cannot be empty. Please enter the task:", reply_markup=get_cancel_keyboard())
        return

    await state.update_data(task=task)
    await state.set_state(AddDeadline.due_date)
    await message.answer(
        "📅 **Step 3/3**: Please enter the due date in format **DD.MM** (e.g., *25.12*):",
        reply_markup=get_cancel_keyboard(),
        parse_mode="Markdown"
    )

# Step 3: Receive Due Date with validation & save to SQLite
@router.message(AddDeadline.due_date)
async def process_due_date(message: Message, state: FSMContext):
    date_text = message.text.strip()
    
    if not re.match(r"^\d{2}\.\d{2}$", date_text):
        await message.answer(
            "❌ **Wrong date format!** Please use **DD.MM** format (e.g., *05.06* for June 5th).\n\n"
            "Try again:",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
        return

    try:
        day, month = map(int, date_text.split("."))
        datetime(year=2026, month=month, day=day)
    except ValueError:
        await message.answer(
            "❌ **Invalid date!** Please enter a real calendar date in **DD.MM** format.\n\n"
            "Try again:",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
        return

    data = await state.get_data()
    subject = data.get("subject")
    task = data.get("task")
    user_id = message.from_user.id
    
    add_task(user_id, subject, task, date_text)
    await state.clear()
    
    await message.answer(
        f"✅ **Deadline Saved Successfully!**\n\n"
        f"📚 Subject: *{subject}*\n"
        f"📝 Task: *{task}*\n"
        f"📅 Due Date: *{date_text}*\n",
        reply_markup=get_main_menu_keyboard(user_id),
        parse_mode="Markdown"
    )

# Receive Reminder Time input with validation
@router.message(SetReminder.time_input)
async def process_reminder_time(message: Message, state: FSMContext):
    time_text = message.text.strip()
    
    if not re.match(r"^\d{2}:\d{2}$", time_text):
        await message.answer(
            "❌ **Wrong time format!** Please use **HH:MM** format (e.g., *08:30* or *20:00*).\n\n"
            "Try again:",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
        return

    try:
        hours, minutes = map(int, time_text.split(":"))
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            raise ValueError()
    except ValueError:
        await message.answer(
            "❌ **Invalid time!** Hours must be 00-23 and minutes 00-59.\n\n"
            "Try again:",
            reply_markup=get_cancel_keyboard(),
            parse_mode="Markdown"
        )
        return

    user_id = message.from_user.id
    set_user_reminder(user_id, time_text)
    await state.clear()
    
    await message.answer(
        f"⏰ **Reminder Set Successfully!**\n\n"
        f"You will receive your daily checklist every day at **{time_text}** (Server Local Time).\n"
        f"The reminder covers what is due **today** and **tomorrow**.",
        reply_markup=get_main_menu_keyboard(user_id),
        parse_mode="Markdown"
    )

# "📋 My list" handler
@router.callback_query(F.data == "list_tasks")
async def process_list_tasks(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    tasks = get_user_tasks(user_id)
    
    if not tasks:
        text = "📋 **My list**\n\nYou have no saved deadlines yet.\n\nClick '➕ Add' to create one!"
        keyboard = get_main_menu_keyboard(user_id)
    else:
        text = "📋 **My list** (sorted by due date):\n\n"
        keyboard_buttons = []
        for idx, t in enumerate(tasks, start=1):
            text += f"{idx}. 📅 *{t['due_date']}* | **{t['subject']}**: {t['task']}\n"
            keyboard_buttons.append([
                InlineKeyboardButton(text="✅ Done", callback_data=f"done_{t['id']}"),
                InlineKeyboardButton(text="🗑 Delete", callback_data=f"confirm_del_{t['id']}")
            ])
        keyboard_buttons.append([InlineKeyboardButton(text="🔙 Main Menu", callback_data="main_menu")])
        keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    await callback.answer()

# Done task callback
@router.callback_query(F.data.startswith("done_"))
async def process_done_task(callback: CallbackQuery, state: FSMContext):
    task_id = int(callback.data.split("_")[1])
    user_id = callback.from_user.id
    
    delete_task(task_id, user_id)
    await callback.answer("🎉 Task marked as done! Great job! 🦆", show_alert=True)
    await process_list_tasks(callback, state)

# Confirm Delete callback
@router.callback_query(F.data.startswith("confirm_del_"))
async def process_confirm_delete(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    task_id = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    
    task = get_task(task_id, user_id)
    if not task:
        await callback.answer("⚠️ Task not found or already deleted.", show_alert=True)
        await process_list_tasks(callback, state)
        return
    
    text = (
        f"⚠️ **Are you sure you want to delete this task?**\n\n"
        f"📚 Subject: *{task['subject']}*\n"
        f"📝 Task: *{task['task']}*\n"
        f"📅 Due Date: *{task['due_date']}*"
    )
    
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="Yes, delete", callback_data=f"yes_del_{task_id}"),
                InlineKeyboardButton(text="No, keep", callback_data="list_tasks")
            ]
        ]
    )
    
    try:
        await callback.message.edit_text(text, reply_markup=keyboard, parse_mode="Markdown")
    except TelegramBadRequest:
        pass
    await callback.answer()

# Yes, Delete callback
@router.callback_query(F.data.startswith("yes_del_"))
async def process_yes_delete(callback: CallbackQuery, state: FSMContext):
    task_id = int(callback.data.split("_")[2])
    user_id = callback.from_user.id
    
    delete_task(task_id, user_id)
    await callback.answer("🗑️ Task deleted successfully.")
    await process_list_tasks(callback, state)

# Main menu callback
@router.callback_query(F.data == "main_menu")
async def process_main_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    user_id = callback.from_user.id
    try:
        await callback.message.edit_text(
            "🦆 **Deadline Duck** main menu:\n\nChoose an option below:",
            reply_markup=get_main_menu_keyboard(user_id),
            parse_mode="Markdown"
        )
    except TelegramBadRequest:
        pass
    await callback.answer()

# Background reminder scheduler checking every 30 seconds
async def reminder_scheduler(bot: Bot):
    last_sent = {}
    while True:
        try:
            now = datetime.now()
            current_time_str = now.strftime("%H:%M")
            current_date_str = now.strftime("%Y-%m-%d")
            
            users = get_all_users_with_reminders()
            for user_id, reminder_time in users:
                if reminder_time == current_time_str:
                    key = (user_id, f"{current_date_str}-{current_time_str}")
                    if key not in last_sent:
                        last_sent[key] = True
                        
                        today_str = now.strftime("%d.%m")
                        tomorrow_str = (now + timedelta(days=1)).strftime("%d.%m")
                        
                        tasks = get_user_tasks(user_id)
                        today_tasks = [t for t in tasks if t['due_date'] == today_str]
                        tomorrow_tasks = [t for t in tasks if t['due_date'] == tomorrow_str]
                        
                        if today_tasks or tomorrow_tasks:
                            msg = (
                                "🦆 **Deadline Duck Daily Reminder!**\n"
                                "🌍 *(Time zone: Server Local Time)*\n\n"
                            )
                            
                            if today_tasks:
                                msg += f"🚨 **Due Today ({today_str})**:\n"
                                for t in today_tasks:
                                    msg += f"- **{t['subject']}**: {t['task']}\n"
                                msg += "\n"
                                
                            if tomorrow_tasks:
                                msg += f"📅 **Due Tomorrow ({tomorrow_str})**:\n"
                                for t in tomorrow_tasks:
                                    msg += f"- **{t['subject']}**: {t['task']}\n"
                            
                            await bot.send_message(user_id, msg, parse_mode="Markdown")
        except Exception as e:
            logging.error(f"Error in reminder scheduler: {e}")
            
        await asyncio.sleep(30)

async def main():
    init_db()
    
    bot = Bot(token=BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    
    # Start background reminder scheduler
    asyncio.create_task(reminder_scheduler(bot))
    
    print("Deadline Duck bot is starting with reminder scheduler...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
