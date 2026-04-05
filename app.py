from flask import Flask, render_template, redirect, url_for, request, flash, g, abort
from models import db, User, Service, Booking
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
#الmain
app.config['SECRET_KEY'] = 'secret123'
#ال session
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///home_service.db'
# sql lite
db.init_app(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------- إنشاء قاعدة البيانات والأدمن الافتراضي ----------
with app.app_context():
    db.create_all()
    admin = User.query.filter_by(email='admin@example.com').first()
    if not admin:
        admin = User(
            name='Admin',
            email='admin@example.com',
            password=generate_password_hash('admin123'),
            phone='0000000000',
            address='HQ',
            is_admin=True
        )
        db.session.add(admin)
        db.session.commit()
        print("تم إنشاء حساب الأدمن: admin@example.com / admin123")

# ---------- Navbar: عداد الحجوزات الجديدة ----------
@app.before_request
def before_request():
    if current_user.is_authenticated and current_user.is_admin:
        g.new_bookings_count = Booking.query.filter_by(is_new=True).count()
    else:
        g.new_bookings_count = 0

# ---------- Routes عامة ----------
@app.route('/')
def home():
    services = Service.query.all()
    return render_template('home.html', services=services)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        address = request.form['address']
        password = generate_password_hash(request.form['password'])

        if User.query.filter_by(email=email).first():
            flash('الإيميل موجود بالفعل!')
            return redirect(url_for('register'))

        new_user = User(
            name=name,
            email=email,
            phone=phone,
            address=address,
            password=password,
            is_admin=False
        )
        db.session.add(new_user)
        db.session.commit()
        flash('تم التسجيل بنجاح! يمكنك تسجيل الدخول الآن')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash('الإيميل أو الباسورد غير صحيح!')
            return redirect(url_for('login'))

    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('home'))

@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=current_user)

# ---------- خدمة وإضافة خدمات ----------
@app.route('/add_service', methods=['GET', 'POST'])
@login_required
def add_service():
    if not current_user.is_admin:
        flash('غير مسموح لك بإضافة خدمات!')
        return redirect(url_for('home'))

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = float(request.form['price'])
        new_service = Service(name=name, description=description, price=price)
        db.session.add(new_service)
        db.session.commit()
        flash('تمت إضافة الخدمة بنجاح')
        return redirect(url_for('home'))

    return render_template('add_service.html')

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        phone = request.form['phone']
        message = request.form['message']
        return redirect(url_for('home'))
    return render_template('contact.html')

# ---------- حجوزات ----------
# Quick Order
@app.route('/quick_book/<int:service_id>', methods=['GET', 'POST'])
@login_required
def quick_book(service_id):
    service = Service.query.get_or_404(service_id)
    if request.method == 'POST':
        date_str = request.form['date'] 
        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()  
        except ValueError:
            flash("التاريخ غير صالح! استخدم الصيغة YYYY-MM-DD")
            return redirect(url_for('quick_book', service_id=service.id))
        
        booking = Booking(
            user_id=current_user.id,
            service_id=service.id,
            customer_name=current_user.name,
            phone=current_user.phone,
            address=current_user.address,
            date=date_obj
        )
        db.session.add(booking)
        db.session.commit()
        return render_template(
            'thank_you.html',
            service_name=service.name,
            customer_name=current_user.name,
            phone=current_user.phone,
            address=current_user.address,
            date=booking.date
        )
    return render_template('quick_book.html', service=service)


# Full Order
@app.route('/book/<int:service_id>', methods=['GET', 'POST'])
@login_required
def book(service_id):
    service = Service.query.get_or_404(service_id)
    if request.method == 'POST':
        customer_name = request.form.get('customer_name', current_user.name)
        phone = request.form.get('phone', current_user.phone)
        address = request.form.get('address', current_user.address)
        date_str = request.form['date']

        try:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash("التاريخ غير صالح! استخدم الصيغة YYYY-MM-DD")
            return redirect(url_for('book', service_id=service.id))
        
        booking = Booking(
            customer_name=customer_name,
            phone=phone,
            address=address,
            service_id=service.id,
            user_id=current_user.id,
            date=date_obj
        )
        db.session.add(booking)
        db.session.commit()
        return render_template(
            'thank_you.html',
            service_name=service.name,
            customer_name=customer_name,
            phone=phone,
            address=address,
            date=booking.date
        )
    return render_template('book.html', service=service)

# ---------- إدارة الحجوزات (للأدمن فقط) ----------
@app.route('/orders')
@login_required
def orders_page():
    if not current_user.is_admin:
        abort(403)
    bookings = Booking.query.order_by(Booking.date.asc()).all()
    return render_template('orders.html', bookings=bookings)

@app.route('/confirm_booking/<int:booking_id>')
@login_required
def confirm_booking(booking_id):
    if not current_user.is_admin:
        abort(403) #كانه return
    booking = Booking.query.get_or_404(booking_id)
    booking.status = "Confirmed"
    booking.is_new = False
    db.session.commit()
    return redirect(url_for('orders_page'))

@app.route('/cancel_booking/<int:booking_id>')
@login_required
def cancel_booking(booking_id):
    if not current_user.is_admin:
        abort(403)
    booking = Booking.query.get_or_404(booking_id)
    booking.status = "Cancelled"
    booking.is_new = False
    db.session.commit()
    return redirect(url_for('orders_page'))

if __name__ == '__main__':
    app.run(debug=True)
