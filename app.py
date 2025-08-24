from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_mail import Mail, Message
from itsdangerous import URLSafeTimedSerializer, SignatureExpired
from werkzeug.security import generate_password_hash, check_password_hash
# from flask_login import login_required


app = Flask(__name__)
app.config['SECRET_KEY'] = 'supersecretkey'
app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:1234@localhost/postgres'

# Flask-Mail config
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USERNAME'] = 'dhrubaa4bmajumder@gmail.com'
app.config['MAIL_PASSWORD'] = 'lrhs slhp ofkc nety'

db = SQLAlchemy(app)
mail = Mail(app)


# Token generator
s = URLSafeTimedSerializer(app.config['SECRET_KEY'])

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    verified = db.Column(db.Boolean, default=False)

#  -------  Register Route  -------------


# Register route
@app.route('/', methods=['POST', 'GET'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        # ডুপ্লিকেট ইমেইল চেক
        if User.query.filter_by(email=email).first():
            flash("This email already existed!", "danger")
            return redirect(url_for('register'))

        # পাসওয়ার্ড hash করা
        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')

        new_user = User(email=email, password=hashed_password, verified=False)
        try:
            db.session.add(new_user)
            db.session.commit()
        except:
            flash("Database problem!", "danger")
            return redirect(url_for('register'))

# ---------  email verification send  ---------------
        token = s.dumps(email, salt='email-confirm')
        link = url_for('confirm_email', token=token, _external=True)

        try:
            msg = Message('Confirm Email', sender='dhrubaa4bmajumder@gmail.com', recipients=[email])
            msg.body = f'Click this link verify your account.: {link}'
            mail.send(msg)
        except:
            flash("Email could not be send!", "danger")
            return redirect(url_for('register'))

        flash("Register successfull. Check your email for verification.", "success")
        return redirect(url_for('login'))

    return render_template('register.html')


#  Email Confirmation Route 
@app.route('/confirm/<token>')
def confirm_email(token):
    try:
        email = s.loads(token, salt='email-confirm', max_age=3600)  # 1 hour valid
    except SignatureExpired:
        return redirect(url_for('login'))

    user = User.query.filter_by(email=email).first()
    user.verified = True
    db.session.commit()

    return '<h1>Email verified! Now you can log in.</h1>'


#  ------------    Login Route   ---------------
@app.route('/login', methods=['POST', 'GET'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        user = User.query.filter_by(email=email).first()

        if not user:
            flash("No account found with this email!", "danger")
            return redirect(url_for('login'))

        if not check_password_hash(user.password, password):
            flash("Password is incorrect!", "danger")
            return redirect(url_for('login'))

        if not user.verified:
            flash("Please verify your email first.", "warning")
            return redirect(url_for('login'))

        session['user_email'] = user.email
        
        flash("Login Successfully!", "success")
        return redirect(url_for('home'))

    return render_template('login.html')




@app.route('/home')
def home():
    user_email = session.get('user_email')   # session থেকে email নেওয়া
    if not user_email:
        flash("দয়া করে আগে লগইন করুন!", "warning")
        return redirect(url_for('login'))
    
    return render_template('home.html', email= user_email)


#  ---------   Logout  -______------------___---__--_---_----
@app.route('/logout')
def logout():
    session.clear()
    flash("You are logout.", "success")
    return redirect(url_for('login'))