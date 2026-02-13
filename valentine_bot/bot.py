import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler, InlineQueryHandler
import os
from datetime import datetime
import sqlite3
import random
import string

# Загружаем переменные окружения из файла .env
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    # Если python-dotenv не установлен, продолжаем без него
    pass


# Включаем логирование
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Токен бота из переменной окружения
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Подключение к базе данных
def get_db_connection():
    conn = sqlite3.connect('valentine_bot.db')
    return conn

# Инициализация базы данных
def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Таблица пользователей
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            telegram_id INTEGER UNIQUE,
            username TEXT,
            referred_by INTEGER,
            join_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            valentines_sent INTEGER DEFAULT 0,
            valentines_received INTEGER DEFAULT 0
        )
    ''')
    
    # Таблица валентинок
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS valentines (
            id INTEGER PRIMARY KEY,
            sender_id INTEGER,
            receiver_id INTEGER,
            message TEXT,
            sent_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            is_anonymous BOOLEAN DEFAULT 1
        )
    ''')
    
    conn.commit()
    conn.close()

# Генерация реферальной ссылки
def generate_referral_link(user_id):
    return f"https://t.me/ValentineAnonBot?start={user_id}"

# Поиск пользователя по юзернейму
def get_user_by_username(username):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Убираем @ из юзернейма, если он есть
    if username.startswith('@'):
        username = username[1:]
    
    cursor.execute(
        "SELECT telegram_id FROM users WHERE username = ?",
        (username,)
    )
    result = cursor.fetchone()
    conn.close()
    
    if result:
        return result[0]
    return None

# Регистрация нового пользователя
async def register_user(telegram_id, username=None, referred_by=None):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute(
            "INSERT INTO users (telegram_id, username, referred_by) VALUES (?, ?, ?)",
            (telegram_id, username, referred_by)
        )
        conn.commit()
        logger.info(f"Новый пользователь зарегистрирован: {telegram_id}")
    except sqlite3.IntegrityError:
        # Обновляем юзернейм, если пользователь уже существует
        cursor.execute(
            "UPDATE users SET username = ? WHERE telegram_id = ?",
            (username, telegram_id)
        )
        conn.commit()
        logger.info(f"Обновлен юзернейм пользователя: {telegram_id}")
    
    conn.close()

# Обработчик команды /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    referral_code = None
    
    # Проверяем, есть ли реферальный код в команде
    if context.args:
        referral_code = int(context.args[0])
        # Проверяем, что реферальный код не от самого пользователя
        if referral_code != user.id:
            await register_user(user.id, user.username, referral_code)
        else:
            await register_user(user.id, user.username)
    else:
        await register_user(user.id, user.username)
    
    # Отправляем приветственное сообщение
    welcome_message = (
        f"Привет, {user.first_name}! 💌\n\n"
        f"Я бот для анонимных валентинок. Вы можете отправить анонимное сообщение любому пользователю через меня.\n\n"
        f"Отправляйте валентинки по юзернейму (@username) или по ID пользователя.\n\n"
        f"Ваша персональная реферальная ссылка: {generate_referral_link(user.id)}\n"
        f"Поделитесь ей с друзьями!"
    )
    
    keyboard = [
        [InlineKeyboardButton("💌 Отправить валентинку", callback_data='send_valentine')],
        [InlineKeyboardButton("📊 Моя статистика", callback_data='show_stats')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(welcome_message, reply_markup=reply_markup)

# Обработчик нажатий на кнопки
async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    if query.data == 'send_valentine':
        await query.edit_message_text(
            text="Введите юзернейм или ID получателя и ваше анонимное сообщение в формате:\n\n"
                 "`@юзернейм_получателя Сообщение` или `ID_получателя Сообщение`\n\n"
                 "Пример: `@username Привет, ты самый лучший!`",
            parse_mode='Markdown'
        )
    elif query.data == 'show_stats':
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute(
            "SELECT valentines_sent, valentines_received FROM users WHERE telegram_id = ?",
            (query.from_user.id,)
        )
        stats = cursor.fetchone()
        
        if stats:
            sent, received = stats
            await query.edit_message_text(
                text=f"📊 Ваша статистика:\n\n"
                     f"Отправлено валентинок: {sent}\n"
                     f"Получено валентинок: {received}"
            )
        else:
            await query.edit_message_text(text="Статистика недоступна.")
        
        conn.close()

# Обработчик текстовых сообщений
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    text = update.message.text
    
    # Если это команда, игнорируем
    if text.startswith('/'):
        return
    
    # Проверяем, является ли сообщение попыткой отправить валентинку
    parts = text.split(' ', 1)
    if len(parts) >= 2:
        recipient_identifier = parts[0].strip()
        message = parts[1].strip()
        
        # Определяем, является ли идентификатор ID или юзернеймом
        receiver_id = None
        
        # Сначала пробуем как ID
        try:
            receiver_id = int(recipient_identifier)
        except ValueError:
            # Если не число, пробуем как юзернейм
            receiver_id = get_user_by_username(recipient_identifier)
        
        if receiver_id:
            # Отправляем валентинку
            success = await send_valentine(update, context, user.id, receiver_id, message)
            
            if success:
                # Увеличиваем счетник отправленных валентинок
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE users SET valentines_sent = valentines_sent + 1 WHERE telegram_id = ?",
                    (user.id,)
                )
                cursor.execute(
                    "UPDATE users SET valentines_received = valentines_received + 1 WHERE telegram_id = ?",
                    (receiver_id,)
                )
                conn.commit()
                conn.close()
                
                await update.message.reply_text("💌 Валентинка успешно отправлена!")
            else:
                await update.message.reply_text("❌ Ошибка при отправке валентинки. Проверьте получателя.")
        else:
            await update.message.reply_text(
                "❌ Не удалось найти получателя. Проверьте ID или юзернейм.\n\n"
                "Используйте формат:\n"
                "`ID_получателя Сообщение` или `@юзернейм_получателя Сообщение`\n\n"
                "Или воспользуйтесь кнопкой 'Отправить валентинку'.",
                parse_mode='Markdown'
            )
    else:
        await update.message.reply_text(
            "Если вы хотите отправить валентинку, используйте формат:\n"
            "`ID_получателя Сообщение` или `@юзернейм_получателя Сообщение`\n\n"
            "Или воспользуйтесь кнопкой 'Отправить валентинку'.",
            parse_mode='Markdown'
        )

# Отправка валентинки
async def send_valentine(update: Update, context: ContextTypes.DEFAULT_TYPE, sender_id, receiver_id, message):
    try:
        # Создаем инлайн-кнопку для ответа
        keyboard = [[InlineKeyboardButton("💌 Ответить анонимно", switch_inline_query=f"@{update.effective_user.username} ")]]
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        # Отправляем сообщение получателю
        await context.bot.send_message(
            chat_id=receiver_id,
            text=f"💌 Новая анонимная валентинка!\n\n{message}",
            reply_markup=reply_markup
        )
        
        # Сохраняем валентинку в базу данных
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO valentines (sender_id, receiver_id, message) VALUES (?, ?, ?)",
            (sender_id, receiver_id, message)
        )
        conn.commit()
        conn.close()
        
        return True
    except Exception as e:
        logger.error(f"Ошибка при отправке валентинки: {e}")
        return False

