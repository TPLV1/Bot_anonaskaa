import asyncio
import json
import os
import random
import string
from datetime import datetime
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram import Router
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters.callback_data import CallbackData

API_TOKEN = "8433431586:AAHvHj8wC5hxVXn_dDSPlTRj1sojXhn7XcI"
DATA_FILE = "users.json"
BOT_USERNAME = "anonaskaa"  # Замените на ваш username бота (без подчеркиваний и _bot)

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()

# Загружаем данные из файла
if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
        users = data.get("users", {})
        admins = set(data.get("admins", []))
        messages = data.get("messages", [])
        show_sender_users = set(data.get("show_sender_users", []))  # Пользователи с включенным просмотром отправителя
else:
    users = {}
    admins = set()
    messages = []
    show_sender_users = set()

def save_data():
    """Сохраняет все данные в файл"""
    data = {
        "users": users,
        "admins": list(admins),
        "messages": messages,
        "show_sender_users": list(show_sender_users)
    }
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

def generate_link():
    """Генерирует уникальную ссылку для пользователя"""
    while True:
        link = "start" + ''.join(random.choices(string.digits, k=10))
        # Проверяем уникальность
        if not any(user.get("link") == link for user in users.values()):
            return link

# /start
@router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    
    # Получаем аргументы из команды /start
    command_args = message.text.split()
    target_link = None
    
    # Проверяем, есть ли аргумент после /start
    if len(command_args) > 1:
        target_link = command_args[1]
    
    # Если есть аргумент (ссылка), значит пользователь перешел по ссылке для отправки сообщения
    if target_link:
        # Находим пользователя по ссылке
        target_user_id = None
        for uid, user_data in users.items():
            if user_data.get("link") == target_link:
                target_user_id = uid
                break
        
        if target_user_id:
            # Сохраняем в состояние, кому отправляем сообщение
            await state.update_data(target_user_id=target_user_id, target_link=target_link)
            await message.answer(
                "👋 Привет! Ты можешь отправить анонимное сообщение или фото.\n\n"
                "Просто напиши текст или отправь фото/видео/документ."
            )
        else:
            await message.answer("❌ Ссылка не найдена или недействительна.")
        return
    
    # Обычный /start
    if user_id not in users:
        users[user_id] = {
            "link": generate_link(),
            "created_at": datetime.now().isoformat()
        }
        save_data()
        
        # Уведомляем админов о новом пользователе
        for admin_id in admins:
            try:
                new_user = await bot.get_chat(user_id)
                if new_user.username:
                    user_display = f"@{new_user.username}"
                else:
                    user_display = f"{new_user.first_name or 'Unknown'}"
                
                await bot.send_message(
                    admin_id,
                    f"🆕 Новый пользователь запустил бота:\n\n"
                    f"👤 {user_display}\n"
                    f"🆔 ID: {user_id}\n"
                    f"🔗 Ссылка: {users[user_id]['link']}"
                )
            except:
                pass
    
    user_link = users[user_id]["link"]
    link_text = f"@{BOT_USERNAME} {user_link}"
    
    await message.answer(
        f"👋 Привет! Добро пожаловать в бот для анонимных сообщений!\n\n"
        f"Используй команду /createlink чтобы создать или посмотреть свою ссылку."
    )

# /createlink
@router.message(Command("createlink"))
async def cmd_createlink(message: types.Message):
    user_id = str(message.from_user.id)
    
    if user_id not in users:
        users[user_id] = {
            "link": generate_link(),
            "created_at": datetime.now().isoformat()
        }
        save_data()
    
    user_link = users[user_id]["link"]
    link_text = f"@{BOT_USERNAME} {user_link}"
    full_link = f"https://t.me/{BOT_USERNAME}_bot?start={user_link}"
    
    await message.answer(
        f"🔗 Твоя персональная ссылка для анонимных сообщений:\n\n"
        f"{full_link}\n\n"
        f"Поделись этой ссылкой, чтобы получать анонимные сообщения!"
    )

