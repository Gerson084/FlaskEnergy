"""Routes for consumption data management"""
from flask import Blueprint, request, jsonify, session, redirect, url_for
from datetime import datetime, timedelta
from app.database import db
from app.models import ConsumoTemporal, Distrito, Subestacion, AuditoriaLog
from app.validators import validar_numero_positivo

consumo_bp = Blueprint('consumo', __name__, url_prefix='/consumo')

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

@consumo_bp.route('/')
def listar():
    """Listar registros de consumo temporal"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    distrito_filtro = request.args.get('distrito', '')
    subestacion_filtro = request.args.get('subestacion', '')
    tipo_evento = request.args.get('tipo_evento', '')
    anomalia_filtro = request.args.get('anomalia', '')
    
    query = ConsumoTemporal.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                ConsumoTemporal.distrito_id.ilike(f'%{busqueda}%'),
                ConsumoTemporal.subestacion_id.ilike(f'%{busqueda}%')
            )
        )
    
    if distrito_filtro:
        query = query.filter_by(distrito_id=distrito_filtro)
    
    if subestacion_filtro:
        query = query.filter_by(subestacion_id=subestacion_filtro)
    
    if tipo_evento:
        query = query.filter_by(tipo_evento=tipo_evento)
    
    if anomalia_filtro:
        anomalia = anomalia_filtro == 'si'
        query = query.filter_by(anomalia=anomalia)
    
    consumos = query.order_by(ConsumoTemporal.timestamp.desc()).paginate(page=pagina, per_page=20)
    
    return jsonify({
        'consumos': [c.to_dict() for c in consumos.items],
        'total': consumos.total,
        'paginas': consumos.pages,
        'pagina_actual': pagina
    }), 200

@consumo_bp.route('/registrar', methods=['POST'])
def registrar_consumo():
    """Registrar nuevo consumo temporal (puede ser llamado desde el simulador)"""
    data = request.get_json() if request.is_json else request.form
    
    distrito_id = data.get('district_id', '').strip()
    subestacion_id = data.get('substation_id', '').strip()
    consumo_kw = data.get('consumo_kw', '')
    capacidad_kw = data.get('capacidad_kw', '')
    timestamp_str = data.get('timestamp', '')
    tipo_evento = data.get('tipo_evento', 'normal')
    notas = data.get('notas', '').strip()
    
    # Validaciones
    valido, msg = validar_numero_positivo(consumo_kw, 'Consumo')
    if not valido:
        return jsonify({'error': msg}), 400
    
    valido, msg = validar_numero_positivo(capacidad_kw, 'Capacidad')
    if not valido:
        return jsonify({'error': msg}), 400
    
    consumo_kw = float(consumo_kw)
    capacidad_kw = float(capacidad_kw)
    
    # Verificar que los IDs existan
    if not Distrito.query.filter_by(id=distrito_id).first():
        return jsonify({'error': f'Distrito {distrito_id} no existe'}), 404
    
    if not Subestacion.query.filter_by(id=subestacion_id).first():
        return jsonify({'error': f'Subestación {subestacion_id} no existe'}), 404
    
    # Determinar tipo de evento automáticamente
    porcentaje = (consumo_kw / capacidad_kw) * 100
    if porcentaje > 90:
        tipo_evento = 'sobrecarga'
    elif porcentaje > 75:
        tipo_evento = 'pico'
    else:
        tipo_evento = 'normal'
    
    anomalia = porcentaje > 95
    
    # Parsear timestamp si viene
    timestamp = datetime.utcnow()
    if timestamp_str:
        try:
            timestamp = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
        except:
            pass
    
    # Crear registro de consumo
    nuevo_consumo = ConsumoTemporal(
        distrito_id=distrito_id,
        subestacion_id=subestacion_id,
        consumo_kw=consumo_kw,
        capacidad_kw=capacidad_kw,
        porcentaje_uso=porcentaje,
        tipo_evento=tipo_evento,
        anomalia=anomalia,
        notas=notas,
        timestamp=timestamp
    )
    
    db.session.add(nuevo_consumo)
    db.session.commit()
    
    # Registrar en auditoría solo si es una operación del usuario
    if 'user_id' in session:
        registrar_auditoria(session['user_id'], 'crear', 'consumo_temporal', nuevo_consumo.id,
                          descripcion=f'Consumo registrado para {subestacion_id}',
                          valores_nuevos=nuevo_consumo.to_dict())
    
    return jsonify({
        'success': True,
        'message': 'Consumo registrado exitosamente',
        'consumo': nuevo_consumo.to_dict()
    }), 201

@consumo_bp.route('/estadisticas')
def estadisticas():
    """Obtener estadísticas de consumo"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    # Últimas 24 horas
    desde = datetime.utcnow() - timedelta(hours=24)
    
    consumos_24h = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp >= desde
    ).all()
    
    if not consumos_24h:
        return jsonify({
            'consumo_promedio': 0,
            'consumo_maximo': 0,
            'consumo_minimo': 0,
            'sobrecarga_count': 0,
            'anomalia_count': 0
        }), 200
    
    porcentajes = [c.porcentaje_uso for c in consumos_24h]
    
    return jsonify({
        'consumo_promedio': round(sum(porcentajes) / len(porcentajes), 2),
        'consumo_maximo': round(max(porcentajes), 2),
        'consumo_minimo': round(min(porcentajes), 2),
        'sobrecarga_count': sum(1 for c in consumos_24h if c.tipo_evento == 'sobrecarga'),
        'anomalia_count': sum(1 for c in consumos_24h if c.anomalia),
        'total_registros': len(consumos_24h)
    }), 200

