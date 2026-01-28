import io
import json
from docxtpl import DocxTemplate
from datetime import datetime


class ReporteBimestralGenerator:
    """
    Generador de Reportes Bimestrales en formato Word usando docxtpl.
    """
    @staticmethod
    def generar_docx(reporte, template_path):
        doc = DocxTemplate(template_path)
        req = reporte.service_request
        student = req.student
        project = req.project
        
        # Parsear actividades (unidas por |)
        actividades_list = reporte.actividades.split('|')
        while len(actividades_list) < 8:
            actividades_list.append("")
            
        context = {
            "numero_reporte": int(reporte.numero_reporte),
            "inicio_dia": str(reporte.fecha_inicio.day),
            "inicio_mes": str(reporte.fecha_inicio.month),
            "inicio_año": str(reporte.fecha_inicio.year),
            "fin_dia": str(reporte.fecha_fin.day),
            "fin_mes": str(reporte.fecha_fin.month),
            "fin_año": str(reporte.fecha_fin.year),
            "nombre_estudiante": (student.full_name or "").upper(),
            "nombres": (student.first_name or "").upper(),
            "paterno": (student.last_name_paterno or "").upper(),
            "materno": (student.last_name_materno or "").upper(),
            "num_control": student.control_number,
            "carrera": (student.career or "").upper(),
            "semestre": str(student.semester) if student.semester else "",
            "nombre_programa": (project.name or "").upper(),
            "dependencia": "INSTITUTO TECNOLÓGICO DE AGUASCALIENTES",
            "nombre_responsable": (project.manager.full_name or "").upper() if project.manager else "POR ASIGNAR",
            "cargo_responsable": "JEFE DE LABORATORIO",
            "horas_bimestre": str(reporte.horas_bimestre),
            "horas_acumuladas": str(reporte.horas_acumuladas),
            "obs_estudiante": reporte.observaciones_est or "",
            "obs_responsable": reporte.observaciones_resp or "",
        }
        
        # Actividades
        for i in range(1, 9):
            act = actividades_list[i-1]
            context[f"actividad_{i}"] = act
            context[f"act_{i}"] = act
            
        # Autoevaluación Estudiante (marcas X y valores)
        for i in range(1, 9):
            valor = getattr(reporte, f'auto_est_{i}', 0)
            context[f"ev_est_{i}"] = int(valor)
            for v in range(5):
                context[f"ae_{i}_{v}"] = "X" if valor == v else ""
                context[f"e{i}_{v}"] = "X" if valor == v else ""
                
        # Evaluación Responsable (marcas X y valores)
        for i in range(1, 8):
            valor = getattr(reporte, f'eval_resp_{i}', 0)
            context[f"ev_resp_{i}"] = int(valor)
            for v in range(5):
                context[f"er_{i}_{v}"] = "X" if valor == v else ""
                context[f"r{i}_{v}"] = "X" if valor == v else ""
        
        doc.render(context)
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)
        return file_stream

