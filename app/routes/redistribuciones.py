"""Routes for energy redistribution management"""
from flask import Blueprint, request, jsonify, session, redirect, url_for
from datetime import datetime
from app.database import db
from app.models import Redistribucion, Distrito, Subestacion, ConsumoTemporal, AuditoriaLog
from app.validators import validar_numero_positivo

redistribuciones_bp = Blueprint('redistribuciones', __name__, url_prefix='/redistribuciones')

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

def es_admin_u_operador():
    """Verifica si el usuario es admin u operador"""
    return session.get('rol') in ['admin', 'operador']

@redistribuciones_bp.route('/')
def listar():
    """Listar redistribuciones de energía"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    estado_filtro = request.args.get('estado', '')
    tipo_filtro = request.args.get('tipo', '')
    
    query = Redistribucion.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                Redistribucion.distrito_origen_id.ilike(f'%{busqueda}%'),
                Redistribucion.distrito_destino_id.ilike(f'%{busqueda}%'),
                Redistribucion.razon.ilike(f'%{busqueda}%')
            )
        )
    
    if estado_filtro:
        query = query.filter_by(estado=estado_filtro)
    
    if tipo_filtro:
        query = query.filter_by(tipo_redistribucion=tipo_filtro)
    
    redistribuciones = query.order_by(Redistribucion.timestamp_inicio.desc()).paginate(page=pagina, per_page=10)
    
    return jsonify({
        'redistribuciones': [r.to_dict() for r in redistribuciones.items],
        'total': redistribuciones.total,
        'paginas': redistribuciones.pages,
        'pagina_actual': pagina
    }), 200

@redistribuciones_bp.route('/crear', methods=['POST'])
def crear():
    """Crear nueva redistribución de energía"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin_u_operador():
        return jsonify({'error': 'No tienes permisos para crear redistribuciones'}), 403
    
    data = request.get_json()
    
    distrito_origen_id = data.get('distrito_origen_id', '').strip()
    distrito_destino_id = data.get('distrito_destino_id', '').strip()
    subestacion_origen_id = data.get('subestacion_origen_id', '').strip()
    subestacion_destino_id = data.get('subestacion_destino_id', '').strip()
    energia_redistribuida = data.get('energia_redistribuida_kw', '')
    tipo_redistribucion = data.get('tipo_redistribucion', 'manual')
    razon = data.get('razon', '').strip()
    
    # Validaciones
    if not subestacion_origen_id or not subestacion_destino_id:
        return jsonify({'error': 'Subestaciones son requeridas'}), 400
    
    # Verificar existencia de subestaciones
    subestacion_origen = Subestacion.query.get_or_404(subestacion_origen_id)
    subestacion_destino = Subestacion.query.get_or_404(subestacion_destino_id)
    
    # Auto-completar distritos si no se enviaron
    if not distrito_origen_id:
        distrito_origen_id = subestacion_origen.distrito
    if not distrito_destino_id:
        distrito_destino_id = subestacion_destino.distrito
    
    if distrito_origen_id == distrito_destino_id:
        return jsonify({'error': 'No puedes redistribuir al mismo distrito'}), 400
    
    distrito_origen = Distrito.query.get_or_404(distrito_origen_id)
    distrito_destino = Distrito.query.get_or_404(distrito_destino_id)
    
    valido, msg = validar_numero_positivo(energia_redistribuida, 'Energía')
    if not valido:
        return jsonify({'error': msg}), 400
    
    if not razon:
        return jsonify({'error': 'Razón es requerida'}), 400
    
    # Obtener consumos actuales
    ultimo_consumo_origen = ConsumoTemporal.query.filter_by(
        subestacion_id=subestacion_origen_id
    ).order_by(ConsumoTemporal.timestamp.desc()).first()
    
    ultimo_consumo_destino = ConsumoTemporal.query.filter_by(
        subestacion_id=subestacion_destino_id
    ).order_by(ConsumoTemporal.timestamp.desc()).first()
    
    consumo_origen_antes = ultimo_consumo_origen.consumo_kw if ultimo_consumo_origen else 0
    consumo_destino_antes = ultimo_consumo_destino.consumo_kw if ultimo_consumo_destino else 0
    
    energia_redistribuida_kw = float(energia_redistribuida)
    
    # Crear redistribución
    nueva_redistribucion = Redistribucion(
        distrito_origen_id=distrito_origen_id,
        distrito_destino_id=distrito_destino_id,
        subestacion_origen_id=subestacion_origen_id,
        subestacion_destino_id=subestacion_destino_id,
        energia_redistribuida_kw=energia_redistribuida_kw,
        porcentaje_redistribuido=(energia_redistribuida_kw / subestacion_origen.capacidad_kw) * 100,
        tipo_redistribucion=tipo_redistribucion,
        razon=razon,
        usuario_id=session['user_id'],
        consumo_origen_antes=consumo_origen_antes,
        consumo_destino_antes=consumo_destino_antes
    )
    
    db.session.add(nueva_redistribucion)
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'crear', 'redistribuciones', nueva_redistribucion.id,
                      descripcion=f'Redistribución creada: {distrito_origen_id} → {distrito_destino_id}',
                      valores_nuevos=nueva_redistribucion.to_dict())
    
    return jsonify({
        'success': True,
        'message': 'Redistribución creada exitosamente',
        'redistribucion': nueva_redistribucion.to_dict()
    }), 201

