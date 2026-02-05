from flask import Blueprint, render_template, redirect, url_for, flash, request, send_file, abort, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User, Project, ServiceRequest, RequestStatus, ReporteBimestral, Laboratory, Role, ReporteFinal
from app import db, limiter
from datetime import datetime
import io, json
from docx import Document
from docx.shared import Pt
from app.utils import ReporteFinalGenerator
from app.services import get_student_progress
import os
from app.template_manager import TemplateManager

tm = TemplateManager()



def check_and_save_file(file_stream, project_id, filename):
    """
    Guarda el archivo generado si no existe y devuelve la ruta.
    Si ya existe, devuelve la ruta existente.
    """
    base_dir = "app/static/generated_docs"
    project_dir = os.path.join(base_dir, f"project_{project_id}")
    
    if not os.path.exists(project_dir):
        os.makedirs(project_dir)
        
    full_path = os.path.join(project_dir, filename)
    
    # Guardar siempre la nueva versión si se acaba de generar (o lógica de solo guardar si no existe)
    # En este caso, la función llamadora decide si generar o no. 
    # Si llegamos aquí con un stream, es porque queremos guardar.
    if file_stream:
        file_stream.seek(0)
        with open(full_path, "wb") as f:
            f.write(file_stream.read())
        file_stream.seek(0)
    
    return full_path

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def register():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        full_name = request.form.get('full_name').upper()
        control_number = request.form.get('control_number')
        email = request.form.get('email')
        password = request.form.get('password')
        career = request.form.get('career')
        municipality = request.form.get('municipality').upper()
        state = request.form.get('state').upper()
        
        # Validaciones
        if len(password) < 6:
            flash('La contraseña debe tener al menos 6 caracteres.', 'danger')
            return render_template('auth/register.html')
            
        if User.query.filter_by(control_number=control_number).first():
            flash('El número de control ya está registrado.', 'danger')
            return render_template('auth/register.html')

        # Opcional: Validar correo institucional
        # if not email.endswith('@aguascalientes.tecnm.mx'):
        #     flash('Por favor usa tu correo institucional.', 'warning')

        new_user = User(
            full_name=full_name,
            control_number=control_number,
            email=email,
            career=career,
            municipality=municipality,
            state=state,
            role=Role.STUDENT.value,
            is_active=True,
            horas_acumuladas=0
        )
        new_user.set_password(password)
        
        try:
            db.session.add(new_user)
            db.session.commit()
            flash('¡Registro exitoso! Ahora puedes iniciar sesión.', 'success')
            return redirect(url_for('auth.login'))
        except Exception as e:
            db.session.rollback()
            flash('Ocurrió un error durante el registro. Inténtalo de nuevo.', 'danger')
            
    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(control_number=username).first()
        
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('auth.dashboard_redirect'))
        
        flash('Número de control o contraseña incorrectos', 'danger')
    return render_template('auth/login.html')

@auth_bp.route('/dashboard')
@login_required
def dashboard_redirect():
    role = current_user.role
    
    # Role is now a string
    role_value = str(role)

    print(f"DEBUG ROLE: {role} (Type: {type(role)}) -> Value: {role_value}")

    if role_value == 'student':
        return redirect(url_for('auth.student_dashboard'))
    elif role_value == 'lab_chief':
        return redirect(url_for('auth.lab_chief_dashboard'))
    elif role_value == 'dept_chief':
        return redirect(url_for('auth.admin_dashboard'))
    elif role_value == 'sys_admin':
        return redirect(url_for('auth.super_admin_dashboard'))
        
    return "Rol no reconocido", 400

@auth_bp.route('/student/dashboard')
@login_required
def student_dashboard():
    # Obtenemos todos los reportes del alumno
    # Asegúrate de verificar que es estudiante
    reportes = ReporteBimestral.query.join(ServiceRequest).filter(
        ServiceRequest.student_id == current_user.id
    ).order_by(ReporteBimestral.numero_reporte.asc()).all()
    
    # Calculamos progreso dinámico
    progress = get_student_progress(current_user.id)
    
    return render_template('student/dashboard.html', 
                            reportes=reportes, 
                            progress=progress)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))



@auth_bp.route('/apply/<int:project_id>', methods=['POST'])
@login_required
def apply_project(project_id):
    # 1. Verificar si el alumno ya tiene una solicitud activa o aprobada
    existing_request = ServiceRequest.query.filter_by(student_id=current_user.id).first()
    
    if existing_request:
        flash('Ya tienes una solicitud en curso o ya perteneces a un proyecto.', 'warning')
        return redirect(url_for('auth.dashboard_redirect'))

    # 2. Crear la nueva solicitud
    new_request = ServiceRequest(
        student_id=current_user.id,
        project_id=project_id,
        status=RequestStatus.PENDIENTE,
        solicitud_template=tm.get_current_template('solicitud')
    )

    
    try:
        db.session.add(new_request)
        db.session.commit()
        flash('¡Solicitud enviada con éxito! Espera la aprobación del Jefe de Departamento.', 'success')
    except Exception as e:
        db.session.rollback()
        flash('Error al procesar la solicitud.', 'danger')
    
    flash('¡Solicitud enviada con éxito!', 'success')     
    return redirect(url_for('auth.dashboard_redirect'))

# --- RUTAS DE ADMINISTRACIÓN (JEFE DE DEPTO) ---

@auth_bp.route('/admin/requests')
@login_required
def view_requests():
    # Solo permitimos la entrada si es Jefe de Departamento
    if current_user.role != 'dept_chief':
        flash('No tienes permisos para acceder aquí.', 'danger')
        return redirect(url_for('auth.dashboard_redirect'))
    
    # Obtenemos todas las solicitudes pendientes
    pending_requests = ServiceRequest.query.filter_by(status=RequestStatus.PENDIENTE).all()
    return render_template('admin/manage_requests.html', requests=pending_requests)

# --- RUTAS DE SUPER ADMIN ---

@auth_bp.route('/super-admin/dashboard')
@login_required
def super_admin_dashboard():
    if current_user.role != 'sys_admin':
        flash('Acceso denegado.', 'danger')
        return redirect(url_for('auth.dashboard_redirect'))
        
    total_labs = Laboratory.query.count()
    total_admins = User.query.filter_by(role=Role.DEPT_CHIEF.value).count()
    total_chiefs = User.query.filter_by(role=Role.LAB_CHIEF.value).count()
    total_students = User.query.filter_by(role=Role.STUDENT.value).count()
    
    return render_template('super_admin/dashboard.html',
                           total_labs=total_labs,
                           total_admins=total_admins,
                           total_chiefs=total_chiefs,
                           total_students=total_students)

# --- NUEVAS RUTAS ADMIN (Gestión de Laboratorios, Jefes, Proyectos, Alumnos) ---

@auth_bp.route('/admin/dashboard')
@login_required
def admin_dashboard():
    if current_user.role != 'dept_chief':
        flash('No tienes permisos de Administrador.', 'danger')
        return redirect(url_for('auth.dashboard_redirect'))
    
    # Contadores para el dashboard
    total_labs = Laboratory.query.count()
    total_chiefs = User.query.filter_by(role=Role.LAB_CHIEF.value).count()
    total_students = User.query.filter_by(role=Role.STUDENT.value).count()
    pending_reqs = ServiceRequest.query.filter_by(status=RequestStatus.PENDIENTE).count()
    
    return render_template('admin/admin_dashboard.html', 
                           total_labs=total_labs,
                           total_chiefs=total_chiefs,
                           total_students=total_students,
                           pending_reqs=pending_reqs)

# A. GESTIÓN DE LABORATORIOS

@auth_bp.route('/admin/labs', methods=['GET', 'POST'])
@login_required
def manage_labs():
    if current_user.role != 'dept_chief':
        return redirect(url_for('auth.dashboard_redirect'))
        
    if request.method == 'POST':
        # Crear nuevo laboratorio
        name = request.form.get('name').upper()
        location = request.form.get('location')
        description = request.form.get('description')
        
        new_lab = Laboratory(name=name, location=location, description=description)
        try:
            db.session.add(new_lab)
            db.session.commit()
            flash('Laboratorio creado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear laboratorio: {e}', 'danger')
            
    labs = Laboratory.query.all()
    return render_template('admin/manage_labs.html', labs=labs)

