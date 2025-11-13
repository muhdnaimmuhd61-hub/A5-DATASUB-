# app.py - Single-file A5 Datasubs demo app (mock payments + auto-credit topup)
# Features:
# - Register / Login / Logout
# - Multi-language (en, ha, yo, ig)
# - Dashboard with "Welcome to A5 datasub"
# - Wallet balance
# - Top-up (Bank transfer) with AUTO-CREDIT demo (instant)
# - Airtime purchase (mock)
# - Pay Bill (NEPA, WAEC, NECO) (mock)
# - Referral system (100NGN credit to referrer on successful registration)
# - Transactions and simple admin panel for pending topups (optional)
#
# Run:
# pip install flask werkzeug
# python app.py
#
from flask import Flask, request, redirect, session, url_for, render_template_string, flash
import sqlite3, os, uuid
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key')
DATABASE = os.path.join(os.path.dirname(__file__), 'datasubs.db')

# -----------------
# Translations (English, Hausa, Yoruba, Igbo)
# -----------------
TRANSLATIONS = {
    'en': {
        'welcome': 'Welcome to A5 datasub',
        'login': 'Login',
        'register': 'Register',
        'logout': 'Logout',
        'email': 'Email',
        'password': 'Password',
        'name': 'Full name',
        'phone': 'Phone number',
        'dashboard': 'Dashboard',
        'buy_airtime': 'Buy Airtime',
        'pay_bill': 'Pay Bill',
        'referral': 'Referral',
        'wallet': 'Wallet Balance',
        'submit': 'Submit',
        'amount': 'Amount (NGN)',
        'operator': 'Operator',
        'biller': 'Biller',
        'bill_type': 'Bill Type',
        'transactions': 'Transactions',
        'language': 'Language',
        'welcome_msg': 'Fast, secure airtime & bill payments',
        'success': 'Success',
        'failed': 'Failed',
        'topup': 'Top-up / Deposit',
        'bank_details': 'Bank Details',
        'reference': 'Bank Reference / Teller ID',
        'pending': 'pending',
        'no_pending': 'No pending topups.'
    },
    'ha': {
        'welcome': 'Barka da zuwa A5 datasub',
        'login': 'Shiga',
        'register': 'Yi rijista',
        'logout': 'Fita',
        'email': 'Imel',
        'password': 'Kalmar sirri',
        'name': 'Sunan ka',
        'phone': 'Lambar waya',
        'dashboard': 'Dashboard',
        'buy_airtime': 'Sayi Airtime',
        'pay_bill': 'Biya Bili',
        'referral': 'Referral',
        'wallet': 'Kudin Aljihunka',
        'submit': 'Aika',
        'amount': 'Adadi (NGN)',
        'operator': 'Kamfanin sadarwa',
        'biller': 'Mai karbar billa',
        'bill_type': 'Nauin bili',
        'transactions': 'Ma'amaloli',
        'language': 'Yare',
        'welcome_msg': 'Sayi airtime da biyan bili cikin sauri',
        'success': 'Nasara',
        'failed': 'An kasa',
        'topup': 'Sanya Kudi / Deposit',
        'bank_details': 'Bayanin Banki',
        'reference': 'Lambar ma\'auni / Teller ID',
        'pending': 'ana jira',
        'no_pending': 'Babu topup da suka tsaya.'
    },
    'yo': {
        'welcome': 'Kaabo si A5 datasub',
        'login': 'Wọlé',
        'register': 'Forúkọsílẹ',
        'logout': 'Jade',
        'email': 'Imeeli',
        'password': 'Ọrọ aṣínà',
        'name': 'Oruko kikun',
        'phone': 'Nọmba foonu',
        'dashboard': 'Dashboard',
        'buy_airtime': 'Ra Airtime',
        'pay_bill': 'Sanwo Bili',
        'referral': 'Referral',
        'wallet': 'Iwọn Apo',
        'submit': 'Firanṣẹ',
        'amount': 'Iye (NGN)',
        'operator': 'Opereta',
        'biller': 'Biller',
        'bill_type': 'Iru Bili',
        'transactions': 'Iṣowo',
        'language': 'Ede',
        'welcome_msg': 'Ra san, aabo airtime & sanwo bili',
        'success': 'Aseyori',
        'failed': 'Kò ṣaṣeyọri',
        'topup': 'Top-up / Fikun-un',
        'bank_details': 'Alaye Banki',
        'reference': 'Akọsilẹ Bank / Teller ID',
        'pending': 'nduro',
        'no_pending': 'Ko si topup to nduro.'
    },
    'ig': {
        'welcome': 'Nnọọ na A5 datasub',
        'login': 'Banye',
        'register': 'Debanye',
        'logout': 'Pụọ',
        'email': 'Email',
        'password': 'Okwuntughe',
        'name': 'Aha zuru ezu',
        'phone': 'Nọmba ekwentị',
        'dashboard': 'Dashboard',
        'buy_airtime': 'Zụta Airtime',
        'pay_bill': 'Kwụrụ Bill',
        'referral': 'Referral',
        'wallet': 'Akụnụ ego',
        'submit': 'Zipu',
        'amount': 'Ego (NGN)',
        'operator': 'Operator',
        'biller': 'Biller',
        'bill_type': 'Ụdị Bill',
        'transactions': 'Ngwaahịa',
        'language': 'Asụsụ',
        'welcome_msg': 'Zụta airtime & biyan bili ngwa ngwa',
        'success': 'Nnọchiteanya',
        'failed': 'Nkwụsịrị',
        'topup': 'Top-up / Depozit',
        'bank_details': 'Akụkọ Banki',
        'reference': 'Nọmba Ntụaka / Teller ID',
        'pending': 'na-eche',
        'no_pending': 'Enweghị topup na-eche.'
    }
}