@consumo_bp.route('/timeline')
def timeline():
    """Obtener datos de consumo en el tiempo (últimas 2 horas)"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    desde = datetime.utcnow() - timedelta(hours=2)
    
    consumos = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp >= desde
    ).order_by(ConsumoTemporal.timestamp.asc()).all()
    
    # Agrupar por minuto y calcular promedio
    datos = {}
    for consumo in consumos:
        minuto = consumo.timestamp.strftime('%H:%M')
        if minuto not in datos:
            datos[minuto] = {'suma': 0, 'count': 0}
        datos[minuto]['suma'] += consumo.porcentaje_uso
        datos[minuto]['count'] += 1
    
    timeline = [
        {'timestamp': k, 'promedio_uso': round(v['suma'] / v['count'], 2)}
        for k, v in sorted(datos.items())
    ]
    
    return jsonify(timeline), 200

@consumo_bp.route('/por-distrito/<distrito_id>')
def por_distrito(distrito_id):
    """Obtener consumo de un distrito específico"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    distrito = Distrito.query.get_or_404(distrito_id)
    
    desde = datetime.utcnow() - timedelta(hours=24)
    consumos = ConsumoTemporal.query.filter(
        ConsumoTemporal.distrito_id == distrito_id,
        ConsumoTemporal.timestamp >= desde
    ).order_by(ConsumoTemporal.timestamp.desc()).limit(100).all()
    
    return jsonify({
        'distrito': distrito.to_dict(),
        'consumos': [c.to_dict() for c in consumos]
    }), 200

@consumo_bp.route('/por-subestacion/<subestacion_id>')
def por_subestacion(subestacion_id):
    """Obtener consumo actual y reciente de una subestación específica (para mapa en tiempo real)"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    subestacion = Subestacion.query.get_or_404(subestacion_id)
    
    # Obtener el registro más reciente de consumo de la última hora
    desde = datetime.utcnow() - timedelta(hours=1)
    consumo_actual = ConsumoTemporal.query.filter(
        ConsumoTemporal.subestacion_id == subestacion_id,
        ConsumoTemporal.timestamp >= desde
    ).order_by(ConsumoTemporal.timestamp.desc()).first()
    
    if not consumo_actual:
        # Si no hay consumo reciente, devolver valores por defecto
        consumo_actual = ConsumoTemporal(
            subestacion_id=subestacion_id,
            distrito_id=subestacion.distrito,
            consumo_kw=0,
            capacidad_kw=subestacion.capacidad_kw,
            porcentaje_uso=0,
            tipo_evento='normal',
            anomalia=False
        )
    
    return jsonify({
        'subestacion': subestacion.to_dict(),
        'consumo_actual': consumo_actual.to_dict() if consumo_actual.id else {
            'consumo_kw': 0,
            'capacidad_kw': subestacion.capacidad_kw,
            'porcentaje_uso': 0,
            'tipo_evento': 'normal',
            'anomalia': False,
            'timestamp': datetime.utcnow().isoformat()
        }
    }), 200

@consumo_bp.route('/limpiar-antiguos', methods=['POST'])
def limpiar_antiguos():
    """Limpiar registros de consumo más antiguos que X días"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if session.get('rol') != 'admin':
        return jsonify({'error': 'No tienes permisos'}), 403
    
    dias = request.get_json().get('dias', 30)
    
    desde = datetime.utcnow() - timedelta(days=dias)
    
    consumos_antiguos = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp < desde
    ).all()
    
    count = len(consumos_antiguos)
    
    for consumo in consumos_antiguos:
        db.session.delete(consumo)
    
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'limpiar', 'consumo_temporal', None,
                       descripcion=f'Se eliminaron {count} registros de consumo anteriores a {dias} días')
    
    return jsonify({
        'success': True,
        'message': f'Se eliminaron {count} registros de consumo',
        'registros_eliminados': count
    }), 200

