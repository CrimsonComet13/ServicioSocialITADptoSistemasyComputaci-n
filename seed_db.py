print("Iniciando el proceso de seed...")
from app import create_app, db
from app.models import User, Project, Role
from datetime import date

app = create_app()

def seed():
    with app.app_context():
        # 1. Borrar y crear tablas limpias
        print("Eliminando tablas antiguas...")
        db.drop_all()
        print("Creando tablas nuevas...")
        db.create_all()
        
        # 2. Crear Usuarios Base
        print("Insertando usuarios...")
        
        # Jefe de Departamento (Titular)
        dept_chief = User(
            control_number="ADMIN01",
            full_name="M.C. JOSÉ LUIS GIL VÁZQUEZ",
            role=Role.DEPT_CHIEF,
            email="direccion@aguascalientes.tecnm.mx"
        )
        dept_chief.set_password("admin123")
        
        # Jefe de Laboratorio (Responsable del proyecto)
        lab_chief = User(
            control_number="DOCENTE01",
            full_name="ING. RESPONSABLE DE PRUEBA",
            role=Role.LAB_CHIEF,
            email="responsable@aguascalientes.tecnm.mx"
        )
        lab_chief.set_password("docente123")
        
        # Estudiante (Con todos los campos para el Word)
        student = User(
            control_number="19150001",
            full_name="JUAN PÉREZ GARCÍA",
            first_name="JUAN",
            last_name_paterno="PÉREZ",
            last_name_materno="GARCÍA",
            gender="MASCULINO",
            phone="4491234567",
            email="l19150001@aguascalientes.tecnm.mx",
            address="AV. TECNOLÓGICO #100, COL. CENTRO",
            role=Role.STUDENT,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=8,
            credits=210
        )
        student.set_password("alumno123")
        
        db.session.add_all([dept_chief, lab_chief, student])
        db.session.commit() # Commit para obtener IDs
        
        print("--- USUARIOS CREADOS ---")
        
        # 3. Crear un Proyecto de Prueba con fechas
        project = Project(
            name="DESARROLLO DE SISTEMA DE CONTROL ESCOLAR",
            description="Creación de módulos para gestión de servicio social.",
            objectives="Digitalizar los procesos de solicitud y reportes.",
            activities="Diseño de base de datos\nDesarrollo de interfaz\nPruebas unitarias",
            start_date=date(2025, 2, 1), # Fecha de Inicio
            end_date=date(2025, 8, 1),   # Fecha de Terminación
            quota_total=5,
            quota_current=0,
            lab_chief_id=lab_chief.id, 
            is_active=True
        )
        
        db.session.add(project)
        db.session.commit()
        print("--- PROYECTO DE PRUEBA CREADO ---")
        print("Proceso finalizado con éxito.")

if __name__ == '__main__':
    seed()