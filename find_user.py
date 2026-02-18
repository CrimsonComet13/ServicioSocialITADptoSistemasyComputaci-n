
from app import create_app
from app.models import User

app = create_app()

with app.app_context():
    nc = "TEST1771359956608"
    user = User.query.filter_by(control_number=nc).first()
    
    if user:
        print(f"FOUND: User {user.full_name} (ID: {user.id})")
        print(f"Control Number: {user.control_number}")
        print(f"Email: {user.email}")
        print(f"Role: {user.role}")
    else:
        print(f"User with control number {nc} NOT FOUND.")