@auth_bp.route('/admin/labs/edit/<int:lab_id>', methods=['POST'])
@login_required
def edit_lab(lab_id):
    if current_user.role != 'dept_chief':
        return "No autorizado", 403
        
    lab = Laboratory.query.get_or_404(lab_id)
    lab.name = request.form.get('name').upper()
    lab.location = request.form.get('location')
    lab.description = request.form.get('description')
    
    try:
        db.session.commit()
        flash('Laboratorio actualizado.', 'success')
    except:
        db.session.rollback()
        flash('Error al actualizar.', 'danger')
        
    return redirect(url_for('auth.manage_labs'))

@auth_bp.route('/admin/labs/delete/<int:lab_id>', methods=['POST'])
@login_required
def delete_lab(lab_id):
    if current_user.role != 'dept_chief':
        return "No autorizado", 403
        
    lab = Laboratory.query.get_or_404(lab_id)
    
    # Verificar dependencias (opcional: usuarios asignados)
    if lab.chiefs:
        flash('No se puede eliminar: Hay jefes asignados a este laboratorio.', 'warning')
        return redirect(url_for('auth.manage_labs'))

    try:
        db.session.delete(lab)
        db.session.commit()
        flash('Laboratorio eliminado.', 'success')
    except:
        db.session.rollback()
        flash('Error al eliminar.', 'danger')
        
    return redirect(url_for('auth.manage_labs'))

# B. GESTIÓN DE JEFES DE LABORATORIO

@auth_bp.route('/admin/chiefs', methods=['GET', 'POST'])
@login_required
def manage_chiefs():
    if current_user.role != 'dept_chief':
        return redirect(url_for('auth.dashboard_redirect'))
        
    if request.method == 'POST':
        # Registrar nuevo jefe
        try:
            full_name = request.form.get('full_name').upper()
            control_number = request.form.get('control_number')
            password = request.form.get('password')
            lab_id = request.form.get('lab_id')
            
            # Verificar usuario existente
            if User.query.filter_by(control_number=control_number).first():
                flash('El usuario ya existe.', 'warning')
            else:
                new_chief = User(
                    full_name=full_name,
                    control_number=control_number,
                    role=Role.LAB_CHIEF.value,
                    lab_id=lab_id
                )
                new_chief.set_password(password)
                db.session.add(new_chief)
                db.session.commit()
                flash('Jefe de Laboratorio registrado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al registrar jefe: {e}', 'danger')
            
    chiefs = User.query.filter_by(role=Role.LAB_CHIEF.value).all()
    labs = Laboratory.query.all()
    return render_template('admin/manage_chiefs.html', chiefs=chiefs, labs=labs)

