from app import create_app, db
from app.models import User
from sqlalchemy import text

app = create_app()

with app.app_context():
    print("--- INSPECTING DATABASE ---")
    
    # Raw SQL query to see stored values bypassing SQLAlchemy Enum mapping
    try:
        result = db.session.execute(text("SELECT control_number, role, full_name FROM users WHERE control_number = 'SuperAdmin1'"))
        for row in result:
            print(f"RAW ROW: {row}")
    except Exception as e:
        print(f"Raw query failed: {e}")

    # SQLAlchemy query
    try:
        user = User.query.filter_by(control_number='SuperAdmin1').first()
        if user:
            print(f"ORM User: {user.control_number}")
            print(f"ORM Role: {user.role} (Type: {type(user.role)})")
            if hasattr(user.role, 'value'):
                 print(f"ORM Role Value: {user.role.value}")
        else:
            print("User not found via ORM.")
    except Exception as e:
        print(f"ORM query failed: {e}")
