import io
import matplotlib.pyplot as plt
import pandas as pd
import logging
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, ContextTypes
from database import Database

from config import TOKEN
from crypto_api import CryptoAPI

def get_main_keyboard():
    """Создание основной клавиатуры"""
    keyboard = [
        ['📊 Топ криптовалют', '💰 Цена криптовалюты'],
        ['📈 График цены', '❓ Помощь']
    ]
    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

# Настройка логирования
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(__name__)

# Инициализация API
api = CryptoAPI()
db = Database()


# Обработчики команд
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    user = update.effective_user
    logger.info(f"Пользователь {user.id} запустил бота")

    await update.message.reply_text(
        "🚀 Добро пожаловать в Crypto Analyst Bot!\n\n"
        "Я помогу вам отслеживать криптовалюты.\n\n"
        "Используйте команды или кнопки меню 👇",
        reply_markup=get_main_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    help_text = """
📋 Доступные команды:

/start - Начать работу
/help - Помощь
/price [название] - Цена криптовалюты

Примеры:
/price bitcoin
/price ethereum
"""
    await update.message.reply_text(help_text)


async def get_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение цены криптовалюты"""
    try:
        if not context.args:
            await update.message.reply_text("Укажите криптовалюту: /price bitcoin")
            return

        coin_id = context.args[0].lower()
        price_data = api.get_price(coin_id)

        if price_data:
            price = price_data['price']
            change = price_data['change']

            if change > 0:
                change_emoji = "📈"
                change_text = f"+{change:.2f}%"
            elif change < 0:
                change_emoji = "📉"
                change_text = f"{change:.2f}%"
            else:
                change_emoji = "➡️"
                change_text = "0.00%"

            message = (
                f"💰 {coin_id.upper()}\n"
                f"Цена: ${price:,.2f}\n"
                f"Изменение 24ч: {change_emoji} {change_text}"
            )

            await update.message.reply_text(message)
        else:
            await update.message.reply_text(f"Криптовалюта '{coin_id}' не найдена")

    except Exception as e:
        logger.error(f"Ошибка в get_price: {e}")
        await update.message.reply_text("Произошла ошибка")


async def get_top(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получение топ-N криптовалют"""
    try:
        limit = 10
        if context.args and context.args[0].isdigit():
            limit = min(int(context.args[0]), 20)

        top_data = api.get_top_cryptos(limit)

        if top_data:
            message = f"🏆 Топ-{limit} криптовалют:\n\n"

            for i, coin in enumerate(top_data, 1):
                change = coin['price_change_24h']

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
                    f"{i}. {coin['name']} ({coin['symbol']})\n"
                    f"   Цена: ${coin['current_price']:,.2f}\n"
                    f"   Изменение: {change_emoji} {change_text}\n\n"
                )

            await update.message.reply_text(message)
        else:
            await update.message.reply_text("Не удалось получить данные")

    except Exception as e:
        logger.error(f"Ошибка в get_top: {e}")
        await update.message.reply_text("Произошла ошибка")


async def show_trend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показать график изменения цены"""
    try:
        if not context.args:
            await update.message.reply_text("Укажите криптовалюту: /trend bitcoin")
            return

        coin_id = context.args[0].lower()
        days = 7

        if len(context.args) > 1 and context.args[1].isdigit():
            days = min(int(context.args[1]), 90)

        historical_data = api.get_historical_data(coin_id, days)

        if not historical_data:
            await update.message.reply_text(f"Не удалось получить данные для {coin_id}")
            return

        # Создаем график
        df = pd.DataFrame(historical_data)
        df['datetime'] = pd.to_datetime(df['datetime'])

        plt.figure(figsize=(10, 6))
        plt.plot(df['datetime'], df['price'], 'b-', linewidth=2)
        plt.title(f'{coin_id.upper()} - Цена за {days} дней')
        plt.xlabel('Дата')
        plt.ylabel('Цена (USD)')
        plt.grid(True, alpha=0.3)
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Сохраняем в буфер
        buf = io.BytesIO()
        plt.savefig(buf, format='png', dpi=100)
        buf.seek(0)
        plt.close()

        # Отправляем график
        await update.message.reply_photo(
            photo=buf,
            caption=f"График цены {coin_id.upper()} за {days} дней"
        )

    except Exception as e:
        logger.error(f"Ошибка в show_trend: {e}")
        await update.message.reply_text("Ошибка при построении графика")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик текстовых сообщений (кнопки)"""
    text = update.message.text

    if text == '📊 Топ криптовалют':
        await get_top(update, context)
    elif text == '💰 Цена криптовалюты':
        await update.message.reply_text("Введите: /price bitcoin")
    elif text == '📈 График цены':
        await update.message.reply_text("Введите: /trend bitcoin")
    elif text == '❓ Помощь':
        await help_command(update, context)
    else:
        await update.message.reply_text(
            "Используйте кнопки меню или команды из /help",
            reply_markup=get_main_keyboard()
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
            message = "⭐ Ваши избранные криптовалюты:\n\n"

            for i, fav in enumerate(favorites, 1):
                price_data = api.get_price(fav['coin_id'])

                if price_data:
                    change = price_data['change']
                    change_emoji = "📈" if change > 0 else "📉" if change < 0 else "➡️"
                    change_text = f"{change:+.2f}%" if change else "N/A"

                    message += (
                        f"{i}. {fav['coin_name']} ({fav['coin_id']})\n"
                        f"   Цена: ${price_data['price']:,.2f}\n"
                        f"   Изменение: {change_emoji} {change_text}\n\n"
                    )
                else:
                    message += f"{i}. {fav['coin_name']} ({fav['coin_id']}) - данные недоступны\n\n"

            await update.message.reply_text(message)
        else:
            await update.message.reply_text("У вас пока нет избранных криптовалют")

    except Exception as e:
        logger.error(f"Ошибка в show_favorites: {e}")
        await update.message.reply_text("Произошла ошибка")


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

def main():
    """Запуск бота"""
    if not TOKEN:
        print("Ошибка: Токен не найден в .env файле")
        return

    application = Application.builder().token(TOKEN).build()

    # Добавляем обработчики команд
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("price", get_price))
    application.add_handler(CommandHandler("top", get_top))
    application.add_handler(CommandHandler("trend", show_trend))
    application.add_handler(CommandHandler("add_favorite", add_favorite))
    application.add_handler(CommandHandler("favorites", show_favorites))
    application.add_error_handler(error_handler)

    # Обработчик текстовых сообщений
    from telegram.ext import filters
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("Бот запускается...")
    application.run_polling(allowed_updates=Update.ALL_TYPES, drop_pending_updates=True)


if __name__ == '__main__':
    main()