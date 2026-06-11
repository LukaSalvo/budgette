from flask import Flask, render_template, request, redirect, url_for, session, jsonify, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
from datetime import datetime, date
from functools import wraps
import json
import calendar

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY') or os.urandom(24)
DATABASE = os.environ.get('BUDGETTE_DB', 'budget.db')

CATEGORIES = [
    {'name': 'Alimentation', 'icon': '🛒', 'color': '#3E7C4F'},
    {'name': 'Logement',     'icon': '🏠', 'color': '#3D5A80'},
    {'name': 'Transport',    'icon': '🚗', 'color': '#C98A2D'},
    {'name': 'Santé',        'icon': '🏥', 'color': '#C03B21'},
    {'name': 'Loisirs',      'icon': '🎮', 'color': '#6E5A9E'},
    {'name': 'Vêtements',    'icon': '👕', 'color': '#B65C7E'},
    {'name': 'Éducation',    'icon': '📚', 'color': '#2E7E78'},
    {'name': 'Abonnements',  'icon': '📱', 'color': '#C36A33'},
    {'name': 'Restaurants',  'icon': '🍽️', 'color': '#8A8F3C'},
    {'name': 'Autre',        'icon': '💼', 'color': '#6F6A5E'},
]

CAT_COLORS = {c['name']: c['color'] for c in CATEGORIES}


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        email TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        balance REAL DEFAULT 0,
        currency TEXT DEFAULT 'EUR',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL NOT NULL,
        category TEXT NOT NULL,
        description TEXT,
        date DATE DEFAULT CURRENT_DATE,
        type TEXT DEFAULT 'expense',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        category TEXT NOT NULL,
        monthly_limit REAL NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    conn.commit()
    conn.close()


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session and not session.get('guest'):
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated


def get_user_balance():
    if session.get('guest'):
        return session.get('guest_balance', 1000.0)
    conn = get_db()
    user = conn.execute('SELECT balance FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return user['balance'] if user else 0


# ── Routes ──────────────────────────────────────────────────────────────────

@app.route('/')
def index():
    if 'user_id' in session or session.get('guest'):
        return redirect(url_for('dashboard'))
    return render_template('index.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session.pop('guest', None)
            return redirect(url_for('dashboard'))
        flash('Email ou mot de passe incorrect.', 'error')
    return render_template('login.html')


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        try:
            balance = float(request.form.get('balance', 0))
        except ValueError:
            balance = 0.0
        if not username or not email or not password:
            flash('Tous les champs sont requis.', 'error')
            return render_template('register.html')
        conn = get_db()
        try:
            conn.execute(
                'INSERT INTO users (username, email, password_hash, balance) VALUES (?,?,?,?)',
                (username, email, generate_password_hash(password), balance)
            )
            conn.commit()
            user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
            session['user_id'] = user['id']
            session['username'] = user['username']
            conn.close()
            return redirect(url_for('dashboard'))
        except sqlite3.IntegrityError:
            flash('Email ou nom d\'utilisateur déjà utilisé.', 'error')
            conn.close()
    return render_template('register.html')


@app.route('/guest')
def guest():
    session.clear()
    session['guest'] = True
    session['guest_balance'] = 1500.0
    session['guest_expenses'] = []
    return redirect(url_for('dashboard'))


@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))


# ── Dashboard ────────────────────────────────────────────────────────────────

