import unittest
import os
from tests.base_test import BaseTestCase
from app.utils import ReporteBimestralGenerator
from app.models import User, ServiceRequest, ReporteBimestral, RequestStatus, Project
from app import db
from datetime import date
from docx import Document

class TestDocxGeneration(BaseTestCase):
    def setUp(self):
        super().setUp()
        # Setup shared data
        self.student = User(
            email='docx_student@test.com', 
            role='student', 
            full_name='TEST STUDENT DOCX', 
            control_number='DOCX123',
            career='ISC',
            semester=8
        )
        self.student.set_password('pass')
        
        self.lab_chief = User(email='chief_docx@test.com', role='lab_chief', full_name='Chief Docx')
        self.lab_chief.set_password('pass')
        
        db.session.add(self.student)
        db.session.add(self.lab_chief)
        db.session.commit() # Commit to get IDs
        
        self.project = Project(
            name="DOCX Project", 
            description="Desc", 
            lab_chief_id=self.lab_chief.id,
            start_date=date.today(),
            end_date=date.today()
        )
        db.session.add(self.project)
        db.session.commit()
        
        self.req = ServiceRequest(
            student_id=self.student.id,
            project_id=self.project.id,
            status=RequestStatus.APROBADO
        )
        db.session.add(self.req)
        db.session.commit()

    def test_reporte_bimestral_content(self):
        # Create Report
        report = ReporteBimestral(
            service_request_id=self.req.id,
            numero_reporte=1,
            fecha_inicio=date.today(),
            fecha_fin=date.today(),
            horas_bimestre=100,
            horas_acumuladas=100,
            actividades="Actividad 1|Actividad 2",
            estado='Borrador'
        )
        db.session.add(report)
        db.session.commit()
        
        # Locate Template
        # We assume the test runs from project root
        template_path = os.path.join(os.getcwd(), 'app', 'static', 'templates', 'reporte_bimestral.docx')
        
        if not os.path.exists(template_path):
            self.skipTest(f"Template not found at {template_path}. Skipping DOCX verification.")
            
        # Generate DOCX
        # function returns a BytesIO stream
        stream = ReporteBimestralGenerator.generar_docx(report, template_path)
        
        self.assertIsNotNone(stream)
        self.assertTrue(stream.getbuffer().nbytes > 0)
        
        # Verify Content using python-docx
        try:
            doc = Document(stream)
            full_text = " ".join([p.text for p in doc.paragraphs])
            
            # Check for Tables too (forms usually use tables)
            for table in doc.tables:
                for row in table.rows:
                    for cell in row.cells:
                        full_text += " " + cell.text
            
            # Assertions
            self.assertIn("TEST STUDENT DOCX", full_text)
            self.assertIn("DOCX123", full_text)
            self.assertIn("DOCX PROJECT", full_text.upper()) # Template usually uppercases
            self.assertIn("100", full_text) # Hours
            
        except Exception as e:
            self.fail(f"Failed to read generated DOCX: {e}")