@redistribuciones_bp.route('/<int:redistribucion_id>/completar', methods=['POST'])
def completar(redistribucion_id):
    """Completar una redistribución activa"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin_u_operador():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    redistribucion = Redistribucion.query.get_or_404(redistribucion_id)
    
    if redistribucion.estado != 'activa':
        return jsonify({'error': f'La redistribución ya está {redistribucion.estado}'}), 400
    
    # Obtener consumos finales
    ultimo_consumo_origen = ConsumoTemporal.query.filter_by(
        subestacion_id=redistribucion.subestacion_origen_id
    ).order_by(ConsumoTemporal.timestamp.desc()).first()
    
    ultimo_consumo_destino = ConsumoTemporal.query.filter_by(
        subestacion_id=redistribucion.subestacion_destino_id
    ).order_by(ConsumoTemporal.timestamp.desc()).first()
    
    valores_anteriores = redistribucion.to_dict()
    
    redistribucion.consumo_origen_despues = ultimo_consumo_origen.consumo_kw if ultimo_consumo_origen else 0
    redistribucion.consumo_destino_despues = ultimo_consumo_destino.consumo_kw if ultimo_consumo_destino else 0
    redistribucion.timestamp_fin = datetime.utcnow()
    redistribucion.estado = 'completada'
    
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'actualizar', 'redistribuciones', redistribucion.id,
                      descripcion=f'Redistribución completada: {redistribucion.distrito_origen_id} → {redistribucion.distrito_destino_id}',
                      valores_anteriores=valores_anteriores,
                      valores_nuevos=redistribucion.to_dict())
    
    return jsonify({
        'success': True,
        'message': 'Redistribución completada',
        'redistribucion': redistribucion.to_dict()
    }), 200

@redistribuciones_bp.route('/<int:redistribucion_id>/pausar', methods=['POST'])
def pausar(redistribucion_id):
    """Pausar una redistribución activa"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin_u_operador():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    redistribucion = Redistribucion.query.get_or_404(redistribucion_id)
    
    if redistribucion.estado != 'activa':
        return jsonify({'error': f'Solo se pueden pausar redistribuciones activas'}), 400
    
    valores_anteriores = redistribucion.to_dict()
    redistribucion.estado = 'pausada'
    
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'actualizar', 'redistribuciones', redistribucion.id,
                      descripcion=f'Redistribución pausada: {redistribucion.distrito_origen_id}',
                      valores_anteriores=valores_anteriores,
                      valores_nuevos=redistribucion.to_dict())
    
    return jsonify({
        'success': True,
        'message': 'Redistribución pausada',
        'redistribucion': redistribucion.to_dict()
    }), 200

@redistribuciones_bp.route('/<int:redistribucion_id>/reanudar', methods=['POST'])
def reanudar(redistribucion_id):
    """Reanudar una redistribución pausada"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin_u_operador():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    redistribucion = Redistribucion.query.get_or_404(redistribucion_id)
    
    if redistribucion.estado != 'pausada':
        return jsonify({'error': f'Solo se pueden reanudar redistribuciones pausadas'}), 400
    
    valores_anteriores = redistribucion.to_dict()
    redistribucion.estado = 'activa'
    
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'actualizar', 'redistribuciones', redistribucion.id,
                      descripcion=f'Redistribución reanudada: {redistribucion.distrito_origen_id}',
                      valores_anteriores=valores_anteriores,
                      valores_nuevos=redistribucion.to_dict())
    
    return jsonify({
        'success': True,
        'message': 'Redistribución reanudada',
        'redistribucion': redistribucion.to_dict()
    }), 200

@redistribuciones_bp.route('/<int:redistribucion_id>', methods=['GET'])
def obtener(redistribucion_id):
    """Obtener detalles de una redistribución"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    redistribucion = Redistribucion.query.get_or_404(redistribucion_id)
    return jsonify(redistribucion.to_dict()), 200

