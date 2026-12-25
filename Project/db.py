import click
from flask import g, current_app
import pymysql
from dotenv import load_dotenv
import os

load_dotenv()

#Return a connection to the database
def get_db():
    if 'db' not in g: #g stores objects that might be accessed multiple times, reuses an existing connection if called twice on same request
        g.db = pymysql.connect(
            host = os.environ['DB_HOST'],
            port = int(os.getenv('DB_PORT', 3306)),
            user =os.environ['DB_USER'],
            password = os.environ['DB_PASSWORD'],
            database = os.environ['DB_NAME'],
            cursorclass = pymysql.cursors.DictCursor
        )
    return g.db

#Closes the connection
def close_db(e=None):
    db = g.pop('db', None)

    if db is not None:
        db.close()

def init_db():
    db = get_db()

    with current_app.open_resource('schema.sql') as f:
        schema = f.read().decode('utf-8')

        #Split each create statement on ';' and run seperately
        create_statements = []
        for query in schema.split(';'):
            if query.strip():
                create_statements.append(query.strip())

        with db.cursor() as cursor:
            for statement in create_statements:
                cursor.execute(statement)
        db.commit()

@click.command('init-db') #Creates init-db that flask can use to call init_db()
def init_db_command():
    init_db()
    click.echo('Initialized the database')

def init_app(app):
    app.teardown_appcontext(close_db) # calls close_db() after a response
    app.cli.add_command(init_db_command)