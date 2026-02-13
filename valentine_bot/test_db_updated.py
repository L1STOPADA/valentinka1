import sqlite3
import os
from datetime import datetime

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

# Функция для поиска пользователя по юзернейму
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

# Тестирование работы с базой данных
def test_database():
    print("Тестирование базы данных...")
    
    # Инициализируем базу данных
    init_db()
    
    # Подключаемся к базе данных
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Тестируем таблицу пользователей
    print("\n1. Тестируем таблицу пользователей:")
    try:
        cursor.execute("INSERT OR REPLACE INTO users (telegram_id, username) VALUES (?, ?)", (123456789, "test_user"))
        conn.commit()
        print("   - Успешно добавлен/обновлен пользователь")
    except Exception as e:
        print(f"   - Ошибка при добавлении пользователя: {e}")
    
    # Проверяем добавление данных
    cursor.execute("SELECT * FROM users WHERE telegram_id = ?", (123456789,))
    user = cursor.fetchone()
    if user:
        print(f"   - Пользователь найден: {user}")
    
    # Тестируем поиск по юзернейму
    print("\n2. Тестируем поиск по юзернейму:")
    user_id = get_user_by_username("@test_user")
    if user_id:
        print(f"   - Пользователь найден по юзернейму: {user_id}")
    else:
        print("   - Пользователь не найден по юзернейму")
    
    # Тестируем таблицу валентинок
    print("\n3. Тестируем таблицу валентинок:")
    try:
        cursor.execute("INSERT INTO valentines (sender_id, receiver_id, message) VALUES (?, ?, ?)", 
                      (123456789, 987654321, "Тестовое сообщение"))
        conn.commit()
        print("   - Успешно добавлена валентинка")
    except Exception as e:
        print(f"   - Ошибка при добавлении валентинки: {e}")
    
    # Проверяем добавление валентинки
    cursor.execute("SELECT * FROM valentines WHERE sender_id = ?", (123456789,))
    valentine = cursor.fetchone()
    if valentine:
        print(f"   - Валентинка найдена: {valentine}")
    
    conn.close()
    print("\nТестирование базы данных завершено!")

if __name__ == "__main__":
    test_database()