@redistribuciones_bp.route('/verificar-sobrecarga', methods=['GET', 'POST'])
def verificar_sobrecarga():
    """Verificar subestaciones en sobrecarga y crear redistribuciones automáticas"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if session.get('rol') not in ['admin', 'operador']:
        return jsonify({'error': 'No tienes permisos'}), 403
    
    # Obtener todas las subestaciones con consumo reciente > 95%
    from datetime import timedelta
    desde = datetime.utcnow() - timedelta(minutes=10)
    
    sobrecargadas = db.session.query(ConsumoTemporal).filter(
        ConsumoTemporal.timestamp >= desde,
        ConsumoTemporal.porcentaje_uso > 95
    ).all()
    
    redistribuciones_creadas = []
    
    for consumo in sobrecargadas:
        subestacion_problema = Subestacion.query.get(consumo.subestacion_id)
        if not subestacion_problema:
            continue
        
        # Buscar subestación en el mismo distrito con menor consumo
        subestaciones_mismo_distrito = Subestacion.query.filter_by(
            distrito=subestacion_problema.distrito
        ).all()
        
        mejor_subestacion = None
        menor_consumo = float('inf')
        
        for sub in subestaciones_mismo_distrito:
            if sub.id == subestacion_problema.id:
                continue
            
            ultimo_consumo = ConsumoTemporal.query.filter_by(
                subestacion_id=sub.id
            ).order_by(ConsumoTemporal.timestamp.desc()).first()
            
            consumo_actual = ultimo_consumo.porcentaje_uso if ultimo_consumo else 0
            
            if consumo_actual < menor_consumo:
                menor_consumo = consumo_actual
                mejor_subestacion = sub
        
        # Si encontramos una subestación receptora con menor consumo
        if mejor_subestacion and menor_consumo < 75:  # Solo si está por debajo del 75%
            # Calcular energía a redistribuir (reducir a 90% si está > 95%)
            energia_a_redistribuir = (consumo.porcentaje_uso - 90) / 100 * subestacion_problema.capacidad_kw
            
            # Verificar que no exista ya una redistribución activa similar
            existe = Redistribucion.query.filter_by(
                subestacion_origen_id=subestacion_problema.id,
                subestacion_destino_id=mejor_subestacion.id,
                estado='activa',
                tipo_redistribucion='automatica'
            ).first()
            
            if not existe:
                nueva_redistribucion = Redistribucion(
                    distrito_origen_id=subestacion_problema.distrito,
                    distrito_destino_id=mejor_subestacion.distrito,
                    subestacion_origen_id=subestacion_problema.id,
                    subestacion_destino_id=mejor_subestacion.id,
                    energia_redistribuida_kw=energia_a_redistribuir,
                    porcentaje_redistribuido=(energia_a_redistribuir / subestacion_problema.capacidad_kw) * 100,
                    tipo_redistribucion='automatica',
                    razon=f'Redistribución automática: sobrecarga detectada ({consumo.porcentaje_uso:.2f}%)',
                    usuario_id=session['user_id'],
                    consumo_origen_antes=consumo.consumo_kw,
                    consumo_destino_antes=0,
                    estado='activa'
                )
                
                db.session.add(nueva_redistribucion)
                db.session.commit()
                
                registrar_auditoria(
                    session['user_id'], 'crear', 'redistribuciones', nueva_redistribucion.id,
                    descripcion=f'Redistribución automática activada: {subestacion_problema.id} (consumo {consumo.porcentaje_uso:.2f}%)',
                    valores_nuevos=nueva_redistribucion.to_dict()
                )
                
                redistribuciones_creadas.append(nueva_redistribucion.to_dict())
    
    return jsonify({
        'success': True,
        'redistribuciones_creadas': redistribuciones_creadas,
        'total': len(redistribuciones_creadas)
    }), 200

@redistribuciones_bp.route('/buscar-receptor/<subestacion_origen_id>', methods=['GET'])
def buscar_receptor(subestacion_origen_id):
    """Buscar subestación receptora con menor consumo para redistribuir energía"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    subestacion_origen = Subestacion.query.get_or_404(subestacion_origen_id)
    
    # Obtener todas las subestaciones en el mismo distrito
    subestaciones_disponibles = Subestacion.query.filter_by(
        distrito=subestacion_origen.distrito
    ).all()
    
    receptores = []
    
    for sub in subestaciones_disponibles:
        if sub.id == subestacion_origen_id:
            continue
        
        ultimo_consumo = ConsumoTemporal.query.filter_by(
            subestacion_id=sub.id
        ).order_by(ConsumoTemporal.timestamp.desc()).first()
        
        consumo_actual = ultimo_consumo.porcentaje_uso if ultimo_consumo else 0
        
        # Solo mostrar subestaciones con consumo < 85%
        if consumo_actual < 85:
            receptores.append({
                'id': sub.id,
                'nombre': sub.nombre,
                'capacidad_kw': sub.capacidad_kw,
                'consumo_actual_porcentaje': consumo_actual,
                'consumo_actual_kw': ultimo_consumo.consumo_kw if ultimo_consumo else 0,
                'disponible_kw': (100 - consumo_actual) / 100 * sub.capacidad_kw
            })
    
    # Ordenar por menor consumo
    receptores.sort(key=lambda x: x['consumo_actual_porcentaje'])
    
    return jsonify({
        'subestacion_origen': subestacion_origen.to_dict(),
        'receptores_disponibles': receptores,
        'total': len(receptores)
    }), 200
