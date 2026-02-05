from app import create_app, db
from sqlalchemy import text
import sys

app = create_app()

with app.app_context():
    print("--- DIAGNOSIS START ---", flush=True)
    
    # 1. Print Schema
    try:
        result = db.session.execute(text("SELECT sql FROM sqlite_master WHERE type='table' AND name='users'"))
        for row in result:
            print(f"SCHEMA:\n{row[0]}", flush=True)
    except Exception as e:
        print(f"Schema query failed: {e}", flush=True)
        
    # 2. Test Update to Known Good
    target_user = 'SuperAdmin1'
    try:
        print(f"Attempting to set role = 'dept_chief' for {target_user}...", flush=True)
        db.session.execute(text(f"UPDATE users SET role = 'dept_chief' WHERE control_number = '{target_user}'"))
        db.session.commit()
        
        # Verify
        res = db.session.execute(text(f"SELECT role FROM users WHERE control_number = '{target_user}'")).scalar()
        print(f"Result after 'dept_chief': '{res}'", flush=True)
        
    except Exception as e:
        print(f"Update dept_chief failed: {e}", flush=True)

    # 3. Test Update to super_admin
    try:
        print(f"Attempting to set role = 'super_admin' for {target_user}...", flush=True)
        db.session.execute(text(f"UPDATE users SET role = 'super_admin' WHERE control_number = '{target_user}'"))
        db.session.commit()
        
        # Verify
        res = db.session.execute(text(f"SELECT role FROM users WHERE control_number = '{target_user}'")).scalar()
        print(f"Result after 'super_admin': '{res}'", flush=True)
        
    except Exception as e:
        print(f"Update super_admin failed: {e}", flush=True)
        
    print("--- DIAGNOSIS END ---", flush=True)
