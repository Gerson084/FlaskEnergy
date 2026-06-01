"""CRUD routes for Subestaciones - Substation management"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from app.database import db
from app.models import Subestacion, Distrito, AuditoriaLog
from app.validators import validar_nombre, validar_coordenadas, validar_id_codigo, validar_numero_positivo

subestaciones_bp = Blueprint('subestaciones', __name__, url_prefix='/subestaciones')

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

@subestaciones_bp.route('/')
def listar():
    """Listar todas las subestaciones"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    distrito_filtro = request.args.get('distrito', '')
    estado_filtro = request.args.get('estado', '')
    
    query = Subestacion.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                Subestacion.id.ilike(f'%{busqueda}%'),
                Subestacion.nombre.ilike(f'%{busqueda}%')
            )
        )
    
    if distrito_filtro:
        query = query.filter_by(distrito=distrito_filtro)
    
    if estado_filtro:
        query = query.filter_by(estado_operativo=estado_filtro)
    
    subestaciones = query.order_by(Subestacion.nombre.asc()).paginate(page=pagina, per_page=10)
    
    distritos = Distrito.query.all()
    
    if request.is_json:
        return jsonify({
            'subestaciones': [s.to_dict() for s in subestaciones.items],
            'total': subestaciones.total,
            'paginas': subestaciones.pages,
            'pagina_actual': pagina
        })
    
    return render_template('subestaciones/listar.html', subestaciones=subestaciones, 
                         busqueda=busqueda, distritos=distritos,
                         distrito_filtro=distrito_filtro, estado_filtro=estado_filtro)