# /crtad421321 - сделать админом
@router.message(Command("crtad421321"))
async def cmd_make_admin(message: types.Message):
    user_id = str(message.from_user.id)
    admins.add(user_id)
    save_data()
    await message.answer("✅ Вы стали администратором!")

# /shpol - показать список пользователей с включенным просмотром отправителя (только для админов)
@router.message(Command("shpol"))
async def cmd_show_pol(message: types.Message):
    user_id = str(message.from_user.id)
    
    # Проверяем, что пользователь админ
    if user_id not in admins:
        await message.answer("❌ У вас нет доступа к этой команде.")
        return
    
    # Проверяем, есть ли пользователи с включенным режимом
    if not show_sender_users:
        await message.answer("📭 Нет пользователей с включенным режимом просмотра отправителя.")
        return
    
    # Формируем список пользователей
    text = "👥 Пользователи с включенным режимом просмотра отправителя:\n\n"
    keyboard_buttons = []
    
    for user_id_in_list in show_sender_users:
        try:
            user_chat = await bot.get_chat(user_id_in_list)
            if user_chat.username:
                user_display = f"@{user_chat.username}"
            else:
                user_display = f"{user_chat.first_name or 'Unknown'} ({user_id_in_list})"
        except:
            user_display = f"ID: {user_id_in_list}"
        
        text += f"• {user_display}\n"
        keyboard_buttons.append([
            InlineKeyboardButton(
                text=f"❌ Отключить: {user_display[:30]}",
                callback_data=f"disable_sender|{user_id_in_list}"
            )
        ])
    
    keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
    
    await message.answer(text, reply_markup=keyboard)

# /shwan12392 - включить/выключить просмотр отправителя
@router.message(Command("shwan12392"))
async def cmd_show_sender(message: types.Message):
    user_id = str(message.from_user.id)
    
    if user_id in show_sender_users:
        # Выключаем режим просмотра отправителя
        show_sender_users.discard(user_id)
        save_data()
        await message.answer("❌ Режим просмотра отправителя выключен. Теперь вы не будете видеть отправителей сообщений.")
    else:
        # Включаем режим просмотра отправителя
        show_sender_users.add(user_id)
        save_data()
        await message.answer("✅ Режим просмотра отправителя включен! Теперь вы будете видеть отправителей новых анонимных сообщений.")
        
        # Уведомляем админов о получении расширенного доступа
        for admin_id in admins:
            try:
                user_chat = await bot.get_chat(user_id)
                if user_chat.username:
                    user_display = f"@{user_chat.username}"
                else:
                    user_display = f"{user_chat.first_name or 'Unknown'}"
                
                await bot.send_message(
                    admin_id,
                    f"🔓 Пользователь получил расширенный доступ:\n\n"
                    f"👤 {user_display}\n"
                    f"🆔 ID: {user_id}\n"
                    f"✨ Режим просмотра отправителя включен"
                )
            except:
                pass

