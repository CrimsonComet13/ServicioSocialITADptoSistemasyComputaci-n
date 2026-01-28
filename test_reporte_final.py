"""
Guía Rápida de Uso - Generación de Reporte Final
=================================================

Este archivo contiene ejemplos de código para probar y usar
la funcionalidad de generación de Reporte Final.
"""

# ============================================
# 1. INSTALACIÓN DE DEPENDENCIAS
# ============================================

"""
Ejecutar en la terminal:

    pip install docxtpl==0.16.7

O instalar todas las dependencias:

    pip install -r requirements.txt
"""


# ============================================
# 2. USO BÁSICO DESDE FLASK
# ============================================

"""
La ruta ya está configurada en app/routes/auth.py:

    /reporte-final/descargar/<int:id>

Ejemplo de uso en una plantilla HTML:

    <a href="{{ url_for('auth.descargar_reporte_final', id=reporte.id) }}" 
       class="btn btn-primary">
        Descargar Reporte Final
    </a>
"""


# ============================================
# 3. USO PROGRAMÁTICO (TESTING)
# ============================================

from app.models import ReporteFinal
from app.utils import ReporteFinalGenerator

def test_generar_reporte(reporte_id):
    """
    Función de prueba para generar un reporte sin usar Flask.
    
    Args:
        reporte_id: ID del reporte en la base de datos
    """
    # Obtener el reporte
    reporte = ReporteFinal.query.get(reporte_id)
    
    if not reporte:
        print(f"Reporte con ID {reporte_id} no encontrado")
        return
    
    # Generar el documento
    template_path = "app/static/templates/Reporte_Final.docx"
    
    try:
        file_stream = ReporteFinalGenerator.generar_docx(reporte, template_path)
        
        # Guardar en disco para inspección
        with open(f"test_reporte_{reporte_id}.docx", "wb") as f:
            f.write(file_stream.read())
        
        print(f"✅ Reporte generado exitosamente: test_reporte_{reporte_id}.docx")
        
    except Exception as e:
        print(f"❌ Error al generar reporte: {str(e)}")
        import traceback
        traceback.print_exc()


# ============================================
# 4. VERIFICAR MAPEO DE ETIQUETAS
# ============================================

def verificar_contexto(reporte_id):
    """
    Imprime el contexto completo que se enviará a la plantilla.
    Útil para debugging.
    """
    from app.models import ReporteFinal
    import json
    
    reporte = ReporteFinal.query.get(reporte_id)
    if not reporte:
        print(f"Reporte {reporte_id} no encontrado")
        return
    
    req = reporte.service_request
    student = req.student
    project = req.project
    
    # Construir contexto (simplificado)
    context = {
        'nombre_estudiante': (student.full_name or '').upper(),
        'no_control': student.control_number or '',
        'carrera': (student.career or '').upper(),
        'proyecto': (project.name or '').upper(),
    }
    
    # Actividades
    try:
        actividades_list = json.loads(reporte.actividades) if reporte.actividades else []
    except:
        actividades_list = []
    
    while len(actividades_list) < 8:
        actividades_list.append({"desc": "", "logro": "", "evid": ""})
    
    for i in range(1, 9):
        act = actividades_list[i - 1]
        context[f'act_desc_{i}'] = act.get('desc', '')
    
    # Evaluaciones
    for criterio in range(1, 8):
        valor = getattr(reporte, f'eval_resp_{criterio}', 0)
        context[f'eval_resp_{criterio}_valor'] = valor
        for escala in range(5):
            context[f'r{criterio}_{escala}'] = 'X' if valor == escala else ''
    
    # Imprimir
    print("\n" + "="*60)
    print("CONTEXTO GENERADO PARA LA PLANTILLA")
    print("="*60)
    import pprint
    pprint.pprint(context)
    print("="*60 + "\n")


# ============================================
# 5. CREAR DATOS DE PRUEBA
# ============================================

def crear_reporte_prueba():
    """
    Crea un reporte de prueba con datos ficticios.
    Útil para testing sin necesidad de llenar formularios.
    """
    from app import db
    from app.models import ReporteFinal, ServiceRequest
    import json
    
    # Obtener una solicitud activa (ajustar según tu BD)
    service_request = ServiceRequest.query.first()
    
    if not service_request:
        print("No hay solicitudes de servicio en la BD")
        return
    
    # Crear actividades de prueba
    actividades = []
    for i in range(1, 9):
        actividades.append({
            "desc": f"Actividad {i}: Descripción de prueba",
            "logro": f"Logro obtenido en actividad {i}",
            "evid": f"Evidencia {i}"
        })
    
    # Crear reporte
    reporte = ReporteFinal(
        service_request_id=service_request.id,
        presentacion="Esta es una presentación de prueba del proyecto.",
        actividades=json.dumps(actividades),
        aprendizaje="Aprendizajes obtenidos durante el servicio social.",
        beneficio="Beneficios aportados a la comunidad.",
        conocimientos="Conocimientos aplicados en el proyecto.",
        
        # Autoevaluación (valores aleatorios 0-4)
        auto_est_1=4, auto_est_2=3, auto_est_3=4, auto_est_4=3,
        auto_est_5=4, auto_est_6=3, auto_est_7=4, auto_est_8=3,
        
        # Evaluación del responsable
        eval_resp_1=4, eval_resp_2=3, eval_resp_3=4,
        eval_resp_4=3, eval_resp_5=4, eval_resp_6=3, eval_resp_7=4,
        
        observaciones_resp="Excelente desempeño del estudiante.",
        calificacion_final=9.5,
        estado='Aprobado'
    )
    
    db.session.add(reporte)
    db.session.commit()
    
    print(f"✅ Reporte de prueba creado con ID: {reporte.id}")
    return reporte.id


