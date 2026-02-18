import unittest
from tests.base_test import BaseTestCase
from app.models import User, Project, RequestStatus, ServiceRequest
from app import db
from datetime import date

class TestFlow(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Setup Users
        # Student needs credits for approval check
        self.student = User(
            email='f_student@test.com', 
            role='student', 
            full_name='Flow Student', 
            control_number='F100', 
            credits=80
        )
        self.student.set_password('pass')
        
        self.lab_chief = User(
            email='f_chief@test.com', 
            role='lab_chief', 
            full_name='Flow Chief',
            control_number='F_CHIEF'
        )
        self.lab_chief.set_password('pass')
        
        # Using 'dept_chief' as the admin role name based on code
        self.admin = User(
            email='f_admin@test.com', 
            role='dept_chief', 
            full_name='Flow Admin', 
            department='Sistemas',
            control_number='F_ADMIN'
        ) 
        self.admin.set_password('pass')
        
        db.session.add_all([self.student, self.lab_chief, self.admin])
        db.session.commit()
        
        # Project
        self.project = Project(
            name="Flow Project", 
            description="desc", 
            lab_chief_id=self.lab_chief.id,
            dept_chief_id=self.admin.id,
            start_date=date.today(),
            end_date=date.today()
        )
        db.session.add(self.project)
        db.session.commit()

    def test_application_approval_flow(self):
        # 1. Student Login & Apply
        self.client.post('/login', data={'username': 'F100', 'password': 'pass'}, follow_redirects=True)
        
        # Apply route
        self.client.post(f'/apply/{self.project.id}', follow_redirects=True)
        
        req = ServiceRequest.query.filter_by(student_id=self.student.id).first()
        self.assertIsNotNone(req)
        self.assertEqual(req.status, RequestStatus.PENDIENTE)
        
        # 2. Admin Approve
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'F_ADMIN', 'password': 'pass'}, follow_redirects=True)
        
        # Route: /admin/approve/<request_id>
        resp = self.client.post(f'/admin/approve/{req.id}', follow_redirects=True)
        self.assertIn(b'aprobada', resp.data) # Flash message
        
        db.session.refresh(req)
        self.assertEqual(req.status, RequestStatus.APROBADA_DEPTO)

        # 3. Lab Chief Accept
        self.client.get('/logout')
        self.client.post('/login', data={'username': 'F_CHIEF', 'password': 'pass'}, follow_redirects=True)
        
        # Route: /lab/accept/<request_id>
        resp = self.client.post(f'/lab/accept/{req.id}', follow_redirects=True)
        self.assertIn(b'aceptado', resp.data)

        db.session.refresh(req)
        self.assertEqual(req.status, RequestStatus.EN_PROCESO)