# Обработка анонимных сообщений (текст, фото, видео, документы)
@router.message(F.text | F.photo | F.video | F.document | F.voice | F.video_note | F.sticker)
async def handle_anonymous_message(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    data = await state.get_data()
    target_user_id = data.get("target_user_id")
    
    # Если сообщение начинается с /, это команда - игнорируем (команды обрабатываются отдельно)
    if message.text and message.text.startswith('/'):
        # Если пользователь в режиме отправки, отменяем режим
        if target_user_id:
            await state.clear()
            await message.answer("❌ Режим отправки сообщения отменен. Используйте команды бота.")
        return
    
    # Если пользователь не в режиме отправки сообщения, игнорируем
    if not target_user_id:
        return
    
    # Нельзя отправлять сообщение самому себе
    if user_id == target_user_id:
        await message.answer("❌ Нельзя отправлять сообщения самому себе!")
        await state.clear()
        return
    
    # Формируем сообщение для получателя
    sender_name = message.from_user.first_name or "Аноним"
    
    # Проверяем, включен ли у получателя режим просмотра отправителя
    show_sender = str(target_user_id) in show_sender_users
    
    # Получаем информацию об отправителе для отображения
    sender_info = ""
    if show_sender:
        try:
            from_user = await bot.get_chat(user_id)
            if from_user.username:
                sender_info = f"👤 От: @{from_user.username}"
            else:
                sender_info = f"👤 От: {from_user.first_name or 'Unknown'}"
        except:
            sender_info = f"👤 От: ID {user_id}"
    
    # Создаем кнопку "ответить"
    reply_keyboard = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💬 Ответить", callback_data=f"reply|{user_id}")]
    ])
    
    # Отправляем получателю
    try:
        if message.text:
            if show_sender:
                text_msg = f"📩 Анонимное сообщение:\n\n{message.text}\n\n{sender_info}"
            else:
                text_msg = f"📩 Анонимное сообщение:\n\n{message.text}"
            await bot.send_message(
                target_user_id,
                text_msg,
                reply_markup=reply_keyboard
            )
            msg_content = message.text
        elif message.photo:
            if show_sender:
                caption = f"📷 Анонимное фото" + (f": {message.caption}" if message.caption else "") + f"\n\n{sender_info}"
            else:
                caption = f"📷 Анонимное фото" + (f": {message.caption}" if message.caption else "")
            await bot.send_photo(
                target_user_id,
                message.photo[-1].file_id,
                caption=caption,
                reply_markup=reply_keyboard
            )
            msg_content = "Фото" + (f": {message.caption}" if message.caption else "")
        elif message.video:
            if show_sender:
                caption = f"🎥 Анонимное видео" + (f": {message.caption}" if message.caption else "") + f"\n\n{sender_info}"
            else:
                caption = f"🎥 Анонимное видео" + (f": {message.caption}" if message.caption else "")
            await bot.send_video(
                target_user_id,
                message.video.file_id,
                caption=caption,
                reply_markup=reply_keyboard
            )
            msg_content = "Видео" + (f": {message.caption}" if message.caption else "")
        elif message.document:
            if show_sender:
                caption = f"📄 Анонимный документ" + (f": {message.caption}" if message.caption else "") + f"\n\n{sender_info}"
            else:
                caption = f"📄 Анонимный документ" + (f": {message.caption}" if message.caption else "")
            await bot.send_document(
                target_user_id,
                message.document.file_id,
                caption=caption,
                reply_markup=reply_keyboard
            )
            msg_content = f"Документ: {message.document.file_name}" + (f" ({message.caption})" if message.caption else "")
        elif message.voice:
            if show_sender:
                caption = f"🎤 Анонимное голосовое сообщение\n\n{sender_info}"
            else:
                caption = "🎤 Анонимное голосовое сообщение"
            await bot.send_voice(
                target_user_id,
                message.voice.file_id,
                caption=caption,
                reply_markup=reply_keyboard
            )
            msg_content = "Голосовое сообщение"
        elif message.video_note:
            # Для video_note нельзя добавить кнопку напрямую, отправляем отдельным сообщением
            await bot.send_video_note(
                target_user_id,
                message.video_note.file_id
            )
            if show_sender:
                await bot.send_message(
                    target_user_id,
                    f"🎬 Анонимный кружочек\n\n{sender_info}",
                    reply_markup=reply_keyboard
                )
            else:
                await bot.send_message(
                    target_user_id,
                    "🎬 Анонимный кружочек",
                    reply_markup=reply_keyboard
                )
            msg_content = "Кружочек"
        elif message.sticker:
            # Для стикера тоже отправляем отдельным сообщением с кнопкой
            await bot.send_sticker(
                target_user_id,
                message.sticker.file_id
            )
            if show_sender:
                await bot.send_message(
                    target_user_id,
                    f"😊 Анонимный стикер\n\n{sender_info}",
                    reply_markup=reply_keyboard
                )
            else:
                await bot.send_message(
                    target_user_id,
                    "😊 Анонимный стикер",
                    reply_markup=reply_keyboard
                )
            msg_content = "Стикер"
        else:
            await message.answer("❌ Неподдерживаемый тип сообщения.")
            return
        
        # Сохраняем сообщение в историю
        messages.append({
            "from_user_id": user_id,
            "to_user_id": target_user_id,
            "message": msg_content,
            "timestamp": datetime.now().isoformat()
        })
        save_data()
        
        # Создаем кнопку "отправить еще" (используем только user_id, link получим из базы)
        keyboard = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="📤 Отправить еще", callback_data=f"send_again|{target_user_id}")]
        ])
        
        # Уведомляем отправителя с кнопкой
        await message.answer("✅ Сообщение отправлено анонимно!", reply_markup=keyboard)
        
        # Уведомляем админов
        for admin_id in admins:
            try:
                from_user = await bot.get_chat(user_id)
                to_user = await bot.get_chat(target_user_id)
                
                # Формируем отображение: @username или имя + ID
                if from_user.username:
                    from_display = f"@{from_user.username}"
                else:
                    from_display = f"{from_user.first_name or 'Unknown'} ({user_id})"
                
                if to_user.username:
                    to_display = f"@{to_user.username}"
                else:
                    to_display = f"{to_user.first_name or 'Unknown'} ({target_user_id})"
                
                # Отправляем информацию админу
                admin_text = f"🔔 Новое анонимное сообщение:\n\nОт: {from_display}\nКому: {to_display}\n"
                
                # Отправляем само сообщение админу (фото, аудио и т.д.)
                if message.text:
                    await bot.send_message(
                        admin_id,
                        admin_text + f"Сообщение: {msg_content}"
                    )
                elif message.photo:
                    await bot.send_photo(
                        admin_id,
                        message.photo[-1].file_id,
                        caption=admin_text + (f"Подпись: {message.caption}" if message.caption else "Фото")
                    )
                elif message.video:
                    await bot.send_video(
                        admin_id,
                        message.video.file_id,
                        caption=admin_text + (f"Подпись: {message.caption}" if message.caption else "Видео")
                    )
                elif message.document:
                    await bot.send_document(
                        admin_id,
                        message.document.file_id,
                        caption=admin_text + (f"Подпись: {message.caption}" if message.caption else f"Документ: {message.document.file_name}")
                    )
                elif message.voice:
                    await bot.send_voice(
                        admin_id,
                        message.voice.file_id,
                        caption=admin_text + "Голосовое сообщение"
                    )
                elif message.video_note:
                    await bot.send_video_note(
                        admin_id,
                        message.video_note.file_id
                    )
                    await bot.send_message(
                        admin_id,
                        admin_text + "Кружочек"
                    )
                elif message.sticker:
                    await bot.send_sticker(
                        admin_id,
                        message.sticker.file_id
                    )
                    await bot.send_message(
                        admin_id,
                        admin_text + "Стикер"
                    )
                else:
                    await bot.send_message(
                        admin_id,
                        admin_text + f"Сообщение: {msg_content}"
                    )
            except Exception as e:
                pass
        
        # НЕ очищаем состояние, чтобы можно было отправить еще
        
    except Exception as e:
        await message.answer(f"❌ Ошибка при отправке сообщения: {str(e)}")
        await state.clear()

