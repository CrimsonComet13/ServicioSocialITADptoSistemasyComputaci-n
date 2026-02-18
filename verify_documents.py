import unittest
import os
from datetime import datetime
from app import create_app, db
from app.models import User, Role, Project, ServiceRequest, RequestStatus, ReporteBimestral, ReporteFinal
from app.utils import (
    OficioPresentacionGenerator, 
    CartaAceptacionGenerator, 
    CartaTerminacionGenerator, 
    ReporteBimestralGenerator, 
    ReporteFinalGenerator
)
from docx import Document

class TestDocumentGeneration(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
        self.template_dir = os.path.join(os.getcwd(), 'app', 'static', 'templates')
        self.output_dir = os.path.join(os.getcwd(), 'test_outputs')
        if not os.path.exists(self.output_dir):
            os.makedirs(self.output_dir)

        with self.app.app_context():
            db.create_all()
            self.create_test_data()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            try:
                db.drop_all()
            except:
                pass

    def create_test_data(self):
        try:
            import time
            unique_id = int(time.time() * 1000)

            # Admin/Dept Chief
            admin = User(
                full_name='Jefe Departamento', 
                email=f'admin_{unique_id}@test.com', 
                control_number=f'ADMIN{unique_id}', 
                role=Role.DEPT_CHIEF.value, 
                department='Sistemas', 
                is_active=True
            )
            admin.set_password('password')
            db.session.add(admin)
            db.session.commit()
            db.session.refresh(admin)

            # Student
            student = User(
                full_name='Juan Perez', 
                first_name='Juan',
                last_name_paterno='Perez',
                last_name_materno='Lopez',
                control_number=f'2024{unique_id}', 
                role=Role.STUDENT.value, 
                career='Ing. Sistemas',
                semester=9,
                address='Calle Falsa 123',
                phone='4491234567',
                email=f'student_{unique_id}@test.com',
                gender='Masculino',
                municipality='Aguascalientes',
                state='Aguascalientes',
                is_active=True
            )
            student.set_password('password')
            db.session.add(student)
            
            # Project
            project = Project(
                name='Sistema de Gestion de Servicio Social', 
                description='Desarrollo de sistema web',
                objectives='Automatizar procesos',
                activities='Programacion, Pruebas, Documentacion',
                start_date=datetime(2024, 1, 1).date(),
                end_date=datetime(2024, 6, 30).date(),
                project_type='Interno',
                quota_total=5, 
                manager=admin,
                is_active=True
            )
            db.session.add(project)
            db.session.commit()
            db.session.refresh(project)

            # Service Request
            req = ServiceRequest(
                student=student, 
                project=project, 
                status=RequestStatus.EN_PROCESO
            )
            db.session.add(req)
            db.session.commit()
            db.session.refresh(req)

            self.student_id = student.id
            self.project_id = project.id
            self.req_id = req.id
            self.admin_id = admin.id

        except Exception as e:
            print(f"Error creating test data: {e}")
            raise e

    def test_oficio_presentacion(self):
        with self.app.app_context():
            student = User.query.get(self.student_id)
            project = Project.query.get(self.project_id)
            
            template_path = os.path.join(self.template_dir, 'Oficio_Presentacion.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return
                
            stream = OficioPresentacionGenerator.generar_docx(student, project, template_path)
            output_path = os.path.join(self.output_dir, 'Test_Oficio_Presentacion.docx')
            with open(output_path, 'wb') as f:
                f.write(stream.read())
            print(f"Generated: {output_path}")

    def test_carta_aceptacion(self):
        with self.app.app_context():
            student = User.query.get(self.student_id)
            project = Project.query.get(self.project_id)

            template_path = os.path.join(self.template_dir, 'Carta_Aceptacion.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return

            stream = CartaAceptacionGenerator.generar_docx(student, project, template_path)
            output_path = os.path.join(self.output_dir, 'Test_Carta_Aceptacion.docx')
            with open(output_path, 'wb') as f:
                f.write(stream.read())
            print(f"Generated: {output_path}")

    def test_carta_terminacion(self):
        with self.app.app_context():
            student = User.query.get(self.student_id)
            project = Project.query.get(self.project_id)

            template_path = os.path.join(self.template_dir, 'Carta_Terminacion.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return

            stream = CartaTerminacionGenerator.generar_docx(student, project, template_path)
            output_path = os.path.join(self.output_dir, 'Test_Carta_Terminacion.docx')
            with open(output_path, 'wb') as f:
                f.write(stream.read())
            print(f"Generated: {output_path}")

    def test_reporte_bimestral(self):
        with self.app.app_context():
            req = ServiceRequest.query.get(self.req_id)
            
            template_path = os.path.join(self.template_dir, 'reporte_bimestral.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return

            reporte = ReporteBimestral(
                service_request=req,
                numero_reporte=1,
                fecha_inicio=datetime(2024, 1, 1).date(),
                fecha_fin=datetime(2024, 2, 29).date(),
                horas_bimestre=80,
                horas_acumuladas=80,
                actividades="Desarrollo del backend|Diseño de base de datos|Pruebas unitarias",
                observaciones_est="Todo bien",
                observaciones_resp="Excelente trabajo",
                auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4,
                auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
                eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=4,
                eval_resp_5=4, eval_resp_6=4, eval_resp_7=4
            )
            
            stream = ReporteBimestralGenerator.generar_docx(reporte, template_path)
            output_path = os.path.join(self.output_dir, 'Test_Reporte_Bimestral.docx')
            with open(output_path, 'wb') as f:
                f.write(stream.read())
            print(f"Generated: {output_path}")

    def test_reporte_final(self):
        with self.app.app_context():
            req = ServiceRequest.query.get(self.req_id)

            template_path = os.path.join(self.template_dir, 'Reporte_Final.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return

            reporte = ReporteFinal(
                service_request=req,
                presentacion="Presentacion del proyecto...",
                actividades='[{"desc": "Actividad 1", "logro": "Logro 1", "evid": "Evidencia 1"}]',
                aprendizaje='["Aprendizaje 1", "Aprendizaje 2"]',
                beneficio='["Beneficio 1"]',
                conocimientos='["Conocimiento 1"]',
                calificacion_final=95.0,
                observaciones_resp="Buen desempeño",
                auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4,
                auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
                eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=4,
                eval_resp_5=4, eval_resp_6=4, eval_resp_7=4
            )
            
            stream = ReporteFinalGenerator.generar_docx(reporte, template_path)
            output_path = os.path.join(self.output_dir, 'Test_Reporte_Final.docx')
            with open(output_path, 'wb') as f:
                f.write(stream.read())
            print(f"Generated: {output_path}")

    def test_solicitud_manual(self):
        with self.app.app_context():
            student = User.query.get(self.student_id)
            project = Project.query.get(self.project_id)

            template_path = os.path.join(self.template_dir, 'oficio_solicitud.docx')
            if not os.path.exists(template_path):
                print(f"SKIPPING: Template not found: {template_path}")
                return
                
            doc = Document(template_path)
            reemplazos = {
                "{{paterno}}": (student.last_name_paterno or "").upper(),
                "{{materno}}": (student.last_name_materno or "").upper(),
                "{{nombres}}": (student.first_name or "").upper(),
                "{{email}}": (student.email or ""),
                "{{programa}}": (project.name or "").upper(),
            }
            
            for p in doc.paragraphs:
                for key, val in reemplazos.items():
                    if key in p.text:
                        p.text = p.text.replace(key, val)
                        
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        for p in cell.paragraphs:
                            for key, val in reemplazos.items():
                                if key in p.text:
                                    p.text = p.text.replace(key, val)
                                    
            output_path = os.path.join(self.output_dir, 'Test_Solicitud.docx')
            doc.save(output_path)
            print(f"Generated: {output_path}")

if __name__ == '__main__':
    unittest.main()
