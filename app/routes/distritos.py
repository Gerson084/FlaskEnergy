"""CRUD routes for Distritos - District management"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from app.database import db
from app.models import Distrito, AuditoriaLog
from app.validators import validar_nombre, validar_coordenadas, validar_id_codigo, validar_numero_positivo

distritos_bp = Blueprint('distritos', __name__, url_prefix='/distritos')

def es_admin():
    """Verifica si el usuario actual es admin u operador"""
    return session.get('rol') in ['admin', 'operador']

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

@distritos_bp.route('/')
def listar():
    """Listar todos los distritos"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    activo_filtro = request.args.get('activo', '')
    
    query = Distrito.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                Distrito.id.ilike(f'%{busqueda}%'),
                Distrito.nombre.ilike(f'%{busqueda}%'),
                Distrito.descripcion.ilike(f'%{busqueda}%')
            )
        )
    
    if activo_filtro:
        activo = activo_filtro == 'activo'
        query = query.filter_by(activo=activo)
    
    distritos = query.order_by(Distrito.nombre.asc()).paginate(page=pagina, per_page=10)
    
    if request.is_json:
        return jsonify({
            'distritos': [d.to_dict() for d in distritos.items],
            'total': distritos.total,
            'paginas': distritos.pages,
            'pagina_actual': pagina
        })
    
    return render_template('distritos/listar.html', distritos=distritos, 
                         busqueda=busqueda, activo_filtro=activo_filtro)

@distritos_bp.route('/crear', methods=['GET', 'POST'])
def crear():
    """Crear nuevo distrito"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        distrito_id = data.get('id', '').strip()
        nombre = data.get('nombre', '').strip()
        latitud = data.get('latitud', '')
        longitud = data.get('longitud', '')
        descripcion = data.get('descripcion', '').strip()
        poblacion = data.get('poblacion_estimada', 0, type=int)
        demanda_pico = data.get('demanda_pico_kw', 0, type=float)
        
        # Validaciones
        valido, msg = validar_id_codigo(distrito_id)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/crear.html', error=msg)
        
        if Distrito.query.filter_by(id=distrito_id).first():
            msg = 'Distrito con este ID ya existe'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/crear.html', error=msg)
        
        valido, msg = validar_nombre(nombre)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/crear.html', error=msg)
        
        if Distrito.query.filter_by(nombre=nombre).first():
            msg = 'Distrito con este nombre ya existe'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/crear.html', error=msg)
        
        valido, msg = validar_coordenadas(latitud, longitud)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/crear.html', error=msg)
        
        # Crear distrito
        nuevo_distrito = Distrito(
            id=distrito_id,
            nombre=nombre,
            latitud=float(latitud),
            longitud=float(longitud),
            descripcion=descripcion,
            poblacion_estimada=poblacion,
            demanda_pico_kw=demanda_pico
        )
        db.session.add(nuevo_distrito)
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'crear', 'distritos', nuevo_distrito.id,
                          descripcion=f'Nuevo distrito creado: {nombre}',
                          valores_nuevos=nuevo_distrito.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Distrito creado exitosamente',
                          'distrito': nuevo_distrito.to_dict()}), 201
        
        return redirect(url_for('distritos.listar'))
    
    return render_template('distritos/crear.html')

@distritos_bp.route('/<distrito_id>/editar', methods=['GET', 'POST'])
def editar(distrito_id):
    """Editar distrito existente"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    distrito = Distrito.query.get_or_404(distrito_id)
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        valores_anteriores = distrito.to_dict()
        
        nombre = data.get('nombre', '').strip()
        latitud = data.get('latitud', '')
        longitud = data.get('longitud', '')
        descripcion = data.get('descripcion', '').strip()
        poblacion = data.get('poblacion_estimada', 0, type=int)
        demanda_pico = data.get('demanda_pico_kw', 0, type=float)
        activo = data.get('activo') in ['true', 'True', True]
        
        # Validaciones
        valido, msg = validar_nombre(nombre)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/editar.html', distrito=distrito, error=msg)
        
        if nombre != distrito.nombre and Distrito.query.filter_by(nombre=nombre).first():
            msg = 'Distrito con este nombre ya existe'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/editar.html', distrito=distrito, error=msg)
        
        valido, msg = validar_coordenadas(latitud, longitud)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('distritos/editar.html', distrito=distrito, error=msg)
        
        # Guardar estado anterior del activo
        estaba_activo = distrito.activo
        
        # Actualizar
        distrito.nombre = nombre
        distrito.latitud = float(latitud)
        distrito.longitud = float(longitud)
        distrito.descripcion = descripcion
        distrito.poblacion_estimada = poblacion
        distrito.demanda_pico_kw = demanda_pico
        distrito.activo = activo
        
        # Si se desactivó el distrito, desactivar todas sus subestaciones
        if estaba_activo and not activo:
            subestaciones = Subestacion.query.filter_by(distrito=distrito.id).all()
            for sub in subestaciones:
                sub.activa = False
                sub.estado_operativo = 'inactiva'
        
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'actualizar', 'distritos', distrito.id,
                          descripcion=f'Distrito actualizado: {nombre}',
                          valores_anteriores=valores_anteriores,
                          valores_nuevos=distrito.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Distrito actualizado',
                          'distrito': distrito.to_dict()}), 200
        
        return redirect(url_for('distritos.listar'))
    
    if request.is_json:
        return jsonify(distrito.to_dict()), 200
    
    return render_template('distritos/editar.html', distrito=distrito)

@distritos_bp.route('/<distrito_id>/eliminar', methods=['POST'])
def eliminar(distrito_id):
    """Eliminar distrito"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    distrito = Distrito.query.get_or_404(distrito_id)
    
    # Verificar si tiene subestaciones
    if distrito.subestaciones:
        return jsonify({'error': 'No se puede eliminar un distrito con subestaciones'}), 400
    
    valores_eliminados = distrito.to_dict()
    nombre = distrito.nombre
    
    db.session.delete(distrito)
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'eliminar', 'distritos', distrito_id,
                      descripcion=f'Distrito eliminado: {nombre}',
                      valores_anteriores=valores_eliminados)
    
    return jsonify({'success': True, 'message': 'Distrito eliminado exitosamente'}), 200

@distritos_bp.route('/<distrito_id>', methods=['GET'])
def obtener(distrito_id):
    """Obtener detalles de un distrito"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    distrito = Distrito.query.get_or_404(distrito_id)
    return jsonify(distrito.to_dict()), 200

@distritos_bp.route('/api/todos')
def api_todos_distritos():
    """Endpoint público para obtener todos los distritos (para mapas/APIs externas)"""
    distritos = Distrito.query.all()
    return jsonify({
        'distritos': [d.to_dict() for d in distritos],
        'total': len(distritos)
    }), 200