@app.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    current_month = today.strftime('%Y-%m')

    if session.get('guest'):
        balance = session.get('guest_balance', 1500.0)
        all_exp = session.get('guest_expenses', [])
        monthly_exp = [e for e in all_exp if e.get('date', '').startswith(current_month)]
        monthly_total = sum(e['amount'] for e in monthly_exp if e.get('type') == 'expense')
        monthly_income = sum(e['amount'] for e in monthly_exp if e.get('type') == 'income')
        recent = sorted(all_exp, key=lambda x: x.get('date', ''), reverse=True)[:5]
        cat_totals = {}
        for e in monthly_exp:
            if e.get('type') == 'expense':
                cat = e.get('category', 'Autre')
                cat_totals[cat] = cat_totals.get(cat, 0) + e['amount']
        daily_data = _daily_data_guest(all_exp, current_month)
        return render_template('dashboard.html',
            balance=balance, monthly_total=monthly_total, monthly_income=monthly_income,
            recent_expenses=recent, category_totals=cat_totals,
            categories=CATEGORIES, is_guest=True,
            daily_data=json.dumps(daily_data),
            current_month_label=_month_label(today),
            days_left=_days_left(today),
        )

    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    monthly_expenses = conn.execute(
        "SELECT * FROM expenses WHERE user_id=? AND strftime('%Y-%m',date)=? ORDER BY date DESC",
        (session['user_id'], current_month)
    ).fetchall()
    monthly_total = sum(e['amount'] for e in monthly_expenses if e['type'] == 'expense')
    monthly_income = sum(e['amount'] for e in monthly_expenses if e['type'] == 'income')
    recent = conn.execute(
        'SELECT * FROM expenses WHERE user_id=? ORDER BY date DESC, created_at DESC LIMIT 5',
        (session['user_id'],)
    ).fetchall()
    cat_rows = conn.execute(
        "SELECT category, SUM(amount) as total FROM expenses WHERE user_id=? AND type='expense' AND strftime('%Y-%m',date)=? GROUP BY category",
        (session['user_id'], current_month)
    ).fetchall()
    cat_totals = {r['category']: r['total'] for r in cat_rows}
    daily_data = _daily_data_db(conn, session['user_id'], current_month)
    conn.close()

    return render_template('dashboard.html',
        user=user, balance=user['balance'],
        monthly_total=monthly_total, monthly_income=monthly_income,
        recent_expenses=recent, category_totals=cat_totals,
        categories=CATEGORIES, is_guest=False,
        daily_data=json.dumps(daily_data),
        current_month_label=_month_label(today),
        days_left=_days_left(today),
    )


def _daily_data_guest(expenses, month):
    data = {}
    for e in expenses:
        if e.get('date', '').startswith(month) and e.get('type') == 'expense':
            day = e['date']
            data[day] = data.get(day, 0) + e['amount']
    return data


def _daily_data_db(conn, user_id, month):
    rows = conn.execute(
        "SELECT date, SUM(amount) as total FROM expenses WHERE user_id=? AND type='expense' AND strftime('%Y-%m',date)=? GROUP BY date",
        (user_id, month)
    ).fetchall()
    return {r['date']: r['total'] for r in rows}


def _month_label(d):
    months = ['Janvier','Février','Mars','Avril','Mai','Juin',
              'Juillet','Août','Septembre','Octobre','Novembre','Décembre']
    return f"{months[d.month-1]} {d.year}"


def _days_left(d):
    last = calendar.monthrange(d.year, d.month)[1]
    return last - d.day


# ── Expenses ─────────────────────────────────────────────────────────────────

@app.route('/expenses', methods=['GET', 'POST'])
@login_required
def expenses():
    if request.method == 'POST':
        try:
            amount = float(request.form.get('amount', 0))
        except ValueError:
            flash('Montant invalide.', 'error')
            return redirect(url_for('expenses'))
        category = request.form.get('category', 'Autre')
        description = request.form.get('description', '').strip()
        exp_date = request.form.get('date') or date.today().isoformat()
        exp_type = request.form.get('type', 'expense')

        if session.get('guest'):
            lst = session.get('guest_expenses', [])
            lst.append({
                'id': len(lst) + 1,
                'amount': amount, 'category': category,
                'description': description, 'date': exp_date, 'type': exp_type
            })
            session['guest_expenses'] = lst
            session['guest_balance'] = session.get('guest_balance', 0) + (amount if exp_type == 'income' else -amount)
            flash('Transaction ajoutée!', 'success')
            return redirect(url_for('expenses'))

        conn = get_db()
        conn.execute(
            'INSERT INTO expenses (user_id, amount, category, description, date, type) VALUES (?,?,?,?,?,?)',
            (session['user_id'], amount, category, description, exp_date, exp_type)
        )
        delta = amount if exp_type == 'income' else -amount
        conn.execute('UPDATE users SET balance = balance + ? WHERE id = ?', (delta, session['user_id']))
        conn.commit()
        conn.close()
        flash('Transaction ajoutée!', 'success')
        return redirect(url_for('expenses'))

    month_filter = request.args.get('month', '')
    cat_filter = request.args.get('category', '')
    type_filter = request.args.get('type', '')

    if session.get('guest'):
        lst = session.get('guest_expenses', [])
        if month_filter:
            lst = [e for e in lst if e.get('date', '').startswith(month_filter)]
        if cat_filter:
            lst = [e for e in lst if e.get('category') == cat_filter]
        if type_filter:
            lst = [e for e in lst if e.get('type') == type_filter]
        lst = sorted(lst, key=lambda x: x.get('date', ''), reverse=True)
        return render_template('expenses.html', expenses=lst, categories=CATEGORIES,
                               is_guest=True, today=date.today().isoformat(),
                               month_filter=month_filter, cat_filter=cat_filter, type_filter=type_filter)

    conn = get_db()
    query = 'SELECT * FROM expenses WHERE user_id=?'
    params = [session['user_id']]
    if month_filter:
        query += " AND strftime('%Y-%m',date)=?"
        params.append(month_filter)
    if cat_filter:
        query += ' AND category=?'
        params.append(cat_filter)
    if type_filter:
        query += ' AND type=?'
        params.append(type_filter)
    query += ' ORDER BY date DESC, created_at DESC'
    lst = conn.execute(query, params).fetchall()
    conn.close()
    return render_template('expenses.html', expenses=lst, categories=CATEGORIES,
                           is_guest=False, today=date.today().isoformat(),
                           month_filter=month_filter, cat_filter=cat_filter, type_filter=type_filter)


