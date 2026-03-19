import os
import sys
from datetime import datetime, timedelta
from flask import Flask, render_template, jsonify
from flask_sqlalchemy import SQLAlchemy
import logging

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)

# База данных PostgreSQL на Render
database_url = os.environ.get('DATABASE_URL', 'sqlite:///messages.db')
if database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

app.config['SQLALCHEMY_DATABASE_URI'] = database_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# Модели
class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    message_id = db.Column(db.Integer, unique=True)
    chat_id = db.Column(db.Integer)
    user_id = db.Column(db.Integer)
    username = db.Column(db.String(255))
    text = db.Column(db.Text)
    date = db.Column(db.DateTime, default=datetime.utcnow)

class Settings(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True)
    value = db.Column(db.Text)

# Создаем таблицы
with app.app_context():
    db.create_all()
    logger.info("База данных готова")

# Функция статистики
def get_stats(period='day'):
    now = datetime.utcnow()
    
    if period == 'day':
        start = now - timedelta(days=1)
    elif period == 'week':
        start = now - timedelta(days=7)
    elif period == 'month':
        start = now - timedelta(days=30)
    else:
        start = now - timedelta(days=365)
    
    messages = Message.query.filter(Message.date >= start).all()
    
    # Группировка по часам/дням
    stats = {}
    for msg in messages:
        if period == 'day':
            key = msg.date.strftime('%H:00')
        else:
            key = msg.date.strftime('%d.%m')
        stats[key] = stats.get(key, 0) + 1
    
    labels = sorted(stats.keys())
    values = [stats[k] for k in labels]
    
    return {
        'labels': labels,
        'values': values,
        'total': len(messages),
        'avg': round(len(messages) / max(len(labels), 1), 1),
        'peak': labels[values.index(max(values))] if values else '-',
        'unique_users': db.session.query(Message.user_id).distinct().count()
    }

# Маршруты
@app.route('/')
def index():
    settings = {
        'bg_color': '#1a1a2e',
        'button_color': '#0f3460',
        'border_color': '#e94560',
        'text_color': '#ffffff',
        'bg_image': ''
    }
    return render_template('index.html', settings=settings)

@app.route('/api/stats/<period>')
def api_stats(period):
    return jsonify(get_stats(period))

@app.route('/api/messages')
def api_messages():
    messages = Message.query.order_by(Message.date.desc()).limit(50).all()
    return jsonify([{
        'id': m.id,
        'username': m.username or 'Unknown',
        'text': m.text or '',
        'date': m.date.strftime('%Y-%m-%d %H:%M:%S')
    } for m in messages])

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)