@auth_bp.route('/admin/chiefs/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_chief(user_id):
    if current_user.role != 'dept_chief': return "No autorizado", 403
    
    chief = User.query.get_or_404(user_id)
    try:
        db.session.delete(chief)
        db.session.commit()
        flash('Usuario eliminado.', 'success')
    except:
        db.session.rollback()
        flash('Error al eliminar.', 'danger')
    
    return redirect(url_for('auth.manage_chiefs'))

# C. MIS PROYECTOS (ADMIN)
@auth_bp.route('/admin/my-projects')
@login_required
def admin_my_projects():
    if current_user.role != 'dept_chief':
        return redirect(url_for('auth.dashboard_redirect'))
        
    # El admin ve sus propios proyectos (donde él es lab_chief_id)
    all_projects = Project.query.filter_by(lab_chief_id=current_user.id).all()
    
    active_projects = [p for p in all_projects if p.is_active]
    history_projects = [p for p in all_projects if not p.is_active]
    
    return render_template('admin/my_projects.html', 
                         active_projects=active_projects,
                         history_projects=history_projects)

@auth_bp.route('/project/toggle-status/<int:project_id>', methods=['POST'])
@login_required
def toggle_project_status(project_id):
    project = Project.query.get_or_404(project_id)
    
    # Verificar permisos (Dueño del proyecto o Admin si es gestión global)
    # En este caso, solo permitimos al dueño (Lab Chief o Admin actuando como Lab Chief)
    if project.lab_chief_id != current_user.id:
        flash("No tienes permiso para modificar este proyecto.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    try:
        project.is_active = not project.is_active
        db.session.commit()
        status_msg = "reactivado" if project.is_active else "archivado/finalizado"
        flash(f"El proyecto '{project.name}' ha sido {status_msg}.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error al cambiar el estado del proyecto: {str(e)}", "danger")
        
    # Redireccionar según el rol
    # Redireccionar según el rol
    if current_user.role == 'dept_chief':
        return redirect(url_for('auth.admin_my_projects'))
    elif current_user.role == 'lab_chief':
        return redirect(url_for('auth.lab_my_projects'))
    
    return redirect(url_for('auth.dashboard_redirect'))

@auth_bp.route('/admin/create-project', methods=['POST'])
@login_required
def admin_create_project():
    if current_user.role != 'dept_chief':
        return redirect(url_for('auth.dashboard_redirect'))
        
    try:
        name = request.form.get('name').upper()
        
        new_project = Project(
            name=name,
            project_type=request.form.get('project_type'),
            objectives=request.form.get('objectives'),
            activities=request.form.get('activities').upper(),
            quota_total=request.form.get('quota_total', type=int),
            quota_current=0,
            lab_chief_id=current_user.id, # Asignado al Admin
            is_active=True,
            start_date=datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date(),
            end_date=datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()
        )
        
        db.session.add(new_project)
        db.session.commit()
        flash(f"Proyecto '{name}' creado exitosamente.", "success")
        
    except Exception as e:
        db.session.rollback()
        flash(f"Error al crear proyecto: {e}", "danger")
        
    return redirect(url_for('auth.admin_my_projects'))

@auth_bp.route('/admin/manage-students-global')
@login_required
def admin_students_global():
    if current_user.role != 'dept_chief':
        return redirect(url_for('auth.dashboard_redirect'))
        
    search = request.args.get('search', '').strip()
    only_complete = request.args.get('only_complete') == 'true'
    
    query = User.query.filter_by(role=Role.STUDENT.value)
    
    if search:
        query = query.filter(
            (User.full_name.ilike(f'%{search}%')) | 
            (User.control_number.ilike(f'%{search}%'))
        )
        
    students = query.all()
    
    # Procesar progreso y filtrar si es necesario
    students_with_progress = []
    for s in students:
        prog = get_student_progress(s.id)
        if only_complete and prog['porcentaje_total'] < 100:
            continue
        s.progress = prog
        students_with_progress.append(s)
        
    return render_template('admin/students_global.html', students=students_with_progress)

@auth_bp.route('/admin/approve/<int:request_id>', methods=['POST'])
@login_required
def approve_request(request_id):
    if current_user.role != 'dept_chief':
        return "No autorizado", 403
        
    req = ServiceRequest.query.get_or_404(request_id)
    req.status = RequestStatus.APROBADA_DEPTO
    
    try:
        db.session.commit()
        flash(f'Solicitud de {req.student.full_name} aprobada.', 'success')
    except:
        db.session.rollback()
        flash('Error al aprobar.', 'danger')
    flash(f'Solicitud de {req.student.full_name} aprobada.', 'success')
    return redirect(url_for('auth.view_requests'))

@auth_bp.route('/lab/manage')
@login_required
def lab_manage_requests():
    if current_user.role != 'lab_chief':
        flash('Acceso denegado.', 'danger')
        return redirect(url_for('auth.dashboard_redirect'))
    
    # El Jefe de Lab ve solicitudes que ya tienen visto bueno del Depto 
    # y que pertenecen a sus proyectos
    my_projects = [p.id for p in current_user.managed_projects]
    requests = ServiceRequest.query.filter(
        ServiceRequest.status == RequestStatus.APROBADA_DEPTO,
        ServiceRequest.project_id.in_(my_projects)
    ).all()
    
    return render_template('lab/manage_students.html', requests=requests)

@auth_bp.route('/lab/accept/<int:request_id>', methods=['POST'])
@login_required
def lab_accept_student(request_id):
    if current_user.role != 'lab_chief':
        return "No autorizado", 403
        
    req = ServiceRequest.query.get_or_404(request_id)
    
    # Cambiamos a EN_PROCESO y registramos fecha de inicio
    req.status = RequestStatus.EN_PROCESO
    req.start_date = datetime.utcnow().date()
    
    # Registramos el template de aceptación vigente
    req.aceptacion_template = tm.get_current_template('aceptacion')
    
    # Actualizamos el cupo del proyecto
    req.project.quota_current += 1

    
    try:
        db.session.commit()
        flash(f'Has aceptado a {req.student.full_name}. El proyecto ahora tiene {req.project.quota_current} alumnos.', 'success')
    except:
        db.session.rollback()
        flash('Error al procesar aceptación.', 'danger')
        
    return redirect(url_for('auth.lab_manage_requests'))


@auth_bp.route('/download/solicitud')
@login_required
def download_solicitud():
    """
    Genera un oficio de solicitud en formato Word (.docx)
    """
    req = ServiceRequest.query.filter_by(student_id=current_user.id).first()
    if not req:
        flash("Debes seleccionar un proyecto primero.", "warning")
        return redirect(url_for('auth.dashboard_redirect'))

    # Usar template guardado o actual como fallback
    template_file = req.solicitud_template or tm.get_current_template('solicitud')
    template_path = tm.get_template_path(template_file)
    
    # Fallback extra si no existe el archivo
    if not os.path.exists(template_path):
        template_path = "app/static/templates/oficio_solicitud.docx"

    now = datetime.now()
    
    meses_es = {
        1: "ENERO", 2: "FEBRERO", 3: "MARZO", 4: "ABRIL",
        5: "MAYO", 6: "JUNIO", 7: "JULIO", 8: "AGOSTO",
        9: "SEPTIEMBRE", 10: "OCTUBRE", 11: "NOVIEMBRE", 12: "DICIEMBRE"
    }
    
    try:
        doc = Document(template_path)
        tipo_db = str(req.project.project_type or "Otros").upper()
        
        # 1. Mapeo de datos fijos y variables
        reemplazos = {
            # DATOS PERSONALES
            "{{paterno}}": str(current_user.last_name_paterno or "").upper(),
            "{{materno}}": str(current_user.last_name_materno or "").upper(),
            "{{nombres}}": str(current_user.first_name or "").upper(),
            "{{sexo}}": str(current_user.gender or "").upper(),
            "{{telefono}}": str(current_user.phone or ""),
            "{{email}}": str(current_user.email or ""),
            "{{domicilio}}": str(current_user.address or "").upper(),
            # ESCOLARIDAD
            "{{no_control}}": str(current_user.control_number or ""),
            "{{carrera}}": str(current_user.career or "").upper(),
            "{{periodo}}": "AGO-DIC 2025", 
            "{{semestre}}": str(current_user.semester or ""),
            "{{creditos}}": str(current_user.credits or ""),
            # PROGRAMA
            "{{dependencia}}": "INSTITUTO TECNOLÓGICO DE AGUASCALIENTES",
            "{{domicilio_dep}}": "AV. ADOLFO LÓPEZ MATEOS #1801 OTE. CP. 20256",
            "{{titular}}": "M.C. JOSÉ LUIS GIL VÁZQUEZ",
            "{{cargo_titular}}": "DIRECTOR",
            "{{responsable}}": str(req.project.manager.full_name if req.project.manager else "POR ASIGNAR").upper(),
            "{{cargo_responsable}}": "JEFE DE LABORATORIO",
            "{{nombre_proyecto}}": str(req.project.name).upper(),
            "{{fecha_inicio}}": req.project.start_date.strftime('%d/%m/%Y') if req.project.start_date else "",
            "{{fecha_fin}}": req.project.end_date.strftime('%d/%m/%Y') if req.project.end_date else "",
            "{{actividades}}": str(req.project.activities or "").upper(),
            # FECHA
            "{{dia}}": str(now.day),
            "{{mes}}": meses_es[now.month],
            "{{anio}}": str(now.year)
        }

        # 2. Definición de marcas de tipo de proyecto (COINCIDENCIA EXACTA CON EL WORD)
        # Usamos el texto exacto que aparece antes del paréntesis en tu plantilla
        marcas_tipo = {
            "Educación para adultos": "EDUCACIÓN" in tipo_db,
            "Actividades deportivas": "DEPORT" in tipo_db,
            "Desarrollo de comunidad": "COMUNIDAD" in tipo_db,
            "Actividades culturales": "CULTUR" in tipo_db,
            "Actividades cívicas": "CÍVIC" in tipo_db,
            "Apoyo a la salud": "SALUD" in tipo_db,
            "Desarrollo Sustentable": "SUSTENTABLE" in tipo_db,
            "Medio ambiente": "AMBIENTE" in tipo_db or "ECOLOG" in tipo_db,
            "Otros": "OTROS" in tipo_db
        }

        def procesar_elemento(p):
            # A. Reemplazar etiquetas {{...}}
            for key, val in reemplazos.items():
                if key in p.text:
                    p.text = p.text.replace(key, val)
            
            # B. Marcar Modalidad (SIEMPRE Interna como solicitado)
            # Manejamos variaciones de espacios y guiones bajos: ( ), ( _ ), (  )
            if "Interna" in p.text:
                import re
                p.text = re.sub(r'Interna\s*\([\s_]*\)', 'Interna (X)', p.text)
            if "Externa" in p.text:
                import re
                p.text = re.sub(r'Externa\s*\([\s_]*\)', 'Externa ( )', p.text)

            # C. Marcar Tipo de Proyecto (Patrón: ( ) Nombre)
            # Usamos regex para ignorar variaciones de espacios y mayúsculas
            for nombre, marcado in marcas_tipo.items():
                import re
                # Escapamos el nombre y permitimos variaciones de mayúsculas y espacios (\s incluye \xa0)
                nombre_esc = re.escape(nombre)
                patron = fr'\([\s_]*\)\s*(?i:{nombre_esc})'
                if re.search(patron, p.text):
                    # Marcamos con X si corresponde, manteniendo el nombre original
                    p.text = re.sub(patron, lambda m: f"({'X' if marcado else ' '}) {m.group().split(')', 1)[1].strip()}", p.text)
            
            # D. Aplicar Arial 9 sin destruir el formato de párrafo
            for run in p.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(9)

        # Aplicar a párrafos y tablas
        for p in doc.paragraphs:
            procesar_elemento(p)
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    for p in cell.paragraphs:
                        procesar_elemento(p)

        filename = f"Solicitud_SS_{current_user.control_number}.docx"
        saved_path = os.path.join("app/static/generated_docs", f"project_{req.project_id}", filename)
        
        if os.path.exists(saved_path):
            return send_file(saved_path, as_attachment=True, download_name=filename)

        file_stream = io.BytesIO()
        doc.save(file_stream)
        
        # Guardar en disco
        check_and_save_file(file_stream, req.project_id, filename)
        
        return send_file(file_stream, as_attachment=True, 
                                 download_name=filename)
    except Exception as e:
        print(f"Error: {e}")
        flash("Error al generar el documento.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))

@auth_bp.route('/download/aceptacion')
@login_required
def download_acceptance():
    """
    Genera un oficio de aceptación en formato Word (.docx)
    """
    req = ServiceRequest.query.filter_by(student_id=current_user.id).first()
    if not req or req.status != RequestStatus.EN_PROCESO:
        flash("Aún no tienes un oficio de aceptación generado.", "warning")
        return redirect(url_for('auth.dashboard_redirect'))

    # Usar template guardado o actual como fallback
    template_file = req.aceptacion_template or tm.get_current_template('aceptacion')
    template_path = tm.get_template_path(template_file)

    if not os.path.exists(template_path):
        template_path = "app/static/templates/oficio_aceptacion.docx"

    try:
        doc = Document(template_path)
        # Lógica de reemplazo simple para la aceptación
        reemplazos = {
            "{{nombre_alumno}}": current_user.full_name.upper(),
            "{{proyecto}}": req.project.name.upper()
        }
        for p in doc.paragraphs:
            for key, value in reemplazos.items():
                if key in p.text:
                    p.text = p.text.replace(key, value)

        filename = f"Aceptacion_{current_user.control_number}.docx"
        saved_path = os.path.join("app/static/generated_docs", f"project_{req.project_id}", filename)
        
        if os.path.exists(saved_path):
            return send_file(saved_path, as_attachment=True, download_name=filename)
            
        file_stream = io.BytesIO()
        doc.save(file_stream)
        
        check_and_save_file(file_stream, req.project_id, filename)
        
        return send_file(file_stream, as_attachment=True, 
                                 download_name=filename)
    except Exception as e:
        flash(f"Error: {str(e)}", "danger")
        return redirect(url_for('auth.dashboard_redirect'))

@auth_bp.route('/lab-chief/dashboard')
@login_required
def lab_chief_dashboard():
    role = str(current_user.role)
    
    if role != 'lab_chief':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.login'))
    
    # Proyectos creados por este jefe
    my_projects = Project.query.filter_by(lab_chief_id=current_user.id).all()
    
    # Solicitudes de alumnos que YA fueron aprobadas por el Depto 
    # y están esperando que el Jefe de Lab los acepte
    my_project_ids = [p.id for p in my_projects]
    pending_requests = ServiceRequest.query.filter(
        ServiceRequest.project_id.in_(my_project_ids),
        ServiceRequest.status == RequestStatus.APROBADA_DEPTO # Estado correcto según tu lógica
    ).all()
    
    # Cambiamos a la carpeta donde realmente tienes el archivo
    return render_template('lab/lab_chief_dashboard.html', 
                            projects=my_projects, 
                            requests=pending_requests)

@auth_bp.route('/lab-chief/create-project', methods=['POST'])
@login_required
def create_project():
    # Validación robusta del rol
    user_role = str(current_user.role)
    
    if user_role != 'lab_chief':
        flash("No tienes permisos de Jefe de Laboratorio.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    try:
        # Obtenemos los datos del formulario
        name = request.form.get('name').upper()
        p_type = request.form.get('project_type')
        activities = request.form.get('activities').upper()
        quota = request.form.get('quota_total', type=int) or 5 # Valor por defecto si viene vacío
        start_dt = datetime.strptime(request.form.get('start_date'), '%Y-%m-%d').date()
        end_dt = datetime.strptime(request.form.get('end_date'), '%Y-%m-%d').date()

        # Creamos el objeto proyecto
        new_project = Project(
            name=request.form.get('name').upper(),
            project_type=request.form.get('project_type'),
            objectives=request.form.get('objectives'),    # <--- NUEVO: Campo para el Word y Tarjeta
            activities=request.form.get('activities').upper(),
            quota_total=request.form.get('quota_total', type=int),
            quota_current=0,
            lab_chief_id=current_user.id,
            is_active=True,
            start_date=start_dt, # Fecha real del formulario
            end_date=end_dt
        )
        
        db.session.add(new_project)
        db.session.commit()
        flash(f"Proyecto '{name}' creado exitosamente con cupo para {quota} alumnos.", "success")
        
    except Exception as e:
        db.session.rollback()
        print(f"ERROR AL CREAR PROYECTO: {e}") # Esto saldrá en tu terminal negra
        flash(f"Error al guardar en la base de datos: {str(e)}", "danger")
        
    return redirect(url_for('auth.lab_chief_dashboard'))

@auth_bp.route('/lab-chief/approve-student/<int:request_id>', methods=['POST'])
@login_required
def lab_approve_student(request_id):
    if current_user.role != 'lab_chief' and current_user.role != 'dept_chief':
        return "No autorizado", 403
        
    req = ServiceRequest.query.get_or_404(request_id)
    
    # Cambiamos a EN_PROCESO
    req.status = RequestStatus.EN_PROCESO
    req.start_date = datetime.utcnow().date()
    
    # Registramos el template de aceptación vigente
    req.aceptacion_template = tm.get_current_template('aceptacion')
    
    # Actualizamos el cupo del proyecto
    req.project.quota_current += 1

    
    try:
        db.session.commit()
        flash(f'Has aceptado a {req.student.full_name}.', 'success')
    except:
        db.session.rollback()
        flash('Error al procesar aceptación.', 'danger')
        
    return redirect(url_for('auth.lab_chief_dashboard'))     

@auth_bp.route('/lab-chief/my-projects')
@login_required
def lab_my_projects():
    all_projects = Project.query.filter_by(lab_chief_id=current_user.id).all()
    
    active_projects = [p for p in all_projects if p.is_active]
    history_projects = [p for p in all_projects if not p.is_active]
    
    return render_template('lab/my_projects.html', 
                         active_projects=active_projects,
                         history_projects=history_projects)

@auth_bp.route('/lab-chief/statistics')
@login_required
def lab_statistics():
    projects = Project.query.filter_by(lab_chief_id=current_user.id).all()
    
    stats = {
        'total_cupos': sum(p.quota_total for p in projects),
        'ocupados': sum(p.quota_current for p in projects),
        'proyectos_activos': len([p for p in projects if p.is_active])
    }
    
    return render_template('lab/statistics.html', stats=stats, projects=projects)

@auth_bp.route('/lab-chief/manage-students')
@login_required
def lab_manage_students():
    # Validación de rol
    user_role = str(current_user.role)
    if user_role != 'lab_chief':
        return redirect(url_for('auth.dashboard_redirect'))

    # Obtenemos los alumnos que ya están aceptados en proyectos de este jefe
    active_students = ServiceRequest.query.join(Project).filter(
        Project.lab_chief_id == current_user.id,
        ServiceRequest.status == RequestStatus.EN_PROCESO
    ).all()

    # Añadimos datos de progreso a cada estudiante
    for req in active_students:
        req.student_progress = get_student_progress(req.student_id)

    return render_template('lab/manage_students.html', students=active_students)

@auth_bp.route('/lab-chief/estudiante/<int:estudiante_id>/reportes')
@login_required
def lab_student_reports(estudiante_id):
    # Validación de rol
    if current_user.role != 'lab_chief':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    # Verificar que el estudiante pertenece a un proyecto del jefe
    student = User.query.get_or_404(estudiante_id)
    active_request = ServiceRequest.query.join(Project).filter(
        ServiceRequest.student_id == estudiante_id,
        Project.lab_chief_id == current_user.id,
        ServiceRequest.status == RequestStatus.EN_PROCESO
    ).first()
    
    if not active_request:
        flash("Este estudiante no está bajo tu supervisión.", "danger")
        return redirect(url_for('auth.lab_manage_students'))
    
    # Obtener todos los reportes bimestrales del estudiante
    reportes = ReporteBimestral.query.filter_by(
        service_request_id=active_request.id
    ).order_by(ReporteBimestral.numero_reporte.asc()).all()
    
    return render_template('lab/student_reports.html', 
                         student=student, 
                         reportes=reportes,
                         active_request=active_request)

@auth_bp.route('/lab-chief/estudiante/<int:estudiante_id>/dar-de-baja', methods=['POST'])
@login_required
def lab_unenroll_student(estudiante_id):
    # Validación de rol
    if current_user.role != 'lab_chief':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    # Verificar que el estudiante pertenece a un proyecto del jefe
    active_request = ServiceRequest.query.join(Project).filter(
        ServiceRequest.student_id == estudiante_id,
        Project.lab_chief_id == current_user.id,
        ServiceRequest.status == RequestStatus.EN_PROCESO
    ).first()
    
    if not active_request:
        flash("Este estudiante no está bajo tu supervisión.", "danger")
        return redirect(url_for('auth.lab_manage_students'))
    
    # Cambiar estado a BAJA
    active_request.status = RequestStatus.BAJA
    
    try:
        db.session.commit()
        flash(f"El estudiante {active_request.student.full_name} ha sido dado de baja exitosamente.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Error al dar de baja al estudiante: {str(e)}", "danger")
    
    return redirect(url_for('auth.lab_manage_students'))


@auth_bp.route('/lab-chief/evaluaciones')
@login_required
def lab_evaluaciones_dashboard():
    if current_user.role != 'lab_chief':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.login'))

    # Get pending reports from students in projects managed by this lab chief
    my_projects = Project.query.filter_by(lab_chief_id=current_user.id).all()
    my_project_ids = [p.id for p in my_projects]

    pending_reports = ReporteBimestral.query.join(ServiceRequest).filter(
        ServiceRequest.project_id.in_(my_project_ids),
        ReporteBimestral.estado == 'Pendiente'
    ).all()
    
    # NUEVO: Reportes Finales Pendientes
    pending_finals = ReporteFinal.query.join(ServiceRequest).filter(
        ServiceRequest.project_id.in_(my_project_ids),
        ReporteFinal.estado == 'En Revisión'
    ).all()

    return render_template('lab/dashboard_evaluaciones.html', reportes=pending_reports, reportes_finales=pending_finals)





@auth_bp.route('/evaluar-reporte/<int:id>', methods=['GET', 'POST'])
@login_required
def evaluar_reporte(id):
    if current_user.role not in ['lab_chief', 'dept_chief']:
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.login'))

    reporte = ReporteBimestral.query.get_or_404(id)

    # Verify the report belongs to a project managed by this user (lab chief or admin)
    if reporte.service_request.project.lab_chief_id != current_user.id:
        flash("No tienes permisos para evaluar este reporte.", "danger")
        if current_user.role == 'dept_chief':
             return redirect(url_for('auth.admin_evaluaciones_dashboard'))
        return redirect(url_for('auth.lab_evaluaciones_dashboard'))

    if request.method == 'POST':
        # Update evaluation fields
        reporte.eval_resp_1 = int(request.form.get('ev_jefe_1', 0))
        reporte.eval_resp_2 = int(request.form.get('ev_jefe_2', 0))
        reporte.eval_resp_3 = int(request.form.get('ev_jefe_3', 0))
        reporte.eval_resp_4 = int(request.form.get('ev_jefe_4', 0))
        reporte.eval_resp_5 = int(request.form.get('ev_jefe_5', 0))
        reporte.eval_resp_6 = int(request.form.get('ev_jefe_6', 0))
        reporte.eval_resp_7 = int(request.form.get('ev_jefe_7', 0))
        reporte.observaciones_resp = request.form.get('obs_jefe')
        reporte.estado = 'Aprobado'

        try:
            db.session.commit()
            flash('Evaluación guardada exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash('Error al guardar la evaluación.', 'danger')

            flash('Error al guardar la evaluación.', 'danger')

        if current_user.role == 'dept_chief':
             return redirect(url_for('auth.admin_evaluaciones_dashboard'))
        return redirect(url_for('auth.lab_evaluaciones_dashboard'))

    return render_template('reportes/evaluar.html', reporte=reporte)

@auth_bp.route('/reporte-bimestral', methods=['GET', 'POST'])
@login_required
def reporte_bimestral():
    if request.method == 'POST':
        # Extraer actividades de los 8 campos del formulario
        lista_actividades = []
        for i in range(1, 9):
            act = request.form.get(f'actividad_{i}')
            if act: lista_actividades.append(act)
        
        # Calcular horas_acumuladas antes de crear el objeto
        # Suponemos que si es el primer reporte, horas_acumuladas = horas_bimestre
        # Si no, sumamos las horas del bimestre actual a las horas acumuladas del reporte anterior
        
        # Primero, recuperamos el último reporte del usuario
        last_report = ReporteBimestral.query.join(ServiceRequest).filter(
            ServiceRequest.student_id == current_user.id
        ).order_by(ReporteBimestral.numero_reporte.desc()).first()
        
        horas_bimestre_actual = int(request.form.get('horas_b', 0))
        
        if last_report:
            horas_acumuladas_calc = last_report.horas_acumuladas + horas_bimestre_actual
        else:
            horas_acumuladas_calc = horas_bimestre_actual

        nuevo_reporte = ReporteBimestral(
            numero_reporte=request.form.get('numero_reporte'),
            fecha_inicio=datetime.strptime(request.form.get('inicio'), '%Y-%m-%d'),
            fecha_fin=datetime.strptime(request.form.get('fin'), '%Y-%m-%d'),
            horas_bimestre=horas_bimestre_actual,
            horas_acumuladas=horas_acumuladas_calc, # Corregido: ahora se calcula
            actividades="|".join(lista_actividades),
            # se capturan todas las evaluaciones del 0 al 4
            auto_est_1=request.form.get('est_1'), 
            # ... resto de campos (asegúrate de que todos los campos nullable=False estén presentes)
            # service_request_id no es directamente de user_id, sino de la solicitud activa
            service_request_id=current_user.requests[0].id if current_user.requests else None,
            template_filename=tm.get_current_template('bimestral')
        )

        if nuevo_reporte.service_request_id is None:
            flash('Debes tener una solicitud de servicio social activa para enviar un reporte.', 'danger')
            return redirect(url_for('auth.student_dashboard_reportes'))
        
        db.session.add(nuevo_reporte)
        db.session.commit()
        flash('Reporte guardado exitosamente', 'success')
        return redirect(url_for('auth.student_dashboard_reportes')) # Corregido: Redirige a la vista de reportes del estudiante
        
    return render_template('reporte_form.html')

# --- VISTAS DE ESTUDIANTE ---

@auth_bp.route('/student/catalog')
@login_required
def project_catalog():
    # Validación de rol
    if current_user.role != 'student':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    # Obtener todos los proyectos disponibles
    projects = Project.query.filter_by(is_active=True).all()
    
    # Verificar si el estudiante ya tiene una solicitud activa
    has_active_request = ServiceRequest.query.filter(
        ServiceRequest.student_id == current_user.id,
        ServiceRequest.status.in_([RequestStatus.PENDIENTE, RequestStatus.APROBADA_DEPTO, RequestStatus.EN_PROCESO])
    ).first() is not None
    
    return render_template('student/catalog.html', projects=projects, has_active_request=has_active_request)


@auth_bp.route('/student/my-reports')
@login_required
def student_dashboard_reportes():
    # Esta es la ruta para el botón "Mis Reportes"
    reportes = ReporteBimestral.query.join(ServiceRequest).filter(
        ServiceRequest.student_id == current_user.id
    ).order_by(ReporteBimestral.numero_reporte.asc()).all()
    total_horas = sum(r.horas_bimestre for r in reportes) if reportes else 0
    return render_template('student/dashboard_reportes.html', reportes=reportes, total_horas=total_horas)

@auth_bp.route('/student/new-report', methods=['GET', 'POST'])
@login_required
def nuevo_reporte():
    # Verificar si el estudiante tiene un proyecto activo
    active_request = ServiceRequest.query.filter_by(
        student_id=current_user.id,
        status=RequestStatus.EN_PROCESO
    ).first()
    has_active_project = active_request is not None

    if request.method == 'POST':
        if not has_active_project:
            flash('Debes tener un proyecto de servicio social activo para enviar un reporte.', 'danger')
            return redirect(url_for('auth.student_dashboard_reportes'))

        # Lógica para guardar actividades
        lista_actividades = [request.form.get(f'actividad_{i}') for i in range(1, 9) if request.form.get(f'actividad_{i}')]

        # Calcular horas_acumuladas antes de crear el objeto
        last_report = ReporteBimestral.query.join(ServiceRequest).filter(
            ServiceRequest.student_id == current_user.id
        ).order_by(ReporteBimestral.numero_reporte.desc()).first()
        
        horas_bimestre_actual = int(request.form.get('horas_b', 0))
        if last_report:
            horas_acumuladas_calc = last_report.horas_acumuladas + horas_bimestre_actual
        else:
            horas_acumuladas_calc = horas_bimestre_actual

        nuevo = ReporteBimestral(
            numero_reporte=request.form.get('numero_reporte'),
            fecha_inicio=datetime.strptime(request.form.get('inicio'), '%Y-%m-%d'),
            fecha_fin=datetime.strptime(request.form.get('fin'), '%Y-%m-%d'),
            horas_bimestre=horas_bimestre_actual,
            horas_acumuladas=horas_acumuladas_calc,
            actividades="|".join(lista_actividades),
            observaciones_est=request.form.get('obs_est'),
            estado='Pendiente',
            service_request_id=active_request.id,
            template_filename=tm.get_current_template('bimestral')
        )

        
        # Guardar autoevaluación
        for i in range(1, 9):
            val = request.form.get(f'auto_{i}', type=int)
            if val is not None:
                setattr(nuevo, f'auto_est_{i}', val)

        db.session.add(nuevo)
        db.session.commit()
        flash('Reporte enviado a revisión exitosamente.', 'success')
        return redirect(url_for('auth.student_dashboard_reportes'))

    return render_template('student/nuevo_reporte.html', has_active_project=has_active_project)

@auth_bp.route('/student/my-project') # <--- Ruta para student_my_projects
@login_required
def student_my_project():
    # Ruta para el botón "Mis Proyectos"
    solicitud = ServiceRequest.query.filter_by(student_id=current_user.id).first()
    return render_template('student/my_project.html', solicitud=solicitud)

@auth_bp.route('/admin/evaluaciones')
@login_required
def admin_evaluaciones_dashboard():
    if current_user.role != 'dept_chief':
        flash("Acceso no autorizado.", "danger")
        return redirect(url_for('auth.login'))

    # El admin ve todos los reportes de todos los proyectos
    pending_reports = ReporteBimestral.query.filter_by(estado='Pendiente').all()
    pending_finals = ReporteFinal.query.filter_by(estado='En Revisión').all()

    return render_template('admin/evaluaciones.html', reportes=pending_reports, reportes_finales=pending_finals)

@auth_bp.route('/reporte/descargar/<int:id>')
@login_required
def descargar_reporte_bimestral(id):
    reporte = ReporteBimestral.query.get_or_404(id)
    
    # Verificación de permisos
    is_owner = reporte.service_request.student_id == current_user.id
    is_lab_chief = reporte.service_request.project.lab_chief_id == current_user.id
    is_admin = current_user.role == 'dept_chief'
    
    if not (is_owner or is_lab_chief or is_admin): 
        flash("No tienes permiso para descargar este reporte.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))

        return redirect(url_for('auth.dashboard_redirect'))

    # Determinar template
    template_file = reporte.template_filename or tm.get_current_template('bimestral')
    template_path = tm.get_template_path(template_file)
    
    # Fallback si el archivo versionado no existe (ej. borrado manual)
    if not os.path.exists(template_path):
        template_path = "app/static/templates/reporte_bimestral.docx"

    from app.utils import ReporteBimestralGenerator

    
    filename = f"Reporte_{reporte.numero_reporte}_{reporte.service_request.student.control_number}.docx"
    saved_path = os.path.abspath(os.path.join("app/static/generated_docs", f"project_{reporte.service_request.project_id}", filename))
    
    if os.path.exists(saved_path):
        return send_file(saved_path, as_attachment=True, download_name=filename)

    try:
        file_stream = ReporteBimestralGenerator.generar_docx(reporte, template_path)
        check_and_save_file(file_stream, reporte.service_request.project_id, filename)
        
        return send_file(file_stream, as_attachment=True, download_name=filename)
    except Exception as e:
        flash(f"Error generando el documento: {str(e)}", "danger")
        return redirect(url_for('auth.dashboard_redirect'))

@auth_bp.route('/student/final-report', methods=['GET', 'POST'])
@login_required
def student_final_report():
    # 1. Verificar Proyecto Activo y Horas
    active_request = ServiceRequest.query.filter_by(student_id=current_user.id, status=RequestStatus.EN_PROCESO).first()
    if not active_request:
        flash("No tienes un proyecto activo para realizar el reporte final.", "warning")
        return redirect(url_for('auth.student_dashboard_reportes'))
        
    # Verificar horas acumuladas (deben sumar >= 500 según reglamento)
    from app.services import get_student_progress
    progress = get_student_progress(current_user.id)
    total_horas = progress['total_horas']
    
    if total_horas < 500:
        # Debug para el usuario: mostrar cuántas horas lleva y de cuántos reportes
        count_aprobados = len([r for r in active_request.reports_bimestrales if r.estado in ['Aprobado', 'Evaluado', 'Validado']])
        flash(f"Aún no cumples con las 500 horas reglamentarias. Llevas {total_horas} horas en {count_aprobados} reportes aprobados.", "warning")
        return redirect(url_for('auth.student_dashboard'))

    # Obtener o crear el reporte final (Borrador)
    reporte = ReporteFinal.query.filter_by(service_request_id=active_request.id).first()
    
    if request.method == 'POST':
        if not reporte:
            reporte = ReporteFinal(
                service_request_id=active_request.id,
                template_filename=tm.get_current_template('final')
            )
            db.session.add(reporte)

            
        # Captura de datos del formulario
        reporte.presentacion = request.form.get('presentacion')
        
        # Guardar reflexiones como listas JSON
        reporte.aprendizaje = json.dumps(request.form.getlist('apr[]'), ensure_ascii=False)
        reporte.beneficio = json.dumps(request.form.getlist('ben[]'), ensure_ascii=False)
        reporte.conocimientos = json.dumps(request.form.getlist('con[]'), ensure_ascii=False)
        
        # Actividades (JSON)
        # Asumiendo que el form envía arrays act_desc[], act_logro[], act_evid[]
        actividades = []
        descripciones = request.form.getlist('act_desc[]')
        logros = request.form.getlist('act_logro[]')
        evidencias = request.form.getlist('act_evid[]')
        
        for i in range(len(descripciones)):
            if descripciones[i].strip(): # Solo agregar si hay descripción
                actividades.append({
                    "desc": descripciones[i],
                    "logro": logros[i] if i < len(logros) else "",
                    "evid": evidencias[i] if i < len(evidencias) else ""
                })
        reporte.actividades = json.dumps(actividades)
        
        # Autoevaluación
        for i in range(1, 9):
            val = request.form.get(f'auto_est_{i}', type=int)
            setattr(reporte, f'auto_est_{i}', val)
            
        # Cambiar estado a En Revisión
        reporte.estado = 'En Revisión'
        
        try:
            db.session.commit()
            flash("Reporte Final enviado a revisión.", "success")
            return redirect(url_for('auth.student_dashboard_reportes'))
        except Exception as e:
            db.session.rollback()
            flash("Error al guardar el reporte: " + str(e), "danger")

    return render_template('student/final_report.html', reporte=reporte)

@auth_bp.route('/lab-chief/final-report/<int:id>', methods=['GET', 'POST'])
@login_required
def lab_chief_final_report(id):
    # Validar permisos (Jefe o Admin)
    if current_user.role not in ['lab_chief', 'dept_chief']:
        flash("Acceso no autorizado", "danger")
        return redirect(url_for('auth.login'))
        
    reporte = ReporteFinal.query.get_or_404(id)
    
    # Validar ownership del proyecto
    if reporte.service_request.project.lab_chief_id != current_user.id:
        flash("No gestionas este proyecto.", "danger")
        return redirect(url_for('auth.lab_evaluaciones_dashboard'))
        
    if request.method == 'POST':
        # Guardar evaluación del jefe
        for i in range(1, 8):
            val = request.form.get(f'eval_resp_{i}', type=int)
            setattr(reporte, f'eval_resp_{i}', val)
            
        reporte.observaciones_resp = request.form.get('observaciones_resp')
        reporte.calificacion_final = request.form.get('calificacion_final', type=float)
        
        # Validar horas antes de aprobar finalmente (Regla 500 hrs)
        from app.services import get_student_progress
        progress = get_student_progress(reporte.service_request.student_id)
        if progress['total_horas'] < 500:
            flash(f"No se puede aprobar el reporte final: El alumno solo tiene {progress['total_horas']} horas aprobadas (mínimo 500).", "danger")
            return redirect(url_for('auth.lab_evaluaciones_dashboard'))

        reporte.estado = 'Aprobado'
        
        # Marcar el ServiceRequest como TERMINADO/APROBADO
        reporte.service_request.status = RequestStatus.APROBADO
        
        try:
            db.session.commit()
            flash("Evaluación de Reporte Final guardada.", "success")
            if current_user.role == 'dept_chief':
                return redirect(url_for('auth.admin_evaluaciones_dashboard'))
            return redirect(url_for('auth.lab_evaluaciones_dashboard'))
        except Exception as e:
            db.session.rollback()
            flash("Error al guardar: " + str(e), "danger")
            
    # Parsear JSON para mostrar actividades en la vista de evaluación
    import json
    try:
        actividades_data = json.loads(reporte.actividades) if reporte.actividades else []
    except:
        actividades_data = []

    return render_template('lab/evaluate_final.html', reporte=reporte, actividades=actividades_data)

@auth_bp.route('/reporte-final/descargar/<int:id>')
@login_required
def descargar_reporte_final(id):
    """
    Descarga el Reporte Final en formato Word (.docx).
    
    Esta ruta genera dinámicamente un documento Word basado en la plantilla
    Reporte_Final.docx, reemplazando todas las etiquetas con los datos del
    estudiante, proyecto, actividades y evaluaciones.
    
    Args:
        id: ID del ReporteFinal en la base de datos
        
    Returns:
        Archivo Word para descarga o redirección con mensaje de error
    """
    # 1. Obtener el reporte de la base de datos
    reporte = ReporteFinal.query.get_or_404(id)
    
    # 2. Validar permisos de acceso
    # Solo puede descargar: el estudiante dueño o el jefe del proyecto
    is_owner = reporte.service_request.student_id == current_user.id
    is_chief = reporte.service_request.project.lab_chief_id == current_user.id
    is_admin = current_user.role == 'dept_chief'
    
    if not (is_owner or is_chief or is_admin):
        flash("No tienes permiso para descargar este reporte.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
    
    # 3. Definir la ruta de la plantilla
    # 3. Definir la ruta de la plantilla
    template_file = reporte.template_filename or tm.get_current_template('final')
    template_path = tm.get_template_path(template_file)
    
    if not os.path.exists(template_path):
        # Fallback a default
        template_path = "app/static/templates/Reporte_Final.docx"

    
    try:
        # 4. Verificar que la plantilla existe
        import os
        if not os.path.exists(template_path):
            print(f"ERROR: Plantilla no encontrada en {template_path}")
            flash("Error: La plantilla del reporte no se encuentra en el servidor.", "danger")
            return redirect(url_for('auth.dashboard_redirect'))
        
        # 5. Generar el documento usando la clase ReporteFinalGenerator
        file_stream = ReporteFinalGenerator.generar_docx(reporte, template_path)
        
        # 6. Preparar el nombre del archivo para descarga
        student_control = reporte.service_request.student.control_number
        filename = f"ReporteFinal_{student_control}.docx"
        
        saved_path = os.path.join("app/static/generated_docs", f"project_{reporte.service_request.project_id}", filename)
        if os.path.exists(saved_path):
            return send_file(saved_path, as_attachment=True, download_name=filename)
        
        # 7. Enviar el archivo al navegador
        check_and_save_file(file_stream, reporte.service_request.project_id, filename)
        
        return send_file(
            file_stream,
            as_attachment=True,
            download_name=filename,
            mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        
    except FileNotFoundError as e:
        print(f"ERROR: Archivo no encontrado - {str(e)}")
        flash(f"Error: No se encontró la plantilla del reporte.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
        
    except json.JSONDecodeError as e:
        print(f"ERROR: Error al parsear JSON de actividades - {str(e)}")
        flash("Error: Los datos de actividades están corruptos. Contacta al administrador.", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
        
    except Exception as e:
        # Log detallado del error para debugging
        print(f"ERROR al generar Reporte Final (ID: {id}): {str(e)}")
        import traceback
        traceback.print_exc()
        
        flash(f"Error al generar el documento: {str(e)}", "danger")
        return redirect(url_for('auth.dashboard_redirect'))
# --- RUTAS DE SUPER ADMIN (Gestión de Admins y Formatos) ---

@auth_bp.route('/super-admin/admins', methods=['GET', 'POST'])
@login_required
def manage_admins():
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
        
    if request.method == 'POST':
        try:
            full_name = request.form.get('full_name').upper()
            control_number = request.form.get('control_number')
            department = request.form.get('department').upper() if request.form.get('department') else None
            password = request.form.get('password')
            
            if User.query.filter_by(control_number=control_number).first():
                flash('El usuario ya existe.', 'warning')
            else:
                new_admin = User(
                    full_name=full_name,
                    control_number=control_number,
                    department=department,
                    role=Role.DEPT_CHIEF.value
                )
                new_admin.set_password(password)
                db.session.add(new_admin)
                db.session.commit()
                flash('Administrador (Jefe de Depto) creado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear administrador: {e}', 'danger')
            
    admins = User.query.filter_by(role=Role.DEPT_CHIEF.value).all()
    return render_template('super_admin/manage_admins.html', admins=admins)

@auth_bp.route('/super-admin/admins/edit/<int:user_id>', methods=['POST'])
@login_required
def edit_admin(user_id):
    if current_user.role != 'sys_admin': return "No autorizado", 403
    
    admin = User.query.get_or_404(user_id)
    try:
        admin.full_name = request.form.get('full_name').upper()
        admin.control_number = request.form.get('control_number')
        admin.department = request.form.get('department').upper() if request.form.get('department') else None
        
        password = request.form.get('password')
        if password:
            admin.set_password(password)
            
        db.session.commit()
        flash('Administrador actualizado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al actualizar: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_admins'))


@auth_bp.route('/super-admin/admins/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_admin(user_id):
    if current_user.role != 'sys_admin': return "No autorizado", 403
    
    admin = User.query.get_or_404(user_id)
    try:
        db.session.delete(admin)
        db.session.commit()
        flash('Administrador eliminado.', 'success')
    except:
        db.session.rollback()
        flash('Error al eliminar.', 'danger')
    
    return redirect(url_for('auth.manage_admins'))

@auth_bp.route('/super-admin/formats')
@login_required
def manage_formats():
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
        
    formats = [
        {"name": "Oficio de Solicitud", "filename": tm.get_current_template('solicitud'), "key": "oficio_solicitud"},
        {"name": "Oficio de Aceptación", "filename": tm.get_current_template('aceptacion'), "key": "oficio_aceptacion"}, 
        {"name": "Reporte Bimestral", "filename": tm.get_current_template('bimestral'), "key": "reporte_bimestral"},
        {"name": "Reporte Final", "filename": tm.get_current_template('final'), "key": "reporte_final"}
    ]
    return render_template('super_admin/manage_formats.html', formats=formats)


@auth_bp.route('/super-admin/upload-format', methods=['POST'])
@login_required
def upload_format():
    if current_user.role != 'sys_admin': return "No autorizado", 403
    
    if 'file' not in request.files:
        flash('No se seleccionó ningún archivo.', 'warning')
        return redirect(url_for('auth.manage_formats'))
        
    file = request.files['file']
    filename = request.form.get('filename')
    
    if file.filename == '':
        flash('No se seleccionó ningún archivo.', 'warning')
        return redirect(url_for('auth.manage_formats'))
        
    if file and filename:
        import os
        from datetime import datetime
        
        # Generar nombre versionado
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        name_only, ext = os.path.splitext(filename)
        new_filename = f"{name_only}_{timestamp}{ext}"
        
        save_path = os.path.join("app/static/templates", new_filename)
        
        # Mapeo de filename original -> template key
        # Esto asume que el input hidden 'filename' en el HTML envía el nombre base (ej. oficio_solicitud.docx)
        # O necesitamos un nuevo campo 'key' en el form.
        # Vamos a inferir la key basado en el filename original esperado.
        
        key_map = {
            "oficio_solicitud.docx": "oficio_solicitud",
            "oficio_aceptacion.docx": "oficio_aceptacion",
            "reporte_bimestral.docx": "reporte_bimestral",
            "Reporte_Final.docx": "reporte_final"
        }
        
        # Si el usuario sube algo con nombre distinto, esto puede fallar. 
        # Lo ideal es modificar el form para enviar la 'key'.
        # Por ahora, checkeamos keys.
        
        target_key = request.form.get('key') # Vamos a añadir este campo al form HTML
        
        if not target_key:
             # Fallback: intentar adivinar por el nombre
             target_key = key_map.get(filename)
        
        if target_key:
            try:
                file.save(save_path)
                
                # Actualizar config
                tm.update_template(target_key, new_filename)
                
                flash(f'Archivo actualizado correctamente. Nueva versión: {new_filename}', 'success')
            except Exception as e:
                flash(f'Error al guardar el archivo: {e}', 'danger')
        else:
            flash('No se pudo identificar el tipo de formato. Asegúrate de usar el formulario correcto.', 'danger')
            
    return redirect(url_for('auth.manage_formats'))


# --- GESTIÓN DE LABORATORIOS ---
@auth_bp.route('/super_admin/manage_laboratories', methods=['GET', 'POST'])
@login_required
def manage_laboratories():
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        name = request.form.get('name')
        location = request.form.get('location')
        description = request.form.get('description')
        
        if name and location:
            new_lab = Laboratory(name=name, location=location, description=description)
            try:
                db.session.add(new_lab)
                db.session.commit()
                flash('Laboratorio creado exitosamente.', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Error al crear el laboratorio: {str(e)}', 'danger')
        else:
            flash('Por favor completa todos los campos requeridos.', 'warning')
            
        return redirect(url_for('auth.manage_laboratories'))

    try:
        laboratories = Laboratory.query.all()
    except Exception as e:
        laboratories = []
        flash(f'Error al cargar laboratorios: {str(e)}', 'danger')
        
    return render_template('super_admin/manage_laboratories.html', laboratories=laboratories)

@auth_bp.route('/super_admin/delete_laboratory/<int:lab_id>', methods=['POST'])
@login_required
def delete_laboratory(lab_id):
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    lab = Laboratory.query.get_or_404(lab_id)
    try:
        # Verificar si tiene jefes asignados
        if lab.chiefs:
            flash('No se puede eliminar el laboratorio porque tiene jefes de laboratorio asignados.', 'warning')
        else:
            db.session.delete(lab)
            db.session.commit()
            flash('Laboratorio eliminado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar el laboratorio: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_laboratories'))

@auth_bp.route('/super_admin/edit_laboratory/<int:lab_id>', methods=['POST'])
@login_required
def edit_laboratory(lab_id):
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    lab = Laboratory.query.get_or_404(lab_id)
    
    try:
        lab.name = request.form.get('name')
        lab.location = request.form.get('location')
        lab.description = request.form.get('description')
        
        db.session.commit()
        flash('Laboratorio actualizado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al actualizar el laboratorio: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_laboratories'))

# --- GESTIÓN DE JEFES DE LAB ---
@auth_bp.route('/super_admin/manage_lab_chiefs', methods=['GET', 'POST'])
@login_required
def manage_lab_chiefs():
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        control_number = request.form.get('control_number')
        full_name = request.form.get('full_name').upper()
        password = request.form.get('password')
        lab_id = request.form.get('lab_id')

        user_exists = User.query.filter_by(control_number=control_number).first()
        if user_exists:
            flash('El usuario ya existe.', 'danger')
        else:
            try:
                new_chief = User(
                    control_number=control_number,
                    full_name=full_name,
                    role='lab_chief',
                    lab_id=lab_id
                )
                new_chief.set_password(password)
                db.session.add(new_chief)
                db.session.commit()
                flash('Jefe de Laboratorio creado exitosamente.', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Error al crear el usuario: {str(e)}', 'danger')
        
        return redirect(url_for('auth.manage_lab_chiefs'))

    try:
        chiefs = User.query.filter_by(role='lab_chief').all()
        laboratories = Laboratory.query.all()
    except Exception as e:
        chiefs = []
        laboratories = []
        flash(f'Error al cargar datos: {str(e)}', 'danger')
        
    return render_template('super_admin/manage_lab_chiefs.html', chiefs=chiefs, laboratories=laboratories)

@auth_bp.route('/super_admin/manage_lab_chiefs/edit/<int:user_id>', methods=['POST'])
@login_required
def edit_lab_chief(user_id):
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    user = User.query.get_or_404(user_id)
    if user.role != 'lab_chief':
        return "No autorizado", 403

    try:
        user.full_name = request.form.get('full_name').upper()
        user.control_number = request.form.get('control_number')
        user.lab_id = request.form.get('lab_id')
        
        password = request.form.get('password')
        if password:
            user.set_password(password)
            
        db.session.commit()
        flash('Jefe de Laboratorio actualizado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al actualizar: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_lab_chiefs'))


@auth_bp.route('/super_admin/delete_lab_chief/<int:user_id>', methods=['POST'])
@login_required
def delete_lab_chief(user_id):
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    user = User.query.get_or_404(user_id)
    if user.role != 'lab_chief':
        flash('El usuario no es un Jefe de Laboratorio.', 'danger')
        return redirect(url_for('auth.manage_lab_chiefs'))

    try:
        db.session.delete(user)
        db.session.commit()
        flash('Jefe de Laboratorio eliminado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar el usuario: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_lab_chiefs'))

# --- LISTA DE ALUMNOS ---
@auth_bp.route('/super_admin/manage_students', methods=['GET', 'POST'])
@login_required
def manage_students():
    if current_user.role != 'sys_admin':
        return redirect(url_for('auth.dashboard_redirect'))
    
    if request.method == 'POST':
        try:
            full_name = request.form.get('full_name').upper()
            control_number = request.form.get('control_number')
            password = request.form.get('password')
            career = request.form.get('career')
            semester = request.form.get('semester')
            
            if User.query.filter_by(control_number=control_number).first():
                flash('El alumno ya existe.', 'warning')
            else:
                new_student = User(
                    full_name=full_name,
                    control_number=control_number,
                    role='student',
                    career=career,
                    semester=semester,
                    horas_acumuladas=0
                )
                new_student.set_password(password)
                db.session.add(new_student)
                db.session.commit()
                flash('Alumno registrado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear alumno: {str(e)}', 'danger')
        return redirect(url_for('auth.manage_students'))
    
    try:
        students = User.query.filter_by(role='student').all()
    except Exception as e:
        students = []
        flash(f'Error al cargar alumnos: {str(e)}', 'danger')
        
    return render_template('super_admin/manage_students.html', students=students)

@auth_bp.route('/super_admin/edit_student/<int:user_id>', methods=['POST'])
@login_required
def edit_student(user_id):
    if current_user.role != 'sys_admin':
        return "No autorizado", 403
        
    student = User.query.get_or_404(user_id)
    
    try:
        student.full_name = request.form.get('full_name').upper()
        student.control_number = request.form.get('control_number')
        student.career = request.form.get('career')
        student.semester = request.form.get('semester')
        
        password = request.form.get('password')
        if password:
            student.set_password(password)
            
        db.session.commit()
        flash('Datos del alumno actualizados.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al actualizar: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_students'))

@auth_bp.route('/super_admin/delete_student/<int:user_id>', methods=['POST'])
@login_required
def delete_student(user_id):
    if current_user.role != 'sys_admin':
        return "No autorizado", 403
        
    student = User.query.get_or_404(user_id)
    
    try:
        db.session.delete(student)
        db.session.commit()
        flash('Alumno eliminado correctamente.', 'success')
    except Exception as e:
        db.session.rollback()
        flash(f'Error al eliminar: {str(e)}', 'danger')
        
    return redirect(url_for('auth.manage_students'))
