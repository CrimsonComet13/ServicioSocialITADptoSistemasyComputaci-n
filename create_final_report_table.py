from app import create_app, db
from app.models import ReporteFinal

app = create_app()

with app.app_context():
    # Esto creará SOLO las tablas que no existan. 
    # Como ReporteFinal es nueva, la creará.
    # No afectará a las existentes.
    db.create_all()
    print("Base de datos actualizada: Tabla 'reportes_finales' creada.")
