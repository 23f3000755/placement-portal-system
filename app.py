import os
from flask import Flask
from application.database import db
from application.models import *

app = None

basedir = os.path.abspath(os.path.dirname(__file__))

def create_app():
    app = Flask(__name__)
    #secret key for sessions and flash messages
    app.secret_key = 'placement_portal_secret'
    app.debug = True
    #to always create the database in instance folder
    app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(basedir, "instance", "placement.sqlite3")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    db.init_app(app)
    app.app_context().push()
    return app

app = create_app()
from application.controllers import *


if __name__ == "__main__":
    #creates tables and seed admin user
    with app.app_context():
        db.create_all()
        #creates admin if not exists
        if not User.query.filter_by(username='admin').first():
            admin_user = User(username='admin', password='admin', type='admin')
            db.session.add(admin_user)
            db.session.commit()
            print("Admin done, username: admin, Password: admin")

    app.run()
