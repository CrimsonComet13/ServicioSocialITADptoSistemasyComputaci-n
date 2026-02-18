import unittest
from tests.base_test import BaseTestCase
from app.models import User

class TestUserModel(BaseTestCase):
    def test_create_user(self):
        user = User(
            email='test@test.com',
            role='student',
            full_name='Test User',
            control_number='12345'
        )
        user.set_password('password')
        
        self.assertEqual(user.email, 'test@test.com')
        self.assertEqual(user.role, 'student')
        self.assertTrue(user.check_password('password'))
        self.assertFalse(user.check_password('wrong_password'))
        
    def test_user_representation(self):
        # Determine if there is __repr__ or similar, if not, skip
        pass
