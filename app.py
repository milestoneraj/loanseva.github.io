import logging
import os
import secrets
from datetime import timedelta

import pytz
from google.cloud import storage
import certifi
from dateutil.relativedelta import relativedelta
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_pymongo import PyMongo
from pymongo import DESCENDING
from pymongo.errors import DuplicateKeyError
from werkzeug.security import generate_password_hash, check_password_hash

from utility import *

app = Flask(__name__)

############################# LOCAL Execution #########################################
# app.config['MONGO_URI'] = 'mongodb://localhost:27017/customers_db'
# app.config['SECRET_KEY'] = 'your_secret_key'  # Required for flash messages
# mongo = PyMongo(app)
#######################################################################################
storage_client = storage.Client()
BUCKET_NAME = 'loanseva'

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

# Ensure the folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)
############################# ATLAS Execution #########################################
# Generate a secure random secret key

IST = pytz.timezone('Asia/Kolkata')

SECRET_KEY = os.getenv('SECRET_KEY', secrets.token_hex(32))
app.config['SECRET_KEY'] = SECRET_KEY
# app.config['MONGO_URI'] = os.getenv('MONGO_URI', 'mongodb://localhost:27017/loan_seva_db?ssl=false')
# mongo = PyMongo(app)
app.config['MONGO_URI'] = os.getenv('MONGO_URI', 'mongodb+srv://rajghosh:1234@cluster0.fvti8.mongodb.net/loan_seva_db?retryWrites=true&w=majority&appName=Cluster0')
mongo = PyMongo(app, tlsCAFile=certifi.where())
app.config['DEBUG'] = False
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # Limit the file size to 16MB
app.config.update(
    SESSION_COOKIE_SECURE=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE='Lax',
)


#######################################################################################
MAX_FILE_SIZE = 150 * 1024
INTEREST_PERCENTAGE_PENALTY = 00
overdue_flag = False
login_attempts = {}


#######################################################################################

# @app.after_request
# def add_security_headers(response):
#     response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
#     response.headers['Cache-Control'] = 'post-check=0, pre-check=0'
#     response.headers['Pragma'] = 'no-cache'
#     return response


@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username').strip()  # Strip whitespace
        password = request.form.get('password')
        keep_logged_in = request.form.get('keepLoggedIn')

        # Email validation
        email_pattern = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
        if not re.match(email_pattern, username):
            flash('Please enter a valid email address.', 'error')
            return render_template('login.html', username=username)

        # Password length validation
        if len(password) < 8:
            flash('Password must be at least 8 characters long.', 'error')
            return render_template('login.html', username=username)

        # Check if username and password are provided
        if not username or not password:
            flash('Both username and password are required', 'error')
            return redirect(url_for('login'))

        # Limit login attempts
        if username in login_attempts and login_attempts[username]['count'] >= 5:
            last_attempt_time = login_attempts[username]['time']
            if datetime.now() - last_attempt_time < timedelta(minutes=15):
                flash('Too many failed attempts. Please try again later.', 'error')
                return redirect(url_for('login'))
            else:
                # Reset after 15 minutes
                login_attempts[username]['count'] = 0

        # Find the admin
        admin = mongo.db.admins.find_one({"username": username})
        if admin and check_password_hash(admin['password'], password):
            # Successful login, clear attempts
            login_attempts.pop(username, None)

            session['username'] = username
            session['admin_name'] = f"{admin['first_name']} {admin['last_name']}"
            session['admin_title'] = 'Mr.' if admin['gender'].lower() == 'male' else 'Ms.'
            session['admin_id'] = str(admin['_id'])

            update_collections()
            response = redirect(url_for('dashboard'))
            if keep_logged_in:
                response.set_cookie('username', username, max_age=60 * 60 * 24 * 30)  # 30 days
                response.set_cookie('password', generate_password_hash(password), max_age=60 * 60 * 24 * 30)
            return response
        else:
            flash('Invalid username or password', 'error')

            # Track login attempts
            if username in login_attempts:
                login_attempts[username]['count'] += 1
            else:
                login_attempts[username] = {'count': 1, 'time': datetime.now()}

            return render_template('login.html', username=username, password=password)

    saved_username = request.cookies.get('username')
    # saved_password = request.cookies.get('password')

    return render_template('login.html', username=saved_username)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        first_name = request.form.get('firstName')
        middle_name = request.form.get('middleName')
        last_name = request.form.get('lastName')
        gender = request.form.get('gender')
        phone = request.form.get('phone')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm-password')

        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return redirect(url_for('signup'))

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        admins_details = list(mongo.db.admins.find())
        recent_id = fetch_max_sequence_number(admins_details)
        last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
        new_admin = {
            '_id': f"ADMN{(last_sequence + 1):04}",
            'first_name': first_name,
            'middle_name': middle_name,
            'last_name': last_name,
            'gender': gender,
            'phone': phone,
            'email': email,
            'username': email,  # Using email as username
            'password': hashed_password
        }
        mongo.db.admins.insert_one(new_admin)
        return redirect(url_for('admin_registration_confirmation'))

    return render_template('signup.html')


