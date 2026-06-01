"""CRUD routes for Usuarios - User management"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash
from app.database import db
from app.models import Usuario, AuditoriaLog
from app.validators import validar_email, validar_username, validar_password, validar_nombre

usuarios_bp = Blueprint('usuarios', __name__, url_prefix='/usuarios')

def es_admin():
    """Verifica si el usuario actual es admin"""
    return session.get('rol') == 'admin'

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

@usuarios_bp.route('/')
def listar():
    """Listar todos los usuarios"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    rol_filtro = request.args.get('rol', '')
    estado_filtro = request.args.get('estado', '')
    
    query = Usuario.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                Usuario.username.ilike(f'%{busqueda}%'),
                Usuario.email.ilike(f'%{busqueda}%'),
                Usuario.nombre_completo.ilike(f'%{busqueda}%')
            )
        )
    
    if rol_filtro:
        query = query.filter_by(rol=rol_filtro)
    
    if estado_filtro:
        activo = estado_filtro == 'activo'
        query = query.filter_by(activo=activo)
    
    usuarios = query.order_by(Usuario.created_at.desc()).paginate(page=pagina, per_page=10)
    
    if request.is_json:
        return jsonify({
            'usuarios': [u.to_dict() for u in usuarios.items],
            'total': usuarios.total,
            'paginas': usuarios.pages,
            'pagina_actual': pagina
        })
    
    return render_template('usuarios/listar.html', usuarios=usuarios, busqueda=busqueda, 
                         rol_filtro=rol_filtro, estado_filtro=estado_filtro)

@usuarios_bp.route('/crear', methods=['GET', 'POST'])
def crear():
    """Crear nuevo usuario"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        nombre_completo = data.get('nombre_completo', '').strip()
        rol = data.get('rol', 'usuario')
        telefono = data.get('telefono', '').strip()
        departamento = data.get('departamento', '').strip()
        
        # Validaciones
        valido, msg = validar_username(username)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        if not validar_email(email):
            msg = 'Email inválido'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        valido, msg = validar_password(password)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        valido, msg = validar_nombre(nombre_completo)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        # Verificar duplicados
        if Usuario.query.filter_by(username=username).first():
            msg = 'Usuario ya existe'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        if Usuario.query.filter_by(email=email).first():
            msg = 'Email ya está registrado'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/crear.html', error=msg)
        
        # Crear usuario
        nuevo_usuario = Usuario(
            username=username,
            email=email,
            password_hash=generate_password_hash(password),
            nombre_completo=nombre_completo,
            rol=rol,
            telefono=telefono,
            departamento=departamento
        )
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'crear', 'usuarios', nuevo_usuario.id,
                          descripcion=f'Nuevo usuario creado: {username}',
                          valores_nuevos=nuevo_usuario.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Usuario creado exitosamente',
                          'usuario': nuevo_usuario.to_dict()}), 201
        
        return redirect(url_for('usuarios.listar'))
    
    return render_template('usuarios/crear.html')

@usuarios_bp.route('/<int:usuario_id>/editar', methods=['GET', 'POST'])
def editar(usuario_id):
    """Editar usuario existente"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    usuario = Usuario.query.get_or_404(usuario_id)
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        valores_anteriores = usuario.to_dict()
        
        email = data.get('email', '').strip()
        nombre_completo = data.get('nombre_completo', '').strip()
        rol = data.get('rol', usuario.rol)
        telefono = data.get('telefono', '').strip()
        departamento = data.get('departamento', '').strip()
        activo = data.get('activo') in ['true', 'True', True]
        
        # Validaciones
        if email != usuario.email and not validar_email(email):
            msg = 'Email inválido'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/editar.html', usuario=usuario, error=msg)
        
        if email != usuario.email and Usuario.query.filter_by(email=email).first():
            msg = 'Email ya está registrado'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/editar.html', usuario=usuario, error=msg)
        
        valido, msg = validar_nombre(nombre_completo)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('usuarios/editar.html', usuario=usuario, error=msg)
        
        # Actualizar
        usuario.email = email
        usuario.nombre_completo = nombre_completo
        usuario.rol = rol
        usuario.telefono = telefono
        usuario.departamento = departamento
        usuario.activo = activo
        
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'actualizar', 'usuarios', usuario.id,
                          descripcion=f'Usuario actualizado: {usuario.username}',
                          valores_anteriores=valores_anteriores,
                          valores_nuevos=usuario.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Usuario actualizado',
                          'usuario': usuario.to_dict()}), 200
        
        return redirect(url_for('usuarios.listar'))
    
    if request.is_json:
        return jsonify(usuario.to_dict()), 200
    
    return render_template('usuarios/editar.html', usuario=usuario)

@usuarios_bp.route('/<int:usuario_id>/eliminar', methods=['POST'])
def eliminar(usuario_id):
    """Eliminar usuario"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    usuario = Usuario.query.get_or_404(usuario_id)
    
    # No permitir eliminar la propia cuenta
    if usuario.id == session['user_id']:
        return jsonify({'error': 'No puedes eliminar tu propia cuenta'}), 400
    
    valores_eliminados = usuario.to_dict()
    username = usuario.username
    
    db.session.delete(usuario)
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'eliminar', 'usuarios', usuario_id,
                      descripcion=f'Usuario eliminado: {username}',
                      valores_anteriores=valores_eliminados)
    
    return jsonify({'success': True, 'message': 'Usuario eliminado exitosamente'}), 200

@usuarios_bp.route('/<int:usuario_id>', methods=['GET'])
def obtener(usuario_id):
    """Obtener detalles de un usuario"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin() and session['user_id'] != usuario_id:
        return jsonify({'error': 'No tienes permisos'}), 403
    
    usuario = Usuario.query.get_or_404(usuario_id)
    return jsonify(usuario.to_dict()), 200
