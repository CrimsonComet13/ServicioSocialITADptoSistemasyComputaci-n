from app import create_app, db
from app.models import User, Project, Role
from datetime import date
from sqlalchemy import text

app = create_app()

def reset_and_seed():
    with app.app_context():
        # 1. Limpieza de tablas
        print("Deshabilitando comprobación de claves foráneas...")
        db.session.execute(text('SET FOREIGN_KEY_CHECKS = 0'))
        db.session.commit()
        print("Eliminando tablas antiguas en MySQL...")
        db.drop_all()
        print("Creando tablas nuevas con la estructura actualizada...")
        db.create_all()
        db.session.execute(text('SET FOREIGN_KEY_CHECKS = 1'))
        db.session.commit()
        
        # 2. Creación de Usuarios (con los nuevos campos del modelo)
        print("Insertando usuarios de prueba...")
        
        # Jefe de Departamento (Titular para la solicitud)
        dept_chief = User(
            control_number="ADMIN01",
            full_name="M.C. JOSÉ LUIS GIL VÁZQUEZ",
            role=Role.DEPT_CHIEF,
            email="direccion@aguascalientes.tecnm.mx"
        )
        dept_chief.set_password("admin123")
        
        # Jefe de Laboratorio (Responsable del programa)
        lab_chief = User(
            control_number="DOCENTE01",
            full_name="ING. RESPONSABLE DE PROYECTO",
            role=Role.LAB_CHIEF,
            email="responsable@aguascalientes.tecnm.mx"
        )
        lab_chief.set_password("docente123")
        
        # Estudiante (Llenado completo para el documento oficial)
        student = User(
            control_number="19150001",
            full_name="JUAN PÉREZ GARCÍA",
            first_name="JUAN",
            last_name_paterno="PÉREZ",
            last_name_materno="GARCÍA",
            gender="MASCULINO",
            phone="4491234567",
            email="l19150001@aguascalientes.tecnm.mx",
            address="AV. ADOLFO LÓPEZ MATEOS #1801 OTE.",
            role=Role.STUDENT,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=8,
            credits=210
        )
        student.set_password("alumno123")
        
        db.session.add_all([dept_chief, lab_chief, student])
        db.session.commit() # Guardamos para obtener el ID del jefe de lab
        
        # 3. Creación del Proyecto de Prueba (con fechas para el Word)
        print("Insertando proyecto de prueba...")
        project = Project(
            name="SISTEMA DE GESTIÓN PARA EL SERVICIO SOCIAL",
            description="Desarrollo de una plataforma web para automatizar solicitudes.",
            objectives="Optimizar el tiempo de respuesta y generación de documentos.",
            activities="Diseño de base de datos\nMaquetación de interfaces\nGeneración dinámica de documentos Word",
            start_date=date(2025, 2, 1), # Se usará en {{fech-inicio}}
            end_date=date(2025, 8, 1),   # Se usará en {{fecha_fin}}
            quota_total=5,
            quota_current=0,
            project_type="Otros",
            lab_chief_id=lab_chief.id,
            is_active=True
        )
        
        db.session.add(project)
        db.session.commit()
        
        print("\n¡ÉXITO!")
        print("Base de datos recreada con éxito.")
        print("Usuario Estudiante: 19150001 / alumno123")

if __name__ == '__main__':
    reset_and_seed()