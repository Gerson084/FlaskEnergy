"""Rutas de autenticación: login, logout, registro"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from app.database import db
from app.models import Usuario, AuditoriaLog
from app.validators import validar_email, validar_username, validar_password, validar_nombre

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

def registrar_auditoria(usuario_id, accion, tabla_afectada, registro_id=None, 
                       descripcion=None, valores_anteriores=None, valores_nuevos=None, 
                       resultado='exitoso', mensaje_error=None):
    """Registra una acción en la auditoría"""
    try:
        log = AuditoriaLog(
            usuario_id=usuario_id,
            accion=accion,
            tabla_afectada=tabla_afectada,
            registro_id=registro_id,
            descripcion=descripcion,
            valores_anteriores=valores_anteriores,
            valores_nuevos=valores_nuevos,
            direccion_ip=request.remote_addr,
            user_agent=request.user_agent.string,
            resultado=resultado,
            mensaje_error=mensaje_error
        )
        db.session.add(log)
        db.session.commit()
    except Exception as e:
        print(f"Error registrando auditoría: {e}")

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Página y procesamiento de login"""
    if request.method == 'POST':
        # API JSON request
        if request.is_json:
            data = request.get_json()
            username = data.get('username', '').strip()
            password = data.get('password', '')
            
            if not username or not password:
                return jsonify({'error': 'Usuario y contraseña son requeridos'}), 400
            
            usuario = Usuario.query.filter_by(username=username).first()
            
            if not usuario or not check_password_hash(usuario.password_hash, password):
                registrar_auditoria(None, 'login_fallido', 'usuarios', username, 
                                  resultado='error', mensaje_error='Credenciales inválidas')
                return jsonify({'error': 'Usuario o contraseña inválida'}), 401
            
            if not usuario.activo:
                return jsonify({'error': 'Usuario desactivado'}), 401
            
            session['user_id'] = usuario.id
            session['username'] = usuario.username
            session['rol'] = usuario.rol
            
            registrar_auditoria(usuario.id, 'login', 'usuarios', usuario.id, 
                              descripcion=f'Login exitoso para usuario {username}')
            
            return jsonify({
                'success': True,
                'message': 'Login exitoso',
                'user': usuario.to_dict()
            }), 200
        
        # Form request
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            return render_template('auth/login.html', error='Usuario y contraseña son requeridos')
        
        usuario = Usuario.query.filter_by(username=username).first()
        
        if not usuario or not check_password_hash(usuario.password_hash, password):
            registrar_auditoria(None, 'login_fallido', 'usuarios', username, 
                              resultado='error', mensaje_error='Credenciales inválidas')
            return render_template('auth/login.html', error='Usuario o contraseña inválida')
        
        if not usuario.activo:
            return render_template('auth/login.html', error='Usuario desactivado')
        
        session['user_id'] = usuario.id
        session['username'] = usuario.username
        session['rol'] = usuario.rol
        
        registrar_auditoria(usuario.id, 'login', 'usuarios', usuario.id, 
                          descripcion=f'Login exitoso para usuario {username}')
        
        return redirect(url_for('main.index'))
    
    return render_template('auth/login.html')