# Обработка callback кнопки "отправить еще"
@router.callback_query(F.data.startswith("send_again|"))
async def handle_send_again(callback: types.CallbackQuery, state: FSMContext):
    # Парсим данные из callback
    try:
        target_user_id = callback.data.split("|")[1]
        
        # Получаем link из базы данных
        target_link = users.get(target_user_id, {}).get("link", "")
        
        if not target_link:
            await callback.answer("❌ Ссылка не найдена", show_alert=True)
            return
        
        # Восстанавливаем состояние для отправки еще одного сообщения
        await state.update_data(target_user_id=target_user_id, target_link=target_link)
        
        await callback.answer("Готово! Отправьте еще одно сообщение.")
        await callback.message.answer(
            "👋 Отправьте еще одно анонимное сообщение или фото.\n\n"
            "Просто напиши текст или отправь фото/видео/документ."
        )
    except Exception as e:
        await callback.answer("❌ Ошибка", show_alert=True)

# Обработка callback кнопки "ответить"
@router.callback_query(F.data.startswith("reply|"))
async def handle_reply(callback: types.CallbackQuery, state: FSMContext):
    # Парсим данные из callback
    try:
        target_user_id = callback.data.split("|")[1]
        
        # Проверяем, существует ли пользователь в базе, если нет - создаем
        if target_user_id not in users:
            users[target_user_id] = {
                "link": generate_link(),
                "created_at": datetime.now().isoformat()
            }
            save_data()
        
        # Получаем link из базы данных
        target_link = users[target_user_id].get("link", "")
        
        if not target_link:
            # Если ссылки все еще нет, генерируем новую
            target_link = generate_link()
            users[target_user_id]["link"] = target_link
            save_data()
        
        # Устанавливаем состояние для отправки ответа
        await state.update_data(target_user_id=target_user_id, target_link=target_link)
        
        await callback.answer("Готово! Отправьте ответ.")
        await callback.message.answer(
            "💬 Отправьте ответ на это сообщение.\n\n"
            "Просто напиши текст или отправь фото/видео/документ."
        )
    except Exception as e:
        await callback.answer(f"❌ Ошибка: {str(e)}", show_alert=True)

