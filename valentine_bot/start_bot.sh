#!/bin/bash
# Установка и запуск бота для анонимных валентинок

# Проверяем наличие Python
if ! command -v python3 &> /dev/null; then
    echo "Python3 не найден. Установите Python 3.8 или выше."
    exit 1
fi

# Устанавливаем python-dotenv для загрузки переменных из .env
pip3 install python-dotenv || pip install python-dotenv

# Устанавливаем зависимости
echo "Установка зависимостей..."
pip3 install python-telegram-bot || pip install python-telegram-bot

# Загружаем переменные окружения из файла .env
if [ -f .env ]; then
    export $(cat .env | xargs)
fi

# Проверяем, установлен ли токен бота
if [ -z "$TELEGRAM_BOT_TOKEN" ]; then
    echo "Не найден токен бота в файле .env"
    echo "Убедитесь, что файл .env содержит строку: TELEGRAM_BOT_TOKEN=ваш_токен_бота"
    exit 1
fi

# Запускаем бота
echo "Запуск бота..."
python3 bot.py