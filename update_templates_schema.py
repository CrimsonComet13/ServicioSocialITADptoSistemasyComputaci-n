from app import create_app, db
from sqlalchemy import text

app = create_app()

def add_column_if_not_exists(connection, table_name, column_name, column_def):
    check_sql = text(f"""
        SELECT COUNT(*) 
        FROM information_schema.COLUMNS 
        WHERE TABLE_SCHEMA = DATABASE() 
        AND TABLE_NAME = '{table_name}' 
        AND COLUMN_NAME = '{column_name}';
    """)
    
    result = connection.execute(check_sql).scalar()
    
    if result == 0:
        print(f"Agregando columna '{column_name}' a '{table_name}'...")
        try:
            connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_def};"))
            print("OK.")
        except Exception as e:
            print(f"Error: {e}")
    else:
        print(f"Columna '{column_name}' en '{table_name}' ya existe.")

def update_schema():
    with app.app_context():
        print("Iniciando actualización de esquema para templates...")
        try:
            with db.engine.connect() as connection:
                # 1. ServiceRequest columns
                add_column_if_not_exists(connection, 'service_requests', 'solicitud_template', 'VARCHAR(255) NULL')
                add_column_if_not_exists(connection, 'service_requests', 'aceptacion_template', 'VARCHAR(255) NULL')
                
                # 2. ReporteBimestral column
                add_column_if_not_exists(connection, 'reportes_bimestrales', 'template_filename', 'VARCHAR(255) NULL')
                
                # 3. ReporteFinal column
                add_column_if_not_exists(connection, 'reportes_finales', 'template_filename', 'VARCHAR(255) NULL')
                
                connection.commit()
                print("Actualización completada.")
        except Exception as e:
            print(f"Error general de conexión o ejecución: {e}")

if __name__ == "__main__":
    update_schema()
