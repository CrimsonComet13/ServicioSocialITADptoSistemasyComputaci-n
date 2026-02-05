from app import create_app, db
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("--- FIXING MYSQL ENUM ---")
    try:
        # 1. Inspect current definition (optional, hard to parse in raw SQL check)
        
        # 2. Alter Table to add 'sys_admin' to ENUM
        # Note: We must list ALL existing values plus the new one.
        # Original: 'student', 'lab_chief', 'dept_chief'
        # New: 'student', 'lab_chief', 'dept_chief', 'sys_admin'
        
        sql = "ALTER TABLE users MODIFY COLUMN role ENUM('student', 'lab_chief', 'dept_chief', 'sys_admin', 'super_admin') NOT NULL"
        # I included 'super_admin' just in case we revert, but 'sys_admin' is the target.
        
        db.session.execute(text(sql))
        db.session.commit()
        print("Table altered successfully.")
        
        # 3. Update the user
        db.session.execute(text("UPDATE users SET role = 'sys_admin' WHERE control_number = 'SuperAdmin1'"))
        db.session.commit()
        print("User updated successfully.")
        
    except Exception as e:
        db.session.rollback()
        print(f"Error: {e}")