@subestaciones_bp.route('/crear', methods=['GET', 'POST'])
def crear():
    """Crear nueva subestación"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    distritos = Distrito.query.filter_by(activo=True).all()
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        subestacion_id = data.get('id', '').strip()
        nombre = data.get('nombre', '').strip()
        distrito = data.get('distrito', '').strip()
        capacidad = data.get('capacidad_kw', '')
        latitud = data.get('latitud', '')
        longitud = data.get('longitud', '')
        voltaje = data.get('voltaje', '13.8 kV')
        frecuencia = data.get('frecuencia', '60 Hz')
        ano_instalacion = data.get('ano_instalacion', '', type=int) if data.get('ano_instalacion') else None
        
        # Validaciones
        valido, msg = validar_id_codigo(subestacion_id)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        if Subestacion.query.filter_by(id=subestacion_id).first():
            msg = 'Subestación con este ID ya existe'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        valido, msg = validar_nombre(nombre)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        if not Distrito.query.filter_by(id=distrito).first():
            msg = 'Distrito no válido'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        valido, msg = validar_numero_positivo(capacidad, 'Capacidad')
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        valido, msg = validar_coordenadas(latitud, longitud)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/crear.html', distritos=distritos, error=msg)
        
        # Crear subestación
        nueva_subestacion = Subestacion(
            id=subestacion_id,
            nombre=nombre,
            distrito=distrito,
            capacidad_kw=float(capacidad),
            latitud=float(latitud),
            longitud=float(longitud),
            voltaje=voltaje,
            frecuencia=frecuencia,
            ano_instalacion=ano_instalacion
        )
        db.session.add(nueva_subestacion)
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'crear', 'subestaciones', nueva_subestacion.id,
                          descripcion=f'Nueva subestación creada: {nombre}',
                          valores_nuevos=nueva_subestacion.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Subestación creada exitosamente',
                          'subestacion': nueva_subestacion.to_dict()}), 201
        
        return redirect(url_for('subestaciones.listar'))
    
    if request.is_json:
        return jsonify({'distritos': [d.to_dict() for d in distritos]}), 200
    
    return render_template('subestaciones/crear.html', distritos=distritos)

@subestaciones_bp.route('/<subestacion_id>/editar', methods=['GET', 'POST'])
def editar(subestacion_id):
    """Editar subestación existente"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    subestacion = Subestacion.query.get_or_404(subestacion_id)
    distritos = Distrito.query.filter_by(activo=True).all()
    
    if request.method == 'POST':
        if request.is_json:
            data = request.get_json()
        else:
            data = request.form
        
        valores_anteriores = subestacion.to_dict()
        
        nombre = data.get('nombre', '').strip()
        distrito = data.get('distrito', '').strip()
        capacidad = data.get('capacidad_kw', '')
        latitud = data.get('latitud', '')
        longitud = data.get('longitud', '')
        voltaje = data.get('voltaje', subestacion.voltaje)
        frecuencia = data.get('frecuencia', subestacion.frecuencia)
        estado = data.get('estado_operativo', subestacion.estado_operativo)
        activa = data.get('activa') in ['true', 'True', True]
        
        # Validaciones
        valido, msg = validar_nombre(nombre)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/editar.html', subestacion=subestacion, 
                                 distritos=distritos, error=msg)
        
        if not Distrito.query.filter_by(id=distrito).first():
            msg = 'Distrito no válido'
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/editar.html', subestacion=subestacion, 
                                 distritos=distritos, error=msg)
        
        valido, msg = validar_numero_positivo(capacidad, 'Capacidad')
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/editar.html', subestacion=subestacion, 
                                 distritos=distritos, error=msg)
        
        valido, msg = validar_coordenadas(latitud, longitud)
        if not valido:
            return (jsonify({'error': msg}), 400) if request.is_json else \
                   render_template('subestaciones/editar.html', subestacion=subestacion, 
                                 distritos=distritos, error=msg)
        
        # Actualizar
        subestacion.nombre = nombre
        subestacion.distrito = distrito
        subestacion.capacidad_kw = float(capacidad)
        subestacion.latitud = float(latitud)
        subestacion.longitud = float(longitud)
        subestacion.voltaje = voltaje
        subestacion.frecuencia = frecuencia
        subestacion.estado_operativo = estado
        subestacion.activa = activa
        
        db.session.commit()
        
        registrar_auditoria(session['user_id'], 'actualizar', 'subestaciones', subestacion.id,
                          descripcion=f'Subestación actualizada: {nombre}',
                          valores_anteriores=valores_anteriores,
                          valores_nuevos=subestacion.to_dict())
        
        if request.is_json:
            return jsonify({'success': True, 'message': 'Subestación actualizada',
                          'subestacion': subestacion.to_dict()}), 200
        
        return redirect(url_for('subestaciones.listar'))
    
    if request.is_json:
        return jsonify(subestacion.to_dict()), 200
    
    return render_template('subestaciones/editar.html', subestacion=subestacion, distritos=distritos)

@subestaciones_bp.route('/<subestacion_id>/eliminar', methods=['POST'])
def eliminar(subestacion_id):
    """Eliminar subestación"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    subestacion = Subestacion.query.get_or_404(subestacion_id)
    
    # Verificar si tiene consumos registrados
    if subestacion.consumos:
        return jsonify({'error': 'No se puede eliminar una subestación con consumos registrados'}), 400
    
    valores_eliminados = subestacion.to_dict()
    nombre = subestacion.nombre
    
    db.session.delete(subestacion)
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'eliminar', 'subestaciones', subestacion_id,
                      descripcion=f'Subestación eliminada: {nombre}',
                      valores_anteriores=valores_eliminados)
    
    return jsonify({'success': True, 'message': 'Subestación eliminada exitosamente'}), 200

@subestaciones_bp.route('/<subestacion_id>', methods=['GET'])
def obtener(subestacion_id):
     """Obtener detalles de una subestación"""
     if 'user_id' not in session:
         return jsonify({'error': 'No autorizado'}), 401
     
     subestacion = Subestacion.query.get_or_404(subestacion_id)
     return jsonify(subestacion.to_dict()), 200

@subestaciones_bp.route('/api/todas')
def api_todas_subestaciones():
    """Endpoint público para obtener subestaciones activas (para mapas/APIs externas)"""
    subestaciones = Subestacion.query.filter_by(activa=True).all()
    return jsonify({
        'subestaciones': [s.to_dict() for s in subestaciones],
        'total': len(subestaciones)
    }), 200
