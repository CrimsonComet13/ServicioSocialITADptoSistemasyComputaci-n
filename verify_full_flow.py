import requests
import unittest
import time
import json
import re
from datetime import datetime, timedelta

BASE_URL = "http://127.0.0.1:5000"

class TestSocialServiceFlow(unittest.TestCase):
    def setUp(self):
        self.session_admin = requests.Session()
        self.session_student = requests.Session()
        self.session_lab = requests.Session()
        
        # Unique identifier for this run
        self.unique_id = int(time.time() * 1000)
        self.student_email = f"student_{self.unique_id}@test.com"
        self.student_cn = f"TEST{self.unique_id}"
        self.student_pass = "password123"

    def get_csrf_token(self, session, url):
        r = session.get(url)
        match = re.search(r'<input[^>]+name="csrf_token"[^>]+value="([^"]+)"', r.text)
        if match:
            return match.group(1)
        return None

    def test_full_flow(self):
        print(f"\n--- STARTING E2E TEST FLOW ({self.unique_id}) ---")

        # 1. REGISTER STUDENT
        print("[1] Registering Student...")
        # Get CSRF from register page
        register_url = f"{BASE_URL}/register"
        r_get = self.session_student.get(register_url)
        print(f"    GET {register_url} Status: {r_get.status_code}")
        print(f"    GET URL After Redirects: {r_get.url}")
        
        csrf = self.get_csrf_token(self.session_student, register_url)
        print(f"    Extracted CSRF: {csrf}")
        
        # If no CSRF, maybe we are on login page?
        if "Ingresar" in r_get.text:
            print("    WARNING: Redirected to Login page?")
        
        self.assertIsNotNone(csrf, "Could not find CSRF token on register page")

        reg_data = {
            "csrf_token": csrf,
            "control_number": self.student_cn,
            "full_name": f"Test Student {self.unique_id}",
            "email": self.student_email,
            "municipality": "Aguascalientes",
            "state": "Aguascalientes",
            "career": "INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            "password": self.student_pass,
        }
        headers = {"Referer": register_url}
        r = self.session_student.post(register_url, data=reg_data, headers=headers)
        print(f"    POST Status: {r.status_code}")
        if r.status_code != 200:
            print(f"    POST Response Text: {r.text[:500]}...")
            
        self.assertEqual(r.status_code, 200)
        self.assertIn("Registro exitoso", r.text) # Check flash message or redirect text
        print("    -> Registration successful.")

        # 2. VALIDATE STUDENT (ADMIN)
        print("[2] Validating Student (Admin)...")
        # Login Admin
        csrf = self.get_csrf_token(self.session_admin, f"{BASE_URL}/login")
        r = self.session_admin.post(f"{BASE_URL}/login", data={
            "csrf_token": csrf,
            "username": "ADMIN01", 
            "password": "admin123"
        })
        self.assertIn("Panel de Administración", r.text)
        
        # Get ID
        from app import create_app
        from app.models import User
        app = create_app()
        with app.app_context():
            user = User.query.filter_by(control_number=self.student_cn).first()
            student_id = user.id
        
        # Validate - POST needs CSRF.
        csrf = self.get_csrf_token(self.session_admin, f"{BASE_URL}/admin/students/pending")
        if not csrf:
             csrf = self.get_csrf_token(self.session_admin, f"{BASE_URL}/login")
        
        # Valid URL: /admin/validate-student/<user_id>/activate
        r = self.session_admin.post(f"{BASE_URL}/admin/validate-student/{student_id}/activate", data={"csrf_token": csrf})
        self.assertEqual(r.status_code, 200) # Redirect?
        # Check if redirect to pending list?
        print("    -> Student validated.")

        # 3. APPLY FOR PROJECT (STUDENT)
        print("[3] Applying for Project (Student)...")
        # Login Student
        csrf = self.get_csrf_token(self.session_student, f"{BASE_URL}/login")
        r = self.session_student.post(f"{BASE_URL}/login", data={
            "csrf_token": csrf,
            "username": self.student_cn, 
            "password": self.student_pass
        })
        self.assertIn("Catálogo de Proyectos", r.text)
        
        # Apply is POST to /apply/<id>
        project_id = 1
        csrf = self.get_csrf_token(self.session_student, f"{BASE_URL}/student/dashboard")
        r = self.session_student.post(f"{BASE_URL}/apply/{project_id}", data={"csrf_token": csrf})
        self.assertEqual(r.status_code, 200)
        print("    -> Project applied.")

        # 4. ACCEPT REQUEST (LAB CHIEF)
        print("[4] Accepting Request (Lab Chief)...")
        # Login Lab Chief
        csrf = self.get_csrf_token(self.session_lab, f"{BASE_URL}/login")
        r = self.session_lab.post(f"{BASE_URL}/login", data={
            "csrf_token": csrf,
            "username": "DOCENTE01", 
            "password": "docente123"
        })
        self.assertIn("Inicio", r.text)
        
        with app.app_context():
             from app.models import ServiceRequest
             req = ServiceRequest.query.filter_by(student_id=student_id).first()
             req_id = req.id

        # Accept is POST to /lab-chief/approve-student/<req_id>
        csrf = self.get_csrf_token(self.session_lab, f"{BASE_URL}/lab-chief/dashboard")
        r = self.session_lab.post(f"{BASE_URL}/lab-chief/approve-student/{req_id}", data={"csrf_token": csrf})
        self.assertEqual(r.status_code, 200)
        print("    -> Request accepted by Lab Chief.")

        # 5. APPROVE REQUEST (DEPT CHIEF)
        # 5. APPROVE REQUEST (DEPT CHIEF)
        print("[5] Approving Request (Dept Chief)...")
        # Approve is POST /admin/approve/<id>
        csrf = self.get_csrf_token(self.session_admin, f"{BASE_URL}/admin/requests")
        r = self.session_admin.post(f"{BASE_URL}/admin/approve/{req_id}", data={"csrf_token": csrf})
        self.assertEqual(r.status_code, 200)
        print("    -> Request approved by Dept Chief.")

        # 6. SUBMIT REPORT 1 (STUDENT)
        print("[6] Submitting Report 1 (Student)...")
        csrf = self.get_csrf_token(self.session_student, f"{BASE_URL}/student/new-report")
        
        report_data = {
            "csrf_token": csrf,
            "numero_reporte": 1,
            "inicio": "2024-01-01",
            "fin": "2024-02-29",
            "horas_b": 250,
            "actividad_1": "Desarrollo",
            "actividad_2": "Pruebas",
            "obs_est": "Ninguna",
            "auto_1": 4, "auto_2": 4, "auto_3": 4, "auto_4":4, "auto_5":4, "auto_6":4, "auto_7":4, "auto_8":4
        }
        r = self.session_student.post(f"{BASE_URL}/student/new-report", data=report_data)
        self.assertIn("Reporte enviado", r.text)
        print("    -> Report 1 submitted.")

        # 7. APPROVE REPORT 1 (LAB CHIEF)
        print("[7] Approving Report 1 (Lab Chief)...")
        with app.app_context():
            from app.models import ReporteBimestral
            rep1 = ReporteBimestral.query.filter_by(service_request_id=req_id, numero_reporte=1).first()
            rep1_id = rep1.id
        
        # Eval is POST to /evaluar-reporte/<id>
        csrf = self.get_csrf_token(self.session_lab, f"{BASE_URL}/evaluar-reporte/{rep1_id}") 
        
        eval_data = {
            "csrf_token": csrf,
            "obs_jefe": "Buen trabajo",
            "ev_jefe_1": 4, "ev_jefe_2": 4, "ev_jefe_3": 4, "ev_jefe_4": 4, 
            "ev_jefe_5": 4, "ev_jefe_6": 4, "ev_jefe_7": 4,
            "action": "Aprobar"
        }
        r = self.session_lab.post(f"{BASE_URL}/evaluar-reporte/{rep1_id}", data=eval_data)
        self.assertEqual(r.status_code, 200)
        print("    -> Report 1 approved.")

        # 8. SUBMIT REPORT 2 (STUDENT)
        print("[8] Submitting Report 2 (Student)...")
        csrf = self.get_csrf_token(self.session_student, f"{BASE_URL}/student/new-report")
        
        report_data_2 = {
            "csrf_token": csrf,
            "numero_reporte": 2,
            "inicio": "2024-03-01",
            "fin": "2024-04-30",
            "horas_b": 250, 
            "actividad_1": "Desarrollo Final",
            "obs_est": "Ninguna",
            "auto_1": 4, "auto_2": 4, "auto_3": 4, "auto_4":4, "auto_5":4, "auto_6":4, "auto_7":4, "auto_8":4
        }
        r = self.session_student.post(f"{BASE_URL}/student/new-report", data=report_data_2)
        print("    -> Report 2 submitted.")

        # 9. APPROVE REPORT 2 (LAB CHIEF)
        print("[9] Approving Report 2 (Lab Chief)...")
        with app.app_context():
            rep2 = ReporteBimestral.query.filter_by(service_request_id=req_id, numero_reporte=2).first()
            rep2_id = rep2.id
        
        csrf = self.get_csrf_token(self.session_lab, f"{BASE_URL}/evaluar-reporte/{rep2_id}")
        
        eval_data["csrf_token"] = csrf
        r = self.session_lab.post(f"{BASE_URL}/evaluar-reporte/{rep2_id}", data=eval_data)
        print("    -> Report 2 approved. Total hours should be 500.")

        # 10. SUBMIT FINAL REPORT (STUDENT)
        print("[10] Submitting Final Report (Student)...")
        csrf = self.get_csrf_token(self.session_student, f"{BASE_URL}/student/final-report")

        final_data = {
            "csrf_token": csrf,
            "presentacion": "Presentacion final...",
            "apr[]": ["Aprendizaje 1"],
            "ben[]": ["Beneficio 1"],
            "con[]": ["Conocimiento 1"],
            "act_desc[]": ["Actividad Final"],
            "act_logro[]": ["Completada"],
            "act_evid[]": ["Codigo"],
            "auto_est_1": 4, "auto_est_2": 4, "auto_est_3": 4, "auto_est_4": 4,
            "auto_est_5": 4, "auto_est_6": 4, "auto_est_7": 4, "auto_est_8": 4
        }
        r = self.session_student.post(f"{BASE_URL}/student/final-report", data=final_data)
        self.assertIn("Reporte Final enviado", r.text)
        print("    -> Final Report submitted.")

        # 11. APPROVE FINAL REPORT (LAB CHIEF)
        print("[11] Approving Final Report (Lab Chief)...")
        with app.app_context():
            from app.models import ReporteFinal
            final_rep = ReporteFinal.query.filter_by(service_request_id=req_id).first()
            final_id = final_rep.id

        csrf = self.get_csrf_token(self.session_lab, f"{BASE_URL}/lab-chief/final-report/{final_id}")

        final_eval_data = {
            "csrf_token": csrf,
            "observaciones_resp": "Excelente",
            "calificacion_final": 100,
            "eval_resp_1": 4, "eval_resp_2": 4, "eval_resp_3": 4, "eval_resp_4": 4,
            "eval_resp_5": 4, "eval_resp_6": 4, "eval_resp_7": 4,
            "action": "Aprobar"
        }
        r = self.session_lab.post(f"{BASE_URL}/lab-chief/final-report/{final_id}", data=final_eval_data)
        self.assertEqual(r.status_code, 200)
        print("    -> Final Report approved.")

        # 12. VALIDATE COMPLETION (DEPT CHIEF)
        print("[12] Validating Completion (Dept Chief)...")
        csrf = self.get_csrf_token(self.session_admin, f"{BASE_URL}/admin/evaluaciones") # Get from any page
        
        # Validate completion is POST
        # @auth_bp.route('/admin/validate-completion/<int:req_id>')
        r = self.session_admin.post(f"{BASE_URL}/admin/validate-completion/{req_id}", data={"csrf_token": csrf})
        self.assertEqual(r.status_code, 200)
        print("    -> Service Request COMPLETION VALIDATED.")

        print("\n--- TEST FLOW COMPLETED SUCCESSFULLY ---")

if __name__ == '__main__':
    unittest.main()
