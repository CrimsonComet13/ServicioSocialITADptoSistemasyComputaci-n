
@auth_bp.route('/admin/validate-completion/<int:req_id>', methods=['POST'])
@login_required
def validate_completion(req_id):
    if current_user.role != 'dept_chief':
        return "No autorizado", 403
        
    req = ServiceRequest.query.get_or_404(req_id)
    
    req.status = RequestStatus.APROBADO
    
    try:
        db.session.commit()
        flash(f'Expediente de {req.student.full_name} validado y finalizado.', 'success')
    except:
        db.session.rollback()
        flash('Error al validar.', 'danger')
        
    return redirect(url_for('auth.admin_evaluaciones_dashboard'))
