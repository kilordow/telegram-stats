import os
import sys
import asyncio
from telegram import Bot
from telegram.ext import Application, MessageHandler, filters
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Токен из переменных окружения
TOKEN = os.environ.get('BOT_TOKEN', '8653109070:AAEwWeUgTwz-v1tTd0wxBmht4pHUUGenMAI')
GROUP_ID = os.environ.get('GROUP_ID', '-5165554742')

# Импортируем базу данных
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app import app, db, Message

async def handle_message(update, context):
    """Сохраняем все сообщения"""
    try:
        if not update.message:
            return
        
        # Проверяем группу
        if str(update.message.chat_id) != GROUP_ID:
            return
        
        with app.app_context():
            # Проверяем дубликат
            existing = Message.query.filter_by(
                message_id=update.message.message_id
            ).first()
            
            if not existing:
                # Определяем текст
                text = update.message.text or "[Медиа]"
                
                # Сохраняем
                msg = Message(
                    message_id=update.message.message_id,
                    chat_id=update.message.chat_id,
                    user_id=update.message.from_user.id,
                    username=update.message.from_user.username or update.message.from_user.first_name,
                    text=text,
                    date=update.message.date
                )
                db.session.add(msg)
                db.session.commit()
                logger.info(f"✅ Сохранено: {msg.username}")
                
    except Exception as e:
        logger.error(f"❌ Ошибка: {e}")

async def main():
    """Запуск бота"""
    logger.info("🤖 Бот запускается...")
    
    app_bot = Application.builder().token(TOKEN).build()
    app_bot.add_handler(MessageHandler(filters.ALL, handle_message))
    
    await app_bot.initialize()
    await app_bot.start()
    await app_bot.updater.start_polling()
    
    logger.info("✅ Бот работает!")
    
    # Держим запущенным
    while True:
        await asyncio.sleep(60)

if __name__ == '__main__':
    asyncio.run(main())