@app.route('/forgot_password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        admin = mongo.db.admins.find_one({"email": email})
        if admin:
            # Here you would normally send a reset email or similar
            flash('A password reset link has been sent to your email.', 'info')
        else:
            flash('Email address not found.', 'error')
        return redirect(url_for('forgot_password'))
    return render_template('forgot_password.html')


@app.route('/admin_registration_confirmation', methods=['GET'])
def admin_registration_confirmation():
    admin_name = session.get('admin_name')
    return render_template('admin_registration_confirmation.html', admin_name=admin_name)


@app.route('/list_admins')
def list_admins():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    admins = mongo.db.admins.find().sort('_id', DESCENDING)
    return render_template('list_admins.html', admins=admins, admin_name=admin_name)


@app.route('/admin_profile')
def admin_profile():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    username = session.get('username')
    if username:
        admin = mongo.db.admins.find_one({"username": username})
        if admin:
            return render_template('admin_profile.html', admin=admin, admin_name=admin_name)
    flash('You need to log in first.', 'error')
    return redirect(url_for('login'))


@app.route('/logout')
def logout():
    if 'username' not in session:
        return redirect(url_for('login'))
    session.pop('username', None)  # Ensure to match your session variable
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    # Calculate the date 5 days ahead
    date_5_days_ahead = (current_date + timedelta(days=5)).replace(hour=0, minute=0, second=0, microsecond=0)
    date_3_days_behind = (current_date - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    notify_count_5_days_ahead = mongo.db.borrowing_details.count_documents({
        'payment_due_date': {'$lte': date_5_days_ahead, '$gt': current_date},
        'total_amount_to_pay': {'$gt': 0}
    })

    notify_count_current_date = mongo.db.borrowing_details.count_documents({
        'payment_due_date': {'$eq': current_date},
        'total_amount_to_pay': {'$gt': 0}
    })

    notify_count_3_days_behind = mongo.db.borrowing_details.count_documents({
        'payment_due_date': {'$gte': date_3_days_behind, '$lt': current_date},
        'total_amount_to_pay': {'$gt': 0}
    })

    notify_new_borrowing = mongo.db.borrowing_details.count_documents({
        'borrowing_date': {'$gte': date_3_days_behind},
        'total_amount_to_pay': {'$gt': 0}
    })

    notify_new_payment = mongo.db.payment_details.count_documents({
        'payment_date': {'$gte': date_3_days_behind}
    })

    notify_new_customer = mongo.db.customers.count_documents({
        'registration_date': {'$gte': date_3_days_behind}
    })

    notify_count = (notify_count_5_days_ahead + notify_count_3_days_behind + notify_count_current_date +
                    notify_new_borrowing + notify_new_payment + notify_new_customer)

    ledger_details = list(mongo.db.ledger_entries.find())
    recent_id = fetch_max_sequence_number(ledger_details)
    last_ledger = mongo.db.ledger_entries.find_one({"_id": recent_id})
    if last_ledger is None:
        last_ledger = {
            'net_bal': 0.0,
            'added_to_wallet_total': 0.0,
            'debit_total': 0.0,
            'payment_total': 0.0,
            'credit_total': 0.0,
            'discount_total': 0.0
        }
    borrowing_details = list(mongo.db.borrowing_details.find())
    interest_earned = 0
    for loan in borrowing_details:
        interest_earned = interest_earned + loan['revised_borrowing'] - loan['borrowing_amount'] + loan['total_amount_paid']
    return render_template('dashboard.html', admin_name=admin_name, notify_count=notify_count, ledger=last_ledger, interest_earned=interest_earned)


@app.route('/notifications')
def notifications():
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    date_5_days_ahead = (current_date + timedelta(days=5)).replace(hour=0, minute=0, second=0, microsecond=0)
    date_3_days_behind = (current_date - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    notify_list = []

    notify_loan_5_days_ahead_list = list(mongo.db.borrowing_details.find({
        'payment_due_date': {'$lte': date_5_days_ahead, '$gt': current_date},
        'total_amount_to_pay': {'$gt': 0}
    }, {
        '_id': 1,
        'customer_name': 1,  # Include customer_name in the result
        'payment_due_date': 1
    }))

    notify_loans_current_date_list = list(mongo.db.borrowing_details.find({
        'payment_due_date': {'$eq': current_date},
        'total_amount_to_pay': {'$gt': 0}
    }, {
        '_id': 1,
        'customer_name': 1,  # Include customer_name in the result
        'payment_due_date': 1
    }))

    notify_loans_3_days_behind_list = list(mongo.db.borrowing_details.find({
        'payment_due_date': {'$gte': date_3_days_behind, '$lt': current_date},
        'total_amount_to_pay': {'$gt': 0}
    }, {
        '_id': 1,
        'customer_name': 1,  # Include customer_name in the result
        'payment_due_date': 1
    }))

    notify_new_borrowing_list = list(mongo.db.borrowing_details.find({
        'borrowing_date': {'$gte': date_3_days_behind},
        'total_amount_to_pay': {'$gt': 0}
    }, {
        '_id': 1,
        'customer_name': 1,
        'borrowing_amount': 1,
        'interest_percentage': 1,
        'borrowing_date': 1
    }))
    notify_new_payment_list = list(mongo.db.payment_details.find({
        'payment_date': {'$gte': date_3_days_behind},
    }, {
        '_id': 1,
        'customer_name': 1,
        'amount_paid': 1,
        'discount': 1,
        'payment_date': 1
    }))
    notify_new_customer_list = list(mongo.db.customers.find({
        'registration_date': {'$gte': date_3_days_behind},
    }, {
        '_id': 1,
        'name': 1,
        'registration_date': 1
    }))

    for borrowing in notify_new_borrowing_list:
        borrowing_id_str = str(borrowing['_id'])
        customer_name = borrowing['customer_name']
        borrowing_amount = borrowing['borrowing_amount']
        interest_percentage = borrowing['interest_percentage']
        borrowing_date = borrowing['borrowing_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': borrowing_id_str, 'customer_name': customer_name, 'borrowing_amount': borrowing_amount,
             'interest_percentage': interest_percentage, 'borrowing_date': borrowing_date, 'date': borrowing_date})

    for payment in notify_new_payment_list:
        payment_id_str = str(payment['_id'])
        customer_name = payment['customer_name']
        payment_amount = round(payment['amount_paid'] + payment['discount'], 2)
        payment_date = payment['payment_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': payment_id_str, 'customer_name': customer_name, 'payment_amount': payment_amount,
             'payment_date': payment_date, 'date': payment_date})

    for customer in notify_new_customer_list:
        customer_id_str = str(customer['_id'])
        customer_name = customer['name']
        registration_date = customer['registration_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': customer_id_str, 'customer_name': customer_name, 'registration_date': registration_date,
             'date': registration_date})

    for loan in notify_loan_5_days_ahead_list:
        loan_id_str = str(loan['_id'])
        customer_name = loan['customer_name']
        payment_due_date = loan['payment_due_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': loan_id_str, 'customer_name': customer_name, 'payment_due_date': payment_due_date,
             'reminder': 'Reminder 1 :', 'date': current_date})

    for loan in notify_loans_current_date_list:
        loan_id_str = str(loan['_id'])
        customer_name = loan['customer_name']
        payment_due_date = loan['payment_due_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': loan_id_str, 'customer_name': customer_name, 'payment_due_date': payment_due_date,
             'reminder': 'Reminder 2 :', 'date': current_date})

    for loan in notify_loans_3_days_behind_list:
        loan_id_str = str(loan['_id'])
        customer_name = loan['customer_name']
        payment_due_date = loan['payment_due_date'].strftime('%d %b, %Y')
        notify_list.append(
            {'_id': loan_id_str, 'customer_name': customer_name, 'payment_due_date': payment_due_date,
             'reminder': 'Final Reminder!!!', 'date': current_date})

    return jsonify(notify_list)


