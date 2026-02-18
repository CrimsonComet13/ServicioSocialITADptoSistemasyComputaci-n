print("Iniciando el proceso de seed...")
from app import create_app, db
from app.models import User, Project, Role, ServiceRequest, RequestStatus, ReporteBimestral, Laboratory
from datetime import date, datetime

app = create_app()

def seed():
    with app.app_context():
        # 1. Borrar y crear tablas limpias
        print("Eliminando tablas antiguas...")
        # Disable foreign key checks to avoid constraint errors
        db.session.execute(db.text('SET FOREIGN_KEY_CHECKS = 0;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS reportes_finales;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS reportes_bimestrales;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS service_requests;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS projects;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS users;'))
        db.session.execute(db.text('DROP TABLE IF EXISTS laboratories;'))
        db.session.execute(db.text('SET FOREIGN_KEY_CHECKS = 1;'))
        db.session.commit()
        
        print("Creando tablas nuevas...")
        db.create_all()
        
        # 1.5 Crear Laboratorios
        print("Creando laboratorios...")
        lab1 = Laboratory(name="LABORATORIO DE SISTEMAS", location="EDIFICIO K", description="Laboratorio de cómputo general")
        lab2 = Laboratory(name="LABORATORIO DE REDES", location="EDIFICIO L", description="Laboratorio especializado en redes")
        lab3 = Laboratory(name="CENTRO DE CÓMPUTO", location="EDIFICIO M", description="Centro de datos y servidores")
        
        db.session.add_all([lab1, lab2, lab3])
        db.session.commit()
        
        # 2. Crear Usuarios
        print("Insertando usuarios...")
        
        # SUPERADMIN
        superadmin = User(
            control_number="SUPER01",
            full_name="DR. MIGUEL ÁNGEL MARTÍNEZ RODRÍGUEZ",
            role=Role.SUPER_ADMIN.value,
            department="DIRECCIÓN GENERAL",
            email="superadmin@aguascalientes.tecnm.mx"
        )
        superadmin.set_password("super123")
        
        # ADMIN / Jefe de Departamento
        admin = User(
            control_number="ADMIN01",
            full_name="M.C. JOSÉ LUIS GIL VÁZQUEZ",
            role=Role.DEPT_CHIEF.value,
            department="SISTEMAS Y COMPUTACIÓN",
            email="direccion@aguascalientes.tecnm.mx"
        )
        admin.set_password("admin123")
        
        # JEFES DE LABORATORIO / PROFESIONALES
        lab_chief1 = User(
            control_number="DOCENTE01",
            full_name="ING. MARÍA ELENA SÁNCHEZ LÓPEZ",
            role=Role.LAB_CHIEF.value,
            lab_id=lab1.id,
            email="maria.sanchez@aguascalientes.tecnm.mx"
        )
        lab_chief1.set_password("docente123")
        
        lab_chief2 = User(
            control_number="DOCENTE02",
            full_name="M.C. CARLOS ALBERTO RAMÍREZ HERNÁNDEZ",
            role=Role.LAB_CHIEF.value,
            lab_id=lab2.id,
            email="carlos.ramirez@aguascalientes.tecnm.mx"
        )
        lab_chief2.set_password("docente123")
        
        lab_chief3 = User(
            control_number="DOCENTE03",
            full_name="ING. PATRICIA TORRES GONZÁLEZ",
            role=Role.LAB_CHIEF.value,
            lab_id=lab3.id,
            email="patricia.torres@aguascalientes.tecnm.mx"
        )
        lab_chief3.set_password("docente123")
        
        # ESTUDIANTES
        students = []
        
        student1 = User(
            control_number="19150001",
            full_name="JUAN PÉREZ GARCÍA",
            first_name="JUAN",
            last_name_paterno="PÉREZ",
            last_name_materno="GARCÍA",
            gender="MASCULINO",
            phone="4491234567",
            email="l19150001@aguascalientes.tecnm.mx",
            address="AV. TECNOLÓGICO #100, COL. CENTRO",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=8,
            credits=168,  # Completó 1er reporte
            horas_acumuladas=168
        )
        student1.set_password("alumno123")
        students.append(student1)
        
        student2 = User(
            control_number="20150002",
            full_name="ANA MARÍA LÓPEZ MARTÍNEZ",
            first_name="ANA MARÍA",
            last_name_paterno="LÓPEZ",
            last_name_materno="MARTÍNEZ",
            gender="FEMENINO",
            phone="4491234568",
            email="l20150002@aguascalientes.tecnm.mx",
            address="CALLE LIBERTAD #45, COL. JARDINES",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=7,
            credits=336,  # Completó 1er y 2do reporte
            horas_acumuladas=336
        )
        student2.set_password("alumno123")
        students.append(student2)
        
        student3 = User(
            control_number="20150003",
            full_name="ROBERTO CARLOS HERNÁNDEZ FLORES",
            first_name="ROBERTO CARLOS",
            last_name_paterno="HERNÁNDEZ",
            last_name_materno="FLORES",
            gender="MASCULINO",
            phone="4491234569",
            email="l20150003@aguascalientes.tecnm.mx",
            address="BLVD. ZACATECAS #200, COL. GREMIAL",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=8,
            credits=500,  # Completó servicio social completo
            horas_acumuladas=500
        )
        student3.set_password("alumno123")
        students.append(student3)
        
        student4 = User(
            control_number="21150004",
            full_name="LAURA FERNANDA GONZÁLEZ RUIZ",
            first_name="LAURA FERNANDA",
            last_name_paterno="GONZÁLEZ",
            last_name_materno="RUIZ",
            gender="FEMENINO",
            phone="4491234570",
            email="l21150004@aguascalientes.tecnm.mx",
            address="AV. UNIVERSIDAD #350, COL. BOSQUES",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=6,
            credits=168,  # Completó 1er reporte
            horas_acumuladas=168
        )
        student4.set_password("alumno123")
        students.append(student4)
        
        student5 = User(
            control_number="21150005",
            full_name="DIEGO ARMANDO CASTRO MORALES",
            first_name="DIEGO ARMANDO",
            last_name_paterno="CASTRO",
            last_name_materno="MORALES",
            gender="MASCULINO",
            phone="4491234571",
            email="l21150005@aguascalientes.tecnm.mx",
            address="CALLE MADERO #78, COL. CENTRO",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=7,
            credits=336,  # Completó 1er y 2do reporte
            horas_acumuladas=336
        )
        student5.set_password("alumno123")
        students.append(student5)
        
        student6 = User(
            control_number="22150006",
            full_name="SOFÍA ALEJANDRA MENDOZA CRUZ",
            first_name="SOFÍA ALEJANDRA",
            last_name_paterno="MENDOZA",
            last_name_materno="CRUZ",
            gender="FEMENINO",
            phone="4491234572",
            email="l22150006@aguascalientes.tecnm.mx",
            address="AV. HÉROE DE NACOZARI #120, COL. VILLAS",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=5,
            credits=500,  # Completó servicio social completo
            horas_acumuladas=500
        )
        student6.set_password("alumno123")
        students.append(student6)
        
        student7 = User(
            control_number="22150007",
            full_name="MIGUEL ÁNGEL VARGAS SANTOS",
            first_name="MIGUEL ÁNGEL",
            last_name_paterno="VARGAS",
            last_name_materno="SANTOS",
            gender="MASCULINO",
            phone="4491234573",
            email="l22150007@aguascalientes.tecnm.mx",
            address="CALLE HIDALGO #90, COL. FERRONALES",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=6,
            credits=168,  # Completó 1er reporte
            horas_acumuladas=168
        )
        student7.set_password("alumno123")
        students.append(student7)
        
        student8 = User(
            control_number="20150008",
            full_name="ANDREA GUADALUPE ORTIZ RAMÍREZ",
            first_name="ANDREA GUADALUPE",
            last_name_paterno="ORTIZ",
            last_name_materno="RAMÍREZ",
            gender="FEMENINO",
            phone="4491234574",
            email="l20150008@aguascalientes.tecnm.mx",
            address="AV. AGUASCALIENTES #450, COL. SAN MARCOS",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=8,
            credits=336,  # Completó 1er y 2do reporte
            horas_acumuladas=336
        )
        student8.set_password("alumno123")
        students.append(student8)
        
        student9 = User(
            control_number="21150009",
            full_name="JOSÉ FERNANDO JIMÉNEZ SILVA",
            first_name="JOSÉ FERNANDO",
            last_name_paterno="JIMÉNEZ",
            last_name_materno="SILVA",
            gender="MASCULINO",
            phone="4491234575",
            email="l21150009@aguascalientes.tecnm.mx",
            address="CALLE CARRANZA #34, COL. INDUSTRIAL",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=7,
            credits=500,  # Completó servicio social completo
            horas_acumuladas=500
        )
        student9.set_password("alumno123")
        students.append(student9)
        
        student10 = User(
            control_number="22150010",
            full_name="VALERIA ISABEL REYES MENDOZA",
            first_name="VALERIA ISABEL",
            last_name_paterno="REYES",
            last_name_materno="MENDOZA",
            gender="FEMENINO",
            phone="4491234576",
            email="l22150010@aguascalientes.tecnm.mx",
            address="AV. SAN FRANCISCO #88, COL. LOMAS",
            role=Role.STUDENT.value,
            career="INGENIERÍA EN SISTEMAS COMPUTACIONALES",
            semester=5,
            credits=168,  # Completó 1er reporte
            horas_acumuladas=168
        )
        student10.set_password("alumno123")
        students.append(student10)
        
        # Agregar todos los usuarios
        db.session.add_all([superadmin, admin, lab_chief1, lab_chief2, lab_chief3] + students)
        db.session.commit()
        
        print(f"--- {len(students) + 5} USUARIOS CREADOS ---")
        print(f"  - 1 Superadmin")
        print(f"  - 1 Admin (Jefe Departamento)")
        print(f"  - 3 Jefes de Laboratorio")
        print(f"  - {len(students)} Estudiantes")
        
        # 3. Crear Proyectos
        print("\nCreando proyectos...")
        
        project1 = Project(
            name="DESARROLLO DE SISTEMA DE CONTROL ESCOLAR",
            description="Creación de módulos para gestión de servicio social.",
            objectives="Digitalizar los procesos de solicitud y reportes.",
            activities="Diseño de base de datos\nDesarrollo de interfaz\nPruebas unitarias",
            project_type="INVESTIGACIÓN",
            start_date=date(2025, 2, 1),
            end_date=date(2025, 8, 1),
            quota_total=5,
            quota_current=2,
            lab_chief_id=lab_chief1.id,
            dept_chief_id=admin.id,
            is_active=True
        )
        
        project2 = Project(
            name="SISTEMA WEB DE INVENTARIO",
            description="Desarrollo de plataforma web para control de inventarios del departamento.",
            objectives="Automatizar el registro y seguimiento de equipos.",
            activities="Análisis de requerimientos\nDiseño de interfaces\nImplementación backend\nPruebas de integración",
            project_type="DESARROLLO TECNOLÓGICO",
            start_date=date(2025, 1, 15),
            end_date=date(2025, 7, 15),
            quota_total=4,
            quota_current=3,
            lab_chief_id=lab_chief2.id,
            dept_chief_id=admin.id,
            is_active=True
        )
        
        project3 = Project(
            name="APLICACIÓN MÓVIL DE BIBLIOTECA DIGITAL",
            description="App móvil para consulta de recursos bibliográficos.",
            objectives="Facilitar el acceso a recursos digitales desde dispositivos móviles.",
            activities="Diseño UX/UI\nDesarrollo en React Native\nIntegración con API\nPublicación en stores",
            project_type="DESARROLLO TECNOLÓGICO",
            start_date=date(2025, 3, 1),
            end_date=date(2025, 9, 1),
            quota_total=3,
            quota_current=2,
            lab_chief_id=lab_chief3.id,
            dept_chief_id=admin.id,
            is_active=True
        )
        
        project4 = Project(
            name="OPTIMIZACIÓN DE REDES DE COMPUTADORAS",
            description="Análisis y mejora del rendimiento de la red institucional.",
            objectives="Incrementar la velocidad y estabilidad de la red.",
            activities="Diagnóstico de red\nAnálisis de tráfico\nImplementación de mejoras\nMonitoreo continuo",
            project_type="INVESTIGACIÓN",
            start_date=date(2024, 8, 1),
            end_date=date(2025, 2, 1),
            quota_total=2,
            quota_current=1,
            lab_chief_id=lab_chief1.id,
            dept_chief_id=admin.id,
            is_active=False  # Proyecto finalizado
        )
        
        project5 = Project(
            name="CHATBOT CON INTELIGENCIA ARTIFICIAL",
            description="Desarrollo de asistente virtual para atención a estudiantes.",
            objectives="Automatizar respuestas a preguntas frecuentes.",
            activities="Recopilación de FAQs\nEntrenamiento de modelo\nDesarrollo de interfaz\nIntegración con sistema",
            project_type="DESARROLLO TECNOLÓGICO",
            start_date=date(2025, 4, 1),
            end_date=date(2025, 10, 1),
            quota_total=4,
            quota_current=1,
            lab_chief_id=lab_chief2.id,
            dept_chief_id=admin.id,
            is_active=True
        )
        
        projects = [project1, project2, project3, project4, project5]
        db.session.add_all(projects)
        db.session.commit()
        
        print(f"--- {len(projects)} PROYECTOS CREADOS ---")
        
        # 4. Crear Solicitudes de Servicio (Service Requests) para algunos estudiantes
        print("\nCreando solicitudes de servicio...")
        
        service_requests = []
        
        # Solicitud para student1 - Proyecto 1
        sr1 = ServiceRequest(
            student_id=student1.id,
            project_id=project1.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 1, 10)  # Antes del inicio del proyecto (15/01/2025)
        )
        service_requests.append(sr1)
        
        # Solicitud para student2 - Proyecto 1
        sr2 = ServiceRequest(
            student_id=student2.id,
            project_id=project1.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 1, 12)
        )
        service_requests.append(sr2)
        
        # Solicitud para student3 - Proyecto 2
        sr3 = ServiceRequest(
            student_id=student3.id,
            project_id=project2.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 1, 10)  # Antes del inicio del proyecto (15/01/2025)
        )
        service_requests.append(sr3)
        
        # Solicitud para student4 - Proyecto 2
        sr4 = ServiceRequest(
            student_id=student4.id,
            project_id=project2.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 1, 11)
        )
        service_requests.append(sr4)
        
        # Solicitud para student5 - Proyecto 2
        sr5 = ServiceRequest(
            student_id=student5.id,
            project_id=project2.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 1, 13)
        )
        service_requests.append(sr5)
        
        # Solicitud para student6 - Proyecto 3
        sr6 = ServiceRequest(
            student_id=student6.id,
            project_id=project3.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 2, 25)  # Antes del inicio del proyecto (01/03/2025)
        )
        service_requests.append(sr6)
        
        # Solicitud para student8 - Proyecto 3
        sr8 = ServiceRequest(
            student_id=student8.id,
            project_id=project3.id,
            status=RequestStatus.EN_PROCESO,
            request_date=datetime(2025, 2, 26)
        )
        service_requests.append(sr8)
        
        # Solicitud para student9 - Proyecto 5
        sr9 = ServiceRequest(
            student_id=student9.id,
            project_id=project5.id,
            status=RequestStatus.PENDIENTE,
            request_date=datetime(2025, 3, 28)  # Antes del inicio del proyecto (01/04/2025)
        )
        service_requests.append(sr9)
        
        db.session.add_all(service_requests)
        db.session.commit()
        
        print(f"--- {len(service_requests)} SOLICITUDES CREADAS ---")
        
        # 5. Crear Reportes Bimestrales basados en las solicitudes
        print("\nCreando reportes bimestrales...")
        
        reports = []
        
        # Reportes para sr1 (student1 - JUAN) - Proyecto 1
        report1_1 = ReporteBimestral(
            service_request_id=sr1.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 2, 1),
            fecha_fin=date(2025, 3, 31),
            horas_bimestre=80,
            horas_acumuladas=80,
            actividades="Investigación de tecnologías web\nAnálisis de requerimientos del sistema\nDiseño de base de datos inicial",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=3, eval_resp_4=4, eval_resp_5=3, eval_resp_6=4, eval_resp_7=4,
            auto_est_1=4, auto_est_2=3, auto_est_3=4, auto_est_4=4, auto_est_5=3, auto_est_6=4, auto_est_7=3, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report1_1)
        
        report1_2 = ReporteBimestral(
            service_request_id=sr1.id,
            numero_reporte=2,
            fecha_inicio=date(2025, 4, 1),
            fecha_fin=date(2025, 5, 31),
            horas_bimestre=90,
            horas_acumuladas=170,
            actividades="Desarrollo del módulo de autenticación\nCreación de interfaces de usuario\nImplementación de CRUD básico",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=3, eval_resp_5=4, eval_resp_6=4, eval_resp_7=4,
            auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=3, auto_est_5=4, auto_est_6=4, auto_est_7=4, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report1_2)
        
        # Reportes para sr2 (student2 - ANA) - Proyecto 1
        report2_1 = ReporteBimestral(
            service_request_id=sr2.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 2, 1),
            fecha_fin=date(2025, 3, 31),
            horas_bimestre=75,
            horas_acumuladas=75,
            actividades="Análisis de herramientas de desarrollo\nDiseño de arquitectura del sistema\nConfiguración de entorno de desarrollo",
            eval_resp_1=4, eval_resp_2=3, eval_resp_3=4, eval_resp_4=4, eval_resp_5=3, eval_resp_6=3, eval_resp_7=4,
            auto_est_1=3, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=3, auto_est_6=4, auto_est_7=3, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report2_1)
        
        # Reportes para sr3 (student3 - ROBERTO) - Proyecto 2
        report3_1 = ReporteBimestral(
            service_request_id=sr3.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 1, 15),
            fecha_fin=date(2025, 3, 15),
            horas_bimestre=85,
            horas_acumuladas=85,
            actividades="Levantamiento de requerimientos\nDiseño de modelo de datos\nCreación de mockups",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=3, eval_resp_5=4, eval_resp_6=4, eval_resp_7=3,
            auto_est_1=4, auto_est_2=4, auto_est_3=3, auto_est_4=4, auto_est_5=4, auto_est_6=3, auto_est_7=4, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report3_1)
        
        report3_2 = ReporteBimestral(
            service_request_id=sr3.id,
            numero_reporte=2,
            fecha_inicio=date(2025, 3, 16),
            fecha_fin=date(2025, 5, 15),
            horas_bimestre=95,
            horas_acumuladas=180,
            actividades="Desarrollo de API REST\nImplementación de gestión de inventario\nPruebas unitarias",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=4, eval_resp_5=3, eval_resp_6=4, eval_resp_7=4,
            auto_est_1=4, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=4, auto_est_6=4, auto_est_7=3, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report3_2)
        
        report3_3 = ReporteBimestral(
            service_request_id=sr3.id,
            numero_reporte=3,
            fecha_inicio=date(2025, 5, 16),
            fecha_fin=date(2025, 7, 15),
            horas_bimestre=88,
            horas_acumuladas=268,
            actividades="Integración frontend-backend\nOptimización de consultas\nDocumentación técnica",
            eval_resp_1=0, eval_resp_2=0, eval_resp_3=0, eval_resp_4=0, eval_resp_5=0, eval_resp_6=0, eval_resp_7=0,
            auto_est_1=0, auto_est_2=0, auto_est_3=0, auto_est_4=0, auto_est_5=0, auto_est_6=0, auto_est_7=0, auto_est_8=0,
            estado="Pendiente"
        )
        reports.append(report3_3)
        
        # Reportes para sr4 (student4 - LAURA) - Proyecto 2
        report4_1 = ReporteBimestral(
            service_request_id=sr4.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 1, 15),
            fecha_fin=date(2025, 3, 15),
            horas_bimestre=78,
            horas_acumuladas=78,
            actividades="Diseño de interfaces de usuario\nPrototipos interactivos\nValidación con usuarios",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=3, eval_resp_4=4, eval_resp_5=4, eval_resp_6=3, eval_resp_7=4,
            auto_est_1=4, auto_est_2=3, auto_est_3=4, auto_est_4=4, auto_est_5=3, auto_est_6=4, auto_est_7=4, auto_est_8=3,
            estado="Aprobado"
        )
        reports.append(report4_1)
        
        # Reportes para sr5 (student5 - DIEGO) - Proyecto 2
        report5_1 = ReporteBimestral(
            service_request_id=sr5.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 1, 15),
            fecha_fin=date(2025, 3, 15),
            horas_bimestre=82,
            horas_acumuladas=82,
            actividades="Investigación de frameworks frontend\nSetup inicial del proyecto\nImplementación de componentes básicos",
            eval_resp_1=3, eval_resp_2=4, eval_resp_3=4, eval_resp_4=3, eval_resp_5=4, eval_resp_6=4, eval_resp_7=3,
            auto_est_1=3, auto_est_2=4, auto_est_3=4, auto_est_4=4, auto_est_5=3, auto_est_6=4, auto_est_7=4, auto_est_8=3,
            estado="Aprobado"
        )
        reports.append(report5_1)
        
        report5_2 = ReporteBimestral(
            service_request_id=sr5.id,
            numero_reporte=2,
            fecha_inicio=date(2025, 3, 16),
            fecha_fin=date(2025, 5, 15),
            horas_bimestre=92,
            horas_acumuladas=174,
            actividades="Desarrollo de dashboard\nIntegración con API\nImplementación de funcionalidades avanzadas",
            eval_resp_1=0, eval_resp_2=0, eval_resp_3=0, eval_resp_4=0, eval_resp_5=0, eval_resp_6=0, eval_resp_7=0,
            auto_est_1=0, auto_est_2=0, auto_est_3=0, auto_est_4=0, auto_est_5=0, auto_est_6=0, auto_est_7=0, auto_est_8=0,
            estado="Pendiente"
        )
        reports.append(report5_2)
        
        # Reportes para sr6 (student6 - SOFÍA) - Proyecto 3
        report6_1 = ReporteBimestral(
            service_request_id=sr6.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 3, 1),
            fecha_fin=date(2025, 4, 30),
            horas_bimestre=70,
            horas_acumuladas=70,
            actividades="Investigación de React Native\nDiseño de wireframes\nConfiguración del entorno móvil",
            eval_resp_1=3, eval_resp_2=4, eval_resp_3=3, eval_resp_4=4, eval_resp_5=3, eval_resp_6=3, eval_resp_7=4,
            auto_est_1=3, auto_est_2=4, auto_est_3=4, auto_est_4=3, auto_est_5=4, auto_est_6=3, auto_est_7=4, auto_est_8=3,
            estado="Aprobado"
        )
        reports.append(report6_1)
        
        # Reportes para sr8 (student8 - ANDREA) - Proyecto 3
        report8_1 = ReporteBimestral(
            service_request_id=sr8.id,
            numero_reporte=1,
            fecha_inicio=date(2025, 3, 1),
            fecha_fin=date(2025, 4, 30),
            horas_bimestre=84,
            horas_acumuladas=84,
            actividades="Análisis de UX/UI para móviles\nCreación de guía de estilos\nDesarrollo de componentes reutilizables",
            eval_resp_1=4, eval_resp_2=4, eval_resp_3=4, eval_resp_4=3, eval_resp_5=4, eval_resp_6=4, eval_resp_7=4,
            auto_est_1=4, auto_est_2=4, auto_est_3=3, auto_est_4=4, auto_est_5=4, auto_est_6=4, auto_est_7=3, auto_est_8=4,
            estado="Aprobado"
        )
        reports.append(report8_1)
        
        report8_2 = ReporteBimestral(
            service_request_id=sr8.id,
            numero_reporte=2,
            fecha_inicio=date(2025, 5, 1),
            fecha_fin=date(2025, 6, 30),
            horas_bimestre=90,
            horas_acumuladas=174,
            actividades="Implementación de navegación\nIntegración con servicios backend\nPruebas en dispositivos físicos",
            eval_resp_1=0, eval_resp_2=0, eval_resp_3=0, eval_resp_4=0, eval_resp_5=0, eval_resp_6=0, eval_resp_7=0,
            auto_est_1=0, auto_est_2=0, auto_est_3=0, auto_est_4=0, auto_est_5=0, auto_est_6=0, auto_est_7=0, auto_est_8=0,
            estado="Pendiente"
        )
        reports.append(report8_2)
        
        db.session.add_all(reports)
        db.session.commit()
        
        print(f"--- {len(reports)} REPORTES BIMESTRALES CREADOS ---")
        
        print("\n" + "="*50)
        print("PROCESO FINALIZADO CON ÉXITO")
        print("="*50)
        print("\nRESUMEN:")
        print(f"  ✓ Usuarios: {len(students) + 5}")
        print(f"  ✓ Proyectos: {len(projects)}")
        print(f"  ✓ Solicitudes de Servicio: {len(service_requests)}")
        print(f"  ✓ Reportes Bimestrales: {len(reports)}")
        print("\nCREDENCIALES DE ACCESO:")
        print("  Superadmin: SUPER01 / super123")
        print("  Admin: ADMIN01 / admin123")
        print("  Docente: DOCENTE01 / docente123")
        print("  Alumno: 19150001 / alumno123")

if __name__ == '__main__':
    seed()