@app.route('/expenses/delete/<int:eid>', methods=['POST'])
@login_required
def delete_expense(eid):
    if session.get('guest'):
        lst = session.get('guest_expenses', [])
        exp = next((e for e in lst if e['id'] == eid), None)
        if exp:
            session['guest_expenses'] = [e for e in lst if e['id'] != eid]
            delta = -exp['amount'] if exp['type'] == 'income' else exp['amount']
            session['guest_balance'] = session.get('guest_balance', 0) + delta
        return redirect(url_for('expenses'))

    conn = get_db()
    exp = conn.execute('SELECT * FROM expenses WHERE id=? AND user_id=?', (eid, session['user_id'])).fetchone()
    if exp:
        conn.execute('DELETE FROM expenses WHERE id=?', (eid,))
        delta = -exp['amount'] if exp['type'] == 'income' else exp['amount']
        conn.execute('UPDATE users SET balance = balance + ? WHERE id=?', (delta, session['user_id']))
        conn.commit()
    conn.close()
    flash('Transaction supprimée.', 'success')
    return redirect(url_for('expenses'))


# ── Projections ───────────────────────────────────────────────────────────────

@app.route('/projections')
@login_required
def projections():
    today = date.today()

    if session.get('guest'):
        all_exp = session.get('guest_expenses', [])
        monthly_cat, monthly_totals, monthly_income = _aggregate_guest(all_exp)
        balance = session.get('guest_balance', 1500.0)
        projection = _build_projection(monthly_cat, monthly_totals, balance, today)
        return render_template('projections.html',
            monthly_data=json.dumps(monthly_cat),
            monthly_totals=json.dumps(monthly_totals),
            monthly_income=json.dumps(monthly_income),
            projection=json.dumps(projection),
            categories=CATEGORIES, cat_colors=CAT_COLORS,
            is_guest=True, current_month=today.strftime('%Y-%m'),
        )

    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM expenses WHERE user_id=? ORDER BY date",
        (session['user_id'],)
    ).fetchall()
    user = conn.execute('SELECT balance FROM users WHERE id=?', (session['user_id'],)).fetchone()
    conn.close()

    monthly_cat, monthly_totals, monthly_income = _aggregate_db(rows)
    projection = _build_projection(monthly_cat, monthly_totals, user['balance'] if user else 0, today)

    return render_template('projections.html',
        monthly_data=json.dumps(monthly_cat),
        monthly_totals=json.dumps(monthly_totals),
        monthly_income=json.dumps(monthly_income),
        projection=json.dumps(projection),
        categories=CATEGORIES, cat_colors=CAT_COLORS,
        is_guest=False, current_month=today.strftime('%Y-%m'),
    )


def _aggregate_guest(expenses):
    monthly_cat = {}
    monthly_totals = {}
    monthly_income = {}
    for e in expenses:
        month = e.get('date', '')[:7]
        if not month:
            continue
        if e.get('type') == 'expense':
            monthly_cat.setdefault(month, {})
            cat = e.get('category', 'Autre')
            monthly_cat[month][cat] = monthly_cat[month].get(cat, 0) + e['amount']
            monthly_totals[month] = monthly_totals.get(month, 0) + e['amount']
        else:
            monthly_income[month] = monthly_income.get(month, 0) + e.get('amount', 0)
    return monthly_cat, monthly_totals, monthly_income


