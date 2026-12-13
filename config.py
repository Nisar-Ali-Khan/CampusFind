
from flask_mysqldb import MySQL
import os

mysql = MySQL()

def configure_database(app):
    app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
    app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
    app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', '')
    app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'campusfind')
    app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

    mysql.init_app(app)