def t(key):
    lang = session.get('lang', 'en')
    return TRANSLATIONS.get(lang, TRANSLATIONS['en']).get(key, key)

# -----------------
# DB helpers
# -----------------
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT,
            email TEXT UNIQUE,
            phone TEXT,
            password TEXT,
            referral_code TEXT UNIQUE,
            referred_by TEXT,
            wallet INTEGER DEFAULT 0,
            created_at TEXT
        )
    ''')
    cur.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            type TEXT,
            provider TEXT,
            target TEXT,
            amount INTEGER,
            status TEXT,
            created_at TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# -----------------
# Helpers
# -----------------
def current_user():
    uid = session.get('user_id')
    if not uid:
        return None
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE id=?', (uid,)).fetchone()
    conn.close()
    return user

# -----------------
# Inline base template
# -----------------
BASE = """
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>{{title}}</title>
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <style>
    body{font-family: Arial, Helvetica, sans-serif; margin:20px; max-width:900px}
    .nav{margin-bottom:20px; display:flex; justify-content:space-between; align-items:center}
    .card{border:1px solid #ddd;padding:16px;border-radius:8px;margin-bottom:12px}
    input, select{padding:8px;margin:6px 0;width:100%}
    button{padding:8px 12px}
    a{color:#0a6; text-decoration:none}
    .small{font-size:0.9em; color:#666}
    .row{display:flex; gap:12px}
    .col{flex:1}
  </style>
</head>
<body>
  <div class="nav">
    <div>
      <strong>{{ t('welcome') }}</strong> — <span class="small">{{ t('welcome_msg') }}</span>
    </div>
    <div>
      <form method="post" action="/set_lang" style="display:inline">
        <select name="lang" onchange="this.form.submit()">
          <option value="en" {% if lang=='en' %}selected{% endif %}>English</option>
          <option value="ha" {% if lang=='ha' %}selected{% endif %}>Hausa</option>
          <option value="yo" {% if lang=='yo' %}selected{% endif %}>Yoruba</option>
          <option value="ig" {% if lang=='ig' %}selected{% endif %}>Igbo</option>
        </select>
      </form>
      &nbsp;
      {% if user %}
        <span class="small">| {{ user['email'] }} | NGN {{ user['wallet'] }}</span>
        &nbsp; <a href="/dashboard">{{ t('dashboard') }}</a> | <a href="/logout">{{ t('logout') }}</a>
      {% else %}
        <a href="/login">{{ t('login') }}</a> | <a href="/register">{{ t('register') }}</a>
      {% endif %}
    </div>
  </div>

  {% with messages = get_flashed_messages() %}
    {% if messages %}
      <ul>
      {% for m in messages %}
        <li>{{m}}</li>
      {% endfor %}
      </ul>
    {% endif %}
  {% endwith %}

  {% block content %}{% endblock %}
</body>
</html>
"""

# -----------------
# Routes
# -----------------
@app.route('/', methods=['GET'])
def index():
    user = current_user()
    lang = session.get('lang', 'en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h2>{{ t('welcome') }}</h2>
        <p>{{ t('welcome_msg') }}</p>
        {% if user %}
          <p><a href="/dashboard">{{ t('dashboard') }}</a></p>
        {% else %}
          <p><a href="/login">{{ t('login') }}</a> | <a href="/register">{{ t('register') }}</a></p>
        {% endif %}
      </div>
    {% endblock %}
    """, title=t('welcome'), t=t, user=user, lang=lang)

@app.route('/set_lang', methods=['POST'])
def set_lang():
    lang = request.form.get('lang', 'en')
    if lang not in TRANSLATIONS:
        lang = 'en'
    session['lang'] = lang
    return redirect(request.referrer or url_for('index'))

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        password = request.form.get('password')
        referred_by = request.form.get('ref') or None
        if not (name and email and password):
            flash('Fill required fields')
            return redirect(url_for('register'))
        pw_hash = generate_password_hash(password)
        referral_code = str(uuid.uuid4())[:8]
        conn = get_db()
        try:
            conn.execute('INSERT INTO users (name,email,phone,password,referral_code,referred_by,created_at) VALUES (?,?,?,?,?,?,?)',
                         (name,email,phone,pw_hash,referral_code,referred_by,datetime.utcnow().isoformat()))
            conn.commit()
            # credit referrer if exists (demo: NGN 100)
            if referred_by:
                cur = conn.execute('SELECT id FROM users WHERE referral_code=?', (referred_by,)).fetchone()
                if cur:
                    conn.execute('UPDATE users SET wallet = wallet + 100 WHERE id=?', (cur['id'],))
                    conn.commit()
            flash('Registration successful. Please log in.')
            return redirect(url_for('login'))
        except sqlite3.IntegrityError:
            flash('Email already registered')
            return redirect(url_for('register'))
        finally:
            conn.close()

    lang = session.get('lang', 'en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('register') }}</h3>
        <form method="post">
          <label>{{ t('name') }}</label>
          <input name="name" required>
          <label>{{ t('email') }}</label>
          <input name="email" type="email" required>
          <label>{{ t('phone') }}</label>
          <input name="phone">
          <label>{{ t('password') }}</label>
          <input name="password" type="password" required>
          <label>Referral code (optional)</label>
          <input name="ref">
          <button>{{ t('submit') }}</button>
        </form>
      </div>
    {% endblock %}
    """, title=t('register'), t=t, lang=lang)

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            flash('Logged in')
            return redirect(url_for('dashboard'))
        flash('Invalid credentials')
        return redirect(url_for('login'))
    lang = session.get('lang', 'en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('login') }}</h3>
        <form method="post">
          <label>{{ t('email') }}</label>
          <input name="email" type="email" required>
          <label>{{ t('password') }}</label>
          <input name="password" type="password" required>
          <button>{{ t('submit') }}</button>
        </form>
      </div>
    {% endblock %}
    """, title=t('login'), t=t, lang=lang)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

@app.route('/dashboard')
def dashboard():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    conn = get_db()
    txs = conn.execute('SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC', (user['id'],)).fetchall()
    conn.close()
    lang = session.get('lang', 'en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('dashboard') }}</h3>
        <p>{{ t('wallet') }}: NGN {{ user['wallet'] }}</p>
        <p>Your referral code: <strong>{{ user['referral_code'] }}</strong></p>
        <p>
          <a href="/buy_airtime">{{ t('buy_airtime') }}</a> |
          <a href="/pay_bill">{{ t('pay_bill') }}</a> |
          <a href="/topup">{{ t('topup') }}</a> |
          <a href="/referral">{{ t('referral') }}</a> |
          <a href="/transactions">{{ t('transactions') }}</a>
        </p>
      </div>

      <div>
        <h4>{{ t('transactions') }}</h4>
        {% for tr in txs %}
          <div class="card">
            <strong>{{ tr['type'] }}</strong> — {{ tr['provider'] }} — NGN {{ tr['amount'] }} — {{ tr['status'] }}
            <div><small>{{ tr['created_at'] }}</small></div>
          </div>
        {% else %}
          <p>No transactions yet.</p>
        {% endfor %}
      </div>
    {% endblock %}
    """, title=t('dashboard'), t=t, user=user, txs=txs, lang=lang)

# -----------------
# Buy Airtime (mock)
# -----------------
@app.route('/buy_airtime', methods=['GET','POST'])
def buy_airtime():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    if request.method == 'POST':
        operator = request.form.get('operator')
        phone = request.form.get('phone')
        try:
            amount = int(request.form.get('amount') or 0)
        except:
            amount = 0
        if amount <= 0:
            flash('Invalid amount')
            return redirect(url_for('buy_airtime'))
        conn = get_db()
        if user['wallet'] >= amount:
            conn.execute('UPDATE users SET wallet = wallet - ? WHERE id=?', (amount, user['id']))
            conn.execute('INSERT INTO transactions (user_id,type,provider,target,amount,status,created_at) VALUES (?,?,?,?,?,?,?)',
                         (user['id'],'airtime',operator,phone,amount,'success',datetime.utcnow().isoformat()))
            conn.commit()
            conn.close()
            flash('Airtime purchase successful (demo).')
            return redirect(url_for('dashboard'))
        else:
            # create pending then redirect to mocked payment (topup) - for simplicity we ask user to topup first
            flash('Insufficient wallet balance. Please top-up first.')
            return redirect(url_for('topup'))
    lang = session.get('lang','en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('buy_airtime') }}</h3>
        <form method="post">
          <label>{{ t('operator') }}</label>
          <select name="operator">
            <option>MTN</option>
            <option>Airtel</option>
            <option>Glo</option>
            <option>9mobile</option>
          </select>
          <label>Phone</label>
          <input name="phone" required>
          <label>{{ t('amount') }}</label>
          <input name="amount" type="number" required>
          <button>{{ t('submit') }}</button>
        </form>
      </div>
    {% endblock %}
    """, title=t('buy_airtime'), t=t, lang=lang)

# -----------------
# Pay Bill (mock: NEPA, WAEC, NECO)
# -----------------
@app.route('/pay_bill', methods=['GET','POST'])
def pay_bill():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    if request.method == 'POST':
        biller = request.form.get('biller')
        account = request.form.get('account')
        bill_type = request.form.get('bill_type')
        try:
            amount = int(request.form.get('amount') or 0)
        except:
            amount = 0
        if amount <= 0:
            flash('Invalid amount')
            return redirect(url_for('pay_bill'))
        conn = get_db()
        if user['wallet'] >= amount:
            conn.execute('UPDATE users SET wallet = wallet - ? WHERE id=?', (amount, user['id']))
            conn.execute('INSERT INTO transactions (user_id,type,provider,target,amount,status,created_at) VALUES (?,?,?,?,?,?,?)',
                         (user['id'],'bill',biller,account + ' ('+bill_type+')',amount,'success',datetime.utcnow().isoformat()))
            conn.commit()
            conn.close()
            flash('Bill payment successful (demo).')
            return redirect(url_for('dashboard'))
        else:
            flash('Insufficient wallet balance. Please top-up first.')
            return redirect(url_for('topup'))
    lang = session.get('lang','en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('pay_bill') }}</h3>
        <form method="post">
          <label>{{ t('biller') }}</label>
          <select name="biller">
            <option>NEPA</option>
            <option>WAEC</option>
            <option>NECO</option>
          </select>
          <label>Account/Customer ID</label>
          <input name="account" required>
          <label>{{ t('bill_type') }}</label>
          <select name="bill_type">
            <option>Electricity</option>
            <option>Exam</option>
          </select>
          <label>{{ t('amount') }}</label>
          <input name="amount" type="number" required>
          <button>{{ t('submit') }}</button>
        </form>
      </div>
    {% endblock %}
    """, title=t('pay_bill'), t=t, lang=lang)

# -----------------
# Top-up (Bank transfer) with AUTO-CREDIT demo
# -----------------
BANK_DETAILS = {
    'bank_name': 'Access Bank PLC',
    'account_name': 'A5 Datasubs Ltd',
    'account_number': '1234567890',
    'sort_code': '044',
    'note': 'Send NGN to the account above and enter the bank reference below to credit your wallet (demo).'
}

@app.route('/topup', methods=['GET','POST'])
def topup():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    if request.method == 'POST':
        try:
            amount = int(request.form.get('amount') or 0)
        except:
            amount = 0
        ref = request.form.get('reference', '').strip()
        if amount <= 0 or not ref:
            flash('Enter amount and bank reference')
            return redirect(url_for('topup'))
        conn = get_db()
        # create pending topup record
        conn.execute('INSERT INTO transactions (user_id,type,provider,target,amount,status,created_at) VALUES (?,?,?,?,?,?,?)',
                     (user['id'], 'topup', BANK_DETAILS['bank_name'], ref, amount, 'pending', datetime.utcnow().isoformat()))
        conn.commit()
        conn.close()

        # === AUTO-CREDIT demo MODE (instant) ===
        # This simulates your backend recognizing the bank transfer and crediting the user's wallet immediately.
        conn = get_db()
        conn.execute('UPDATE users SET wallet = wallet + ? WHERE id=?', (amount, user['id']))
        # mark the transaction success (find latest pending for this user/ref/amount)
        conn.execute('UPDATE transactions SET status=?, created_at=? WHERE user_id=? AND type=? AND target=? AND amount=? AND status=?',
                     ('success', datetime.utcnow().isoformat(), user['id'], 'topup', ref, amount, 'pending'))
        conn.commit()
        conn.close()

        flash(f'Topup of NGN {amount} credited to your wallet (demo). Ref: {ref}')
        return redirect(url_for('dashboard'))

    lang = session.get('lang','en')
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('topup') }}</h3>
        <p>{{ t('bank_details') }}:</p>
        <div style="background:#f9f9f9;padding:8px;border-radius:6px;">
          <strong>Bank:</strong> {{bank.bank_name}}<br>
          <strong>Account Name:</strong> {{bank.account_name}}<br>
          <strong>Account Number:</strong> {{bank.account_number}}<br>
          <strong>Sort Code:</strong> {{bank.sort_code}}<br>
          <small>{{bank.note}}</small>
        </div>
        <form method="post" style="margin-top:12px">
          <label>{{ t('amount') }}</label>
          <input name="amount" type="number" required>
          <label>{{ t('reference') }}</label>
          <input name="reference" required>
          <button>{{ t('submit') }}</button>
        </form>
        <p class="small">Demo mode: top-up will be auto-credited to wallet as soon as you submit the reference.</p>
      </div>
    {% endblock %}
    """, title=t('topup'), t=t, bank=BANK_DETAILS, lang=lang)

# -----------------
# Referral
# -----------------
@app.route('/referral')
def referral():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    lang = session.get('lang','en')
    mycode = user['referral_code']
    # show a simple sharable link (assuming site root)
    link = request.url_root.rstrip('/') + '/register?ref=' + mycode
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>{{ t('referral') }}</h3>
        <p>Share this code with friends: <strong>{{ mycode }}</strong></p>
        <p>Referral link: <input style="width:100%" value="{{ link }}" readonly></p>
        <p class="small">Referral bonus (demo): When a friend registers with your code, you get NGN 100 in wallet.</p>
      </div>
    {% endblock %}
    """, title=t('referral'), t=t, mycode=mycode, link=link, lang=lang)

# -----------------
# Transactions
# -----------------
@app.route('/transactions')
def transactions():
    user = current_user()
    if not user:
        return redirect(url_for('login'))
    conn = get_db()
    txs = conn.execute('SELECT * FROM transactions WHERE user_id=? ORDER BY id DESC', (user['id'],)).fetchall()
    conn.close()
    return render_template_string(BASE + """
    {% block content %}
      <h3>{{ t('transactions') }}</h3>
      {% for tr in txs %}
        <div class="card">{{ tr['type'] }} | {{ tr['provider'] }} | NGN {{ tr['amount'] }} | {{ tr['status'] }} <div><small>{{ tr['created_at'] }}</small></div></div>
      {% else %}
        <p>No transactions</p>
      {% endfor %}
    {% endblock %}
    """, title=t('transactions'), t=t, txs=txs, lang=session.get('lang','en'))

# -----------------
# Simple Admin (view pending topups & optionally confirm)
# - Protected by ADMIN_PWD env var or default 'admin123' for demo
# -----------------
@app.route('/admin/login', methods=['GET','POST'])
def admin_login():
    if request.method == 'POST':
        pwd = request.form.get('pwd','')
        if pwd == os.environ.get('ADMIN_PWD', 'admin123'):
            session['is_admin'] = True
            flash('Admin logged in')
            return redirect(url_for('admin_pending'))
        flash('Wrong admin password')
        return redirect(url_for('admin_login'))
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>Admin Login (demo)</h3>
        <form method="post">
          <label>Password</label>
          <input name="pwd" type="password" required>
          <button>Login</button>
        </form>
      </div>
    {% endblock %}
    """, title='Admin Login', t=t, lang=session.get('lang','en'))

@app.route('/admin/pending', methods=['GET','POST'])
def admin_pending():
    if not session.get('is_admin'):
        return redirect(url_for('admin_login'))
    conn = get_db()
    if request.method == 'POST':
        tx_id = int(request.form.get('tx_id'))
        tx = conn.execute('SELECT * FROM transactions WHERE id=?', (tx_id,)).fetchone()
        if tx and tx['status'] == 'pending' and tx['type'] == 'topup':
            conn.execute('UPDATE users SET wallet = wallet + ? WHERE id=?', (tx['amount'], tx['user_id']))
            conn.execute('UPDATE transactions SET status=?, created_at=? WHERE id=?', ('success', datetime.utcnow().isoformat(), tx_id))
            conn.commit()
            flash(f'Topup id {tx_id} confirmed and wallet credited (NGN {tx["amount"]})')
        return redirect(url_for('admin_pending'))
    txs = conn.execute("SELECT t.*, u.email, u.name FROM transactions t JOIN users u ON t.user_id = u.id WHERE t.type='topup' AND t.status='pending' ORDER BY t.id DESC").fetchall()
    conn.close()
    return render_template_string(BASE + """
    {% block content %}
      <div class="card">
        <h3>Pending Topups (Admin)</h3>
        {% for tx in txs %}
          <div style="border:1px dashed #ccc;padding:8px;margin-bottom:8px">
            <strong>ID:</strong> {{tx['id']}} | <strong>User:</strong> {{tx['name']}} ({{tx['email']}}) <br>
            <strong>Amount:</strong> NGN {{tx['amount']}} | <strong>Ref:</strong> {{tx['target']}} | <strong>When:</strong> {{tx['created_at']}}<br>
            <form method="post" style="margin-top:6px">
              <input type="hidden" name="tx_id" value="{{tx['id']}}">
              <button>Confirm Topup</button>
            </form>
          </div>
        {% else %}
          <p>{{ t('no_pending') }}</p>
        {% endfor %}
      </div>
    {% endblock %}
    """, title='Pending Topups', t=t, txs=txs, lang=session.get('lang','en'))

# -----------------
# Run
# -----------------
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    # Debug True for dev; set to False in prod
    app.run(host='0.0.0.0', port=port, debug=True)
