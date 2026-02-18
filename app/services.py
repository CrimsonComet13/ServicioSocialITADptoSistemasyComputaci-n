from app import db
from app.models import User, ServiceRequest, ReporteBimestral, RequestStatus
from sqlalchemy import func

def get_student_progress(student_id):
    """
    Calcula el progreso del alumno basado en sus reportes bimestrales aprobados.
    
    Retorna un diccionario con:
    - total_horas: Suma de horas acumuladas en reportes aprobados.
    - porcentaje_total: Porcentaje respecto a la meta de 500 horas.
    - bimestre_actual: 1, 2 o 3 según las horas acumuladas.
    - meta_bimestre: Horas meta del bimestre actual (168, 336, 500).
    - horas_faltantes_bimestre: Horas que le faltan para el próximo hito.
    - estatus_global: 'Iniciado', 'En Progreso', 'Completado'.
    """
    # Buscar el request activo
    active_request = ServiceRequest.query.filter_by(
        student_id=student_id
    ).filter(ServiceRequest.status.in_([RequestStatus.EN_PROCESO, RequestStatus.APROBADO])).first()
    
    if not active_request:
        return {
            "total_horas": 0,
            "porcentaje_total": 0,
            "bimestre_actual": 1,
            "meta_bimestre": 168,
            "horas_faltantes_bimestre": 168,
            "estatus_global": "No Iniciado"
        }
    
    # Sumar horas de reportes aprobados
    # Sumar horas de reportes aprobados
    sum_reports = db.session.query(func.sum(ReporteBimestral.horas_bimestre)).filter(
        ReporteBimestral.service_request_id == active_request.id,
        ReporteBimestral.estado.in_(['Aprobado', 'Evaluado', 'Validado'])
    ).scalar() or 0
    
    # Obtener horas acumuladas guardadas en el usuario (para soporte de carga inicial/legacy)
    student = User.query.get(student_id)
    stored_hours = student.horas_acumuladas if student else 0
    
    # Usar el mayor valor para asegurar que no bajen las horas si ya se establecieron manualmente
    total_horas = max(sum_reports, stored_hours)
    
    porcentaje_total = min((total_horas / 500) * 100, 100)
    
    # Determinar bimestre actual y metas
    if total_horas < 168:
        bimestre_actual = 1
        meta_bimestre = 168
        estatus_global = "Iniciado"
    elif total_horas < 336:
        bimestre_actual = 2
        meta_bimestre = 336
        estatus_global = "En Progreso"
    elif total_horas < 500:
        bimestre_actual = 3
        meta_bimestre = 500
        estatus_global = "En Progreso"
    else:
        bimestre_actual = 3
        meta_bimestre = 500
        estatus_global = "Completado"
        
    horas_faltantes_bimestre = max(meta_bimestre - total_horas, 0)
    
    return {
        "total_horas": total_horas,
        "porcentaje_total": round(porcentaje_total, 1),
        "bimestre_actual": bimestre_actual,
        "meta_bimestre": meta_bimestre,
        "horas_faltantes_bimestre": horas_faltantes_bimestre,
        "estatus_global": estatus_global
    }
