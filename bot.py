import logging
import io
import matplotlib.pyplot as plt
import pandas as pd
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes
from telegram.ext import filters

from config import TOKEN
from crypto_api import CryptoAPI
from database import Database

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация
api = CryptoAPI()
db = Database()


# Создаем клавиатуру
def get_main_keyboard():
    keyboard = [
        ['📊 Топ криптовалют', '💰 Цена криптовалюты'],
        ['📈 График цены', '❓ Помощь']
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


# ========== ОБРАБОТЧИКИ КОМАНД ==========

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    logger.info(f"Пользователь {user.id} запустил бота")

    await update.message.reply_text(
        "🚀 Добро пожаловать в Crypto Analyst Bot!\n\n"
        "Я помогу вам отслеживать криптовалюты.\n\n"
        "📋 Основные команды:\n"
        "/price - Цена криптовалюты\n"
        "/top - Топ криптовалют\n"
        "/trend - График изменения цены\n"
        "/favorites - Избранное\n\n"
        "Используйте команды или кнопки меню 👇",
        reply_markup=get_main_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
📋 Доступные команды:

/start - Начать работу
/help - Помощь
/price [название] - Узнать цену криптовалюты
/top [число] - Показать топ криптовалют (по умолчанию 10)
/trend [название] [дни] - Показать график цены
/add_favorite [название] - Добавить в избранное
/favorites - Показать избранное

🎯 Примеры использования:
/price bitcoin
/top 5
/trend ethereum 7
/add_favorite solana
/favorites
"""
    await update.message.reply_text(help_text)


async def get_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение текущей цены криптовалюты"""
    try:
        if not context.args:
            await update.message.reply_text(
                "❓ Укажите название криптовалюты.\n"
                "Пример: /price bitcoin\n"
                "Или: /price ethereum"
            )
            return

        coin_id = context.args[0].lower()

        price_data = api.get_price(coin_id, 'usd')

        if not price_data or 'price' not in price_data:
            await update.message.reply_text(
                f"❌ Криптовалюта '{coin_id}' не найдена.\n"
                f"Попробуйте одно из:\n"
                f"• bitcoin\n• ethereum\n• binancecoin\n• ripple\n• cardano"
            )
            return

        price = price_data.get('price', 0)
        change = price_data.get('change', 0)

        # Эмодзи для изменения цены
        if change > 0:
            change_emoji = "📈"
            change_text = f"+{change:.2f}%"
        elif change < 0:
            change_emoji = "📉"
            change_text = f"{change:.2f}%"
        else:
            change_emoji = "➡️"
            change_text = "0.00%"

        # Форматируем сообщение
        message = (
            f"💰 *{coin_id.upper()}*\n\n"
            f"• Текущая цена: *${price:,.2f}*\n"
            f"• Изменение (24ч): {change_emoji} *{change_text}*"
        )

        await update.message.reply_text(message)

    except Exception as e:
        logger.error(f"Ошибка в get_price: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка при получении данных.\n"
            "Попробуйте позже или проверьте название криптовалюты."
        )


async def get_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение топ-N криптовалют"""
    try:
        # Определяем количество (по умолчанию 10)
        limit = 10
        if context.args and context.args[0].isdigit():
            limit = min(int(context.args[0]), 20)  # Ограничиваем 20

        # Получаем данные
        top_data = api.get_top_cryptos(limit)

        if not top_data:
            await update.message.reply_text(
                "😕 Не удалось получить данные.\n"
                "Пожалуйста, попробуйте позже."
            )
            return

        # Форматируем сообщение
        message = f"🏆 *Топ-{limit} криптовалют:*\n\n"

        for i, coin in enumerate(top_data, 1):
            change = coin.get('price_change_24h', 0)

            if change > 0:
                change_emoji = "📈"
                change_text = f"+{change:.2f}%"
            elif change < 0:
                change_emoji = "📉"
                change_text = f"{change:.2f}%"
            else:
                change_emoji = "➡️"
                change_text = "0.00%"

            message += (
                f"{i}. *{coin.get('name', 'N/A')}* ({coin.get('symbol', '')})\n"
                f"   Цена: *${coin.get('current_price', 0):,.2f}*\n"
                f"   Изменение: {change_emoji} {change_text}\n\n"
            )

        await update.message.reply_text(message)

    except Exception as e:
        logger.error(f"Ошибка в get_top: {e}")
        await update.message.reply_text(
            "😕 Произошла ошибка.\n"
            "Пожалуйста, попробуйте позже."
        )


async def show_trend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать график изменения цены"""
    try:
        if not context.args:
            await update.message.reply_text(
                "❓ Укажите название криптовалюты.\n"
                "Пример: /trend bitcoin\n"
                "Или: /trend ethereum 30 (за 30 дней)"
            )
            return

        coin_id = context.args[0].lower()
        days = 7  # По умолчанию 7 дней

        if len(context.args) > 1 and context.args[1].isdigit():
            days = min(int(context.args[1]), 90)  # Ограничиваем 90 днями

        # Получаем исторические данные
        historical_data = api.get_historical_data(coin_id, days)

        if not historical_data or len(historical_data) < 2:
            await update.message.reply_text(
                f"❌ Не удалось получить данные для '{coin_id}'.\n"
                f"Проверьте название криптовалюты."
            )
            return

        # Создаем DataFrame
        df = pd.DataFrame(historical_data)
        df['datetime'] = pd.to_datetime(df['datetime'])

        # Создаем график
        plt.figure(figsize=(10, 6))
        plt.plot(df['datetime'], df['price'], 'b-', linewidth=2, marker='o', markersize=4)

        # Настройки графика
        plt.title(f'📈 {coin_id.upper()} - Цена за {days} дней', fontsize=16, pad=20)
        plt.xlabel('Дата', fontsize=12)
        plt.ylabel('Цена (USD)', fontsize=12)
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Сохраняем в буфер
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100, bbox_inches='tight')
        buf.seek(0)
        plt.close()

        # Отправляем график
        await update.message.reply_photo(
            photo=buf,
            caption=f"График цены *{coin_id.upper()}* за {days} дней\n"
                    f"Мин: ${df['price'].min():,.2f} | Макс: ${df['price'].max():,.2f}"
        )

    except Exception as e:
        logger.error(f"Ошибка в show_trend: {e}")
        await update.message.reply_text(
            f"😕 Ошибка при построении графика: {str(e)}"
        )


async def add_favorite(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Добавление криптовалюты в избранное"""
    try:
        if not context.args:
            await update.message.reply_text("Укажите криптовалюту: /add_favorite bitcoin")
            return

        coin_id = context.args[0].lower()
        user_id = update.effective_user.id

        # Проверяем, существует ли криптовалюта
        price_data = api.get_price(coin_id)

        if price_data:
            db.add_favorite(user_id, coin_id, coin_id.capitalize())
            await update.message.reply_text(f"✅ {coin_id.capitalize()} добавлен в избранное!")
        else:
            await update.message.reply_text(f"Криптовалюта '{coin_id}' не найдена")

    except Exception as e:
        logger.error(f"Ошибка в add_favorite: {e}")
        await update.message.reply_text("Произошла ошибка")


async def show_favorites(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать избранные криптовалюты"""
    try:
        user_id = update.effective_user.id
        favorites = db.get_favorites(user_id)

        if favorites:
            message = "⭐ *Ваши избранные криптовалюты:*\n\n"

            for i, fav in enumerate(favorites, 1):
                price_data = api.get_price(fav['coin_id'])

                if price_data:
                    change = price_data.get('change', 0)
                    change_emoji = "📈" if change > 0 else "📉" if change < 0 else "➡️"
                    change_text = f"{change:+.2f}%" if change else "N/A"

                    message += (
                        f"{i}. *{fav['coin_name']}* ({fav['coin_id']})\n"
                        f"   Цена: *${price_data.get('price', 0):,.2f}*\n"
                        f"   Изменение: {change_emoji} {change_text}\n\n"
                    )
                else:
                    message += f"{i}. *{fav['coin_name']}* ({fav['coin_id']}) - данные недоступны\n\n"

            await update.message.reply_text(message)
        else:
            await update.message.reply_text("У вас пока нет избранных криптовалют")

    except Exception as e:
        logger.error(f"Ошибка в show_favorites: {e}")
        await update.message.reply_text("Произошла ошибка")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений (кнопки)"""
    text = update.message.text

    if text == '📊 Топ криптовалют':
        await get_top(update, context)
    elif text == '💰 Цена криптовалюты':
        await update.message.reply_text(
            "Введите команду:\n"
            "/price bitcoin - цена Bitcoin\n"
            "/price ethereum - цена Ethereum\n"
            "Или любую другую криптовалюту"
        )
    elif text == '📈 График цены':
        await update.message.reply_text(
            "Введите команду:\n"
            "/trend bitcoin - график Bitcoin\n"
            "/trend ethereum 30 - график Ethereum за 30 дней\n"
            "/trend [название] [дни]"
        )
    elif text == '❓ Помощь':
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "🤔 Я не понял ваш запрос.\n"
            "Используйте кнопки меню или команды из /help",
            reply_markup=get_main_keyboard()
        )


async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик ошибок"""
    logger.error(f"Ошибка: {context.error}", exc_info=context.error)

    try:
        if update and update.effective_message:
            await update.effective_message.reply_text(
                "😕 Произошла ошибка.\n"
                "Пожалуйста, попробуйте еще раз."
            )
    except Exception:
        pass


# ========== ЗАПУСК БОТА ==========

def main():
    """Основная функция запуска бота"""
    print("=" * 50)
    print("🚀 ЗАПУСК CRYPTO ANALYST BOT")
    print("=" * 50)

    # Проверяем токен
    if not TOKEN:
        print("❌ ОШИБКА: Токен не найден!")
        print("Убедитесь, что файл .env существует и содержит TELEGRAM_BOT_TOKEN")
        return

    print(f"✅ Токен загружен (длина: {len(TOKEN)})")
    print("⏳ Создание приложения...")

    try:
        # Создаем Application
        application = Application.builder().token(TOKEN).build()

        print("✅ Приложение создано")
        print("⏳ Добавление обработчиков...")

        # Добавляем обработчики команд
        application.add_handler(CommandHandler("start", start))
        application.add_handler(CommandHandler("help", help_command))
        application.add_handler(CommandHandler("price", get_price))
        application.add_handler(CommandHandler("top", get_top))
        application.add_handler(CommandHandler("trend", show_trend))
        application.add_handler(CommandHandler("add_favorite", add_favorite))
        application.add_handler(CommandHandler("favorites", show_favorites))

        # Обработчик текстовых сообщений
        application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

        # Обработчик ошибок
        application.add_error_handler(error_handler)

        print("✅ Обработчики добавлены")
        print("🚀 Бот запускается...")
        print("=" * 50)
        print("📱 Откройте Telegram и найдите своего бота")
        print("💡 Отправьте /start чтобы начать")
        print("=" * 50)

        # Запускаем бота
        application.run_polling(
            allowed_updates=Update.ALL_TYPES,
            drop_pending_updates=True
        )

    except Exception as e:
        print(f"❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        print("Проверьте:")
        print("1. Интернет соединение")
        print("2. Правильность токена в .env")
        print("3. Что все библиотеки установлены")
        print("4. Что файл .env в правильной папке")


if __name__ == '__main__':
    main()