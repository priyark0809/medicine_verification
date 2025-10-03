from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin, login_user, LoginManager, login_required, logout_user, current_user

# --- App Configuration ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///site.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# --- Flask-Login Manager ---
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- Database Models ---
class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(20), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    is_admin = db.Column(db.Boolean, default=False)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

class Medicine(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    batch_no = db.Column(db.String(50), unique=True, nullable=False)
    expiry_date = db.Column(db.String(20), nullable=False)
    qr_code = db.Column(db.String(100), unique=True, nullable=True)

# --- Routes ---

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user:
            flash('Username already exists.', 'danger')
            return redirect(url_for('register'))
        
        new_user = User(username=username)
        new_user.set_password(password)
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('verify'))
        else:
            flash('Login failed. Check your username and password.', 'danger')
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))

@app.route('/verify', methods=['GET', 'POST'])
@login_required
def verify():
    if request.method == 'POST':
        name = request.form.get('name')
        batch_no = request.form.get('batch_no')
        
        medicine = Medicine.query.filter_by(name=name, batch_no=batch_no).first()
        
        if medicine:
            return render_template('result.html', status='Valid', medicine=medicine)
        else:
            return render_template('result.html', status='Fake')
    return render_template('verify.html')

@app.route('/admin', methods=['GET', 'POST'])
@login_required
def admin():
    if not current_user.is_admin:
        flash('You do not have admin access.', 'danger')
        return redirect(url_for('verify'))

    if request.method == 'POST':
        name = request.form.get('name')
        batch_no = request.form.get('batch_no')
        expiry_date = request.form.get('expiry_date')
        qr_code = request.form.get('qr_code')
        
        existing_medicine = Medicine.query.filter_by(batch_no=batch_no).first()
        if existing_medicine:
            flash('Medicine with this batch number already exists.', 'danger')
        else:
            new_medicine = Medicine(name=name, batch_no=batch_no, expiry_date=expiry_date, qr_code=qr_code)
            db.session.add(new_medicine)
            db.session.commit()
            flash('Medicine added successfully!', 'success')
            return redirect(url_for('admin'))
    
    medicines = Medicine.query.all()
    return render_template('admin.html', medicines=medicines)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
        # Create a default admin user if one doesn't exist
        if not User.query.filter_by(username='admin').first():
            admin_user = User(username='admin', is_admin=True)
            admin_user.set_password('adminpass')
            db.session.add(admin_user)
            db.session.commit()
            print('Admin user created: username=admin, password=adminpass')
    app.run(debug=True)