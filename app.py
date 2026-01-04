from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
import os

# Инициализация Flask приложения
app = Flask(__name__)

# Конфигурация
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secret_key_12345'  # Для сессий

# Инициализация БД
db = SQLAlchemy(app)


# =================== МОДЕЛЬ ПОЛЬЗОВАТЕЛЯ ===================
class User(db.Model):
    """Таблица пользователей в БД"""
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    clicks = db.Column(db.Integer, default=0)  # Количество кликов
    balance = db.Column(db.Float, default=0.0)  # Баланс (валюта игры)

    def __repr__(self):
        return f'<User {self.username}>'


# Создаём таблицы при первом запуске
with app.app_context():
    db.create_all()


# =================== МАРШРУТЫ (ROUTES) ===================

# 1. ГЛАВНАЯ СТРАНИЦА (до входа)
@app.route('/')
def index():
    """Главная страница для незаходивших пользователей"""
    if 'user_id' in session:
        return redirect(url_for('game'))  # Если уже вошли, идём в игру
    return render_template('index.html')


# 2. РЕГИСТРАЦИЯ
@app.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация нового пользователя"""
    if request.method == 'POST':
        # Получаем данные из формы
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()

        # Проверяем, нет ли уже такого пользователя
        if User.query.filter_by(username=username).first():
            return render_template('register.html', error='Пользователь с таким именем уже существует!')

        # Проверяем длину пароля
        if len(password) < 4:
            return render_template('register.html', error='Пароль должен быть минимум 4 символа!')

        # Хешируем пароль (не сохраняем в открытом виде!)
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        # Создаём нового пользователя
        new_user = User(username=username, password=hashed_password, clicks=0, balance=0.0)

        # Добавляем в БД
        db.session.add(new_user)
        db.session.commit()

        # Перенаправляем на страницу входа
        return redirect(url_for('login'))

    return render_template('register.html')


# 3. ВХОД
@app.route('/login', methods=['GET', 'POST'])
def login():
    """Вход пользователя"""
    if request.method == 'POST':
        # Получаем данные из формы
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()

        # Ищем пользователя в БД
        user = User.query.filter_by(username=username).first()

        # Проверяем пароль
        if user and check_password_hash(user.password, password):
            # Всё правильно! Сохраняем в сессию
            session['user_id'] = user.id
            session['username'] = user.username
            return redirect(url_for('game'))
        else:
            # Неверные данные
            return render_template('login.html', error='Неверное имя пользователя или пароль!')

    return render_template('login.html')


# 4. ИГРА (защищённая, нужна авторизация)
@app.route('/game')
def game():
    """Страница игры (только для авторизованных)"""
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Получаем пользователя из БД
    user = User.query.get(session['user_id'])
    return render_template('game.html', username=user.username, clicks=user.clicks, balance=user.balance)


# 5. API ENDPOINT: КЛИК (AJAX запрос)
@app.route('/api/click', methods=['POST'])
def api_click():
    """Обработка клика в игре"""
    if 'user_id' not in session:
        return jsonify({'error': 'Not authorized'}), 401

    # Получаем пользователя
    user = User.query.get(session['user_id'])

    # Увеличиваем клики и баланс (+1 за клик)
    user.clicks += 1
    user.balance += 1.0

    # Сохраняем в БД
    db.session.commit()

    # Возвращаем новые значения в формате JSON
    return jsonify({
        'clicks': user.clicks,
        'balance': round(user.balance, 2)
    })


# 6. ВЫХОД (LOGOUT)
@app.route('/logout')
def logout():
    """Выход из приложения"""
    session.clear()  # Удаляем сессию
    return redirect(url_for('index'))


# =================== ОБРАБОТКА ОШИБОК ===================
@app.errorhandler(404)
def not_found(error):
    """Страница 404"""
    return render_template('404.html'), 404


# =================== ЗАПУСК ПРИЛОЖЕНИЯ ===================
if __name__ == '__main__':
    app.run(debug=True)  # debug=True для разработки (перезагружает при изменениях)