class ReporteFinalGenerator:
    """
    Generador de Reportes Finales en formato Word usando docxtpl.
    """
    
    @staticmethod
    def generar_docx(reporte, template_path):
        doc = DocxTemplate(template_path)
        req = reporte.service_request
        student = req.student
        project = req.project
        
        p_inicio = project.start_date.strftime('%d/%m/%Y') if project.start_date else ''
        p_fin = project.end_date.strftime('%d/%m/%Y') if project.end_date else ''
        
        context = {
            'nombre_estudiante': (student.full_name or '').upper(),
            'no_control': student.control_number or '',
            'carrera': (student.career or '').upper(),
            'semestre': str(student.semester) if student.semester else '',
            'proyecto': (project.name or '').upper(),
            'periodo_inicio': p_inicio,
            'periodo_fin': p_fin,
            'periodo': f"{p_inicio} - {p_fin}",
            'nombre_responsable': (project.manager.full_name or '').upper() if project.manager else '',
            'responsable': (project.manager.full_name or '').upper() if project.manager else '',
            'presentacion': reporte.presentacion or '',
            'presentacion_instancia': reporte.presentacion or '',
            'aprendizaje': reporte.aprendizaje or '',
            'beneficio_social': reporte.beneficio or '',
            'conocimientos_aplicados': reporte.conocimientos or '',
            'observaciones_resp': reporte.observaciones_resp or '',
            'obs_responsable': reporte.observaciones_resp or '',
            'obs_estudiante': '', # No existe en el modelo ReporteFinal
            'estado': str(reporte.estado or ''),
            'fecha_entrega': datetime.now().strftime('%d/%m/%Y'),
            'municipio': (student.municipality or '').upper(),
            'dependencia': "INSTITUTO TECNOLÓGICO DE AGUASCALIENTES",
            'calificacion_final': str(reporte.calificacion_final) if reporte.calificacion_final else '0.0',
        }

        # Procesar Reflexiones (Listas JSON)
        def get_clean_list(json_str):
            try:
                lst = json.loads(json_str) if json_str else []
                if not isinstance(lst, list): lst = [lst] if lst else []
            except: lst = [json_str] if json_str else []
            return [x.strip() for x in lst if x and x.strip()]

        aprendizajes = get_clean_list(reporte.aprendizaje)
        beneficios = get_clean_list(reporte.beneficio)
        conocimientos = get_clean_list(reporte.conocimientos)

        # 1. Etiquetas individuales (estilo actividades)
        for i in range(1, 9):
            context[f"aprendizaje_{i}"] = aprendizajes[i-1] if i <= len(aprendizajes) else ""
            context[f"beneficio_{i}"] = beneficios[i-1] if i <= len(beneficios) else ""
            context[f"conocimientos_{i}"] = conocimientos[i-1] if i <= len(conocimientos) else ""

        # 2. Etiquetas legacy (compatibilidad con salto de línea)
        context['aprendizaje_total'] = "\n".join(aprendizajes)
        context['beneficio_social_total'] = "\n".join(beneficios)
        context['conocimientos_aplicados_total'] = "\n".join(conocimientos)
        
        # Mantener legacy names para el "join" por si acaso, pero recomendar numeradas
        context['aprendizaje'] = "\n".join(aprendizajes)
        context['beneficio_social'] = "\n".join(beneficios)
        context['conocimientos_aplicados'] = "\n".join(conocimientos)

        # 3. Lista para ciclos (reflexiones)
        context['reflexiones'] = []
        max_rows = max(len(aprendizajes), len(beneficios), len(conocimientos), 0)
        for i in range(max_rows):
            context['reflexiones'].append({
                'apr': aprendizajes[i] if i < len(aprendizajes) else "",
                'ben': beneficios[i] if i < len(beneficios) else "",
                'con': conocimientos[i] if i < len(conocimientos) else ""
            })
        
        try:
            actividades_list = json.loads(reporte.actividades) if reporte.actividades else []
        except:
            actividades_list = []
        
        while len(actividades_list) < 8:
            actividades_list.append({"desc": "", "logro": "", "evid": ""})
        
        for i in range(1, 9):
            act = actividades_list[i - 1]
            context[f'act_desc_{i}'] = act.get('desc', '')
            context[f'act_logro_{i}'] = act.get('logro', '')
            context[f'act_evid_{i}'] = act.get('evid', '')
        
        # Autoevaluación Estudiante (auto_est_1..8)
        for i in range(1, 9):
            valor = getattr(reporte, f'auto_est_{i}', 0)
            for v in range(5):
                context[f'ae_{i}_{v}'] = 'X' if valor == v else ''
                context[f'e{i}_{v}'] = 'X' if valor == v else ''
                context[f'auto_est_{i}_{v}'] = 'X' if valor == v else ''
        
        # Evaluación Responsable (eval_resp_1..7)
        for i in range(1, 8):
            valor = getattr(reporte, f'eval_resp_{i}', 0)
            for v in range(5):
                context[f'er_{i}_{v}'] = 'X' if valor == v else ''
                context[f'r{i}_{v}'] = 'X' if valor == v else ''
                context[f'eval_resp_{i}_{v}'] = 'X' if valor == v else ''
                context[f'resp_{i}_{v}'] = 'X' if valor == v else ''
        
        doc.render(context)
        file_stream = io.BytesIO()
        doc.save(file_stream)
        file_stream.seek(0)
        return file_stream
