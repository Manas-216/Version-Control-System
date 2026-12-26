from flask import (Blueprint, flash, g, redirect,
                   render_template, request, url_for)
from werkzeug.exceptions import abort
from app.auth import login_required
from app.db import get_db
from datetime import date

bp = Blueprint('repos', __name__)

@bp.route('/')
def index():
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute( "SELECT RNAME, VISIBILITY, repos.CREATED_ON " \
                        "FROM repos " \
                        "JOIN users " \
                        "ON users.UID = repos.OWNER"
                        )
        repos = cursor.fetchall()
    return render_template('repos/index.html', repos = repos)

@bp.route('/create', methods=('GET', 'POST'))
@login_required
def create():
    if request.method == 'POST':
        rname = request.form.get('rname', "").strip()
        visibility = request.form.get('visibility', "").strip()
        error = None

        if not rname:
            error = 'Repo Name is required.'

        elif not visibility or visibility not in ('public', 'private','Public', 'Private', 'PUBLIC','PRIVATE'):
            error = 'Set the visibility of the repo (PUBLIC/PRIVATE)'
        if error is None:
            created_on = date.today().strftime("%Y-%m-%d")
            db = get_db()
            try:
                with db.cursor() as cursor:
                    cursor.execute( "INSERT INTO REPOS (RNAME, VISIBILITY, CREATED_ON, OWNER) " \
                                    "VALUES (%s, %s, %s, %s)", (rname, visibility.upper(),created_on, g.user['UID'] ))
                    db.commit()
                return redirect(url_for('repos.index'))
            
            except db.IntegrityError:
                db.rollback()
                error = f"Repo {rname} already exists!"
                
        flash(error)

    return render_template('repos/create.html')

def get_repo(id, check_author=True):
    with get_db().cursor() as cursor:
        cursor.execute( "SELECT RID, RNAME, VISIBILITY, CREATED_ON, UID, UNAME" \
                        "FROM REPOS" \
                        "JOIN USERS" \
                        "ON REPOS.OWNER = USERS.UID" \
                        "WHERE REPOS.OWNER = (%s)",
                        (id,)
                        )
        repo = cursor.fetchone()

    if repo is None:
        abort(404, f"repo id {id} doesn't exist.")

    if check_author and repo['UID'] != g.user['UID']:
        abort(403)

    return repo