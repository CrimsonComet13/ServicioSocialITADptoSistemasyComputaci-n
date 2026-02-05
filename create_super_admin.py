from app import create_app, db
from app.models import User, Role
import sys

def create_super_admin():
    app = create_app()
    with app.app_context():
        print("--- CREAR SUPER USUARIO ---")
        
        # Verificar si ya existen argumentos
        if len(sys.argv) == 3:
            control_number = sys.argv[1]
            password = sys.argv[2]
            full_name = "ADMINISTRADOR GENERAL"
        else:
            control_number = input("Usuario (No. Control / ID): ")
            full_name = input("Nombre Completo: ").upper()
            password = input("Contraseña: ")

        # Verificar si ya existe
        existing = User.query.filter_by(control_number=control_number).first()
        if existing:
            print(f"ERROR: El usuario {control_number} ya existe.")
            return

        user = User(
            control_number=control_number,
            full_name=full_name,
            role=Role.SUPER_ADMIN.value,
        )
        user.set_password(password)
        
        try:
            db.session.add(user)
            db.session.commit()
            print(f"\n¡ÉXITO! Super Admin '{full_name}' creado correctamente.")
            print(f"Usuario: {control_number}")
        except Exception as e:
            db.session.rollback()
            print(f"ERROR: {e}")

if __name__ == "__main__":
    create_super_admin()
