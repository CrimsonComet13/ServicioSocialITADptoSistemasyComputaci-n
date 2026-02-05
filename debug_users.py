import sys
import os

# Add the current directory to the path so we can import app logic
sys.path.append(os.getcwd())

from app import create_app,db
from app.models import User

app = create_app()

with app.app_context():
    users = User.query.all()
    print(f"Total users found: {len(users)}")
    print("-" * 60)
    print(f"{'ID':<5} | {'Control No':<15} | {'Role':<15} | {'Name'}")
    print("-" * 60)
    for u in users:
        print(f"{u.id:<5} | {u.control_number:<15} | {u.role:<15} | {u.full_name}")
