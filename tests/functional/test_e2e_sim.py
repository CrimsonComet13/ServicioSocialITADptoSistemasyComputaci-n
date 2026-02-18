import unittest
from tests.base_test import BaseTestCase
from app.models import User, Project, RequestStatus, ServiceRequest, ReporteBimestral
from app import db
from datetime import date

class TestE2ESimulation(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Setup Data
        self.admin = User(
            email='admin_e2e@test.com', 
            role='dept_chief', 
            full_name='Admin E2E', 
            department='Sistemas',
            control_number='ADMIN_E2E'
        )
        self.admin.set_password('pass')
        
        self.chief = User(
            email='chief_e2e@test.com', 
            role='lab_chief', 
            full_name='Chief E2E',
            control_number='CHIEF_E2E'
        )
        self.chief.set_password('pass')
        
        db.session.add_all([self.admin, self.chief])
        db.session.commit()
        
        self.project = Project(
            name="E2E Project", 
            description="Desc", 
            lab_chief_id=self.chief.id, 
            dept_chief_id=self.admin.id, 
            start_date=date.today(), 
            end_date=date.today()
        )
        db.session.add(self.project)
        db.session.commit()

    def test_full_student_journey(self):
        # 1. Create Student (Simulate Registration)
        student = User(
            email='student_e2e@test.com', 
            role='student', 
            full_name='Student E2E', 
            control_number='E2E0', 
            credits=80
        )
        student.set_password('pass')
        db.session.add(student)
        db.session.commit()
        
        # 2. Login & Apply
        self.client.post('/login', data={'username': 'E2E0', 'password': 'pass'}, follow_redirects=True)
        self.client.post(f'/apply/{self.project.id}', follow_redirects=True)
        
        # 3. Admin Approve
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'ADMIN_E2E', 'password': 'pass'}, follow_redirects=True)
        req = ServiceRequest.query.filter_by(student_id=student.id).first()
        self.client.post(f'/admin/approve/{req.id}', follow_redirects=True)
        
        # 4. Chief Accept
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'CHIEF_E2E', 'password': 'pass'}, follow_redirects=True)
        self.client.post(f'/lab/accept/{req.id}', follow_redirects=True)
        
        # 5. Submit Report 1
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'E2E0', 'password': 'pass'}, follow_redirects=True)
        
        # Construct form data
        data = {
            'numero_reporte': '1',
            'horas_b': '168',
            'inicio': str(date.today()),
            'fin': str(date.today()),
            'obs_est': 'Test Report 1'
        }
        # Add activities and auto-eval
        for i in range(1, 9):
            data[f'actividad_{i}'] = f'Activity {i}'
            data[f'auto_{i}'] = '4'
            
        resp = self.client.post('/student/new-report', data=data, follow_redirects=True)
        self.assertIn(b'exitosamente', resp.data)
        
        # Verify DB
        report = ReporteBimestral.query.filter_by(service_request_id=req.id, numero_reporte=1).first()
        self.assertIsNotNone(report)
        self.assertEqual(report.estado, 'Pendiente')
        self.assertEqual(report.horas_bimestre, 168)
