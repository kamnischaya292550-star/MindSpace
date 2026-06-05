from flask import Flask, render_template, request, redirect, url_for, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

app = Flask(__name__, template_folder='templates')
app.secret_key = 'mindspace-secret-key'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

#Storing data from the sign-up page
class User(db.Model):
    __tablename__ = 'user'
    id = db.Column(db.Integer, primary_key = True)
    username = db.Column(db.String(50), unique=True, nullable = False)
    password = db.Column(db.String(50), nullable = False)
    journeys = db.relationship('Journey', backref='author', lazy=True)
#Storing data from the journey page
class Journey(db.Model):
    __tablename__ = 'journey'
    id = db.Column(db.Integer, primary_key = True)
    story = db.Column(db.Text, nullable = False)
    data_datetime = db.Column(db.String(100), nullable = False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable = False)
with app.app_context():
    db.create_all()

    inspector = db.inspect(db.engine)
    if 'journey' in inspector.get_table_names():
        columns = {column['name'] for column in inspector.get_columns('journey')}
        if 'data_datetime' not in columns and 'data_created' in columns:
            db.session.execute(text('ALTER TABLE journey RENAME COLUMN data_created TO data_datetime'))
            db.session.commit()


@app.route("/")
def home_page():
    current_user = session.get('username')
    return render_template('home.html', user_name=current_user)


@app.route("/login", methods=['GET', 'POST'])
def login_page():
    message = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username, password=password).first()
        if user:
            message = "เข้าสู่ระบบสำเร็จ"
            session['username'] = username
            return redirect('/')
        else:
            message = "ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง"
    return render_template('login.html', message=message)


@app.route("/sign-up", methods=['GET', 'POST'])
def signup_page():
    message = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user_exits = User.query.filter_by(username=username).first()
        if user_exits:
            message = "ชื่อผู้ใช้นี้ถูกใช้แล้ว"
        new_user = User(username=username, password=password)
        try:
            db.session.add(new_user)
            db.session.commit()
            message = "สร้างบัญชีผู้ใช้เรียบร้อยแล้ว"
            return redirect('/login')
        except Exception as e:
            message = f"เกิดข้อผิดพลาดในการสร้างบัญชีผู้ใช้: {e}"
    return render_template('sign-up.html', message=message)


@app.route("/profile")
def profile_page():
    username = session.get('username')
    user = User.query.filter_by(username=username).first() if username else None

    return render_template(
        'profile.html',
        user_name=user.username if user else None,
        user_id=user.id if user else None,
        user_password=user.password if user else None)

@app.route("/logout")
def logout_page():
    session.clear()
    return redirect('/login')

@app.route("/journey", methods=['GET', 'POST'])
def journey_page():
    message = None
    current_user = User.query.filter_by(username=session.get('username')).first()

    if not current_user:
        return redirect('/login')

    if request.method == 'POST':
        user_story = request.form.get('story_content')
        user_date = request.form.get('journey_date')
        user_time = request.form.get('journey_time')
        user_id = current_user.id

        combined_datetime = f"{user_date} {user_time}" if user_date or user_time else ""

        try:
            new_entry = Journey(story=user_story, data_datetime=combined_datetime, user_id=user_id)
            db.session.add(new_entry)
            db.session.commit()
            message = "บันทึกข้อมูลเรียบร้อย"
        except Exception as e:
            db.session.rollback()
            message = f"เกิดข้อผิดพลาดในการบันทึกข้อมูล: {e}"
    return render_template('journey.html', message=message)


@app.route("/diary")
def diary_page():
    current_user = User.query.filter_by(username=session.get('username')).first()

    if not current_user:
        return redirect('/login')

    user_journeys = Journey.query.filter_by(user_id=current_user.id).order_by(Journey.id.desc()).all()
    return render_template('diary.html', journeys=user_journeys)

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5000, debug=True)