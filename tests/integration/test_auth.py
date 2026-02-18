import unittest
from tests.base_test import BaseTestCase
from app.models import User
from app import db

class TestAuth(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.user = User(
            email='auth@test.com', 
            role='student', 
            full_name='Test Auth', 
            control_number='AUTH01'
        )
        self.user.set_password('correct_password')
        db.session.add(self.user)
        db.session.commit()
        
    def test_login_success(self):
        response = self.client.post('/login', data={
            'username': 'AUTH01',
            'password': 'correct_password'
        }, follow_redirects=True)
        
        # Student dashboard H2 or content
        self.assertEqual(response.status_code, 200)
        # Check for something unique to the dashboard
        self.assertIn(b'Horas Acumuladas', response.data)
        
    def test_login_failure(self):
        response = self.client.post('/login', data={
            'email': 'auth@test.com',
            'password': 'wrong'
        }, follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        # Flash message check
        # "Correo o contraseña incorrectos" might be encoded differently
        # Usually checking for part of string is safer
        self.assertIn(b'incorrectos', response.data)

    def test_logout(self):
        # Login first
        self.client.post('/login', data={
            'email': 'auth@test.com',
            'password': 'correct_password'
        }, follow_redirects=True)
        
        # Logout
        response = self.client.get('/logout', follow_redirects=True)
        self.assertIn(b'Iniciar Sesion', response.data) # Login page title or header