from telegram import InlineQueryResultArticle, InputTextMessageContent
import uuid

# Обработчик inline-запросов
async def inline_query(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.inline_query.query
    
    if not query:
        return
    
    # Разбиваем запрос на части
    parts = query.split(' ', 1)
    if len(parts) >= 2:
        recipient_identifier = parts[0].strip()
        message = parts[1].strip()
        
        # Проверяем, является ли идентификатор юзернеймом
        if recipient_identifier.startswith('@'):
            # Получаем ID пользователя по юзернейму
            receiver_id = get_user_by_username(recipient_identifier)
            
            if receiver_id:
                # Создаем результат для inline-запроса
                results = [
                    InlineQueryResultArticle(
                        id=str(uuid.uuid4()),
                        title=f"Отправить валентинку @{recipient_identifier[1:]}",
                        input_message_content=InputTextMessageContent(
                            f"{recipient_identifier} {message}"
                        ),
                        description=f"Сообщение: {message[:50]}{'...' if len(message) > 50 else ''}"
                    )
                ]
            else:
                # Если пользователь не найден
                results = [
                    InlineQueryResultArticle(
                        id=str(uuid.uuid4()),
                        title="Пользователь не найден",
                        input_message_content=InputTextMessageContent(
                            f"❌ Пользователь {recipient_identifier} не найден в системе."
                        ),
                        description="Проверьте правильность юзернейма"
                    )
                ]
        else:
            # Если первый элемент не юзернейм, показываем инструкцию
            results = [
                InlineQueryResultArticle(
                    id=str(uuid.uuid4()),
                    title="Формат: @username сообщение",
                    input_message_content=InputTextMessageContent(
                        "Введите @username получателя и сообщение"
                    ),
                    description="Пример: @username Привет!"
                )
            ]
    else:
        # Если запрос слишком короткий
        results = [
            InlineQueryResultArticle(
                id=str(uuid.uuid4()),
                title="Как отправить валентинку?",
                input_message_content=InputTextMessageContent(
                    "Введите @username получателя и сообщение"
                ),
                description="Формат: @username ваше_сообщение"
            )
        ]
    
    await update.inline_query.answer(results, cache_time=0)

def main():
    """Запуск бота"""
    # Инициализируем базу данных
    init_db()
    
    # Создаем приложение
    application = Application.builder().token(TOKEN).build()
    
    # Регистрируем обработчики
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CallbackQueryHandler(button_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    application.add_handler(InlineQueryHandler(inline_query))
    
    # Запускаем бота
    application.run_polling()

if __name__ == '__main__':
    main()