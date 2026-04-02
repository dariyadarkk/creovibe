from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'craftmarket_handmade_secret_key_2024_xK9pL2mN'
DATABASE = os.path.join(os.path.dirname(__file__), 'marketplace.db')


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.executescript('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'user',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            image_url TEXT DEFAULT '',
            seller_id INTEGER NOT NULL,
            category TEXT DEFAULT 'Общее',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (seller_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS cart (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS wishlist (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            UNIQUE(user_id, product_id),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS reviews (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            rating INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            buyer_id INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            delivery_address TEXT DEFAULT '',
            comment TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            seller_id INTEGER NOT NULL,
            product_name TEXT NOT NULL,
            product_image TEXT DEFAULT '',
            price REAL NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 1,
            item_status TEXT NOT NULL DEFAULT 'pending',
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (seller_id) REFERENCES users(id)
        );

        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            recipient_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            type TEXT NOT NULL DEFAULT 'info',
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (recipient_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'open',
            response TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS return_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER NOT NULL,
            buyer_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            response TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
            FOREIGN KEY (buyer_id) REFERENCES users(id) ON DELETE CASCADE
        );
    ''')

    # Seed default users
    default_users = [
        ('user',          'user@craftmarket.ru',     '123', 'user'),
        ('salesman',      'salesman@craftmarket.ru', '123', 'salesman'),
        ('admin',         'admin@craftmarket.ru',    '123', 'admin'),
        ('КрафтМастер',   'kraft@craftmarket.ru',    '123', 'salesman'),
        ('ВязальщицаМаша','masha@craftmarket.ru',    '123', 'salesman'),
    ]
    for username, email, pwd, role in default_users:
        existing = c.execute('SELECT id FROM users WHERE username=?', (username,)).fetchone()
        if not existing:
            c.execute(
                'INSERT INTO users (username, email, password, role) VALUES (?,?,?,?)',
                (username, email, generate_password_hash(pwd), role)
            )
    conn.commit()

    # Seed products
    count = c.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    if count == 0:
        salesman_id = c.execute("SELECT id FROM users WHERE username='salesman'").fetchone()[0]
        kraft_id    = c.execute("SELECT id FROM users WHERE username='КрафтМастер'").fetchone()[0]
        masha_id    = c.execute("SELECT id FROM users WHERE username='ВязальщицаМаша'").fetchone()[0]

        seed_products = [
            ('Вязаный свитер ручной работы',
             'Тёплый свитер ручной вязки из 100% мериносовой шерсти. Классический скандинавский орнамент. Размеры: S, M, L. Цвета: молочный, серый, бордо. Вяжется на заказ в течение 7–10 дней.',
             3200, 'https://picsum.photos/seed/hm1/600/400', salesman_id, 'Вязание'),

            ('Керамическая кружка с рисунком',
             'Авторская кружка из белой глины, расписанная вручную акриловыми красками с покрытием лаком. Объём 350 мл. Рисунок по желанию клиента. Можно мыть в посудомоечной машине.',
             950, 'https://picsum.photos/seed/hm2/600/400', salesman_id, 'Керамика'),

            ('Кожаный кошелёк ручной работы',
             'Кошелёк из натуральной итальянской кожи ручной выделки. 6 отделений для карт, 2 купюрных кармана. Цвета: коньяк, чёрный, тёмно-коричневый. Гравировка инициалов в подарок.',
             2800, 'https://picsum.photos/seed/hm3/600/400', salesman_id, 'Кожаные изделия'),

            ('Набор ароматических свечей',
             'Набор из 3 соевых свечей ручной отливки с деревянными фитилями. Ароматы: ваниль-корица, лаванда, цитрус-имбирь. Время горения каждой свечи — 40 часов. Красивая подарочная упаковка.',
             1500, 'https://picsum.photos/seed/hm4/600/400', kraft_id, 'Свечи и мыло'),

            ('Серьги из бисера «Лесная фея»',
             'Изящные серьги ручной работы из чешского бисера и натуральных камней. Длина 6 см. Гипоаллергенная фурнитура, серебро 925. Лёгкие, не тянут уши. Каждое изделие уникально.',
             890, 'https://picsum.photos/seed/hm5/600/400', kraft_id, 'Украшения'),

            ('Мягкая игрушка «Мишка Тедди»',
             'Авторская мягкая игрушка ручной работы из плюша. Высота 25 см. Набивка — гипоаллергенный холлофайбер. Подходит детям от 3 лет. Возможен заказ с именной вышивкой.',
             1200, 'https://picsum.photos/seed/hm6/600/400', kraft_id, 'Игрушки'),

            ('Деревянная шкатулка с резьбой',
             'Шкатулка из массива липы с ручной резьбой растительного орнамента. Покрытие: льняное масло + воск. Размер 20×12×8 см. Бархатная подкладка внутри. Идеальный подарок.',
             2400, 'https://picsum.photos/seed/hm7/600/400', masha_id, 'Декор и интерьер'),

            ('Мыло ручной работы «Розовый сад»',
             'Натуральное мыло холодного варения с розовой водой, маслом ши и лепестками розы. Вес 100 г. Без SLS, парабенов и синтетических красителей. Подходит для чувствительной кожи.',
             380, 'https://picsum.photos/seed/hm8/600/400', masha_id, 'Свечи и мыло'),

            ('Вязаная шапка-бини',
             'Стильная шапка вязки резинкой 2×2 из мягкой пряжи акрил+шерсть. Размер универсальный. Доступна в 12 цветах. Можно заказать с помпоном или без. Быстрая доставка — 3 дня.',
             700, 'https://picsum.photos/seed/hm9/600/400', masha_id, 'Вязание'),

            ('Браслет из натуральных камней',
             'Браслет ручной работы из натуральных полудрагоценных камней: аметист, розовый кварц, лазурит. Размер регулируется. Каждый камень несёт особую энергетику. Упаковка-мешочек в подарок.',
             1100, 'https://picsum.photos/seed/hm10/600/400', salesman_id, 'Украшения'),

            ('Панно из макраме «Солнечный лес»',
             'Настенное панно в технике макраме из натурального хлопкового шнура. Размер 60×80 см. Украсит гостиную, спальню или детскую. Крепление в комплекте. Изготавливается 5–7 дней.',
             3500, 'https://picsum.photos/seed/hm11/600/400', kraft_id, 'Декор и интерьер'),

            ('Льняной фартук с вышивкой',
             'Фартук из 100% льна с ручной вышивкой в скандинавском стиле. Регулируемые лямки, 2 кармана. Размер универсальный. Стирка при 40°C. Идеален для кухни или мастерской.',
             1800, 'https://picsum.photos/seed/hm12/600/400', masha_id, 'Одежда'),
        ]
        for p in seed_products:
            c.execute(
                'INSERT INTO products (name, description, price, image_url, seller_id, category) VALUES (?,?,?,?,?,?)',
                p
            )
        conn.commit()
    conn.close()


# ── Decorators ────────────────────────────────────────────────────────────────

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Необходимо войти в систему', 'warning')
            return redirect(url_for('login', next=request.path))
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if 'user_id' not in session:
                flash('Необходимо войти в систему', 'warning')
                return redirect(url_for('login'))
            if session.get('role') not in roles:
                flash('Доступ запрещён', 'danger')
                return redirect(url_for('index'))
            return f(*args, **kwargs)
        return decorated
    return decorator


# ── Helpers ───────────────────────────────────────────────────────────────────

def get_cart_count():
    if 'user_id' not in session:
        return 0
    conn = get_db()
    result = conn.execute(
        'SELECT COALESCE(SUM(quantity), 0) FROM cart WHERE user_id=?',
        (session['user_id'],)
    ).fetchone()[0]
    conn.close()
    return result


def get_unread_notifications_count():
    if 'user_id' not in session:
        return 0
    conn = get_db()
    count = conn.execute(
        'SELECT COUNT(*) FROM notifications WHERE recipient_id=? AND is_read=0',
        (session['user_id'],)
    ).fetchone()[0]
    conn.close()
    return count


def send_notification(recipient_id, title, message, notif_type='info'):
    """Send a notification to a user from the current admin session."""
    conn = get_db()
    conn.execute(
        'INSERT INTO notifications (recipient_id, sender_id, type, title, message) VALUES (?,?,?,?,?)',
        (recipient_id, session.get('user_id', 0), notif_type, title, message)
    )
    conn.commit()
    conn.close()


def get_favorites_ids():
    if 'user_id' not in session:
        return []
    conn = get_db()
    rows = conn.execute('SELECT product_id FROM favorites WHERE user_id=?', (session['user_id'],)).fetchall()
    conn.close()
    return [r[0] for r in rows]


def get_wishlist_ids():
    if 'user_id' not in session:
        return []
    conn = get_db()
    rows = conn.execute('SELECT product_id FROM wishlist WHERE user_id=?', (session['user_id'],)).fetchall()
    conn.close()
    return [r[0] for r in rows]


@app.context_processor
def inject_notifications():
    return {'unread_notifications': get_unread_notifications_count()}


# ── Main catalog ──────────────────────────────────────────────────────────────

@app.route('/')
def index():
    conn = get_db()
    search    = request.args.get('search', '').strip()
    category  = request.args.get('category', '')
    min_price = request.args.get('min_price', '')
    max_price = request.args.get('max_price', '')
    sort      = request.args.get('sort', 'newest')

    query = '''
        SELECT p.*, u.username AS seller_name,
               COALESCE(AVG(r.rating), 0) AS avg_rating,
               COUNT(DISTINCT r.id) AS review_count
        FROM products p
        JOIN users u ON p.seller_id = u.id
        LEFT JOIN reviews r ON p.id = r.product_id
        WHERE 1=1
    '''
    params = []

    if search:
        query += ' AND (p.name LIKE ? OR p.description LIKE ?)'
        params.extend([f'%{search}%', f'%{search}%'])
    if category:
        query += ' AND p.category = ?'
        params.append(category)
    if min_price:
        try:
            query += ' AND p.price >= ?'
            params.append(float(min_price))
        except ValueError:
            pass
    if max_price:
        try:
            query += ' AND p.price <= ?'
            params.append(float(max_price))
        except ValueError:
            pass

    query += ' GROUP BY p.id'
    order_map = {
        'price_asc':  ' ORDER BY p.price ASC',
        'price_desc': ' ORDER BY p.price DESC',
        'rating':     ' ORDER BY avg_rating DESC',
        'newest':     ' ORDER BY p.created_at DESC',
    }
    query += order_map.get(sort, ' ORDER BY p.created_at DESC')

    products   = conn.execute(query, params).fetchall()
    categories = conn.execute('SELECT DISTINCT category FROM products ORDER BY category').fetchall()
    conn.close()

    return render_template(
        'index.html',
        products=products, categories=categories,
        cart_count=get_cart_count(), fav_ids=get_favorites_ids(), wish_ids=get_wishlist_ids(),
        search=search, category=category, min_price=min_price, max_price=max_price, sort=sort,
    )


@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db()
    product = conn.execute(
        'SELECT p.*, u.username AS seller_name FROM products p JOIN users u ON p.seller_id=u.id WHERE p.id=?',
        (product_id,)
    ).fetchone()
    if not product:
        flash('Товар не найден', 'danger')
        conn.close()
        return redirect(url_for('index'))

    reviews = conn.execute(
        'SELECT r.*, u.username FROM reviews r JOIN users u ON r.user_id=u.id WHERE r.product_id=? ORDER BY r.created_at DESC',
        (product_id,)
    ).fetchall()
    comments = conn.execute(
        'SELECT c.*, u.username FROM comments c JOIN users u ON c.user_id=u.id WHERE c.product_id=? ORDER BY c.created_at DESC',
        (product_id,)
    ).fetchall()
    avg_rating = conn.execute('SELECT COALESCE(AVG(rating),0) FROM reviews WHERE product_id=?', (product_id,)).fetchone()[0]
    user_review = None
    if 'user_id' in session:
        user_review = conn.execute(
            'SELECT id FROM reviews WHERE user_id=? AND product_id=?', (session['user_id'], product_id)
        ).fetchone()
    related = conn.execute(
        'SELECT p.*, u.username AS seller_name FROM products p JOIN users u ON p.seller_id=u.id WHERE p.category=? AND p.id!=? LIMIT 4',
        (product['category'], product_id)
    ).fetchall()
    conn.close()

    return render_template(
        'product_detail.html',
        product=product, reviews=reviews, comments=comments,
        avg_rating=round(avg_rating, 1), user_review=user_review, related=related,
        cart_count=get_cart_count(), fav_ids=get_favorites_ids(), wish_ids=get_wishlist_ids(),
    )


# ── Cart ──────────────────────────────────────────────────────────────────────

@app.route('/cart')
@login_required
def cart():
    conn = get_db()
    items = conn.execute(
        '''SELECT c.id, c.quantity, p.id AS product_id, p.name, p.price, p.image_url, u.username AS seller_name
           FROM cart c
           JOIN products p ON c.product_id=p.id
           JOIN users u ON p.seller_id=u.id
           WHERE c.user_id=?''',
        (session['user_id'],)
    ).fetchall()
    total = sum(i['price'] * i['quantity'] for i in items)
    conn.close()
    return render_template('cart.html', items=items, total=total, cart_count=get_cart_count())


@app.route('/cart/add/<int:product_id>', methods=['POST'])
@login_required
def cart_add(product_id):
    if session.get('role') == 'salesman':
        flash('Продавцы не могут добавлять товары в корзину', 'warning')
        return redirect(request.referrer or url_for('index'))
    conn = get_db()
    product = conn.execute('SELECT id FROM products WHERE id=?', (product_id,)).fetchone()
    if not product:
        flash('Товар не найден', 'danger')
        conn.close()
        return redirect(url_for('index'))
    existing = conn.execute('SELECT id FROM cart WHERE user_id=? AND product_id=?', (session['user_id'], product_id)).fetchone()
    if existing:
        conn.execute('UPDATE cart SET quantity=quantity+1 WHERE id=?', (existing['id'],))
    else:
        conn.execute('INSERT INTO cart (user_id, product_id, quantity) VALUES (?,?,1)', (session['user_id'], product_id))
    conn.commit()
    conn.close()
    flash('Товар добавлен в корзину', 'success')
    return redirect(request.referrer or url_for('index'))


@app.route('/cart/remove/<int:item_id>', methods=['POST'])
@login_required
def cart_remove(item_id):
    conn = get_db()
    conn.execute('DELETE FROM cart WHERE id=? AND user_id=?', (item_id, session['user_id']))
    conn.commit()
    conn.close()
    flash('Товар удалён из корзины', 'info')
    return redirect(url_for('cart'))


@app.route('/cart/update/<int:item_id>', methods=['POST'])
@login_required
def cart_update(item_id):
    try:
        qty = max(1, int(request.form.get('quantity', 1)))
    except ValueError:
        qty = 1
    conn = get_db()
    conn.execute('UPDATE cart SET quantity=? WHERE id=? AND user_id=?', (qty, item_id, session['user_id']))
    conn.commit()
    conn.close()
    return redirect(url_for('cart'))


# ── Favorites ─────────────────────────────────────────────────────────────────

@app.route('/favorites')
@login_required
def favorites():
    conn = get_db()
    items = conn.execute(
        '''SELECT p.*, u.username AS seller_name, COALESCE(AVG(r.rating),0) AS avg_rating
           FROM favorites f
           JOIN products p ON f.product_id=p.id
           JOIN users u ON p.seller_id=u.id
           LEFT JOIN reviews r ON p.id=r.product_id
           WHERE f.user_id=?
           GROUP BY p.id''',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('favorites.html', items=items, cart_count=get_cart_count(), fav_ids=get_favorites_ids())


@app.route('/favorites/toggle/<int:product_id>', methods=['POST'])
@login_required
def favorites_toggle(product_id):
    conn = get_db()
    existing = conn.execute('SELECT id FROM favorites WHERE user_id=? AND product_id=?', (session['user_id'], product_id)).fetchone()
    if existing:
        conn.execute('DELETE FROM favorites WHERE id=?', (existing['id'],))
        msg = 'Удалено из избранного'
        in_fav = False
    else:
        conn.execute('INSERT INTO favorites (user_id, product_id) VALUES (?,?)', (session['user_id'], product_id))
        msg = 'Добавлено в избранное'
        in_fav = True
    conn.commit()
    conn.close()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'message': msg, 'in_favorites': in_fav})
    flash(msg, 'info')
    return redirect(request.referrer or url_for('index'))


# ── Wishlist ──────────────────────────────────────────────────────────────────

@app.route('/wishlist')
@login_required
def wishlist():
    conn = get_db()
    items = conn.execute(
        '''SELECT p.*, u.username AS seller_name, COALESCE(AVG(r.rating),0) AS avg_rating
           FROM wishlist w
           JOIN products p ON w.product_id=p.id
           JOIN users u ON p.seller_id=u.id
           LEFT JOIN reviews r ON p.id=r.product_id
           WHERE w.user_id=?
           GROUP BY p.id''',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('wishlist.html', items=items, cart_count=get_cart_count(), wish_ids=get_wishlist_ids())


@app.route('/wishlist/toggle/<int:product_id>', methods=['POST'])
@login_required
def wishlist_toggle(product_id):
    conn = get_db()
    existing = conn.execute('SELECT id FROM wishlist WHERE user_id=? AND product_id=?', (session['user_id'], product_id)).fetchone()
    if existing:
        conn.execute('DELETE FROM wishlist WHERE id=?', (existing['id'],))
        msg = 'Удалено из списка желаний'
        in_wish = False
    else:
        conn.execute('INSERT INTO wishlist (user_id, product_id) VALUES (?,?)', (session['user_id'], product_id))
        msg = 'Добавлено в список желаний'
        in_wish = True
    conn.commit()
    conn.close()
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'message': msg, 'in_wishlist': in_wish})
    flash(msg, 'info')
    return redirect(request.referrer or url_for('index'))


# ── Reviews & Comments ────────────────────────────────────────────────────────

@app.route('/product/<int:product_id>/review', methods=['POST'])
@login_required
def add_review(product_id):
    if session.get('role') == 'salesman':
        flash('Продавцы не могут оставлять отзывы', 'warning')
        return redirect(url_for('product_detail', product_id=product_id))
    rating = request.form.get('rating', '').strip()
    text   = request.form.get('text', '').strip()
    if not rating or not text:
        flash('Заполните все поля отзыва', 'danger')
        return redirect(url_for('product_detail', product_id=product_id))
    try:
        rating = int(rating)
        if not 1 <= rating <= 5:
            raise ValueError
    except ValueError:
        flash('Некорректный рейтинг (1–5)', 'danger')
        return redirect(url_for('product_detail', product_id=product_id))
    conn = get_db()
    existing = conn.execute('SELECT id FROM reviews WHERE user_id=? AND product_id=?', (session['user_id'], product_id)).fetchone()
    if existing:
        flash('Вы уже оставили отзыв на этот товар', 'warning')
    else:
        conn.execute(
            'INSERT INTO reviews (user_id, product_id, rating, text) VALUES (?,?,?,?)',
            (session['user_id'], product_id, rating, text)
        )
        conn.commit()
        flash('Отзыв успешно добавлен!', 'success')
    conn.close()
    return redirect(url_for('product_detail', product_id=product_id))


@app.route('/product/<int:product_id>/comment', methods=['POST'])
@login_required
def add_comment(product_id):
    text = request.form.get('text', '').strip()
    if not text:
        flash('Комментарий не может быть пустым', 'danger')
        return redirect(url_for('product_detail', product_id=product_id))
    if len(text) > 1000:
        flash('Комментарий слишком длинный (максимум 1000 символов)', 'danger')
        return redirect(url_for('product_detail', product_id=product_id))
    conn = get_db()
    conn.execute('INSERT INTO comments (user_id, product_id, text) VALUES (?,?,?)', (session['user_id'], product_id, text))
    conn.commit()
    conn.close()
    flash('Комментарий добавлен', 'success')
    return redirect(url_for('product_detail', product_id=product_id))


# ── Auth ──────────────────────────────────────────────────────────────────────

@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        if not username or not password:
            flash('Введите логин и пароль', 'danger')
            return render_template('login.html')
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id']  = user['id']
            session['username'] = user['username']
            session['role']     = user['role']
            flash(f'Добро пожаловать, {user["username"]}!', 'success')
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('index'))
        flash('Неверный логин или пароль', 'danger')
    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_id' in session:
        return redirect(url_for('index'))
    form_data = {}
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email    = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        confirm  = request.form.get('confirm_password', '')
        role     = request.form.get('role', 'user')
        agree    = request.form.get('agree')
        form_data = {'username': username, 'email': email, 'role': role}

        errors = []
        if not username or len(username) < 3:
            errors.append('Имя пользователя должно содержать минимум 3 символа')
        if not email or '@' not in email:
            errors.append('Введите корректный email')
        if not password or len(password) < 3:
            errors.append('Пароль должен содержать минимум 3 символа')
        if password != confirm:
            errors.append('Пароли не совпадают')
        if role not in ('user', 'salesman'):
            role = 'user'
        if not agree:
            errors.append('Необходимо принять пользовательское соглашение')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('register.html', form_data=form_data)

        conn = get_db()
        existing = conn.execute('SELECT id FROM users WHERE username=? OR email=?', (username, email)).fetchone()
        if existing:
            flash('Пользователь с таким именем или email уже существует', 'danger')
            conn.close()
            return render_template('register.html', form_data=form_data)

        conn.execute(
            'INSERT INTO users (username, email, password, role) VALUES (?,?,?,?)',
            (username, email, generate_password_hash(password), role)
        )
        conn.commit()
        user = conn.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
        conn.close()

        session['user_id']  = user['id']
        session['username'] = user['username']
        session['role']     = user['role']
        flash('Регистрация успешна! Добро пожаловать!', 'success')
        return redirect(url_for('index'))
    return render_template('register.html', form_data=form_data)


# ── Salesman ──────────────────────────────────────────────────────────────────

@app.route('/salesman/dashboard')
@role_required('salesman', 'admin')
def salesman_dashboard():
    conn = get_db()
    if session['role'] == 'admin':
        products = conn.execute(
            '''SELECT p.*, u.username AS seller_name, COUNT(DISTINCT r.id) AS review_count
               FROM products p JOIN users u ON p.seller_id=u.id
               LEFT JOIN reviews r ON p.id=r.product_id
               GROUP BY p.id ORDER BY p.created_at DESC'''
        ).fetchall()
    else:
        products = conn.execute(
            '''SELECT p.*, u.username AS seller_name, COUNT(DISTINCT r.id) AS review_count
               FROM products p JOIN users u ON p.seller_id=u.id
               LEFT JOIN reviews r ON p.id=r.product_id
               WHERE p.seller_id=?
               GROUP BY p.id ORDER BY p.created_at DESC''',
            (session['user_id'],)
        ).fetchall()
    conn.close()
    return render_template('salesman_dashboard.html', products=products, cart_count=get_cart_count())


@app.route('/salesman/sales')
@role_required('salesman', 'admin')
def salesman_sales():
    status_filter = request.args.get('status', 'all')
    conn = get_db()

    if status_filter != 'all' and status_filter in STATUS_LABELS:
        items = conn.execute(
            '''SELECT oi.*, o.delivery_address, o.created_at AS order_date,
                      o.status AS order_status, o.buyer_id,
                      u.username AS buyer_name, u.email AS buyer_email
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN users u ON o.buyer_id = u.id
               WHERE oi.seller_id=? AND oi.item_status=?
               ORDER BY o.created_at DESC''',
            (session['user_id'], status_filter)
        ).fetchall()
    else:
        items = conn.execute(
            '''SELECT oi.*, o.delivery_address, o.created_at AS order_date,
                      o.status AS order_status, o.buyer_id,
                      u.username AS buyer_name, u.email AS buyer_email
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN users u ON o.buyer_id = u.id
               WHERE oi.seller_id=?
               ORDER BY o.created_at DESC''',
            (session['user_id'],)
        ).fetchall()

    # Overall stats (ignoring filter)
    all_items = conn.execute(
        '''SELECT oi.*, o.status AS order_status
           FROM order_items oi
           JOIN orders o ON oi.order_id = o.id
           WHERE oi.seller_id=?''',
        (session['user_id'],)
    ).fetchall()

    total_revenue = sum(i['price'] * i['quantity'] for i in all_items
                        if i['item_status'] == 'delivered')
    total_sold    = sum(i['quantity'] for i in all_items if i['item_status'] == 'delivered')
    total_orders  = len(set(i['order_id'] for i in all_items))

    status_counts = {}
    for s in STATUS_LABELS:
        status_counts[s] = sum(1 for i in all_items if i['item_status'] == s)

    # Top products by revenue
    product_stats = {}
    for i in all_items:
        pid = i['product_id']
        if pid not in product_stats:
            product_stats[pid] = {'name': i['product_name'], 'image': i['product_image'],
                                   'qty': 0, 'revenue': 0.0}
        if i['item_status'] == 'delivered':
            product_stats[pid]['qty'] += i['quantity']
            product_stats[pid]['revenue'] += i['price'] * i['quantity']
    top_products = sorted(product_stats.values(), key=lambda x: x['revenue'], reverse=True)[:5]

    conn.close()
    filtered_revenue = sum(i['price'] * i['quantity'] for i in items)
    return render_template('salesman_sales.html',
                           items=items,
                           total_revenue=total_revenue,
                           total_sold=total_sold,
                           total_orders=total_orders,
                           top_products=top_products,
                           status_counts=status_counts,
                           status_labels=STATUS_LABELS,
                           current_status=status_filter,
                           filtered_revenue=filtered_revenue,
                           cart_count=get_cart_count())


@app.route('/salesman/add', methods=['GET', 'POST'])
@role_required('salesman', 'admin')
def salesman_add():
    categories = ['Украшения', 'Вязание', 'Керамика', 'Кожаные изделия', 'Свечи и мыло', 'Игрушки', 'Декор и интерьер', 'Одежда']
    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price_raw   = request.form.get('price', '').strip()
        image_url   = request.form.get('image_url', '').strip()
        category    = request.form.get('category', '').strip()

        errors = []
        if not name:
            errors.append('Название товара обязательно')
        if not description:
            errors.append('Описание товара обязательно')
        price = None
        if not price_raw:
            errors.append('Цена обязательна')
        else:
            try:
                price = float(price_raw)
                if price <= 0:
                    errors.append('Цена должна быть больше 0')
            except ValueError:
                errors.append('Цена должна быть числом')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('add_product.html', form_data=request.form, categories=categories, cart_count=get_cart_count())

        conn = get_db()
        conn.execute(
            'INSERT INTO products (name, description, price, image_url, seller_id, category) VALUES (?,?,?,?,?,?)',
            (name, description, price, image_url or 'https://via.placeholder.com/600x400', session['user_id'], category or 'Общее')
        )
        conn.commit()
        conn.close()
        flash('Товар успешно добавлен!', 'success')
        return redirect(url_for('salesman_dashboard'))
    return render_template('add_product.html', form_data={}, categories=categories, cart_count=get_cart_count())


@app.route('/salesman/edit/<int:product_id>', methods=['GET', 'POST'])
@role_required('salesman', 'admin')
def salesman_edit(product_id):
    categories = ['Украшения', 'Вязание', 'Керамика', 'Кожаные изделия', 'Свечи и мыло', 'Игрушки', 'Декор и интерьер', 'Одежда']
    conn = get_db()
    product = conn.execute('SELECT * FROM products WHERE id=?', (product_id,)).fetchone()
    if not product:
        flash('Товар не найден', 'danger')
        conn.close()
        return redirect(url_for('salesman_dashboard'))
    if session['role'] != 'admin' and product['seller_id'] != session['user_id']:
        flash('Вы можете редактировать только свои товары', 'danger')
        conn.close()
        return redirect(url_for('salesman_dashboard'))

    if request.method == 'POST':
        name        = request.form.get('name', '').strip()
        description = request.form.get('description', '').strip()
        price_raw   = request.form.get('price', '').strip()
        image_url   = request.form.get('image_url', '').strip()
        category    = request.form.get('category', '').strip()

        errors = []
        if not name:
            errors.append('Название обязательно')
        if not description:
            errors.append('Описание обязательно')
        price = None
        try:
            price = float(price_raw)
            if price <= 0:
                errors.append('Цена должна быть больше 0')
        except (ValueError, TypeError):
            errors.append('Укажите корректную цену')

        if errors:
            for e in errors:
                flash(e, 'danger')
            conn.close()
            return render_template('edit_product.html', product=product, categories=categories, cart_count=get_cart_count())

        conn.execute(
            'UPDATE products SET name=?, description=?, price=?, image_url=?, category=? WHERE id=?',
            (name, description, price, image_url, category, product_id)
        )
        conn.commit()

        # If admin edited someone else's product — send notification to seller
        if session['role'] == 'admin' and product['seller_id'] != session['user_id']:
            reason = request.form.get('admin_reason', '').strip()
            old_price = product['price']
            changes = []
            if product['name'] != name:
                changes.append(f'Название: «{product["name"]}» → «{name}»')
            if abs(old_price - price) > 0.01:
                changes.append(f'Цена: {old_price:,.0f}  → {price:,.0f} ')
            if product['category'] != category:
                changes.append(f'Категория: {product["category"]} → {category}')
            if product['description'] != description:
                changes.append('Описание изменено')
            if product['image_url'] != image_url:
                changes.append('Изображение изменено')
            change_text = '; '.join(changes) if changes else 'Изменений не обнаружено'
            msg = f'Администратор отредактировал ваш товар «{name}».\n\nИзменения: {change_text}.'
            if reason:
                msg += f'\n\nПричина: {reason}'
            send_notification(
                recipient_id=product['seller_id'],
                title=f'Товар «{name}» был изменён администратором',
                message=msg,
                notif_type='warning'
            )

        conn.close()
        flash('Товар обновлён!', 'success')
        return redirect(url_for('salesman_dashboard'))

    conn.close()
    return render_template('edit_product.html', product=product, categories=categories, cart_count=get_cart_count())


@app.route('/salesman/delete/<int:product_id>', methods=['POST'])
@role_required('salesman', 'admin')
def salesman_delete(product_id):
    conn = get_db()
    product = conn.execute('SELECT * FROM products WHERE id=?', (product_id,)).fetchone()
    if not product:
        flash('Товар не найден', 'danger')
    elif session['role'] != 'admin' and product['seller_id'] != session['user_id']:
        flash('Вы можете удалять только свои товары', 'danger')
    else:
        conn.execute('DELETE FROM products WHERE id=?', (product_id,))
        conn.commit()
        flash('Товар удалён', 'success')
    conn.close()
    return redirect(url_for('salesman_dashboard'))


# ── Admin ─────────────────────────────────────────────────────────────────────

@app.route('/admin/dashboard')
@role_required('admin')
def admin_dashboard():
    conn = get_db()
    stats = {
        'users':    conn.execute('SELECT COUNT(*) FROM users').fetchone()[0],
        'products': conn.execute('SELECT COUNT(*) FROM products').fetchone()[0],
        'reviews':  conn.execute('SELECT COUNT(*) FROM reviews').fetchone()[0],
        'comments': conn.execute('SELECT COUNT(*) FROM comments').fetchone()[0],
    }
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    products = conn.execute(
        '''SELECT p.*, u.username AS seller_name,
                  ROUND(COALESCE(AVG(r.rating), 0), 1) AS avg_rating,
                  COUNT(r.id) AS review_count
           FROM products p
           JOIN users u ON p.seller_id = u.id
           LEFT JOIN reviews r ON r.product_id = p.id
           GROUP BY p.id
           ORDER BY p.created_at DESC'''
    ).fetchall()
    reviews = conn.execute(
        '''SELECT r.*, u.username, p.name AS product_name FROM reviews r
           JOIN users u ON r.user_id=u.id JOIN products p ON r.product_id=p.id
           ORDER BY r.created_at DESC LIMIT 50'''
    ).fetchall()
    comments = conn.execute(
        '''SELECT c.*, u.username, p.name AS product_name FROM comments c
           JOIN users u ON c.user_id=u.id JOIN products p ON c.product_id=p.id
           ORDER BY c.created_at DESC LIMIT 50'''
    ).fetchall()
    complaints = conn.execute(
        '''SELECT cp.*, u.username AS buyer_name, o.total_price
           FROM complaints cp
           JOIN users u ON cp.buyer_id=u.id
           JOIN orders o ON cp.order_id=o.id
           ORDER BY cp.created_at DESC'''
    ).fetchall()
    returns = conn.execute(
        '''SELECT rr.*, u.username AS buyer_name, o.total_price
           FROM return_requests rr
           JOIN users u ON rr.buyer_id=u.id
           JOIN orders o ON rr.order_id=o.id
           ORDER BY rr.created_at DESC'''
    ).fetchall()
    conn.close()
    return render_template(
        'admin_dashboard.html',
        stats=stats, users=users, products=products,
        reviews=reviews, comments=comments,
        complaints=complaints, returns=returns,
        complaint_status_labels=COMPLAINT_STATUS_LABELS,
        return_status_labels=RETURN_STATUS_LABELS,
        complaint_reasons=COMPLAINT_REASONS,
        cart_count=get_cart_count()
    )


@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@role_required('admin')
def admin_delete_user(user_id):
    if user_id == session['user_id']:
        flash('Нельзя удалить собственный аккаунт', 'danger')
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    conn.execute('DELETE FROM users WHERE id=?', (user_id,))
    conn.commit()
    conn.close()
    flash('Пользователь удалён', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete_product/<int:product_id>', methods=['POST'])
@role_required('admin')
def admin_delete_product(product_id):
    reason = request.form.get('reason', '').strip()
    if not reason:
        flash('Укажите причину удаления товара', 'danger')
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    product = conn.execute('SELECT name, seller_id FROM products WHERE id=?', (product_id,)).fetchone()
    if product:
        send_notification(
            recipient_id=product['seller_id'],
            title=f'Ваш товар удалён администратором',
            message=f'Товар «{product["name"]}» был удалён администратором.\n\nПричина: {reason}',
            notif_type='danger'
        )
        conn.execute('DELETE FROM products WHERE id=?', (product_id,))
        conn.commit()
        flash('Товар удалён', 'success')
    conn.close()
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete_review/<int:review_id>', methods=['POST'])
@role_required('admin')
def admin_delete_review(review_id):
    conn = get_db()
    conn.execute('DELETE FROM reviews WHERE id=?', (review_id,))
    conn.commit()
    conn.close()
    flash('Отзыв удалён', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete_comment/<int:comment_id>', methods=['POST'])
@role_required('admin')
def admin_delete_comment(comment_id):
    conn = get_db()
    conn.execute('DELETE FROM comments WHERE id=?', (comment_id,))
    conn.commit()
    conn.close()
    flash('Комментарий удалён', 'success')
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/change_role/<int:user_id>', methods=['POST'])
@role_required('admin')
def admin_change_role(user_id):
    new_role = request.form.get('role')
    if new_role not in ('user', 'salesman', 'admin'):
        flash('Некорректная роль', 'danger')
        return redirect(url_for('admin_dashboard'))
    conn = get_db()
    conn.execute('UPDATE users SET role=? WHERE id=?', (new_role, user_id))
    conn.commit()
    conn.close()
    flash('Роль пользователя изменена', 'success')
    return redirect(url_for('admin_dashboard'))


# ── Orders (checkout & buyer history) ────────────────────────────────────────

STATUS_LABELS = {
    'pending':   ('Ожидает подтверждения', 'warning'),
    'confirmed': ('Подтверждён',           'primary'),
    'shipped':   ('Отправлен',             'info'),
    'delivered': ('Доставлен',             'success'),
    'cancelled': ('Отменён',               'danger'),
}


@app.route('/cart/checkout', methods=['GET', 'POST'])
@login_required
def checkout():
    if session.get('role') == 'salesman':
        flash('Мастера не могут оформлять заказы', 'warning')
        return redirect(url_for('index'))

    conn = get_db()
    items = conn.execute(
        '''SELECT c.id, c.quantity, p.id AS product_id, p.name, p.price,
                  p.image_url, p.seller_id, u.username AS seller_name
           FROM cart c
           JOIN products p ON c.product_id = p.id
           JOIN users u ON p.seller_id = u.id
           WHERE c.user_id = ?''',
        (session['user_id'],)
    ).fetchall()

    if not items:
        flash('Корзина пуста', 'warning')
        conn.close()
        return redirect(url_for('cart'))

    total = sum(i['price'] * i['quantity'] for i in items)

    if request.method == 'POST':
        address = request.form.get('address', '').strip()
        comment = request.form.get('comment', '').strip()
        if not address:
            flash('Укажите адрес доставки', 'danger')
            conn.close()
            return render_template('checkout.html', items=items, total=total,
                                   cart_count=get_cart_count())

        # Create order
        cur = conn.execute(
            'INSERT INTO orders (buyer_id, total_price, delivery_address, comment) VALUES (?,?,?,?)',
            (session['user_id'], total, address, comment)
        )
        order_id = cur.lastrowid

        # Create order items
        seller_items = {}  # seller_id -> list of product names
        for item in items:
            conn.execute(
                '''INSERT INTO order_items
                   (order_id, product_id, seller_id, product_name, product_image, price, quantity)
                   VALUES (?,?,?,?,?,?,?)''',
                (order_id, item['product_id'], item['seller_id'],
                 item['name'], item['image_url'], item['price'], item['quantity'])
            )
            seller_items.setdefault(item['seller_id'], []).append(
                f'«{item["name"]}» × {item["quantity"]} шт.'
            )

        # Clear cart
        conn.execute('DELETE FROM cart WHERE user_id=?', (session['user_id'],))
        conn.commit()

        # Notify each seller about new order
        buyer_name = session['username']
        for seller_id, product_list in seller_items.items():
            products_text = '\n'.join(f'• {p}' for p in product_list)
            send_notification(
                recipient_id=seller_id,
                title=f'Новый заказ №{order_id}',
                message=f'Покупатель {buyer_name} оформил заказ на ваши товары:\n{products_text}\n\nАдрес доставки: {address}',
                notif_type='info'
            )

        conn.close()
        flash(f'Заказ №{order_id} успешно оформлен! Мастер свяжется с вами для подтверждения.', 'success')
        return redirect(url_for('order_detail', order_id=order_id))

    conn.close()
    return render_template('checkout.html', items=items, total=total,
                           cart_count=get_cart_count())


@app.route('/orders')
@login_required
def orders():
    conn = get_db()
    if session.get('role') == 'admin':
        buyer_orders = conn.execute(
            '''SELECT o.*, u.username AS buyer_name FROM orders o
               JOIN users u ON o.buyer_id = u.id
               ORDER BY o.created_at DESC'''
        ).fetchall()
    else:
        buyer_orders = conn.execute(
            'SELECT * FROM orders WHERE buyer_id=? ORDER BY created_at DESC',
            (session['user_id'],)
        ).fetchall()

    orders_with_items = []
    for o in buyer_orders:
        items = conn.execute(
            'SELECT * FROM order_items WHERE order_id=?', (o['id'],)
        ).fetchall()
        label, color = STATUS_LABELS.get(o['status'], (o['status'], 'secondary'))
        orders_with_items.append({'order': o, 'order_items': items,
                                  'status_label': label, 'status_color': color})
    conn.close()
    is_admin = session.get('role') == 'admin'
    return render_template('orders.html', orders=orders_with_items,
                           is_admin=is_admin, cart_count=get_cart_count())


@app.route('/purchases')
@login_required
def purchases():
    status_filter = request.args.get('status', 'all')
    conn = get_db()

    if status_filter != 'all' and status_filter in STATUS_LABELS:
        buyer_orders = conn.execute(
            'SELECT * FROM orders WHERE buyer_id=? AND status=? ORDER BY created_at DESC',
            (session['user_id'], status_filter)
        ).fetchall()
    else:
        buyer_orders = conn.execute(
            'SELECT * FROM orders WHERE buyer_id=? ORDER BY created_at DESC',
            (session['user_id'],)
        ).fetchall()

    orders_with_items = []
    for o in buyer_orders:
        items = conn.execute(
            'SELECT * FROM order_items WHERE order_id=?', (o['id'],)
        ).fetchall()
        label, color = STATUS_LABELS.get(o['status'], (o['status'], 'secondary'))
        orders_with_items.append({'order': o, 'order_items': items,
                                  'status_label': label, 'status_color': color})

    # Stats: total spent, count by status
    all_orders = conn.execute(
        'SELECT * FROM orders WHERE buyer_id=?', (session['user_id'],)
    ).fetchall()
    total_spent = sum(o['total_price'] for o in all_orders if o['status'] != 'cancelled')
    total_items = conn.execute(
        '''SELECT COALESCE(SUM(oi.quantity), 0)
           FROM order_items oi JOIN orders o ON oi.order_id=o.id
           WHERE o.buyer_id=? AND o.status != 'cancelled' ''',
        (session['user_id'],)
    ).fetchone()[0]
    status_counts = {}
    for s in STATUS_LABELS:
        status_counts[s] = sum(1 for o in all_orders if o['status'] == s)
    conn.close()

    return render_template('purchases.html',
                           orders=orders_with_items,
                           total_spent=total_spent,
                           total_items=total_items,
                           status_counts=status_counts,
                           status_labels=STATUS_LABELS,
                           current_status=status_filter,
                           cart_count=get_cart_count())


@app.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    conn = get_db()
    order = conn.execute('SELECT * FROM orders WHERE id=?', (order_id,)).fetchone()
    if not order:
        flash('Заказ не найден', 'danger')
        conn.close()
        return redirect(url_for('orders'))
    # Allow buyer or admin to view; seller can also view if they have items in this order
    if session['role'] not in ('admin',) and order['buyer_id'] != session['user_id']:
        # Maybe seller owns items in this order
        seller_item = conn.execute(
            'SELECT id FROM order_items WHERE order_id=? AND seller_id=?',
            (order_id, session['user_id'])
        ).fetchone()
        if not seller_item:
            flash('Доступ запрещён', 'danger')
            conn.close()
            return redirect(url_for('index'))

    items = conn.execute(
        'SELECT * FROM order_items WHERE order_id=?', (order_id,)
    ).fetchall()
    buyer = conn.execute('SELECT username, email FROM users WHERE id=?', (order['buyer_id'],)).fetchone()

    # Complaint / return status for this order
    complaint = conn.execute(
        'SELECT * FROM complaints WHERE order_id=? AND buyer_id=?',
        (order_id, order['buyer_id'])
    ).fetchone()
    return_req = conn.execute(
        'SELECT * FROM return_requests WHERE order_id=? AND buyer_id=?',
        (order_id, order['buyer_id'])
    ).fetchone()
    conn.close()

    label, color = STATUS_LABELS.get(order['status'], (order['status'], 'secondary'))
    item_statuses = {k: v for k, v in STATUS_LABELS.items()}
    return render_template('order_detail.html', order=order, items=items, buyer=buyer,
                           status_label=label, status_color=color,
                           status_labels=item_statuses,
                           complaint=complaint, return_req=return_req,
                           complaint_status_labels=COMPLAINT_STATUS_LABELS,
                           return_status_labels=RETURN_STATUS_LABELS,
                           cart_count=get_cart_count())


@app.route('/orders/<int:order_id>/cancel', methods=['POST'])
@login_required
def order_cancel(order_id):
    conn = get_db()
    order = conn.execute('SELECT * FROM orders WHERE id=? AND buyer_id=?',
                         (order_id, session['user_id'])).fetchone()
    if not order:
        flash('Заказ не найден', 'danger')
    elif order['status'] not in ('pending',):
        flash('Отменить можно только заказ в статусе "Ожидает подтверждения"', 'warning')
    else:
        conn.execute("UPDATE orders SET status='cancelled', updated_at=CURRENT_TIMESTAMP WHERE id=?",
                     (order_id,))
        conn.execute("UPDATE order_items SET item_status='cancelled' WHERE order_id=?", (order_id,))
        conn.commit()
        flash('Заказ отменён', 'info')
    conn.close()
    return redirect(url_for('order_detail', order_id=order_id))


# ── Seller orders ─────────────────────────────────────────────────────────────

@app.route('/salesman/orders')
@role_required('salesman', 'admin')
def salesman_orders():
    conn = get_db()
    if session['role'] == 'admin':
        items = conn.execute(
            '''SELECT oi.*, o.delivery_address, o.comment AS order_comment,
                      o.created_at AS order_date, o.status AS order_status,
                      u.username AS buyer_name, u.email AS buyer_email,
                      s.username AS seller_name
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN users u ON o.buyer_id = u.id
               JOIN users s ON oi.seller_id = s.id
               ORDER BY o.created_at DESC'''
        ).fetchall()
    else:
        items = conn.execute(
            '''SELECT oi.*, o.delivery_address, o.comment AS order_comment,
                      o.created_at AS order_date, o.status AS order_status,
                      u.username AS buyer_name, u.email AS buyer_email,
                      s.username AS seller_name
               FROM order_items oi
               JOIN orders o ON oi.order_id = o.id
               JOIN users u ON o.buyer_id = u.id
               JOIN users s ON oi.seller_id = s.id
               WHERE oi.seller_id = ?
               ORDER BY o.created_at DESC''',
            (session['user_id'],)
        ).fetchall()

    # Group by order
    grouped = {}
    for item in items:
        oid = item['order_id']
        if oid not in grouped:
            label, color = STATUS_LABELS.get(item['order_status'], (item['order_status'], 'secondary'))
            grouped[oid] = {
                'order_id': oid,
                'delivery_address': item['delivery_address'],
                'order_comment': item['order_comment'],
                'order_date': item['order_date'],
                'order_status': item['order_status'],
                'status_label': label,
                'status_color': color,
                'buyer_name': item['buyer_name'],
                'buyer_email': item['buyer_email'],
                'order_items': [],
            }
        grouped[oid]['order_items'].append(item)

    # Load return requests for seller's orders
    order_ids = list(grouped.keys())
    returns = []
    if order_ids:
        placeholders = ','.join('?' * len(order_ids))
        returns = conn.execute(
            f'''SELECT rr.*, u.username AS buyer_name, o.total_price
                FROM return_requests rr
                JOIN users u ON rr.buyer_id=u.id
                JOIN orders o ON rr.order_id=o.id
                WHERE rr.order_id IN ({placeholders})
                ORDER BY rr.created_at DESC''',
            order_ids
        ).fetchall()

    conn.close()
    return render_template('salesman_orders.html',
                           orders=list(grouped.values()),
                           status_labels=STATUS_LABELS,
                           returns=returns,
                           return_status_labels=RETURN_STATUS_LABELS,
                           cart_count=get_cart_count())


@app.route('/salesman/orders/<int:order_id>/item/<int:item_id>/status', methods=['POST'])
@role_required('salesman', 'admin')
def salesman_update_item_status(order_id, item_id):
    new_status = request.form.get('status')
    allowed = ('pending', 'confirmed', 'shipped', 'delivered', 'cancelled')
    if new_status not in allowed:
        flash('Некорректный статус', 'danger')
        return redirect(url_for('salesman_orders'))

    conn = get_db()
    # Only seller who owns the item (or admin) can update
    if session['role'] == 'admin':
        item = conn.execute('SELECT id FROM order_items WHERE id=? AND order_id=?',
                            (item_id, order_id)).fetchone()
    else:
        item = conn.execute(
            'SELECT id FROM order_items WHERE id=? AND order_id=? AND seller_id=?',
            (item_id, order_id, session['user_id'])
        ).fetchone()

    if not item:
        flash('Позиция заказа не найдена', 'danger')
        conn.close()
        return redirect(url_for('salesman_orders'))

    # Get product name and buyer_id before updating
    order_info = conn.execute(
        '''SELECT oi.product_name, o.buyer_id
           FROM order_items oi
           JOIN orders o ON oi.order_id = o.id
           WHERE oi.id=?''',
        (item_id,)
    ).fetchone()

    conn.execute('UPDATE order_items SET item_status=? WHERE id=?', (new_status, item_id))

    # Sync overall order status based on all its items
    all_statuses = [r[0] for r in conn.execute(
        'SELECT item_status FROM order_items WHERE order_id=?', (order_id,)
    ).fetchall()]

    if all(s == 'delivered' for s in all_statuses):
        order_status = 'delivered'
    elif all(s == 'cancelled' for s in all_statuses):
        order_status = 'cancelled'
    elif any(s == 'shipped' for s in all_statuses):
        order_status = 'shipped'
    elif any(s == 'confirmed' for s in all_statuses):
        order_status = 'confirmed'
    else:
        order_status = 'pending'

    conn.execute('UPDATE orders SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?',
                 (order_status, order_id))
    conn.commit()

    # Send notification to buyer
    if order_info:
        status_label, _ = STATUS_LABELS.get(new_status, (new_status, 'secondary'))
        notif_icons = {
            'confirmed': ('warning', f'Ваш заказ №{order_id} подтверждён',
                          f'Товар «{order_info["product_name"]}» подтверждён продавцом. Ожидайте отправки.'),
            'shipped':   ('info',    f'Ваш заказ №{order_id} отправлен',
                          f'Товар «{order_info["product_name"]}» отправлен. Ожидайте доставки.'),
            'delivered': ('success', f'Ваш заказ №{order_id} доставлен',
                          f'Товар «{order_info["product_name"]}» доставлен. Спасибо за покупку!'),
            'cancelled': ('danger',  f'Ваш заказ №{order_id} отменён',
                          f'Товар «{order_info["product_name"]}» был отменён продавцом.'),
        }
        if new_status in notif_icons:
            ntype, ntitle, nmsg = notif_icons[new_status]
            send_notification(
                recipient_id=order_info['buyer_id'],
                title=ntitle,
                message=nmsg,
                notif_type=ntype
            )

    conn.close()
    flash('Статус позиции обновлён', 'success')
    return redirect(url_for('salesman_orders'))


# ── Complaints ────────────────────────────────────────────────────────────────

COMPLAINT_REASONS = [
    'Товар не соответствует описанию',
    'Плохое качество товара',
    'Повреждён при доставке',
    'Неполная комплектация',
    'Мошенничество / обман',
    'Другая причина',
]

RETURN_REASONS = [
    'Товар не подошёл по размеру/цвету',
    'Товар не соответствует описанию',
    'Бракованный товар',
    'Получил не тот товар',
    'Передумал / изменил решение',
    'Другая причина',
]

COMPLAINT_STATUS_LABELS = {
    'open':        ('Открыта',          'warning'),
    'in_review':   ('На рассмотрении',  'info'),
    'resolved':    ('Решена',           'success'),
    'rejected':    ('Отклонена',        'danger'),
}

RETURN_STATUS_LABELS = {
    'pending':   ('Ожидает решения', 'warning'),
    'approved':  ('Одобрен',         'success'),
    'rejected':  ('Отклонён',        'danger'),
}


@app.route('/orders/<int:order_id>/complaint', methods=['GET', 'POST'])
@login_required
def complaint_submit(order_id):
    conn = get_db()
    order = conn.execute(
        'SELECT * FROM orders WHERE id=? AND buyer_id=?', (order_id, session['user_id'])
    ).fetchone()
    if not order:
        flash('Заказ не найден', 'danger')
        conn.close()
        return redirect(url_for('orders'))
    if order['status'] != 'delivered':
        flash('Жалобу можно подать только на доставленный заказ', 'warning')
        conn.close()
        return redirect(url_for('order_detail', order_id=order_id))

    # Check if complaint already exists
    existing = conn.execute(
        'SELECT id FROM complaints WHERE order_id=? AND buyer_id=?', (order_id, session['user_id'])
    ).fetchone()

    if request.method == 'POST':
        if existing:
            flash('Жалоба на этот заказ уже подана', 'warning')
            conn.close()
            return redirect(url_for('order_detail', order_id=order_id))
        reason = request.form.get('reason', '').strip()
        description = request.form.get('description', '').strip()
        if not reason or not description:
            flash('Заполните все поля', 'danger')
            conn.close()
            return render_template('complaint.html', order=order, reasons=COMPLAINT_REASONS,
                                   cart_count=get_cart_count())
        conn.execute(
            'INSERT INTO complaints (order_id, buyer_id, reason, description) VALUES (?,?,?,?)',
            (order_id, session['user_id'], reason, description)
        )
        conn.commit()
        # Notify admin
        admins = conn.execute("SELECT id FROM users WHERE role='admin'").fetchall()
        buyer_name = session['username']
        for adm in admins:
            send_notification(
                recipient_id=adm['id'],
                title=f'Новая жалоба на заказ №{order_id}',
                message=f'Покупатель {buyer_name} подал жалобу на заказ №{order_id}.\n\nПричина: {reason}\n\n{description}',
                notif_type='danger'
            )
        conn.close()
        flash('Жалоба подана. Администратор рассмотрит её в ближайшее время.', 'success')
        return redirect(url_for('order_detail', order_id=order_id))

    conn.close()
    return render_template('complaint.html', order=order, reasons=COMPLAINT_REASONS,
                           existing=existing, cart_count=get_cart_count())


@app.route('/orders/<int:order_id>/return', methods=['GET', 'POST'])
@login_required
def return_submit(order_id):
    conn = get_db()
    order = conn.execute(
        'SELECT * FROM orders WHERE id=? AND buyer_id=?', (order_id, session['user_id'])
    ).fetchone()
    if not order:
        flash('Заказ не найден', 'danger')
        conn.close()
        return redirect(url_for('orders'))
    if order['status'] != 'delivered':
        flash('Возврат можно оформить только на доставленный заказ', 'warning')
        conn.close()
        return redirect(url_for('order_detail', order_id=order_id))

    existing = conn.execute(
        'SELECT id FROM return_requests WHERE order_id=? AND buyer_id=?', (order_id, session['user_id'])
    ).fetchone()

    if request.method == 'POST':
        if existing:
            flash('Заявка на возврат по этому заказу уже подана', 'warning')
            conn.close()
            return redirect(url_for('order_detail', order_id=order_id))
        reason = request.form.get('reason', '').strip()
        description = request.form.get('description', '').strip()
        if not reason or not description:
            flash('Заполните все поля', 'danger')
            conn.close()
            return render_template('return_request.html', order=order, reasons=RETURN_REASONS,
                                   cart_count=get_cart_count())
        conn.execute(
            'INSERT INTO return_requests (order_id, buyer_id, reason, description) VALUES (?,?,?,?)',
            (order_id, session['user_id'], reason, description)
        )
        conn.commit()
        # Notify sellers involved in this order
        sellers = conn.execute(
            'SELECT DISTINCT seller_id FROM order_items WHERE order_id=?', (order_id,)
        ).fetchall()
        buyer_name = session['username']
        for s in sellers:
            send_notification(
                recipient_id=s['seller_id'],
                title=f'Заявка на возврат по заказу №{order_id}',
                message=f'Покупатель {buyer_name} оформил заявку на возврат по заказу №{order_id}.\n\nПричина: {reason}\n\n{description}',
                notif_type='warning'
            )
        # Also notify admin
        admins = conn.execute("SELECT id FROM users WHERE role='admin'").fetchall()
        for adm in admins:
            send_notification(
                recipient_id=adm['id'],
                title=f'Заявка на возврат по заказу №{order_id}',
                message=f'Покупатель {buyer_name} оформил заявку на возврат по заказу №{order_id}.\n\nПричина: {reason}\n\n{description}',
                notif_type='warning'
            )
        conn.close()
        flash('Заявка на возврат подана. Продавец свяжется с вами.', 'success')
        return redirect(url_for('order_detail', order_id=order_id))

    conn.close()
    return render_template('return_request.html', order=order, reasons=RETURN_REASONS,
                           existing=existing, cart_count=get_cart_count())


@app.route('/complaints/<int:complaint_id>/respond', methods=['POST'])
@role_required('admin')
def complaint_respond(complaint_id):
    response = request.form.get('response', '').strip()
    new_status = request.form.get('status', 'in_review')
    if new_status not in COMPLAINT_STATUS_LABELS:
        new_status = 'in_review'
    conn = get_db()
    complaint = conn.execute(
        'SELECT c.*, o.id AS oid FROM complaints c JOIN orders o ON c.order_id=o.id WHERE c.id=?',
        (complaint_id,)
    ).fetchone()
    if complaint:
        conn.execute(
            '''UPDATE complaints SET status=?, response=?,
               resolved_at=CASE WHEN ? IN ('resolved','rejected') THEN CURRENT_TIMESTAMP ELSE resolved_at END
               WHERE id=?''',
            (new_status, response, new_status, complaint_id)
        )
        conn.commit()
        if response:
            status_label = COMPLAINT_STATUS_LABELS.get(new_status, (new_status, 'secondary'))[0]
            send_notification(
                recipient_id=complaint['buyer_id'],
                title=f'Ответ по жалобе на заказ №{complaint["order_id"]}',
                message=f'Статус вашей жалобы изменён на «{status_label}».\n\nОтвет администратора: {response}',
                notif_type='info'
            )
    conn.close()
    flash('Ответ сохранён', 'success')
    return redirect(url_for('admin_dashboard') + '#complaintsTab')


@app.route('/returns/<int:return_id>/respond', methods=['POST'])
@role_required('admin', 'salesman')
def return_respond(return_id):
    response = request.form.get('response', '').strip()
    new_status = request.form.get('status', 'pending')
    if new_status not in RETURN_STATUS_LABELS:
        new_status = 'pending'
    conn = get_db()
    ret = conn.execute('SELECT * FROM return_requests WHERE id=?', (return_id,)).fetchone()
    if ret:
        conn.execute(
            '''UPDATE return_requests SET status=?, response=?,
               resolved_at=CASE WHEN ? IN ('approved','rejected') THEN CURRENT_TIMESTAMP ELSE resolved_at END
               WHERE id=?''',
            (new_status, response, new_status, return_id)
        )
        conn.commit()
        if response:
            status_label = RETURN_STATUS_LABELS.get(new_status, (new_status, 'secondary'))[0]
            notif_type = 'success' if new_status == 'approved' else ('danger' if new_status == 'rejected' else 'info')
            send_notification(
                recipient_id=ret['buyer_id'],
                title=f'Решение по возврату заказа №{ret["order_id"]}',
                message=f'Статус вашей заявки на возврат изменён на «{status_label}».\n\nКомментарий: {response}',
                notif_type=notif_type
            )
    conn.close()
    flash('Ответ сохранён', 'success')
    if session['role'] == 'admin':
        return redirect(url_for('admin_dashboard') + '#returnsTab')
    return redirect(url_for('salesman_orders'))


# ── Notifications ──────────────────────────────────────────────────────────────

@app.route('/notifications')
@login_required
def notifications():
    conn = get_db()
    notifs = conn.execute(
        '''SELECT n.*, u.username AS sender_name
           FROM notifications n
           JOIN users u ON n.sender_id = u.id
           WHERE n.recipient_id = ?
           ORDER BY n.created_at DESC''',
        (session['user_id'],)
    ).fetchall()
    conn.close()
    return render_template('notifications.html', notifications=notifs, cart_count=get_cart_count())


@app.route('/notifications/<int:notif_id>/read', methods=['POST'])
@login_required
def notification_read(notif_id):
    conn = get_db()
    conn.execute('UPDATE notifications SET is_read=1 WHERE id=? AND recipient_id=?',
                 (notif_id, session['user_id']))
    conn.commit()
    conn.close()
    return redirect(url_for('notifications'))


@app.route('/notifications/read_all', methods=['POST'])
@login_required
def notifications_read_all():
    conn = get_db()
    conn.execute('UPDATE notifications SET is_read=1 WHERE recipient_id=?', (session['user_id'],))
    conn.commit()
    conn.close()
    return redirect(url_for('notifications'))


# ── Policy ────────────────────────────────────────────────────────────────────

@app.route('/privacy')
def privacy():
    return render_template('privacy.html', cart_count=get_cart_count())


@app.route('/terms')
def terms():
    return render_template('terms.html', cart_count=get_cart_count())


# ── Error handlers ────────────────────────────────────────────────────────────

@app.errorhandler(404)
def not_found(e):
    return render_template('404.html', cart_count=get_cart_count()), 404


@app.errorhandler(500)
def server_error(e):
    return render_template('404.html', cart_count=get_cart_count(), error_code=500), 500


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