@app.route('/notify-details/<_id>', methods=['GET'])
def notify_details(_id):
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    if _id.startswith('CUST'):
        customer = mongo.db.customers.find_one({'_id': _id})
        if customer:
            customer_list = {
                '_id': customer['_id'],
                'customer_name': customer['name'],
                'dob': customer['dob'],
                'address': customer['address'] + ', ' + customer['city'] + ', ' + customer['state'] + ', ' + customer[
                    'country'] + ' - ' + customer['pin'],
                'phone': customer['phone'],
                'email': customer['email'],
                'registration_date': customer['registration_date'].strftime('%d %b, %Y'),
            }
            return jsonify(customer_list)

    if _id.startswith('PMT'):
        payment = mongo.db.payment_details.find_one({'_id': _id})
        loan = mongo.db.borrowing_details.find_one({'_id': payment['loan_id']})
        if loan['payment_due_date'] is None:
            loan['payment_due_date'] = current_date
        if payment:
            payment_list = {
                '_id': payment['_id'],
                'loan_id': payment['loan_id'],
                'customer_name': payment['customer_name'],
                'phone': payment['phone'],
                'borrowing_amount': payment['borrowing_amount'],
                'borrowing_date': payment['borrowing_date'].strftime('%d %b, %Y'),
                'amount_paid': payment['amount_paid'],
                'discount': payment['discount'],
                'payment_date': payment['payment_date'].strftime('%d %b, %Y'),
                'minimum_payment_due': loan['minimum_payment_due'],
                'past_interest_due': loan['past_interest_due'],
                'total_amount_to_pay': loan['total_amount_to_pay'],
                'payment_due_date': loan['payment_due_date'].strftime('%d %b, %Y')
            }
            return jsonify(payment_list)

    if _id.startswith('LN'):
        loan = mongo.db.borrowing_details.find_one({'_id': _id})
        if loan:
            loan_list = {
                'customer_name': loan['customer_name'],
                'phone': loan['phone'],
                'borrowing_amount': loan['borrowing_amount'],
                'borrowing_date': loan['borrowing_date'].strftime('%d %b, %Y'),
                'interest_percentage': loan['interest_percentage'],
                'minimum_payment_due': loan['minimum_payment_due'],
                'past_interest_due': loan['past_interest_due'],
                'total_amount_to_pay': loan['total_amount_to_pay'],
                'payment_due_date': loan['payment_due_date'].strftime('%d %b, %Y')
            }
            return jsonify(loan_list)
        else:
            return jsonify({'error': 'Loan not found'}), 404


