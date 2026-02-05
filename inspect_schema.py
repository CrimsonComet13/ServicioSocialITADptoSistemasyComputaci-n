from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("--- SCHEMA INSPECTION ---")
    try:
        result = db.session.execute(text("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"))
        for row in result:
            print(row[0])
    except Exception as e:
        print(f"Schema query failed: {e}")
