import unittest
from app import create_app, db

from config import Config

import os
class TestConfig(Config):
    TESTING = True
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    SQLALCHEMY_DATABASE_URI = 'sqlite:///' + os.path.join(BASE_DIR, 'test.db')
    WTF_CSRF_ENABLED = False
    SERVER_NAME = 'localhost'

class BaseTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app(TestConfig)
        
        self.client = self.app.test_client()
        self.app_context = self.app.app_context()
        self.app_context.push()

        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()
        
        import os
        if os.path.exists('test.db'):
            try:
                os.remove('test.db')
            except PermissionError:
                pass # File might be locked, harmless for next test if overwritten or handled by overwrite logic