def allowed_file(filename):
    allowed_extensions = {'pdf', 'jpg', 'jpeg', 'png'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions


@app.route('/register', methods=['GET', 'POST'])
def register():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    customer_details = list(mongo.db.customers.find())
    recent_id = fetch_max_sequence_number(customer_details)
    last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
    _id = f"CUST{(last_sequence + 1):04}"
    if request.method == 'POST':
        dob_str = request.form.get('dob')
        dob = datetime.strptime(dob_str, '%Y-%m-%d')
        today = datetime.today()
        age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
        phone = request.form.get('phone')
        pin = request.form.get('pin')
        first_name = request.form.get('firstName')
        last_name = request.form.get('lastName')
        middle_name = request.form.get('middleName')
        city = request.form.get('city')
        state = request.form.get('state')
        country = request.form.get('country')

        if age < 18:
            flash('You must be at least 18 years old.', 'error')
            return redirect(url_for('register'))

        if not re.match(r'^\d{10}$', phone):
            flash('Phone number must be exactly 10 digits.', 'error')
            return redirect(url_for('register'))

        if not re.match(r'^[a-zA-Z0-9]+$', pin):
            flash('PIN code can only be alphanumeric.', 'error')
            return redirect(url_for('register'))

        text_fields = [first_name, last_name, middle_name, country, state, city]
        if any(re.search(r'[^a-zA-Z\s]', field) for field in text_fields):
            flash('Text fields should not contain numeric characters.', 'error')
            return redirect(url_for('register'))

        new_customer = {
            '_id': _id,
            'name': (request.form.get('initial') + ' ' + request.form.get('firstName') + ' ' +
                     request.form.get('middleName') + ' ' + request.form.get('lastName')).title(),
            'dob': dob,
            'gender': request.form.get('gender'),
            'guardian_name': request.form.get('guardianName').title(),
            'relationship': request.form.get('relationship'),
            'address': request.form.get('address').title(),
            'pin': request.form.get('pin'),
            'city': request.form.get('city').title(),
            'state': request.form.get('state').title(),
            'country': request.form.get('country').title(),
            'phone': request.form.get('phone'),
            'email': request.form.get('email').lower(),
            'document': request.form.get('document'),
            'referrer_name': request.form.get('referrerName'),
            'referrer_id': request.form.get('referrerID'),
            'registration_date': today,
            'status': 'New',
            'amount_borrowed': 0.00,
            'amount_collected': 0.00,
            'discount_amount': 0.00,
            'total_unsettled_borrowing': 0.00,
            'number_of_loan_taken': 0,
            'number_of_active_loans': 0,
            'last_amount_paid': 0.00,
            'last_borrowing_date': None,
            'last_payment_date': None,
            'miss_payment_count_hist': 0,
            'late_payment_count_hist': 0
        }
        try:
            mongo.db.customers.insert_one(new_customer)
            return redirect(url_for('customer_registration_confirmation'))
        except DuplicateKeyError:
            flash('Phone number already exists. Please use a different number.', 'error')
            return render_template('register.html', customer=new_customer, admin_name=admin_name)

    return render_template('register.html', customer_id=_id, admin_name=admin_name)


@app.route('/check-phone', methods=['GET'])
def check_phone():
    phone = request.args.get('phone')
    customer = mongo.db.customers.find_one({"phone": phone})
    if customer:
        return jsonify({"exists": True})
    return jsonify({"exists": False})


@app.route('/fetch-referrer', methods=['GET'])
def fetch_referrer():
    referrer_id = request.args.get('id')
    referrer = mongo.db.customers.find_one({"_id": referrer_id})
    if referrer:
        return jsonify({"exists": True, "referredByName": referrer['name']})
    return jsonify({"exists": False})


@app.route('/customer_borrowing_details/<customer_id>', methods=['GET', 'POST'])
def customer_borrowing_details(customer_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    update_collections()
    customer = mongo.db.customers.find_one({"_id": customer_id})
    borrowing_details = list(mongo.db.borrowing_details.find({"customer_id": customer_id}))
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    date_3_days_behind = current_date - timedelta(days=3)
    global overdue_flag
    total_pay_flag = False
    fully_paid_flag = False
    for loan in borrowing_details:
        loan['payment_due_date'] = convert_to_datetime(loan.get('payment_due_date', ''))
    # Fetch the loan_id dynamically
    if request.method == 'POST':
        confirm_input = request.form.get('confirmInput')
        loan_id = request.form.get('loan_id')

        if confirm_input != 'Confirm':
            flash('Payment cancelled.')
            return redirect(url_for('customer_borrowing_details', customer_id=customer_id))

        try:
            amount_paid = float(request.form.get('amount_paid'))
            discount = float(request.form.get('discount'))
        except ValueError:
            flash('Invalid amount or discount value.', 'error')
            return redirect(url_for('customer_borrowing_details', customer_id=customer_id))

        loan = mongo.db.borrowing_details.find_one({"_id": loan_id})
        payment_details = list(mongo.db.payment_details.find())
        recent_id = fetch_max_sequence_number(payment_details)
        last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
        new_payment_details = {
            '_id': f"PMT{(last_sequence + 1):04}",
            'loan_id': loan_id,
            'customer_id': customer_id,
            'customer_name': customer['name'],
            'phone': customer['phone'],
            'payment_date': datetime.now(),
            'amount_paid': round(amount_paid, 2),
            'discount': round(discount, 2),
            'borrowing_amount': loan['borrowing_amount'],
            'revised_borrowing': loan['revised_borrowing'],
            'interest_percentage': loan['interest_percentage'],
            'borrowing_date': loan['borrowing_date'],
            'current_interest_amount': loan['current_interest_amount'],
            'past_interest_due': loan['past_interest_due'],
            'delinquent_amount': loan['delinquent_amount'],
            'minimum_payment_due': loan['minimum_payment_due'],
            'total_amount_to_pay': loan['total_amount_to_pay'],
            'payment_due_date': loan['payment_due_date'],
        }
        due_day_count = (current_date - loan['payment_due_date']).days - 1
        next_payment_due_date = loan['payment_due_date'] + relativedelta(months=1)
        days_current_cycle = (next_payment_due_date - loan['payment_due_date']).days
        due_day_calculated = min(due_day_count, days_current_cycle)
        cal_factor = (INTEREST_PERCENTAGE_PENALTY / 100) * (due_day_calculated / days_current_cycle)
        late_payment_count = 0
        miss_payment_count = 0
        if loan:
            payment_due_date = loan.get('payment_due_date', '')
            if payment_due_date is None:
                flash('Next payment due date is not set or invalid.', 'error')

            total_amount_to_pay = loan.get('total_amount_to_pay', 0)
            payment_amount = round(amount_paid + discount, 2)

            if payment_amount > total_amount_to_pay:
                flash('Payment amount cannot be greater than the amount to pay including principal.', 'error')
                return redirect(url_for('customer_borrowing_details', customer_id=customer_id))

            if payment_amount >= loan['delinquent_amount']:
                if loan['delinquent_amount'] > 0.0:
                    payment_amount = round(payment_amount - loan['delinquent_amount'], 2)
                    loan['delinquent_interest'] = round(
                        loan['delinquent_interest'] + (loan['delinquent_amount'] * cal_factor), 2)
                    loan['delinquent_amount'] = 0.0
                    loan['loan_status'] = 'Active-Overdue'

                if payment_amount >= loan['past_interest_due']:
                    if loan['past_interest_due'] > 0:
                        loan['payment_due_date'] += relativedelta(months=1)
                    payment_amount = round(payment_amount - loan['past_interest_due'], 2)
                    loan['overdue_amount'] = 0.0
                    loan['past_interest_due'] = 0.0
                    loan['delinquent_interest'] = 0.0
                    loan['overdue_interest'] = 0.0
                    loan['loan_status'] = 'Active'
                    if payment_amount >= loan['current_interest_amount']:
                        if (current_date >= loan['payment_due_date'] - relativedelta(months=1)
                                and loan['current_interest_amount'] > 0):
                            loan['payment_due_date'] = loan['payment_due_date'] + relativedelta(months=1)
                        payment_amount = round(payment_amount - loan['current_interest_amount'], 2)
                        loan['current_interest_amount'] = 0.0
                        loan['revised_borrowing'] = round(loan['revised_borrowing'] - payment_amount, 2)
                        if loan['revised_borrowing'] == 0:
                            loan['loan_status'] = 'Fully Paid'
                            loan['payment_due_date'] = None
                            fully_paid_flag = True
                    else:
                        loan['current_interest_amount'] = round(loan['current_interest_amount'] - payment_amount, 2)
                else:
                    if payment_amount > 0:
                        if payment_amount <= loan['overdue_amount']:
                            loan['overdue_amount'] = round(loan['overdue_amount'] - payment_amount, 2)
                            loan['overdue_interest'] = round(
                                loan['overdue_interest'] + (payment_amount * cal_factor), 2)
                        else:
                            loan['overdue_interest'] = round(
                                loan['overdue_interest'] + (loan['overdue_amount'] * cal_factor), 2)
                            loan['overdue_interest'] = round(
                                loan['overdue_interest'] + loan['overdue_amount'] - payment_amount, 2)
                            loan['overdue_amount'] = 0.0
                            overdue_flag = True
                        loan['past_interest_due'] = round(loan['past_interest_due'] - payment_amount, 2)
            else:
                if payment_amount > 0:
                    loan['delinquent_interest'] = round(loan['delinquent_interest'] + (payment_amount * cal_factor), 2)
                    loan['delinquent_amount'] = round(loan['delinquent_amount'] - payment_amount, 2)

            loan['minimum_payment_due'] = round(
                loan['current_interest_amount'] + loan['past_interest_due'] + loan['delinquent_amount'], 2)
            if not total_pay_flag or current_date > loan['payment_due_date'] - relativedelta(months=1):
                loan['total_amount_to_pay'] = round(loan['revised_borrowing'] + loan['minimum_payment_due'], 2)
            loan['last_payment_date'] = current_date
            loan['last_amount_paid'] = round(amount_paid, 2)
            loan['last_discount'] = round(discount, 2)
            loan['total_amount_paid'] = round(loan.get('total_amount_paid', 0) + amount_paid, 2)
            loan['total_discount'] = round(loan.get('total_discount', 0) + discount, 2)

            mongo.db.borrowing_details.update_one({"_id": loan_id}, {"$set": loan})
            result = mongo.db.payment_details.insert_one(new_payment_details)
            new_payment_id = result.inserted_id

            ledger_details = list(mongo.db.ledger_entries.find())
            recent_id = fetch_max_sequence_number(ledger_details)
            last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
            last_ledger = mongo.db.ledger_entries.find_one({"_id": recent_id})
            if last_ledger is None:
                last_ledger = {
                    'added_to_wallet_total': 0.0,
                    'debit_total': 0.0,
                    'payment_total': 0.0,
                    'credit_total': 0.0,
                    'discount_total': 0.0
                }
            new_ledger_entry = {
                '_id': f"LDGR{(last_sequence + 1):04}",
                'reference_id': new_payment_id,
                'date': current_date,
                'from': customer_id,
                'to': session.get('admin_id'),
                'amount': amount_paid,
                'transaction_type': 'CREDIT',
                'discount': discount,
                'added_to_wallet_total': round(last_ledger.get('added_to_wallet_total', 0.0), 2),
                'payment_total': round(last_ledger.get('payment_total', 0.0) + amount_paid, 2),
                'debit_total': last_ledger.get('debit_total', 0.0),
                'credit_total': round(last_ledger.get('credit_total', 0.0) + amount_paid, 2),
                'discount_total': round(last_ledger.get('discount_total', 0.0) + discount, 2),
                'net_bal': round(
                    last_ledger.get('credit_total', 0.0) + amount_paid - last_ledger.get('debit_total', 0.0), 2)
            }
            mongo.db.ledger_entries.insert_one(new_ledger_entry)

            customer = mongo.db.customers.find_one({"_id": customer_id})
            number_of_active_loans = customer.get('number_of_active_loans', 0)
            borrowing_details = list(mongo.db.borrowing_details.find({"customer_id": customer_id}))
            total_amount_to_pay = sum(b['total_amount_to_pay'] for b in borrowing_details)
            if any(b.get('loan_status') == 'Active-Delinquent' for b in borrowing_details):
                status = 'Active-Delinquent'
            elif any(b.get('loan_status') == 'Active-Overdue' for b in borrowing_details):
                status = 'Active-Overdue'
            elif any(b.get('loan_status') == 'Active' for b in borrowing_details):
                status = 'Active'
            elif borrowing_details and all(b.get('loan_status') == 'Fully Paid' for b in borrowing_details):
                status = 'Fully Paid'
            else:
                status = 'New'
            if fully_paid_flag is True:
                number_of_active_loans -= 1
            if customer:
                customer['status'] = status
                customer['amount_collected'] = round(customer.get('amount_collected', 0) + amount_paid, 2)
                customer['discount_amount'] = round(customer.get('discount_amount', 0) + discount, 2)
                customer['total_unsettled_borrowing'] = round(total_amount_to_pay, 2)
                customer['last_amount_paid'] = round(amount_paid, 2)
                customer['late_payment_count_hist'] = customer.get('late_payment_count_hist', 0) + late_payment_count
                customer['miss_payment_count_hist'] = customer.get('miss_payment_count_hist', 0) + miss_payment_count
                customer['last_payment_date'] = current_date
                customer['number_of_active_loans'] = number_of_active_loans
                mongo.db.customers.update_one({"_id": customer_id}, {"$set": customer})

                # Corrected part to redirect to payment confirmation page
                return redirect(url_for('payment_confirmation', loan_id=loan_id))

            return redirect(url_for('customer_borrowing_details', customer_id=customer_id))

        return redirect(url_for('customer_borrowing_details', customer_id=customer_id))

    status_priority = {
        'Active-Delinquent': 1,
        'Active-Overdue': 2,
        'Active': 3,
        'Fully Paid': 4
    }

    borrowing_details.sort(
        key=lambda loans: (
            status_priority.get(loans.get('loan_status', 'Active'), 5),  # Priority based on loan status
            loans.get('payment_due_date') is None,  # True if payment_due_date is None
            loans.get('payment_due_date', datetime.min),  # Default to datetime.min if payment_due_date is None
            loans.get('borrowing_date', datetime.min)  # Fallback to borrowing_date if needed
        )
    )
    return render_template('customer_borrowing_details.html', customer=customer, borrowing_details=borrowing_details,
                           admin_name=admin_name)


@app.route('/new_borrowing/<customer_id>', methods=['GET', 'POST'])
def new_borrowing(customer_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    customer = mongo.db.customers.find_one({"_id": customer_id})
    if request.method == 'POST':
        # This block executes when the form is submitted (POST request)
        borrowing_amount = float(request.form['borrowing_amount'])
        interest_percentage = float(request.form['interest_percentage'])
        borrowing_date = datetime.strptime(request.form['borrowing_date'], '%Y-%m-%d')
        total_unsettled_borrowing = float(customer['total_unsettled_borrowing'])
        period = request.form['period']
        total_amount_borrowed = float(customer['amount_borrowed'])
        number_of_loan_taken = customer['number_of_loan_taken']
        number_of_active_loans = customer['number_of_active_loans']

        if period == 'year':
            interest_percentage /= 12
        current_interest_amount = borrowing_amount * (interest_percentage / 100)
        total_amount_to_pay = borrowing_amount + current_interest_amount
        payment_due_date = borrowing_date + relativedelta(months=1)
        total_unsettled_borrowing += total_amount_to_pay
        total_amount_borrowed += borrowing_amount
        minimum_payment_due = current_interest_amount
        number_of_loan_taken += 1
        number_of_active_loans += 1
        confirm = request.form.get('confirm')
        if confirm == 'Yes':
            current_date = datetime.now()
            borrowing_details = list(mongo.db.borrowing_details.find())
            recent_id = fetch_max_sequence_number(borrowing_details)
            last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0

            new_borrowing_detail = {
                '_id': f"LN{(last_sequence + 1):04}",
                'customer_id': customer_id,
                'customer_name': customer['name'],
                'phone': customer['phone'],
                'borrowing_amount': round(borrowing_amount, 2),
                'revised_borrowing': round(borrowing_amount, 2),
                'interest_percentage': interest_percentage,
                'borrowing_date': borrowing_date,
                'current_interest_amount': round(current_interest_amount, 2),
                'minimum_payment_due': round(minimum_payment_due, 2),
                'past_interest_due': 0.00,
                'delinquent_amount': 0.00,
                'overdue_amount': 0.00,
                'overdue_interest': 0.00,
                'total_amount_to_pay': round(total_amount_to_pay, 2),
                'delinquent_interest': 0.00,
                'payment_due_date': payment_due_date,
                'last_payment_date': None,
                'last_amount_paid': 0.00,
                'last_discount': 0.00,
                'total_amount_paid': 0.00,
                'total_discount': 0.00,
                'loan_status': 'Active',
                'late_payment_count': 0,
                'miss_payment_count': 0
            }
            result = mongo.db.borrowing_details.insert_one(new_borrowing_detail)
            new_loan_id = result.inserted_id
            ledger_details = list(mongo.db.ledger_entries.find())
            recent_id = fetch_max_sequence_number(ledger_details)
            last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
            last_ledger = mongo.db.ledger_entries.find_one({"_id": recent_id})
            if last_ledger is None:
                last_ledger = {
                    'added_to_wallet_total': 0.0,
                    'debit_total': 0.0,
                    'payment_total': 0.0,
                    'credit_total': 0.0,
                    'discount_total': 0.0
                }
            new_ledger_entry = {
                '_id': f"LDGR{(last_sequence + 1):04}",
                'reference_id': new_loan_id,
                'date': current_date,
                'from': session.get('admin_id'),
                'to': customer_id,
                'amount': borrowing_amount,
                'transaction_type': 'DEBIT',
                'discount': 0.00,
                'added_to_wallet_total': round(last_ledger.get('added_to_wallet_total', 0.0), 2),
                'payment_total': round(last_ledger.get('payment_total', 0.0), 2),
                'debit_total': round(last_ledger.get('debit_total', 0.0) + borrowing_amount, 2),
                'credit_total': last_ledger.get('credit_total', 0.0),
                'discount_total': last_ledger.get('discount_total', 0.0),
                'net_bal': round(
                    last_ledger.get('credit_total', 0.0) - last_ledger.get('debit_total', 0.0) - borrowing_amount, 2)
            }
            mongo.db.ledger_entries.insert_one(new_ledger_entry)
            customer = mongo.db.customers.find_one({"_id": customer_id})
            borrowing_details = list(mongo.db.borrowing_details.find({"customer_id": customer_id}))
            # it will be deleted once code will be in production#     ###########################################
            if any(b.get('loan_status') == 'Active-Delinquent' for b in borrowing_details):
                status = 'Active-Delinquent'
            elif any(b.get('loan_status') == 'Active-Overdue' for b in borrowing_details):
                status = 'Active-Overdue'
            elif any(b.get('loan_status') == 'Active' for b in borrowing_details):
                status = 'Active'
            elif borrowing_details and all(b.get('loan_status') == 'Fully Paid' for b in borrowing_details):
                status = 'Fully Paid'
            else:
                status = 'New'
            #     ############################################     ###########################################

            customer.update({
                'status': status,
                'amount_borrowed': round(total_amount_borrowed, 2),
                'total_unsettled_borrowing': round(total_unsettled_borrowing, 2),
                'number_of_loan_taken': number_of_loan_taken,
                'number_of_active_loans': number_of_active_loans,
                'last_borrowing_date': borrowing_date
            })
            # Update the values in the database
            try:
                mongo.db.customers.update_one({"_id": customer_id}, {"$set": customer})
            except Exception as e:
                logging.error(f"An error occurred: {e}")
            return redirect(url_for('loan_confirmation', loan_id=new_loan_id))

    # This block executes when the page is initially loaded (GET request)
    current_date = datetime.now().strftime('%Y-%m-%d')
    return render_template('new_borrowing.html', customer=customer, admin_name=admin_name, current_date=current_date)


@app.route('/customer_registration_confirmation', methods=['GET'])
def customer_registration_confirmation():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    return render_template('customer_registration_confirmation.html', admin_name=admin_name)


@app.route('/loan_confirmation/<loan_id>')
def loan_confirmation(loan_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    update_collections()
    admin_name = session.get('admin_name')
    borrowing_details = mongo.db.borrowing_details.find_one({"_id": loan_id})
    return render_template('loan_confirmation.html', admin_name=admin_name, borrowing_details=borrowing_details)


@app.route('/payment_confirmation/<loan_id>')
def payment_confirmation(loan_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    update_collections()
    admin_name = session.get('admin_name')
    borrowing_details = mongo.db.borrowing_details.find_one({"_id": loan_id})
    return render_template('payment_confirmation.html', admin_name=admin_name, borrowing_details=borrowing_details)


@app.route('/list_customers')
def list_customers():
    if 'username' not in session:
        return redirect(url_for('login'))
    update_collections()
    admin_name = session.get('admin_name')
    customers = list(mongo.db.customers.find())
    borrowing_details = list(mongo.db.borrowing_details.find())
    current_date = datetime.now()
    date_3_days_behind = (current_date - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    # Create a dictionary to store borrowing details by customer_id
    borrowing_by_customer = {}
    for borrowing in borrowing_details:
        customer_id = str(borrowing['customer_id'])
        if customer_id not in borrowing_by_customer:
            borrowing_by_customer[customer_id] = []
        borrowing_by_customer[customer_id].append(borrowing)
    # Update customer status
    for customer in customers:
        status = customer.get('status', '')
        customer_id = str(customer['_id'])
        if customer_id in borrowing_by_customer:
            borrowings = borrowing_by_customer[customer_id]
            if any(b.get('loan_status') == 'Active-Delinquent' for b in borrowings):
                status = 'Active-Delinquent'
            elif any(b.get('loan_status') == 'Active-Overdue' for b in borrowings):
                status = 'Active-Overdue'
            elif any(b.get('loan_status') == 'Active' for b in borrowings):
                status = 'Active'
            elif borrowings and all(b.get('loan_status') == 'Fully Paid' for b in borrowings):
                status = 'Fully Paid'
            else:
                status = 'New'

        # Update the customer's status in the database--------can be removed---------------------------------
        mongo.db.customers.update_one(
            {'_id': customer_id},
            {'$set': {'status': status}}
        )

    # Render the updated customers in the template
    customers = list(mongo.db.customers.find().sort('_id', DESCENDING))
    return render_template('list_customers.html', customers=customers, admin_name=admin_name)


@app.route('/list_payments_customer_table/<customer_id>')
def list_payments_customer_table(customer_id):
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    payment_details = list(mongo.db.payment_details.find({"customer_id": customer_id}).sort('_id', DESCENDING))
    borrowing_details = list(mongo.db.borrowing_details.find({"customer_id": customer_id}).sort('_id', DESCENDING))

    return render_template('list_payments_customer_table.html', admin_name=admin_name,
                           payment_details=payment_details, borrowing_details=borrowing_details,
                           customer_id=customer_id)


@app.route('/list_payments_table')
def list_payments_table():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    payment_details = list(mongo.db.payment_details.find().sort('_id', DESCENDING))
    return render_template('list_payments_table.html', payment_details=payment_details, admin_name=admin_name)


@app.route('/list_borrowings')
def list_borrowings():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    status_priority = {
        'Active-Delinquent': 1,
        'Active-Overdue': 2,
        'Active': 3,
        'Fully Paid': 4
    }
    borrowing_details = list(mongo.db.borrowing_details.find().sort('_id', DESCENDING))
    borrowing_details.sort(
        key=lambda loans: (
            status_priority.get(loans.get('loan_status', 'Active'), 5),  # Priority based on loan status
            loans.get('payment_due_date') is None,  # True if payment_due_date is None
            loans.get('payment_due_date', datetime.min),  # Default to datetime.min if payment_due_date is None
            loans.get('borrowing_date', datetime.min)  # Fallback to borrowing_date if needed
        )
    )
    customers = {}
    for loan in borrowing_details:
        customer_id = loan.get('customer_id')
        guardian_name = mongo.db.customers.find_one({"_id": loan.get('customer_id')}).get("guardian_name")
        loan['guardian_name'] = guardian_name
        if customer_id not in customers:
            customers[customer_id] = {
                'name': loan.get('customer_name'),
                'phone': loan.get('phone'),
                'customer_id': loan.get('customer_id'),
                'guardian_name': loan.get('guardian_name'),
                'loans': []
            }
        customers[customer_id]['loans'].append(loan)

    return render_template('list_borrowings.html', customers=customers, admin_name=admin_name)


@app.route('/ledger_entries')
def ledger_entries():
    if 'username' not in session:
        return redirect(url_for('login'))
    admin_name = session.get('admin_name')
    borrowing_details = list(mongo.db.borrowing_details.find())
    interest_earned = 0
    for loan in borrowing_details:
        interest_earned = interest_earned + loan['revised_borrowing'] - loan['borrowing_amount'] + loan['total_amount_paid']
    ledger_entry_details = list(mongo.db.ledger_entries.find().sort('_id', DESCENDING))
    return render_template('ledger_entries.html', ledger_entry_details=ledger_entry_details, admin_name=admin_name, interest_earned=round(interest_earned, 2))


@app.route('/add_money', methods=['POST'])
def add_money():
    data = request.json
    amount = float(data.get('added_money', 0))
    if amount <= 0:
        return jsonify({'success': False, 'message': 'Invalid amount.'})
    # Fetch the current wallet balance
    ledger_details = list(mongo.db.ledger_entries.find())
    recent_id = fetch_max_sequence_number(ledger_details)
    last_sequence = int(re.search(r'\d+', recent_id).group() or 0) if recent_id else 0
    last_ledger = mongo.db.ledger_entries.find_one({"_id": recent_id})
    if last_ledger is None:
        last_ledger = {
            'added_to_wallet_total': 0.0,
            'debit_total': 0.0,
            'payment_total': 0.0,
            'credit_total': 0.0,
            'discount_total': 0.0
        }
    if last_ledger:
        new_balance = last_ledger['net_bal'] + amount
        new_added_money = last_ledger['added_to_wallet_total'] + amount
    else:
        return jsonify({'success': False, 'message': 'Wallet not found.'})

    # Create a new ledger entry
    new_ledger_entry = {
        '_id': f"LDGR{(last_sequence + 1):04}",
        'reference_id': 'ADMIN',
        'date': datetime.now(),
        'from': session.get('admin_id'),
        'to': 'WALLET',
        'amount': round(amount, 2),
        'transaction_type': 'CREDIT',
        'discount': 0.0,
        'added_to_wallet_total': round(last_ledger.get('added_to_wallet_total', 0.0) + amount, 2),
        'payment_total': round(last_ledger.get('payment_total', 0.0), 2),
        'debit_total': last_ledger.get('debit_total', 0.0),
        'credit_total': round(last_ledger.get('credit_total', 0.0) + amount, 2),
        'discount_total': last_ledger.get('discount_total', 0.0),
        'net_bal': round(
            last_ledger.get('credit_total', 0.0) + amount - last_ledger.get('debit_total', 0.0), 2)
    }
    mongo.db.ledger_entries.insert_one(new_ledger_entry)

    return jsonify({'success': True, 'new_balance': new_balance, 'new_added_money': new_added_money})


@app.route('/uploadID', methods=['POST'])
def upload_id():
    if 'file' not in request.files:
        return 'No file part', 400

    file = request.files['file']
    customer_id = request.form.get('customer_id')
    customer_name = request.form.get('customer_name')
    customer_document = request.form.get('document')

    if file.filename == '':
        return 'No selected file', 400

    if len(file.read()) > MAX_FILE_SIZE:
        return 'File size exceeds 70KB', 400
    file.seek(0)
    file_extension = os.path.splitext(file.filename)[1].lower()
    new_file_name = f"{customer_document.upper()}_{customer_id}_{capitalize_each_word(customer_name)}{file_extension}"
    folder_name = f"{customer_id}-{capitalize_each_word(customer_name)}"
    file_url = upload_to_gcs(file, folder_name, new_file_name)

    return jsonify(message=f'File uploaded successfully: {file_url}')


@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return 'No file part', 400

    file = request.files['file']
    customer_id = request.form.get('customer_id')
    customer_name = request.form.get('customer_name')
    loan_id = request.form.get('loan_id')

    if file.filename == '':
        return 'No selected file', 400

    if file:
        if len(file.read()) > MAX_FILE_SIZE:
            return 'File size exceeds 70KB', 400
        file.seek(0)
        file_name = os.path.splitext(file.filename)[0].upper()
        file_extension = os.path.splitext(file.filename)[1].lower()
        new_file_name = f"{file_name}_{customer_id}_{loan_id}{file_extension}"
        folder_name = f"{customer_id}-{capitalize_each_word(customer_name)}/{loan_id}"
        file_url = upload_to_gcs(file, folder_name, new_file_name)

        return f'File uploaded successfully: {file_url}', 200

@app.route('/uploadCustDocs', methods=['POST'])
def upload_cust_docs_file():
    if 'file' not in request.files:
        return 'No file part', 400

    file = request.files['file']
    customer_id = request.form.get('customer_id')
    customer_name = request.form.get('customer_name')

    if file.filename == '':
        return 'No selected file', 400

    if file:
        if len(file.read()) > MAX_FILE_SIZE:
            return 'File size exceeds 70KB', 400
        file.seek(0)
        file_name = os.path.splitext(file.filename)[0].upper()
        file_extension = os.path.splitext(file.filename)[1].lower()
        new_file_name = f"{file_name}_{customer_id}{file_extension}"
        folder_name = f"{customer_id}-{capitalize_each_word(customer_name)}"
        file_url = upload_to_gcs(file, folder_name, new_file_name)
        return f'File uploaded successfully: {file_url}', 200


@app.route('/list_customer_documents', methods=['GET'])
def list_cust_documents():
    customer_id = request.args.get('customer_id')
    customer_name = request.args.get('customer_name')

    folder_name = f"{customer_id}-{customer_name}"
    allowed_extensions = {'.jpg', '.png', '.jpeg', '.pdf'}

    try:
        bucket = storage_client.bucket(BUCKET_NAME)
        blobs = bucket.list_blobs(prefix=f"{folder_name}/")
        files = []
        for blob in blobs:
            if os.path.splitext(blob.name)[1].lower() in allowed_extensions:
                file_url = f"https://storage.googleapis.com/{BUCKET_NAME}/{blob.name}"
                files.append({
                    "name": os.path.basename(blob.name),
                    "url": file_url
                })

        return jsonify(files)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/list_documents', methods=['GET'])
def list_documents():
    customer_id = request.args.get('customer_id')
    customer_name = request.args.get('customer_name')
    loan_id = request.args.get('loan_id')
    folder_name = f"{customer_id}-{customer_name}/{loan_id}"
    allowed_extensions = {'.jpg', '.png', '.jpeg', '.pdf'}
    bucket = storage.Client().bucket(BUCKET_NAME)
    blobs = bucket.list_blobs(prefix=f"{folder_name}/")

    files = []
    for blob in blobs:
        if os.path.splitext(blob.name)[1].lower() in allowed_extensions:
            file_url = f"https://storage.googleapis.com/{bucket.name}/{blob.name}"
            files.append({
                'name': os.path.basename(blob.name),
                'url': file_url
            })

    return jsonify(files)


def upload_to_gcs(file, folder_name, file_name):
    bucket = storage_client.bucket(BUCKET_NAME)
    blob = bucket.blob(f"{folder_name}/{file_name}")
    blob.upload_from_file(file)
    return blob.public_url


def update_collections():
    global overdue_flag
    borrowing_details = list(mongo.db.borrowing_details.find({"loan_status": {"$regex": "Active"}}))
    # borrowing_details = list(mongo.db.borrowing_details.find({"loan_status": {"$regex": "Active"}, "customer_id": "CUST0001"}))
    current_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    date_3_days_behind = (current_date - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
    miss_payment_count = 0
    for loan in borrowing_details:
        if current_date > (loan['payment_due_date'] + timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0) and loan['minimum_payment_due'] <= 0:
            loan['current_interest_amount'] = round(loan['revised_borrowing'] * loan['interest_percentage'] / 100, 2)
            loan['minimum_payment_due'] = round(loan['current_interest_amount'] + loan['past_interest_due']
                                                + loan['delinquent_amount'], 2)
            loan['total_amount_to_pay'] = round(loan['revised_borrowing'] + loan['minimum_payment_due'], 2)
            loan['payment_due_date'] = loan['payment_due_date'] + relativedelta(months=1)
        if date_3_days_behind > (loan['payment_due_date'] - relativedelta(months=1)) and loan['minimum_payment_due'] <= 0:
            loan['current_interest_amount'] = round(loan['revised_borrowing'] * loan['interest_percentage'] / 100, 2)
            loan['minimum_payment_due'] = round(loan['current_interest_amount'] + loan['past_interest_due']
                                                + loan['delinquent_amount'], 2)
            loan['total_amount_to_pay'] = round(loan['revised_borrowing'] + loan['minimum_payment_due'], 2)
        if loan['payment_due_date'] < date_3_days_behind:
            due_day_count = (current_date - loan['payment_due_date']).days - 1
            next_payment_due_date = loan['payment_due_date'] + relativedelta(months=1)
            days_current_cycle = (next_payment_due_date - loan['payment_due_date']).days

            if due_day_count >= 3 and loan['overdue_amount'] == 0.0 and loan['loan_status'] == 'Active':
                loan['overdue_amount'] = round(loan['current_interest_amount'], 2)

            if due_day_count >= (days_current_cycle + 3):
                loan['past_interest_due'] = round(loan['delinquent_interest'] + loan['overdue_amount'] +
                                                  ((loan['overdue_amount'] + loan['delinquent_amount']) *
                                                   (INTEREST_PERCENTAGE_PENALTY / 100)) + loan['overdue_interest'], 2)
                loan['delinquent_amount'] = round(loan['delinquent_amount'] + loan['past_interest_due'], 2)
                loan['overdue_amount'] = round(loan['current_interest_amount'], 2)
                loan['current_interest_amount'] = round(loan['revised_borrowing'] * loan['interest_percentage'] / 100
                                                        , 2)
                loan['delinquent_interest'] = 0.0
                loan['overdue_interest'] = 0.0
                loan['payment_due_date'] = next_payment_due_date
                day_count = (current_date - loan['payment_due_date']).days - 1
                next_payment_due_date = loan['payment_due_date'] + relativedelta(months=1)
                days_next_cycle = (next_payment_due_date - loan['payment_due_date']).days
                cal_factor = (INTEREST_PERCENTAGE_PENALTY / 100) * (day_count / days_next_cycle)
                loan['past_interest_due'] = round(loan['delinquent_interest'] + loan['overdue_amount'] +
                                                  ((loan['overdue_amount'] + loan['delinquent_amount']) * cal_factor)
                                                  + loan['overdue_interest'], 2)
                loan['minimum_payment_due'] = round(loan['current_interest_amount'] + loan['past_interest_due']
                                                    + loan['delinquent_amount'], 2)
                loan['total_amount_to_pay'] = round(loan['revised_borrowing'] + loan['minimum_payment_due'], 2)
                loan['miss_payment_count'] += 1
                miss_payment_count += 1
                loan['loan_status'] = 'Active-Delinquent'

            elif 3 <= due_day_count < (days_current_cycle + 3):
                due_day_calculated = min(due_day_count, days_current_cycle)
                cal_factor = (INTEREST_PERCENTAGE_PENALTY / 100) * (due_day_calculated / days_current_cycle)
                loan['past_interest_due'] = round(loan['delinquent_interest'] + loan['overdue_amount'] +
                                                  ((loan['overdue_amount'] + loan['delinquent_amount']) * cal_factor)
                                                  + loan['overdue_interest'], 2)
                loan['minimum_payment_due'] = round(
                    loan['delinquent_amount'] + loan['past_interest_due'] + loan['current_interest_amount'], 2)
                loan['total_amount_to_pay'] = round(loan['revised_borrowing'] + loan['minimum_payment_due'], 2)
                if loan['loan_status'] != 'Active-Delinquent':
                    loan['loan_status'] = 'Active-Overdue'

        mongo.db.borrowing_details.update_one({"_id": loan['_id']}, {"$set": loan})

    customers = list(mongo.db.customers.find({}))
    for customer in customers:
        borrowing_details = list(mongo.db.borrowing_details.find({"customer_id": customer['_id']}))
        total_amount_to_pay = sum(b['total_amount_to_pay'] for b in borrowing_details)
        if any(b.get('loan_status') == 'Active-Delinquent' for b in borrowing_details):
            status = 'Active-Delinquent'
        elif any(b.get('loan_status') == 'Active-Overdue' for b in borrowing_details):
            status = 'Active-Overdue'
        elif any(b.get('loan_status') == 'Active' for b in borrowing_details):
            status = 'Active'
        elif borrowing_details and all(b.get('loan_status') == 'Fully Paid' for b in borrowing_details):
            status = 'Fully Paid'
        else:
            status = 'New'
        if customer:
            customer['status'] = status
            customer['total_unsettled_borrowing'] = round(total_amount_to_pay, 2)
            customer['miss_payment_count_hist'] = customer.get('miss_payment_count_hist', 0) + miss_payment_count
        mongo.db.customers.update_one({"_id": customer['_id']}, {"$set": customer})


@app.route('/clear_flashes', methods=['POST'])
def clear_flashes():
    session.pop('_flashes', None)
    return '', 204  # No Content response


if __name__ == '__main__':
    # app.run(debug=True, host='0.0.0.0', port=5000)
    app.run(debug=True)
