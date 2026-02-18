from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    try:
        # Try to connect and execute simple query
        db.session.execute(text("SELECT 1"))
        print("Connection Successful!")
        
        # Check if users exist (from seed)
        result = db.session.execute(text("SELECT count(*) FROM users"))
        count = result.scalar()
        print(f"User count: {count}")
        
    except Exception as e:
        print(f"Connection Failed: {e}")
