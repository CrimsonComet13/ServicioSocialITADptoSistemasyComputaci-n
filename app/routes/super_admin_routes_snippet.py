
# --- RUTAS DE SUPER ADMIN (Gestión de Admins y Formatos) ---

@auth_bp.route('/super-admin/admins', methods=['GET', 'POST'])
@login_required
def manage_admins():
    if current_user.role.value != 'super_admin':
        return redirect(url_for('auth.dashboard_redirect'))
        
    if request.method == 'POST':
        try:
            full_name = request.form.get('full_name').upper()
            control_number = request.form.get('control_number')
            password = request.form.get('password')
            
            if User.query.filter_by(control_number=control_number).first():
                flash('El usuario ya existe.', 'warning')
            else:
                new_admin = User(
                    full_name=full_name,
                    control_number=control_number,
                    role=Role.DEPT_CHIEF
                )
                new_admin.set_password(password)
                db.session.add(new_admin)
                db.session.commit()
                flash('Administrador (Jefe de Depto) creado exitosamente.', 'success')
        except Exception as e:
            db.session.rollback()
            flash(f'Error al crear administrador: {e}', 'danger')
            
    admins = User.query.filter_by(role=Role.DEPT_CHIEF).all()
    return render_template('super_admin/manage_admins.html', admins=admins)

@auth_bp.route('/super-admin/admins/delete/<int:user_id>', methods=['POST'])
@login_required
def delete_admin(user_id):
    if current_user.role.value != 'super_admin': return "No autorizado", 403
    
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
    if current_user.role.value != 'super_admin':
        return redirect(url_for('auth.dashboard_redirect'))
        
    formats = [
        {"name": "Oficio de Solicitud", "filename": "oficio_solicitud.docx"},
        {"name": "Oficio de Aceptación", "filename": "oficio_aceptacion.docx"}, 
        {"name": "Reporte Bimestral", "filename": "reporte_bimestral.docx"},
        {"name": "Reporte Final", "filename": "Reporte_Final.docx"}
    ]
    return render_template('super_admin/manage_formats.html', formats=formats)

@auth_bp.route('/super-admin/upload-format', methods=['POST'])
@login_required
def upload_format():
    if current_user.role.value != 'super_admin': return "No autorizado", 403
    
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
        save_path = os.path.join("app/static/templates", filename)
        try:
            file.save(save_path)
            flash(f'Archivo {filename} actualizado correctamente.', 'success')
        except Exception as e:
            flash(f'Error al guardar el archivo: {e}', 'danger')
            
    return redirect(url_for('auth.manage_formats'))
