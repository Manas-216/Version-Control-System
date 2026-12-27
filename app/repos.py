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

@bp.route('/<int:rid>/issues')
@login_required
def view_issues(rid):
    repo = get_repo(rid, check_author=False)
    if repo['VISIBILITY'] == 'PRIVATE' and repo['UID'] != g.user['UID']:
        abort(403)

    status_filter = request.args.get('status', '').upper()
    db = get_db()
    with db.cursor() as cursor:
        sql = (
            "SELECT i.ISSUE_ID, i.REPO_ID, i.TITLE, i.STATUS, i.CREATED_ON, "
            "i.CREATED_BY, u.UNAME, "
            "ROW_NUMBER() OVER (PARTITION BY i.REPO_ID ORDER BY i.ISSUE_ID ASC) AS ISSUE_NUM "
            "FROM ISSUES i "
            "JOIN USERS u ON u.UID = i.CREATED_BY "
            "WHERE i.REPO_ID = %s "
        )
        params = [rid]
        if status_filter in ('SOLVED', 'UNSOLVED'):
            sql += "AND i.STATUS = %s "
            params.append(status_filter)
        sql += "ORDER BY i.CREATED_ON DESC, i.ISSUE_ID DESC"

        cursor.execute(sql, tuple(params))
        issues = cursor.fetchall()

    return render_template(
        'repos/view_issues.html',
        repo=repo,
        issues=issues,
        status_filter=status_filter,
    )


@bp.route('/<int:rid>/issues/create', methods=('GET', 'POST'))
@login_required
def create_issue(rid):
    repo = get_repo(rid, check_author=False)
    if repo['VISIBILITY'] == 'PRIVATE' and repo['UID'] != g.user['UID']:
        abort(403)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        error = 'Title is required.' if not title else None

        if error is None:
            created_on = date.today().strftime('%Y-%m-%d')
            db = get_db()
            with db.cursor() as cursor:
                cursor.execute(
                    "INSERT INTO ISSUES (TITLE, STATUS, CREATED_ON, CREATED_BY, REPO_ID) "
                    "VALUES (%s, 'UNSOLVED', %s, %s, %s)",
                    (title, created_on, g.user['UID'], rid),
                )
            db.commit()
            return redirect(url_for('repos.view_issues', rid=rid))

        flash(error)

    return render_template('repos/create_issue.html', repo=repo)


@bp.route('/<int:rid>/issues/<int:issue_id>/update', methods=('GET', 'POST'))
@login_required
def update_issue(rid, issue_id):
    repo = get_repo(rid)
    db = get_db()

    with db.cursor() as cursor:
        cursor.execute(
            "SELECT ISSUE_ID, REPO_ID, TITLE, STATUS, CREATED_BY "
            "FROM ISSUES WHERE ISSUE_ID = %s AND REPO_ID = %s",
            (issue_id, rid),
        )
        issue = cursor.fetchone()

    if issue is None:
        abort(404)

    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        status = request.form.get('status', 'UNSOLVED').upper()
        error = None

        if not title:
            error = 'Title is required.'
        elif status not in ('SOLVED', 'UNSOLVED'):
            error = 'Invalid status.'

        if error is None:
            with db.cursor() as cursor:
                affected = cursor.execute(
                    "UPDATE ISSUES SET TITLE = %s, STATUS = %s "
                    "WHERE ISSUE_ID = %s AND REPO_ID = %s",
                    (title, status, issue_id, rid),
                )
            db.commit()
            if affected == 0:
                flash('Issue not found!')
            return redirect(url_for('repos.view_issues', rid=rid))

        flash(error)

    return render_template('repos/update_issue.html', repo=repo, issue=issue)


@bp.route('/<int:rid>/issues/<int:issue_id>/delete', methods=('POST',))
@login_required
def delete_issue(rid, issue_id):
    get_repo(rid)
    db = get_db()

    with db.cursor() as cursor:
        affected = cursor.execute(
            "DELETE FROM ISSUES WHERE ISSUE_ID = %s AND REPO_ID = %s",
            (issue_id, rid),
        )
    db.commit()
    if affected == 0:
        flash('Issue not found!')
    return redirect(url_for('repos.view_issues', rid=rid))