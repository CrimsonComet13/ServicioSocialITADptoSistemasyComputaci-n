from app import create_app, db
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

app = create_app()

def update_db():
    with app.app_context():
        # 1. Crear tabla laboratories
        print("Verificando tabla 'laboratories'...")
        try:
            with db.engine.connect() as connection:
                # Syntax compatible con MySQL
                connection.execute(text("""
                    CREATE TABLE IF NOT EXISTS laboratories (
                        id INT AUTO_INCREMENT PRIMARY KEY,
                        name VARCHAR(150) NOT NULL,
                        location VARCHAR(200),
                        description TEXT
                    ) ENGINE=InnoDB CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
                """))
                connection.commit()
                print("Tabla 'laboratories' verificada/creada.")
        except Exception as e:
            print(f"Error al crear tabla laboratories: {e}")

        # 2. Agregar columna lab_id a users
        print("Verificando columna 'lab_id' en 'users'...")
        try:
            with db.engine.connect() as connection:
                # Comprobar si existe la columna en MySQL
                check_col = text("""
                    SELECT COUNT(*) 
                    FROM information_schema.COLUMNS 
                    WHERE TABLE_SCHEMA = DATABASE() 
                    AND TABLE_NAME = 'users' 
                    AND COLUMN_NAME = 'lab_id';
                """)
                
                result = connection.execute(check_col).scalar()
                
                if result == 0:
                    print("La columna no existe. Agregando 'lab_id'...")
                    # Agregar columna
                    connection.execute(text("ALTER TABLE users ADD COLUMN lab_id INT NULL;"))
                    # Agregar FK
                    try:
                        connection.execute(text("ALTER TABLE users ADD CONSTRAINT fk_user_lab FOREIGN KEY (lab_id) REFERENCES laboratories(id);"))
                        print("Foreign Key creada.")
                    except Exception as e:
                        print(f"Nota: No se pudo crear FK (tal vez ya existe o indices incompatibles): {e}")

                    connection.commit()
                    print("Columna 'lab_id' agregada exitosamente.")
                else:
                    print("La columna 'lab_id' ya existe.")
                    
        except Exception as e:
            print(f"Error al alterar tabla users: {e}")

if __name__ == "__main__":
    update_db()
