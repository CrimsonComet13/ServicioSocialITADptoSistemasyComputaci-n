from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("--- CONVERTING ROLE TO VARCHAR ---")
    try:
        # Update the column to match models.py definition (String(50))
        sql = "ALTER TABLE users MODIFY COLUMN role VARCHAR(50) NOT NULL"
        
        db.session.execute(text(sql))
        db.session.commit()
        print("Table 'users' altered: role is now VARCHAR(50).")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error: {e}")
