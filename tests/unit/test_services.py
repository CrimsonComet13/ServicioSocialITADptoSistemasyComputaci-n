import unittest
from tests.base_test import BaseTestCase
from app.services import get_student_progress
from app.models import User, ServiceRequest, ReporteBimestral, RequestStatus, Project
from app import db
from datetime import date

class TestServices(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Create a Lab Chief for projects
        self.lab_chief = User(
            email='chief@test.com',
            role='lab_chief',
            full_name='Chief Test',
            control_number='CHIEF01'
        )
        self.lab_chief.set_password('password')
        db.session.add(self.lab_chief)
        db.session.commit()

    def test_get_student_progress_seeded(self):
        """Test validation of fix: seeded hours (500) should override calculated hours (0)"""
        # Create user with 500 hours accumulated (seeded scenario)
        user = User(
            email='sofi@test.com',
            role='student',
            full_name='Sofia Test',
            control_number='22150006',
            horas_acumuladas=500
        )
        user.set_password('password')
        db.session.add(user)
        db.session.flush()
        
        # Create active request
        project = Project(
            name="Test Project", 
            description="Desc", 
            lab_chief_id=self.lab_chief.id,
            start_date=date.today(),
            end_date=date.today()
        )
        db.session.add(project)
        db.session.flush()

        req = ServiceRequest(
            student_id=user.id,
            project_id=project.id,
            status=RequestStatus.APROBADO
        )
        db.session.add(req)
        db.session.commit()
        
        # Call function
        progress = get_student_progress(user.id)
        
        # Assert total_horas is 500 because stored > calculated(0)
        self.assertEqual(progress['total_horas'], 500)
        self.assertEqual(progress['estatus_global'], 'Completado')

    def test_get_student_progress_calculated(self):
        """Test standard scenario: calculated hours from reports"""
        user = User(email='new@test.com', role='student', full_name='New', control_number='111', horas_acumuladas=0)
        user.set_password('pass')
        db.session.add(user)
        db.session.flush()
        
        project = Project(name="P2", description="D", lab_chief_id=self.lab_chief.id)
        db.session.add(project)
        db.session.flush()
        req = ServiceRequest(student_id=user.id, project_id=project.id, status=RequestStatus.APROBADO)
        db.session.add(req)
        db.session.flush()
        
        # Report
        report = ReporteBimestral(
            service_request_id=req.id,
            numero_reporte=1,
            fecha_inicio=date.today(),
            fecha_fin=date.today(),
            horas_bimestre=168,
            horas_acumuladas=168, 
            actividades="[]",
            estado='Aprobado'  # Important: Must be Approved
        )
        db.session.add(report)
        db.session.commit()
        
        progress = get_student_progress(user.id)
        self.assertEqual(progress['total_horas'], 168)
        self.assertEqual(progress['bimestre_actual'], 2)
