from app import create_app, db
from app.models import User, Project, Role, Laboratory, ServiceRequest, RequestStatus, ReporteBimestral, ReporteFinal
from datetime import date, datetime, timedelta
from sqlalchemy import text
import json

app = create_app()

def reseed_all():
    with app.app_context():
        print("--- INICIANDO RESET COMPLETO DE BASE DE DATOS ---")
        
        # 1. Limpieza total
        print("Deshabilitando checks de llaves foráneas...")
        db.session.execute(text('SET FOREIGN_KEY_CHECKS = 0'))
        db.session.commit()
        
        print("Eliminando todas las tablas...")
        db.drop_all()
        
        print("Creando todas las tablas...")
        db.create_all()
        
        db.session.execute(text('SET FOREIGN_KEY_CHECKS = 1'))
        db.session.commit()
        print("Tablas creadas exitosamente.")

        # 2. Laboratorios (3 laboratorios)
        print("Creando laboratorios...")
        lab1 = Laboratory(name="Laboratorio de Sistemas", location="Edificio K, Planta Alta", description="Laboratorio especializado en desarrollo de software y redes.")
        lab2 = Laboratory(name="Laboratorio de Electrónica", location="Edificio L, Planta Baja", description="Laboratorio para prototipado y circuitos.")
        lab3 = Laboratory(name="Laboratorio de Ciencias Básicas", location="Edificio C, Ala Norte", description="Laboratorio interdisciplinario para investigación básica.")
        db.session.add_all([lab1, lab2, lab3])
        db.session.commit()

        # 3. Usuarios
        print("Creando usuarios...")
        
        # ADMIN (Jefe de Depto - Nombre solicitado)
        admin = User(
            control_number="ADMIN01",
            full_name="DR. JORGE NORBERTO MONDRAGÓN REYES",
            role=Role.DEPT_CHIEF.value,
            email="direccion@aguascalientes.tecnm.mx",
            first_name="JORGE NORBERTO",
            last_name_paterno="MONDRAGÓN",
            last_name_materno="REYES"
        )
        admin.set_password("admin123")

        # Jefes de Lab
        jefe_sistemas = User(
            control_number="JEFE01",
            full_name="DRA. ANA MARÍA LÓPEZ",
            role=Role.LAB_CHIEF.value,
            email="ana.lopez@aguascalientes.tecnm.mx",
            lab_id=lab1.id
        )
        jefe_sistemas.set_password("jefe123")

        jefe_electronica = User(
            control_number="JEFE02",
            full_name="ING. ROBERTO CARLOS SOTO",
            role=Role.LAB_CHIEF.value,
            email="roberto.soto@aguascalientes.tecnm.mx",
            lab_id=lab2.id
        )
        jefe_electronica.set_password("jefe123")

        jefe_ciencias = User(
            control_number="JEFE03",
            full_name="M.C. PATRICIA JIMÉNEZ",
            role=Role.LAB_CHIEF.value,
            email="patricia.jimenez@aguascalientes.tecnm.mx",
            lab_id=lab3.id
        )
        jefe_ciencias.set_password("jefe123")

        # Alumnos (10 alumnos)
        alumnos = []
        carreras = ["INGENIERÍA EN SISTEMAS COMPUTACIONALES", "INGENIERÍA ELECTRÓNICA", "INGENIERÍA INDUSTRIAL", "INGENIERÍA MECÁNICA"]
        
        for i in range(1, 11):
            nc = f"1915000{i}" if i < 10 else f"191500{i}"
            alumno = User(
                control_number=nc,
                full_name=f"ALUMNO PRUEBA {i}",
                first_name=f"ALUMNO",
                last_name_paterno=f"APELLIDO{i}",
                last_name_materno="PRUEBA",
                gender="MASCULINO" if i % 2 == 0 else "FEMENINO",
                phone=f"449000000{i}",
                email=f"l{nc}@aguascalientes.tecnm.mx",
                address=f"CALLE PRUEBA #{i}, COLONIA CENTRO",
                role=Role.STUDENT.value,
                career=carreras[i % len(carreras)],
                semester=7 + (i % 3),
                credits=200 + (i * 5)
            )
            alumno.set_password("alumno123")
            alumnos.append(alumno)

        db.session.add_all([admin, jefe_sistemas, jefe_electronica, jefe_ciencias] + alumnos)
        db.session.commit()

        # 4. Proyectos (Más proyectos)
        print("Creando proyectos...")
        p1 = Project(
            name="SISTEMA DE GESTIÓN DE SERVICIO SOCIAL",
            description="Automatización de trámites para el Departamento de Sistemas.",
            objectives="Reducir tiempos de espera, generar documentos PDF/Word automáticamente.",
            activities="Diseño de BD|Desarrollo Backend|Frontend con Flask",
            start_date=date(2025, 1, 15),
            end_date=date(2025, 7, 15),
            quota_total=5,
            quota_current=0,
            lab_chief_id=jefe_sistemas.id,
            project_type="Desarrollo de Software"
        )

        p2 = Project(
            name="MANTENIMIENTO DE REDES WIFI",
            description="Optimización de la señal en áreas comunes.",
            objectives="Mejorar la cobertura en un 30% en el edificio K.",
            activities="Diagnóstico de red|Configuración de APs|Pruebas de latencia",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 8, 1),
            quota_total=3,
            quota_current=0,
            lab_chief_id=jefe_sistemas.id,
            project_type="Infraestructura"
        )

        p3 = Project(
            name="DISEÑO DE TARJETAS PCB",
            description="Apoyo en el taller de electrónica para proyectos escolares.",
            objectives="Diseño y fabricación de 20 tarjetas mensuales.",
            activities="Uso de Altium|Soldadura de componentes|Pruebas de continuidad",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 8, 1),
            quota_total=4,
            quota_current=0,
            lab_chief_id=jefe_electronica.id,
            project_type="Electrónica"
        )

        p4 = Project(
                name="ANÁLISIS ESTRUCTURAL DE CIENCIAS BÁSICAS",
                description="Investigación de materiales para nuevos laboratorios.",
                objectives="Determinar la resistencia de materiales reciclados.",
                activities="Ensayos de tensión|Análisis químico|Redacción de artículos",
                start_date=date(2025, 3, 1),
                end_date=date(2025, 9, 1),
                quota_total=6,
                quota_current=0,
                lab_chief_id=jefe_ciencias.id,
                project_type="Investigación"
            )

        db.session.add_all([p1, p2, p3, p4])
        db.session.commit()

        # 5. Solicitudes de Servicio (ServiceRequests)
        print("Creando solicitudes distribuidas...")
        
        # Distribución de alumnos
        # P1: Alumnos 1, 2, 3 (3 inscritos)
        req1 = ServiceRequest(student_id=alumnos[0].id, project_id=p1.id, status=RequestStatus.EN_PROCESO)
        req2 = ServiceRequest(student_id=alumnos[1].id, project_id=p1.id, status=RequestStatus.EN_PROCESO)
        req3 = ServiceRequest(student_id=alumnos[2].id, project_id=p1.id, status=RequestStatus.APROBADA_DEPTO)
        p1.quota_current += 2
        
        # P2: Alumno 4, 5 (2 inscritos)
        req4 = ServiceRequest(student_id=alumnos[3].id, project_id=p2.id, status=RequestStatus.EN_PROCESO)
        req5 = ServiceRequest(student_id=alumnos[4].id, project_id=p2.id, status=RequestStatus.PENDIENTE)
        p2.quota_current += 1
        
        # P3: Alumno 6 (1 inscrito)
        req6 = ServiceRequest(student_id=alumnos[5].id, project_id=p3.id, status=RequestStatus.EN_PROCESO)
        p3.quota_current += 1
        
        # P4: Alumno 7, 8 (2 inscritos)
        req7 = ServiceRequest(student_id=alumnos[6].id, project_id=p4.id, status=RequestStatus.EN_PROCESO)
        req8 = ServiceRequest(student_id=alumnos[7].id, project_id=p4.id, status=RequestStatus.EN_PROCESO)
        p4.quota_current += 2

        # Alumnos 9 y 10: Sin solicitud activa o en otros estados
        req9 = ServiceRequest(student_id=alumnos[8].id, project_id=p1.id, status=RequestStatus.RECHAZADO)
        req10 = ServiceRequest(student_id=alumnos[9].id, project_id=p4.id, status=RequestStatus.PENDIENTE)

        db.session.add_all([req1, req2, req3, req4, req5, req6, req7, req8, req9, req10])
        db.session.commit()

        # 6. Reportes Bimestrales
        print("Creando reportes bimestrales...")
        
        # Reportes para Alumno 1 (P1) - Tiene 3 reportes completos
        for i in range(1, 4):
            inicio = date(2025, 1, 15) + timedelta(days=(i-1)*60)
            fin = inicio + timedelta(days=60)
            repo = ReporteBimestral(
                service_request_id=req1.id,
                numero_reporte=i,
                fecha_inicio=inicio,
                fecha_fin=fin,
                horas_bimestre=160,
                horas_acumuladas=160 * i,
                actividades=f"Realización de actividad {i}.1|Avance en {i}.2|Pruebas finales de {i}.3",
                eval_resp_1=4, eval_resp_2=4, eval_resp_3=3, eval_resp_4=4, eval_resp_5=4, eval_resp_6=4, eval_resp_7=3,
                auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
                estado='Evaluado'
            )
            db.session.add(repo)

        # Reporte para Alumno 4 (P2) - Pendiente de evaluación
        repo4 = ReporteBimestral(
            service_request_id=req4.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 2, 1),
            fecha_fin=date(2025, 4, 1),
            horas_bimestre=160,
            horas_acumuladas=160,
            actividades="Primera fase del diseño|Entrevistas con usuarios|Documentación técnica",
            auto_est_1=4, auto_est_2=3, auto_est_3=4, auto_est_4=4, auto_est_5=3, auto_est_6=4, auto_est_7=4, auto_est_8=4,
            estado='Pendiente'
        )
        db.session.add(repo4)

        # Reportes para Alumno 7 (P4) - Recién con un reporte evaluado
        repo7 = ReporteBimestral(
                service_request_id=req7.id,
                numero_reporte=1,
                fecha_inicio=date(2025, 3, 1),
                fecha_fin=date(2025, 5, 1),
                horas_bimestre=160,
                horas_acumuladas=160,
                actividades="Selección de materiales|Pruebas de resistencia básica|Registro de datos",
                eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=4, eval_resp_5=4, eval_resp_6=4, eval_resp_7=4,
                auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
                estado='Evaluado'
            )
        db.session.add(repo7)

        db.session.commit()

        # 7. Reporte Final
        print("Creando reporte final...")
        
        # Alumno 1 ya tiene 480 horas (160 * 3), puede tener reporte final
        acts_final = [
            {"desc": "Diseño de la Arquitectura del Sistema", "logro": "Estructura sólida y escalable", "evid": "Diagramas de componentes"},
            {"desc": "Implementación del Motor de Plantillas", "logro": "Generación automática de Word", "evid": "Módulo utils.py"},
            {"desc": "Desarrollo del Dashboard Admin", "logro": "Control total de solicitudes", "evid": "Vistas de administrador"},
            {"desc": "Integración con Base de Datos", "logro": "Persistencia de datos segura", "evid": "Modelos SQLAlchemy"},
            {"desc": "Pruebas de Integración", "logro": "Sistema libre de bugs críticos", "evid": "Reporte de pruebas"},
            {"desc": "Capacitación a Jefes de Lab", "logro": "Usuarios capacitados", "evid": "Lista de asistencia"},
            {"desc": "Documentación Final", "logro": "Manual de usuario completo", "evid": "Archivo PDF"},
            {"desc": "Despliegue en Servidor", "logro": "Sistema en producción", "evid": "URL activa"}
        ]
        
        reporte_final = ReporteFinal(
            service_request_id=req1.id,
            presentacion="El presente proyecto describe la automatización de procesos internos...",
            actividades=json.dumps(acts_final),
            aprendizaje="Aprendí a usar Flask, SQLAlchemy y docxtpl para soluciones reales.",
            beneficio="Ahorro de hasta un 70% en el tiempo de trámites administrativos.",
            conocimientos="Desarrollo web, bases de datos relacionales y lógica de negocios.",
            auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=4, eval_resp_5=4, eval_resp_6=4, eval_resp_7=4,
            observaciones_resp="Excelente trabajo, superó todas las expectativas.",
            calificacion_final=10.0,
            estado='En Revisión'
        )
        
        db.session.add(reporte_final)
        db.session.commit()

        print("\n" + "="*50)
        print("🚀 ¡BD RECREADA Y SEMBRADA EXITOSAMENTE!")
        print("="*50)
        print("Configuración:")
        print(f"- Jefe de Depto: {admin.full_name}")
        print("- Laboratorios creados: 3")
        print("- Usuarios totales: 14")
        print("- Proyectos activos: 4")
        print("="*50)
        print("Credenciales de Acceso:")
        print("- Admin: ADMIN01 / admin123")
        print("- Jefe Sistemas: JEFE01 / jefe123")
        print("- Jefe Electrónica: JEFE02 / jefe123")
        print("- Jefe Ciencias: JEFE03 / jefe123")
        print("- Alumnos: 19150001 al 19150010 / alumno123")
        print("="*50)

if __name__ == '__main__':
    reseed_all()
