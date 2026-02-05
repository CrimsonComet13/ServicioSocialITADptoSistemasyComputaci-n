from app import create_app, db
from app.models import User, Role
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("--- FIXING SUPER ADMIN ROLE ---")
    
    # 1. Update using raw SQL to ensure the string is stored
    try:
        # Forzamos el valor 'sys_admin' en la columna role
        db.session.execute(text("UPDATE users SET role = 'sys_admin' WHERE control_number = 'SuperAdmin1'"))
        db.session.commit()
        print("Database updated manually via SQL.")
    except Exception as e:
        db.session.rollback()
        print(f"SQL update failed: {e}")

    # 2. Verify
    try:
        result = db.session.execute(text("SELECT control_number, role FROM users WHERE control_number = 'SuperAdmin1'"))
        for row in result:
            print(f"VERIFICATION RAW ROW: {row}")
            
        # Verify ORM mapping works
        user = User.query.filter_by(control_number='SuperAdmin1').first()
        if user:
            print(f"ORM Role Check: {user.role}")
    except Exception as e:
        print(f"Verification failed: {e}")
