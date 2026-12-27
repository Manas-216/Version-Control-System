from flask import (Blueprint, flash, g, redirect,
                   render_template, request, url_for)
from werkzeug.exceptions import abort
from app.auth import login_required
from app.db import get_db
from datetime import date
from pymysql.err import IntegrityError
bp = Blueprint('repos', __name__)

@bp.route('/')
@login_required
def index():
    db = get_db()
    with db.cursor() as cursor:
        cursor.execute( "SELECT r.RID, r.RNAME, r.VISIBILITY, r.CREATED_ON, r.OWNER, u.UNAME " \
                        "FROM repos r " \
                        "JOIN users u " \
                        "ON u.UID = r.OWNER " \
                        "WHERE r.VISIBILITY = 'PUBLIC' OR r.OWNER = %s " \
                        "ORDER BY r.CREATED_ON DESC, r.RID DESC ",
                        (g.user['UID'],)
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

        elif not visibility or visibility.lower() not in ('public', 'private'):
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
            
            except IntegrityError:
                db.rollback()
                error = f"Repo {rname} already exists!"
        if error:
            flash(error)

    return render_template('repos/create.html')

def get_repo(rid, check_author=True):
    with get_db().cursor() as cursor:
        cursor.execute( "SELECT RID, r.RNAME, r.VISIBILITY, u.CREATED_ON, u.UID, u.UNAME " \
                        "FROM REPOS r " \
                        "JOIN USERS u " \
                        "ON r.OWNER = u.UID " \
                        "WHERE r.RID = (%s)",
                        (rid,)
                        )
        repo = cursor.fetchone()

    if repo is None:
        abort(404, f"repo id {rid} doesn't exist.")

    if check_author and repo['UID'] != g.user['UID']:
        abort(403)

    return repo

@bp.route('/<int:rid>/update', methods=('GET', 'POST'))
@login_required
def update(rid):
    repo = get_repo(rid)

    if request.method == 'POST':
        rname = request.form.get('rname', "").strip()
        visibility = request.form.get('visibility', "").strip()
        error = None

        if not rname:
            error = 'Repo name  is required!'

        elif not visibility or visibility.lower() not in('public', 'private'):
            error = 'Set the visibility (PUBLIC, PRIVATE)'

        
        if error is None:
            db = get_db()
            with db.cursor() as cursor:
                try:
                    affected = cursor.execute(" UPDATE REPOS " \
                                                "SET RNAME = %s, VISIBILITY = %s " \
                                                "WHERE RID = %s",
                                                (rname, visibility.upper(), rid))
                    if affected == 0:
                        flash("Repo not found!")
                    db.commit()
                    return redirect(url_for('repos.index'))

                except IntegrityError:
                    db.rollback()
                    error = f"Repo {rname} already exists!"
        if error:
            flash(error)
                    
    return render_template('repos/update.html', repo=repo)

@bp.route('/<int:rid>/delete', methods=('POST',))
@login_required
def delete(rid):
    get_repo(rid)
    db = get_db()

    with db.cursor() as cursor:
        affected = cursor.execute(" DELETE FROM REPOS " \
                        "WHERE RID = %s", (rid,))
        if affected == 0:
            flash("Repo not found!")
    db.commit()
    return redirect(url_for('repos.index'))

@bp.route('/<int:rid>/commits')
@login_required
def view_commits(rid):
    repo = get_repo(rid, check_author = False)

    if repo['VISIBILITY'] == 'PRIVATE' and repo['UID'] != g.user['UID']:
        abort(403)

    db = get_db()
    with db.cursor() as cursor:
        cursor.execute( "SELECT c.CID, c.MSG, c.COMMITED_ON, c.CREATED_BY, u.UNAME " \
                        "FROM commits c " \
                        "JOIN repos r " \
                        "ON c.REPO_ID = r.RID " \
                        "JOIN USERS U " \
                        "ON u.UID = c.CREATED_BY " \
                        "WHERE r.RID = %s "
                        "ORDER BY c.COMMITED_ON DESC, c.CID DESC",
                        (rid,)
                        )
        commits = cursor.fetchall()
    return render_template('repos/view_commits.html', repo=repo, commits = commits)

@bp.route('/<int:rid>/commits/create', methods=('GET', 'POST'))
@login_required
def create_commit(rid):
    repo = get_repo(rid, check_author = False)
    if(repo['VISIBILITY'] == 'PRIVATE' and repo['UID'] != g.user['UID']):
        abort(403)

    if request.method == 'POST':
        msg = request.form.get('msg', "").strip()
        error = None

        if not msg:
            error = 'Add a message'

        if error is None:
            created_on = date.today().strftime("%Y-%m-%d")
            db = get_db()
            with db.cursor() as cursor:
                cursor.execute( "INSERT INTO COMMITS ( MSG, COMMITED_ON, CREATED_BY, REPO_ID) " \
                                "VALUES (%s, %s, %s, %s)", ( msg, created_on, g.user['UID'], rid ))
                db.commit()
                return redirect(url_for('repos.view_commits', rid = rid))
        flash(error)

    return render_template('repos/create_commit.html', repo = repo)

@bp.route('/<int:rid>/commits/<int:cid>/update', methods=('GET', 'POST'))
@login_required
def update_commit(rid, cid):
    repo = get_repo(rid)
    db = get_db()

    with db.cursor() as cursor:
        cursor.execute(
            "SELECT CID, MSG, CREATED_BY FROM COMMITS WHERE CID = %s AND REPO_ID = %s",
            (cid, rid),
        )
        commit = cursor.fetchone()

    if commit is None:
        abort(404)

    if request.method == 'POST':
        msg = request.form.get('msg', "").strip()
        error = None

        if not msg:
            error = 'Message is required!'
            flash(error)
        
        if error is None:
            
            with db.cursor() as cursor:
                affected = cursor.execute(" UPDATE COMMITS " \
                                            "SET MSG = %s " \
                                            "WHERE REPO_ID = %s AND CID = %s ",
                                            (msg, rid, cid))
                db.commit()
                if affected == 0:
                    flash('Commit not found!')

                return redirect(url_for('repos.view_commits', rid = rid))

    return render_template('repos/update_commits.html', repo=repo, commit = commit)

@bp.route('/<int:rid>/commits/<int:cid>/delete', methods=('POST',))
@login_required
def delete_commit(rid, cid):
    repo = get_repo(rid)
    db = get_db()

    with db.cursor() as cursor:
        affected = cursor.execute(" DELETE FROM COMMITS " \
                        "WHERE CID = %s and REPO_ID = %s", (cid, rid))
        db.commit()
        if affected == 0:
                    flash("Commit not found!")
    return redirect(url_for('repos.view_commits', rid = rid))

