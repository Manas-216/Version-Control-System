import functools
from flask import(Blueprint, flash, g, redirect, render_template, request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from datetime import date
from app.db import get_db
from pymysql.err import IntegrityError

#Blueprint to handle authentication 
bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/register', methods=('GET', 'POST'))#Registration view
def register():
    if request.method == 'POST':
        username = request.form.get('username', "").strip()# "" sets default value so that strip() never fails
        password = request.form.get("password", "")
        db = get_db()
        error = None

        if not username:
            error = 'Username is required!'
        elif not password:
            error = 'Password is required!'
        if error is None:
            created_on = date.today().strftime("%Y-%m-%d")
            try:
                with db.cursor() as cursor:
                    cursor.execute("INSERT INTO USERS (UNAME, PASSWORD, CREATED_ON) VALUES (%s, %s, %s)",
                                   (username, generate_password_hash(password), created_on)
                                   )
                    db.commit()
            except IntegrityError:
                error = f"User {username} is already registered"
            else:
                return redirect(url_for("auth.login"))#redirect to login page
        flash(error)#Show the error
    return render_template('auth/register.html') #renders the registration html page

@bp.route('/login', methods=('GET', 'POST'))
def login():
    if request.method == 'POST':
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        db = get_db()
        error = None

        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM USERS WHERE UNAME = %s',(username,)) #Comma converts username into a 1-tuple
            user = cursor.fetchone()

        if user is None:
            error  = "Incorrect Username !"

        elif not check_password_hash(user['PASSWORD'], password):
            error = "Incorrect Password !"

        if error is None:
            session.clear() #Clear existing cookies before creating a new one
            session['user_id'] = user['UID']
            return redirect(url_for('index'))

        flash(error)
    return render_template('auth/login.html')

@bp.before_app_request
def load_logged_in_user():
    user_id = session.get('user_id')

    if user_id is None:
        g.user = None

    else:
        with get_db().cursor() as cursor:
            cursor.execute('SELECT * FROM USERS WHERE UID = %s ', (user_id,),
                            )
            g.user = cursor.fetchone()
            
@bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('index'))

def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            return(redirect(url_for('auth.login')))

        return view(**kwargs)

    return wrapped_view
    

           
