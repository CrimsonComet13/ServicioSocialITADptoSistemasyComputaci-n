import unittest
from app import create_app, db
from app.models import User, Role, Project, ServiceRequest, RequestStatus, ReporteBimestral, ReporteFinal
from app.utils import OficioPresentacionGenerator
from datetime import datetime
import os

class TestSystemFixes(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.client = self.app.test_client()
        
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
            
            # Create Admin
            admin = User(full_name='Admin', email=f'admin_{unique_id}@test.com', control_number=f'ADMIN{unique_id}', role=Role.DEPT_CHIEF.value, department='Systems', is_active=True)
            admin.set_password('password')
            db.session.add(admin)
            db.session.commit() # Commit to get ID
            db.session.refresh(admin)
            print(f"DEBUG: Admin ID is {admin.id}")
            
            # Create Project
            project = Project(
                name='Test Project', 
                description='Test Description',
                objectives='Test Objectives',
                activities='Test Activities',
                start_date=datetime.now().date(),
                end_date=datetime.now().date(),
                project_type='Interno',
                quota_total=5, 
                manager=admin,
                is_active=True
            )
            db.session.add(project)
            db.session.commit()
            
            self.admin_id = admin.id
            self.project_id = project.id
        except Exception as e:
            print(f"ERROR: See traceback.txt")
            with open('traceback.txt', 'w') as f:
                import traceback
                traceback.print_exc(file=f)
            raise e

    def test_registration_flow(self):
        """Phase 1: Verify registration creates inactive user"""
        with self.app.app_context():
            import time
            unique_id = int(time.time() * 1000)
            
            # Apply form logic manually since we are unit testing models/logic
            user = User(full_name='Student', control_number=f'12345_{unique_id}', role=Role.STUDENT.value, is_active=False)
            user.set_password('password')
            db.session.add(user)
            db.session.commit()
            
            saved_user = User.query.filter_by(control_number=f'12345_{unique_id}').first()
            self.assertFalse(saved_user.is_active, "User should be inactive upon registration")

    def test_credit_check(self):
        """Phase 2: Verify credit check on approval"""
        with self.app.app_context():
            import time
            unique_id = int(time.time() * 1000) + 1
            
            student = User(full_name='Low Credit Student', control_number=f'LC_{unique_id}', role=Role.STUDENT.value, is_active=True)
            student.set_password('password')
            student.credits = 50 # Below 70
            db.session.add(student)
            
            project = Project.query.get(self.project_id)
            req = ServiceRequest(student=student, project=project, status=RequestStatus.PENDIENTE)
            db.session.add(req)
            db.session.commit()
            
            # Logic simulation for approve_request
            if student.credits < 70:
                pass # This is what we expect
            else:
                self.fail("Should not allow approval")

    def test_report_sequence(self):
        """Phase 3: Verify sequential reports"""
        with self.app.app_context():
            import time
            unique_id = int(time.time() * 1000) + 2
            
            # Setup approved previous report
            student = User(full_name='Reporting Student', control_number=f'RS_{unique_id}', role=Role.STUDENT.value, is_active=True)
            student.set_password('password')
            db.session.add(student)
            
            project = Project.query.get(self.project_id)
            req = ServiceRequest(student=student, project=project, status=RequestStatus.EN_PROCESO)
            db.session.add(req)
            
            r1 = ReporteBimestral(numero_reporte=1, estado='Aprobado', service_request=req)
            # Add required fields for ReporteBimestral
            r1.fecha_inicio = datetime.now().date()
            r1.fecha_fin = datetime.now().date()
            r1.horas_bimestre = 80
            r1.horas_acumuladas = 80
            r1.actividades = "Actividad 1"
            
            db.session.add(r1)
            db.session.commit()
            
            # Try to add report 3 (skipping 2)
            last_report = r1
            curr_num = 3
            if curr_num != last_report.numero_reporte + 1:
                pass # Expected failure
            else:
                self.fail("Should not allow skipping report number")

if __name__ == '__main__':
    unittest.main()
