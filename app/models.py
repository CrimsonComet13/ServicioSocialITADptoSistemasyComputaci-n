from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import enum

# --- ENUMS (Opciones fijas) ---
class Role(enum.Enum):
    STUDENT = "student"
    LAB_CHIEF = "lab_chief"
    DEPT_CHIEF = "dept_chief"
    SUPER_ADMIN = "sys_admin"

class RequestStatus(enum.Enum):
    PENDIENTE = "pendiente"          
    APROBADA_DEPTO = "aprobada_depto" 
    EN_PROCESO = "en_proceso"        
    APROBADO = "aprobado"            
    RECHAZADO = "rechazado"          
    BAJA = "baja"          

# --- TABLAS ---

class Laboratory(db.Model):
    __tablename__ = 'laboratories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    location = db.Column(db.String(200))
    description = db.Column(db.Text)
    
    # Relación para acceder a los proyectos de este laboratorio
    # projects = db.relationship('Project', backref='laboratory', lazy=True) 
    # (Opcional, si quisieras ligar proyecto a lab directamente, pero actualmente el proyecto se liga al jefe)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    control_number = db.Column(db.String(20), unique=True, nullable=False) # NC o RFC
    full_name = db.Column(db.String(150), nullable=False)
    
    # --- NUEVOS CAMPOS PARA EL FORMATO OFICIAL ---
    first_name = db.Column(db.String(100))
    last_name_paterno = db.Column(db.String(100))
    last_name_materno = db.Column(db.String(100))
    gender = db.Column(db.String(10)) # Masculino / Femenino
    phone = db.Column(db.String(20))
    email = db.Column(db.String(100))
    address = db.Column(db.String(255))
    municipality = db.Column(db.String(100))
    state = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    horas_acumuladas = db.Column(db.Integer, default=0)
    # --------------------------------------------

    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False)
    
    # Campos escolares
    career = db.Column(db.String(100), nullable=True)
    semester = db.Column(db.Integer, nullable=True)
    credits = db.Column(db.Integer, default=0) # Requerido para la solicitud
    department = db.Column(db.String(150), nullable=True)
    
    
    # --- NUEVA RELACIÓN CON LABORATORIO ---
    lab_id = db.Column(db.Integer, db.ForeignKey('laboratories.id'), nullable=True)
    laboratory = db.relationship('Laboratory', backref='chiefs')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class Project(db.Model):
    __tablename__ = 'projects'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=False)
    objectives = db.Column(db.Text)
    activities = db.Column(db.Text) 
    
    # Fechas del proyecto para el Word
    start_date = db.Column(db.Date)
    end_date = db.Column(db.Date)
    
    quota_total = db.Column(db.Integer, default=1)   
    quota_current = db.Column(db.Integer, default=0) 
    is_active = db.Column(db.Boolean, default=True)
    
    lab_chief_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    dept_chief_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)  # Jefe de Departamento
    project_type = db.Column(db.String(100), default="Otros")
    
    # Relaciones
    manager = db.relationship('User', foreign_keys=[lab_chief_id])
    dept_chief = db.relationship('User', foreign_keys=[dept_chief_id])

class ServiceRequest(db.Model):
    __tablename__ = 'service_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=False)
    
    status = db.Column(db.Enum(RequestStatus), default=RequestStatus.PENDIENTE)
    request_date = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Template versions used at creation time
    solicitud_template = db.Column(db.String(255), nullable=True)
    aceptacion_template = db.Column(db.String(255), nullable=True)
    
    
    # Relación inversa para acceder a req.project.name
    project = db.relationship('Project', backref='requests_received')
    
    # Relación con User para acceder a student.requests
    student = db.relationship('User', backref='requests', foreign_keys=[student_id])
    
    # Nueva relación inversa con ReporteBimestral
    reports_bimestrales = db.relationship('ReporteBimestral', backref='service_request', lazy=True)
    