@consumo_bp.route('/generar-pico', methods=['POST'])
def generar_pico():
    """Endpoint para generar un pico de consumo (para testing/demo)"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    data = request.get_json() if request.is_json else request.form
    subestacion_id = data.get('subestacion_id', '').strip()
    porcentaje_consumo = float(data.get('porcentaje_consumo', 95))  # Default 95%
    
    subestacion = Subestacion.query.get_or_404(subestacion_id)
    
    # Calcular consumo en kW
    consumo_kw = (porcentaje_consumo / 100) * subestacion.capacidad_kw
    
    # Determinar tipo evento
    if porcentaje_consumo > 95:
        tipo_evento = 'sobrecarga'
        anomalia = True
    elif porcentaje_consumo > 90:
        tipo_evento = 'pico'
        anomalia = False
    else:
        tipo_evento = 'normal'
        anomalia = False
    
    # Crear registro de consumo
    nuevo_consumo = ConsumoTemporal(
        distrito_id=subestacion.distrito,
        subestacion_id=subestacion_id,
        consumo_kw=consumo_kw,
        capacidad_kw=subestacion.capacidad_kw,
        porcentaje_uso=porcentaje_consumo,
        tipo_evento=tipo_evento,
        anomalia=anomalia,
        notas=f'Consumo de prueba generado manualmente - {porcentaje_consumo}%'
    )
    
    db.session.add(nuevo_consumo)
    db.session.commit()
    
    registrar_auditoria(session['user_id'], 'crear', 'consumo_temporal', nuevo_consumo.id,
                       descripcion=f'Pico de consumo generado: {subestacion_id} - {porcentaje_consumo}%',
                       valores_nuevos=nuevo_consumo.to_dict())
    
    return jsonify({
        'success': True,
        'message': f'Pico de consumo generado: {porcentaje_consumo}%',
        'consumo': nuevo_consumo.to_dict()
    }), 201

@consumo_bp.route('/generar-aleatorio', methods=['POST'])
def generar_consumo_aleatorio():
    """Genera datos de consumo aleatorios para todas las subestaciones (simulador automático)"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    import random
    from datetime import datetime, timedelta
    
    subestaciones = Subestacion.query.filter_by(activa=True).all()
    generados = []
    
    for sub in subestaciones:
        # Obtener último consumo de esta subestación
        ultimo = ConsumoTemporal.query.filter_by(
            subestacion_id=sub.id
        ).order_by(ConsumoTemporal.timestamp.desc()).first()
        
        if ultimo:
            # Variación realista: movimiento browniano
            variacion = random.uniform(-8, 8)
            nuevo_porcentaje = ultimo.porcentaje_uso + variacion
        else:
            # Primer consumo: base aleatoria entre 20-60%
            nuevo_porcentaje = random.uniform(20, 60)
        
        # Ocasionalmente generar pico aleatorio (5% probabilidad)
        if random.random() < 0.05:
            nuevo_porcentaje = random.uniform(85, 105)
        
        # Limitar entre 5% y 110%
        nuevo_porcentaje = max(5, min(110, nuevo_porcentaje))
        
        consumo_kw = (nuevo_porcentaje / 100) * sub.capacidad_kw
        
        if nuevo_porcentaje > 95:
            tipo_evento = 'sobrecarga'
            anomalia = True
        elif nuevo_porcentaje > 85:
            tipo_evento = 'pico'
            anomalia = False
        elif nuevo_porcentaje > 75:
            tipo_evento = 'alto'
            anomalia = False
        else:
            tipo_evento = 'normal'
            anomalia = False
        
        timestamp = datetime.utcnow() - timedelta(seconds=random.randint(0, 5))
        
        nuevo = ConsumoTemporal(
            distrito_id=sub.distrito,
            subestacion_id=sub.id,
            consumo_kw=round(consumo_kw, 2),
            capacidad_kw=sub.capacidad_kw,
            porcentaje_uso=round(nuevo_porcentaje, 2),
            tipo_evento=tipo_evento,
            anomalia=anomalia,
            notas='Simulación automática',
            timestamp=timestamp
        )
        db.session.add(nuevo)
        generados.append(nuevo.to_dict())
    
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'Consumos generados para {len(generados)} subestaciones',
        'consumos': generados
    }), 201