def _aggregate_db(rows):
    monthly_cat = {}
    monthly_totals = {}
    monthly_income = {}
    for r in rows:
        month = r['date'][:7]
        if r['type'] == 'expense':
            monthly_cat.setdefault(month, {})
            monthly_cat[month][r['category']] = monthly_cat[month].get(r['category'], 0) + r['amount']
            monthly_totals[month] = monthly_totals.get(month, 0) + r['amount']
        else:
            monthly_income[month] = monthly_income.get(month, 0) + r['amount']
    return monthly_cat, monthly_totals, monthly_income


def _build_projection(monthly_cat, monthly_totals, balance, today):
    months = sorted(monthly_totals.keys())
    if len(months) >= 2:
        avg = sum(monthly_totals[m] for m in months[-3:]) / min(3, len(months))
    elif len(months) == 1:
        avg = monthly_totals[months[0]]
    else:
        avg = 0

    days_in_month = calendar.monthrange(today.year, today.month)[1]
    day_of_month = today.day
    projected_month = (avg / max(day_of_month, 1)) * days_in_month if avg > 0 else 0

    current_month = today.strftime('%Y-%m')
    current_spent = monthly_totals.get(current_month, 0)

    return {
        'avg_monthly': round(avg, 2),
        'projected_month': round(projected_month, 2),
        'current_spent': round(current_spent, 2),
        'remaining_balance': round(balance, 2),
        'projected_eom_balance': round(balance - (projected_month - current_spent), 2),
    }


# ── Simulation ────────────────────────────────────────────────────────────────

@app.route('/simulate')
@login_required
def simulate():
    balance = get_user_balance()
    return render_template('simulate.html', current_balance=balance, categories=CATEGORIES)


@app.route('/api/simulate', methods=['POST'])
@login_required
def api_simulate():
    data = request.get_json(force=True)
    balance = get_user_balance()
    operations = data.get('operations', [])
    steps = [{'label': 'Solde actuel', 'amount': None, 'type': None, 'balance': round(balance, 2)}]
    for op in operations:
        try:
            amount = float(op.get('amount', 0))
        except (ValueError, TypeError):
            continue
        op_type = op.get('type', 'expense')
        label = op.get('label', 'Opération')
        balance += amount if op_type == 'income' else -amount
        steps.append({'label': label, 'amount': amount, 'type': op_type, 'balance': round(balance, 2)})
    return jsonify({'steps': steps, 'final_balance': round(balance, 2)})


# ── Settings ─────────────────────────────────────────────────────────────────

@app.route('/settings', methods=['GET', 'POST'])
@login_required
def settings():
    if session.get('guest'):
        if request.method == 'POST':
            action = request.form.get('action')
            if action == 'update_balance':
                try:
                    session['guest_balance'] = float(request.form.get('balance', 0))
                    flash('Solde mis à jour!', 'success')
                except ValueError:
                    flash('Montant invalide.', 'error')
        return render_template('settings.html', is_guest=True,
                               guest_balance=session.get('guest_balance', 1500.0))

    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
    conn.close()

    if request.method == 'POST':
        action = request.form.get('action')
        conn = get_db()
        if action == 'update_balance':
            try:
                new_balance = float(request.form.get('balance', 0))
                conn.execute('UPDATE users SET balance=? WHERE id=?', (new_balance, session['user_id']))
                conn.commit()
                flash('Solde mis à jour!', 'success')
            except ValueError:
                flash('Montant invalide.', 'error')
        elif action == 'update_profile':
            username = request.form.get('username', '').strip()
            if username:
                conn.execute('UPDATE users SET username=? WHERE id=?', (username, session['user_id']))
                session['username'] = username
                conn.commit()
                flash('Profil mis à jour!', 'success')
        conn.close()
        return redirect(url_for('settings'))

    return render_template('settings.html', user=user, is_guest=False)


# ── API: update balance directly ─────────────────────────────────────────────

@app.route('/api/balance', methods=['POST'])
@login_required
def api_balance():
    data = request.get_json(force=True)
    try:
        new_balance = float(data.get('balance', 0))
    except (ValueError, TypeError):
        return jsonify({'error': 'Invalid amount'}), 400
    if session.get('guest'):
        session['guest_balance'] = new_balance
    else:
        conn = get_db()
        conn.execute('UPDATE users SET balance=? WHERE id=?', (new_balance, session['user_id']))
        conn.commit()
        conn.close()
    return jsonify({'balance': new_balance})


if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5001)