# ============================================
# 6. VALIDAR PLANTILLA
# ============================================

def validar_plantilla():
    """
    Verifica que la plantilla existe y lista las etiquetas encontradas.
    """
    import os
    from docxtpl import DocxTemplate
    
    template_path = "app/static/templates/Reporte_Final.docx"
    
    # Verificar existencia
    if not os.path.exists(template_path):
        print(f"❌ Plantilla NO encontrada en: {template_path}")
        return False
    
    print(f"✅ Plantilla encontrada en: {template_path}")
    
    try:
        doc = DocxTemplate(template_path)
        print("✅ Plantilla válida y puede ser cargada por docxtpl")
        
        # Intentar obtener las etiquetas (esto es aproximado)
        print("\nNota: Para ver las etiquetas exactas, abre el archivo Word")
        print("y busca texto entre {{ y }}")
        
        return True
        
    except Exception as e:
        print(f"❌ Error al cargar plantilla: {str(e)}")
        return False


# ============================================
# 7. EJEMPLO DE USO EN CONSOLA FLASK
# ============================================

"""
Para probar desde la consola de Flask:

    flask shell

Luego ejecutar:

    from app.models import ReporteFinal
    from app.utils import ReporteFinalGenerator
    
    # Obtener un reporte
    reporte = ReporteFinal.query.first()
    
    # Generar documento
    template_path = "app/static/templates/Reporte_Final.docx"
    file_stream = ReporteFinalGenerator.generar_docx(reporte, template_path)
    
    # Guardar para inspección
    with open("test_output.docx", "wb") as f:
        f.write(file_stream.read())
    
    print("Documento generado: test_output.docx")
"""


# ============================================
# 8. TROUBLESHOOTING
# ============================================

"""
PROBLEMA: "Error: La plantilla del reporte no se encuentra en el servidor."
SOLUCIÓN: Verificar que el archivo existe en app/static/templates/Reporte_Final.docx
          (con mayúscula en "Reporte_Final")

PROBLEMA: "Error: Los datos de actividades están corruptos."
SOLUCIÓN: El campo 'actividades' en la BD debe ser un JSON válido:
          [{"desc": "...", "logro": "...", "evid": "..."}, ...]

PROBLEMA: Quedan etiquetas sin reemplazar en el Word generado
SOLUCIÓN: Verificar que las etiquetas en la plantilla coincidan exactamente
          con las del contexto. Usar {{ }} en la plantilla.

PROBLEMA: Las marcas "X" no aparecen en las celdas correctas
SOLUCIÓN: Verificar que los valores en eval_resp_X y auto_est_X estén
          en el rango 0-4 y sean enteros.

PROBLEMA: ImportError: No module named 'docxtpl'
SOLUCIÓN: pip install docxtpl==0.16.7
"""


# ============================================
# 9. SCRIPT DE VALIDACIÓN COMPLETA
# ============================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("VALIDACIÓN DEL SISTEMA DE REPORTE FINAL")
    print("="*60 + "\n")
    
    # 1. Validar plantilla
    print("1. Validando plantilla...")
    if not validar_plantilla():
        print("\n❌ Validación fallida. Corrige los errores antes de continuar.")
        exit(1)
    
    # 2. Verificar dependencias
    print("\n2. Verificando dependencias...")
    try:
        import docxtpl
        print(f"✅ docxtpl instalado (versión: {docxtpl.__version__})")
    except ImportError:
        print("❌ docxtpl NO instalado. Ejecuta: pip install docxtpl==0.16.7")
        exit(1)
    
    print("\n" + "="*60)
    print("✅ VALIDACIÓN COMPLETA - SISTEMA LISTO")
    print("="*60 + "\n")
    
    print("Próximos pasos:")
    print("1. Crear un reporte de prueba: crear_reporte_prueba()")
    print("2. Verificar contexto: verificar_contexto(reporte_id)")
    print("3. Generar documento: test_generar_reporte(reporte_id)")
