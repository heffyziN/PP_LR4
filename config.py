import os
from dotenv import load_dotenv

# Загружаем переменные окружения
load_dotenv()

# Проверяем токен
TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')

# Если токен не найден, выводим ошибку
if not TOKEN:
    print("❌ ОШИБКА: TELEGRAM_BOT_TOKEN не найден в файле .env")
    print("📁 Убедитесь, что файл .env находится в той же папке, что и bot.py")
    print("📝 Пример содержимого .env:")
    print("   TELEGRAM_BOT_TOKEN=1234567890:ABCdefGHIJklmNOPqrsTUVwxyz-123456789")
    exit(1)

# Приветственное сообщение
WELCOME_MESSAGE = """
🚀 Добро пожаловать в Crypto Analyst Bot!

Я помогу вам отслеживать криптовалюты.

📋 Основные команды:
/start - Начать работу
/help - Помощь и список команд
/price - Текущая цена криптовалюты
/top - Топ криптовалют
/trend - График изменения цены
/favorites - Избранные криптовалюты

🎯 Примеры:
/price bitcoin
/top 5
/trend ethereum 7
/add_favorite bitcoin

Используйте команды или кнопки меню 👇
"""