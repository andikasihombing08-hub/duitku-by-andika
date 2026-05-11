from flask import Flask, render_template, request, redirect, url_for, flash, session
from functools import wraps
from datetime import datetime

# Inisialisasi aplikasi Flask
app = Flask(__name__)

# Secret key WAJIB untuk session dan flash messages
app.secret_key = 'duitku_andika_cyber_red_neon_2026'

# ============================================================
# DATA STORAGE - Menggunakan Python Dictionary (tanpa database)
# ============================================================

# Database user: key = email, value = data user
users_db = {}

# Database pengeluaran per user: key = email, value = list pengeluaran
expenses_db = {}

# Database saldo per user: key = email, value = saldo
balance_db = {}

# ============================================================
# KATEGORI PENGELUARAN
# ============================================================
CATEGORIES = [
    'Makan',
    'Transport',
    'Kuliah',
    'Nongkrong',
    'Belanja',
    'Lainnya'
]

# ============================================================
# DECORATOR: LOGIN REQUIRED
# ============================================================
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_email' not in session:
            flash('Silakan login terlebih dahulu!', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# ============================================================
# ROUTE: HALAMAN LOGIN
# ============================================================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if 'user_email' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        
        if not email or not password:
            flash('Email dan password harus diisi!', 'error')
            return redirect(url_for('login'))
        
        if email in users_db and users_db[email]['password'] == password:
            session['user_email'] = email
            session['user_name'] = users_db[email]['name']
            flash(f'Selamat datang kembali, {users_db[email]["name"]}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Email atau password salah', 'error')
            return redirect(url_for('login'))
    
    return render_template('login.html')

# ============================================================
# ROUTE: HALAMAN REGISTER
# ============================================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'user_email' in session:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        
        if not name or not email or not password:
            flash('Semua field harus diisi!', 'error')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('Password minimal 6 karakter!', 'error')
            return redirect(url_for('register'))
        
        if password != confirm_password:
            flash('Password dan konfirmasi password tidak cocok!', 'error')
            return redirect(url_for('register'))
        
        if email in users_db:
            flash('Email sudah terdaftar! Silakan login.', 'error')
            return redirect(url_for('register'))
        
        users_db[email] = {
            'name': name,
            'email': email,
            'password': password,
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        expenses_db[email] = []
        balance_db[email] = 0
        
        flash('Akun berhasil dibuat! Silakan login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

# ============================================================
# ROUTE: LOGOUT
# ============================================================
@app.route('/logout')
def logout():
    session.clear()
    flash('Anda telah logout.', 'success')
    return redirect(url_for('login'))

# ============================================================
# ROUTE: DASHBOARD UTAMA
# ============================================================
@app.route('/')
@login_required
def index():
    user_email = session['user_email']
    user_name = session['user_name']
    
    user_expenses = expenses_db.get(user_email, [])
    user_balance = balance_db.get(user_email, 0)
    
    total_expenses = sum(item['amount'] for item in user_expenses)
    remaining_balance = user_balance - total_expenses
    transaction_count = len(user_expenses)
    
    is_over_budget = total_expenses > user_balance if user_balance > 0 else False
    usage_percent = (total_expenses / user_balance * 100) if user_balance > 0 else 0
    
    return render_template(
        'index.html',
        user_name=user_name,
        user_email=user_email,
        expenses=user_expenses,
        categories=CATEGORIES,
        total_expenses=total_expenses,
        remaining_balance=remaining_balance,
        user_balance=user_balance,
        transaction_count=transaction_count,
        is_over_budget=is_over_budget,
        usage_percent=usage_percent
    )

# ============================================================
# ROUTE: SET SALDO AWAL (pertama kali)
# ============================================================
@app.route('/set_balance', methods=['POST'])
@login_required
def set_balance():
    user_email = session['user_email']
    balance_str = request.form.get('balance', '').strip()
    
    try:
        new_balance = int(balance_str)
        if new_balance < 0:
            flash('Saldo tidak boleh negatif!', 'error')
        else:
            balance_db[user_email] = new_balance
            flash(f'Saldo awal berhasil diatur: Rp {new_balance:,.0f}', 'success')
    except ValueError:
        flash('Saldo harus berupa angka!', 'error')
    
    return redirect(url_for('index'))

# ============================================================
# ROUTE: TAMBAH SALDO (TOP UP)
# Fitur baru: Menambah saldo yang sudah ada
# ============================================================
@app.route('/topup_balance', methods=['POST'])
@login_required
def topup_balance():
    user_email = session['user_email']
    amount_str = request.form.get('topup_amount', '').strip()
    
    try:
        amount = int(amount_str)
        if amount <= 0:
            flash('Nominal saldo tambahan harus lebih dari 0!', 'error')
        else:
            # Tambahkan ke saldo yang sudah ada
            current_balance = balance_db.get(user_email, 0)
            balance_db[user_email] = current_balance + amount
            flash(f'Saldo berhasil ditambahkan! +Rp {amount:,.0f}', 'success')
    except ValueError:
        flash('Nominal harus berupa angka!', 'error')
    
    return redirect(url_for('index'))

# ============================================================
# ROUTE: TAMBAH PENGELUARAN
# ============================================================
@app.route('/add', methods=['POST'])
@login_required
def add_expense():
    user_email = session['user_email']
    
    name = request.form.get('name', '').strip()
    category = request.form.get('category', '').strip()
    amount_str = request.form.get('amount', '').strip()
    date = request.form.get('date', '').strip()
    
    if not name or not category or not amount_str or not date:
        flash('Semua field harus diisi!', 'error')
        return redirect(url_for('index'))
    
    try:
        amount = int(amount_str)
        if amount <= 0:
            flash('Jumlah uang harus lebih dari 0!', 'error')
            return redirect(url_for('index'))
    except ValueError:
        flash('Jumlah uang harus berupa angka!', 'error')
        return redirect(url_for('index'))
    
    new_expense = {
        'id': len(expenses_db.get(user_email, [])) + 1,
        'name': name,
        'category': category,
        'amount': amount,
        'date': date,
        'created_at': datetime.now().strftime('%H:%M:%S')
    }
    
    if user_email not in expenses_db:
        expenses_db[user_email] = []
    expenses_db[user_email].append(new_expense)
    
    flash(f'Pengeluaran "{name}" berhasil ditambahkan!', 'success')
    return redirect(url_for('index'))

# ============================================================
# ROUTE: HAPUS PENGELUARAN
# ============================================================
@app.route('/delete/<int:expense_id>')
@login_required
def delete_expense(expense_id):
    user_email = session['user_email']
    user_expenses = expenses_db.get(user_email, [])
    
    expense_to_delete = None
    for expense in user_expenses:
        if expense['id'] == expense_id:
            expense_to_delete = expense
            break
    
    if expense_to_delete:
        user_expenses.remove(expense_to_delete)
        flash(f'Pengeluaran "{expense_to_delete['name']}" berhasil dihapus!', 'success')
    else:
        flash('Data tidak ditemukan!', 'error')
    
    return redirect(url_for('index'))

# ============================================================
# ROUTE: RESET SEMUA DATA
# ============================================================
@app.route('/reset')
@login_required
def reset_all():
    user_email = session['user_email']
    expenses_db[user_email] = []
    flash('Semua data pengeluaran telah direset!', 'success')
    return redirect(url_for('index'))

# ============================================================
# JALANKAN APLIKASI
# ============================================================
if __name__ == '__main__':
    import os
    app.run(debug=False, host='0.0.0.0', port=int(os.environ.get("PORT", 8080)))