class ReporteBimestral(db.Model):
    __tablename__ = 'reportes_bimestrales'

    id = db.Column(db.Integer, primary_key=True)
    service_request_id = db.Column(db.Integer, db.ForeignKey('service_requests.id'), nullable=False)
    numero_reporte = db.Column(db.Integer, nullable=False)  # 1, 2 o 3
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)
    horas_bimestre = db.Column(db.Integer, nullable=False)
    horas_acumuladas = db.Column(db.Integer, nullable=False)
    actividades = db.Column(db.Text, nullable=False)  # Guardadas como JSON o texto separado
    
    # Template version
    template_filename = db.Column(db.String(255), nullable=True)


    # Evaluación del Responsable (Criterios 1-7, escala 0-4)
    eval_resp_1 = db.Column(db.Integer, default=0)
    eval_resp_2 = db.Column(db.Integer, default=0)
    eval_resp_3 = db.Column(db.Integer, default=0)
    eval_resp_4 = db.Column(db.Integer, default=0)
    eval_resp_5 = db.Column(db.Integer, default=0)
    eval_resp_6 = db.Column(db.Integer, default=0)
    eval_resp_7 = db.Column(db.Integer, default=0)
    observaciones_resp = db.Column(db.Text)

    # Autoevaluación del Estudiante (Criterios 1-8, escala 0-4)
    auto_est_1 = db.Column(db.Integer, default=0)
    auto_est_2 = db.Column(db.Integer, default=0)
    auto_est_3 = db.Column(db.Integer, default=0)
    auto_est_4 = db.Column(db.Integer, default=0)
    auto_est_5 = db.Column(db.Integer, default=0)
    auto_est_6 = db.Column(db.Integer, default=0)
    auto_est_7 = db.Column(db.Integer, default=0)
    auto_est_8 = db.Column(db.Integer, default=0)
    observaciones_est = db.Column(db.Text)

    estado = db.Column(db.String(20), default='Pendiente')

class ReporteFinal(db.Model):
    __tablename__ = 'reportes_finales'

    id = db.Column(db.Integer, primary_key=True)
    service_request_id = db.Column(db.Integer, db.ForeignKey('service_requests.id'), nullable=False)
    
    # Template version
    template_filename = db.Column(db.String(255), nullable=True)
    
    # Contenido del Alumno
    
    # Contenido del Alumno
    presentacion = db.Column(db.Text)
    actividades = db.Column(db.Text) # JSON string: [{"desc": "", "logro": "", "evid": ""}, ...]
    aprendizaje = db.Column(db.Text)
    beneficio = db.Column(db.Text)
    conocimientos = db.Column(db.Text)
    
    # Autoevaluación (0-4)
    auto_est_1 = db.Column(db.Integer, default=0)
    auto_est_2 = db.Column(db.Integer, default=0)
    auto_est_3 = db.Column(db.Integer, default=0)
    auto_est_4 = db.Column(db.Integer, default=0)
    auto_est_5 = db.Column(db.Integer, default=0)
    auto_est_6 = db.Column(db.Integer, default=0)
    auto_est_7 = db.Column(db.Integer, default=0)
    auto_est_8 = db.Column(db.Integer, default=0)
    
    # Contenido del Jefe (Evaluador)
    eval_resp_1 = db.Column(db.Integer, default=0)
    eval_resp_2 = db.Column(db.Integer, default=0)
    eval_resp_3 = db.Column(db.Integer, default=0)
    eval_resp_4 = db.Column(db.Integer, default=0)
    eval_resp_5 = db.Column(db.Integer, default=0)
    eval_resp_6 = db.Column(db.Integer, default=0)
    eval_resp_7 = db.Column(db.Integer, default=0)
    
    observaciones_resp = db.Column(db.Text)
    calificacion_final = db.Column(db.Float, default=0.0)
    
    estado = db.Column(db.String(20), default='Borrador') # Borrador, En Revisión, Aprobado

    # Relación inversa
    service_request = db.relationship('ServiceRequest', backref=db.backref('reporte_final', uselist=False))