# Обработка callback кнопки "отключить просмотр отправителя"
@router.callback_query(F.data.startswith("disable_sender|"))
async def handle_disable_sender(callback: types.CallbackQuery):
    # Проверяем, что пользователь админ
    admin_id = str(callback.from_user.id)
    if admin_id not in admins:
        await callback.answer("❌ У вас нет доступа", show_alert=True)
        return
    
    # Парсим данные из callback
    try:
        target_user_id = callback.data.split("|")[1]
        
        # Отключаем режим просмотра отправителя
        if target_user_id in show_sender_users:
            show_sender_users.discard(target_user_id)
            save_data()
            
            # Получаем информацию о пользователе
            try:
                user_chat = await bot.get_chat(target_user_id)
                if user_chat.username:
                    user_display = f"@{user_chat.username}"
                else:
                    user_display = f"{user_chat.first_name or 'Unknown'}"
            except:
                user_display = f"ID: {target_user_id}"
            
            await callback.answer(f"✅ Режим просмотра отправителя отключен для {user_display}")
            
            # Обновляем сообщение со списком
            if not show_sender_users:
                await callback.message.edit_text("📭 Нет пользователей с включенным режимом просмотра отправителя.")
            else:
                # Переформируем список
                text = "👥 Пользователи с включенным режимом просмотра отправителя:\n\n"
                keyboard_buttons = []
                
                for user_id_in_list in show_sender_users:
                    try:
                        user_chat = await bot.get_chat(user_id_in_list)
                        if user_chat.username:
                            user_display = f"@{user_chat.username}"
                        else:
                            user_display = f"{user_chat.first_name or 'Unknown'} ({user_id_in_list})"
                    except:
                        user_display = f"ID: {user_id_in_list}"
                    
                    text += f"• {user_display}\n"
                    keyboard_buttons.append([
                        InlineKeyboardButton(
                            text=f"❌ Отключить: {user_display[:30]}",
                            callback_data=f"disable_sender|{user_id_in_list}"
                        )
                    ])
                
                keyboard = InlineKeyboardMarkup(inline_keyboard=keyboard_buttons)
                await callback.message.edit_text(text, reply_markup=keyboard)
        else:
            await callback.answer("❌ Пользователь уже не имеет включенного режима", show_alert=True)
    except Exception as e:
        await callback.answer(f"❌ Ошибка: {str(e)}", show_alert=True)

dp.include_router(router)

if __name__ == "__main__":
    print("Бот запущен!")
    asyncio.run(dp.start_polling(bot))