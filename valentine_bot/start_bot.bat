@echo off
REM Установка и запуск бота для анонимных валентинок

REM Проверяем наличие Python
python --version > nul 2>&1
if %errorlevel% neq 0 (
    echo Python не найден. Установите Python 3.8 или выше.
    pause
    exit /b 1
)

REM Устанавливаем python-dotenv для загрузки переменных из .env
pip install python-dotenv

REM Устанавливаем зависимости
echo Установка зависимостей...
pip install python-telegram-bot

REM Загружаем переменные окружения из файла .env
for /f "tokens=*" %%i in ('type .env ^| findstr TELEGRAM_BOT_TOKEN') do set %%i

REM Проверяем, установлен ли токен бота
if "%TELEGRAM_BOT_TOKEN%"=="" (
    echo Не найден токен бота в файле .env
    echo Убедитесь, что файл .env содержит строку: TELEGRAM_BOT_TOKEN=ваш_токен_бота
    pause
    exit /b 1
)

REM Запускаем бота
echo Запуск бота...
python bot.py