@auth_bp.route('/registro', methods=['GET', 'POST'])
def registro():
    """Página y procesamiento de registro"""
    if request.method == 'POST':
        # API JSON request
        if request.is_json:
            data = request.get_json()
            username = data.get('username', '').strip()
            email = data.get('email', '').strip()
            password = data.get('password', '')
            nombre_completo = data.get('nombre_completo', '').strip()
            
            # Validaciones
            valido, msg = validar_username(username)
            if not valido:
                return jsonify({'error': msg}), 400
            
            if not validar_email(email):
                return jsonify({'error': 'Email inválido'}), 400
            
            valido, msg = validar_password(password)
            if not valido:
                return jsonify({'error': msg}), 400
            
            valido, msg = validar_nombre(nombre_completo)
            if not valido:
                return jsonify({'error': msg}), 400
            
            # Verificar duplicados
            if Usuario.query.filter_by(username=username).first():
                return jsonify({'error': 'Usuario ya existe'}), 400
            
            if Usuario.query.filter_by(email=email).first():
                return jsonify({'error': 'Email ya está registrado'}), 400
            
            # Crear usuario
            nuevo_usuario = Usuario(
                username=username,
                email=email,
                password_hash=generate_password_hash(password),
                nombre_completo=nombre_completo,
                rol='usuario'
            )
            db.session.add(nuevo_usuario)
            db.session.commit()
            
            registrar_auditoria(nuevo_usuario.id, 'crear', 'usuarios', nuevo_usuario.id,
                              descripcion=f'Nuevo usuario registrado: {username}',
                              valores_nuevos=nuevo_usuario.to_dict())
            
            return jsonify({
                'success': True,
                'message': 'Registro exitoso. Puede iniciar sesión',
                'user': nuevo_usuario.to_dict()
            }), 201
        
        # Form request
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        nombre_completo = request.form.get('nombre_completo', '').strip()
        
        # Validaciones
        valido, msg = validar_username(username)
        if not valido:
            return render_template('auth/registro.html', error=msg)
        
        if not validar_email(email):
            return render_template('auth/registro.html', error='Email inválido')
        
        valido, msg = validar_password(password)
        if not valido:
            return render_template('auth/registro.html', error=msg)
        
        valido, msg = validar_nombre(nombre_completo)
        if not valido:
            return render_template('auth/registro.html', error=msg)
        
        # Verificar duplicados
        if Usuario.query.filter_by(username=username).first():
            return render_template('auth/registro.html', error='Usuario ya existe')
        
        if Usuario.query.filter_by(email=email).first():
            return render_template('auth/registro.html', error='Email ya está registrado')
        
        # Crear usuario
        nuevo_usuario = Usuario(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            nombre_completo=nombre_completo,
            rol='usuario'
        )
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        registrar_auditoria(nuevo_usuario.id, 'crear', 'usuarios', nuevo_usuario.id,
                          descripcion=f'Nuevo usuario registrado: {username}',
                          valores_nuevos=nuevo_usuario.to_dict())
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/registro.html')

@auth_bp.route('/logout')
def logout():
    """Cierra la sesión del usuario"""
    if 'user_id' in session:
        registrar_auditoria(session['user_id'], 'logout', 'usuarios', session['user_id'],
                          descripcion=f'Logout para usuario {session.get("username")}')
    session.clear()
    return redirect(url_for('auth.login'))

@auth_bp.route('/perfil')
def perfil():
    """Página de perfil del usuario"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    usuario = Usuario.query.get(session['user_id'])
    if not usuario:
        return redirect(url_for('auth.login'))
    
    return render_template('auth/perfil.html', usuario=usuario)

@auth_bp.route('/cambiar-password', methods=['POST'])
def cambiar_password():
    """Endpoint para cambiar contraseña"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json()
    password_actual = data.get('password_actual', '')
    password_nueva = data.get('password_nueva', '')
    
    usuario = Usuario.query.get(session['user_id'])
    
    if not check_password_hash(usuario.password_hash, password_actual):
        registrar_auditoria(usuario.id, 'cambiar_password', 'usuarios', usuario.id,
                          resultado='error', mensaje_error='Contraseña actual incorrecta')
        return jsonify({'error': 'Contraseña actual incorrecta'}), 400
    
    valido, msg = validar_password(password_nueva)
    if not valido:
        return jsonify({'error': msg}), 400
    
    usuario.password_hash = generate_password_hash(password_nueva)
    db.session.commit()
    
    registrar_auditoria(usuario.id, 'cambiar_password', 'usuarios', usuario.id,
                      descripcion='Contraseña cambiada exitosamente')
    
    return jsonify({'success': True, 'message': 'Contraseña actualizada'}), 200
