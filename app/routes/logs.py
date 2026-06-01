"""Routes for audit logs management"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from app.database import db
from app.models import AuditoriaLog

logs_bp = Blueprint('logs', __name__, url_prefix='/logs')

def es_admin():
    """Verifica si el usuario es admin"""
    return session.get('rol') == 'admin'

@logs_bp.route('/')
def listar():
    """Listar logs de auditoría"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    pagina = request.args.get('page', 1, type=int)
    busqueda = request.args.get('busqueda', '').strip()
    accion_filtro = request.args.get('accion', '')
    tabla_filtro = request.args.get('tabla', '')
    resultado_filtro = request.args.get('resultado', '')
    
    query = AuditoriaLog.query
    
    if busqueda:
        query = query.filter(
            db.or_(
                AuditoriaLog.descripcion.ilike(f'%{busqueda}%'),
                AuditoriaLog.usuario.has(username=busqueda) if AuditoriaLog.usuario else False,
                AuditoriaLog.registro_id.ilike(f'%{busqueda}%')
            )
        )
    
    if accion_filtro:
        query = query.filter_by(accion=accion_filtro)
    
    if tabla_filtro:
        query = query.filter_by(tabla_afectada=tabla_filtro)
    
    if resultado_filtro:
        query = query.filter_by(resultado=resultado_filtro)
    
    logs = query.order_by(AuditoriaLog.timestamp.desc()).paginate(page=pagina, per_page=20)
    
    acciones_disponibles = db.session.query(db.distinct(AuditoriaLog.accion)).all()
    tablas_disponibles = db.session.query(db.distinct(AuditoriaLog.tabla_afectada)).all()
    
    if request.is_json:
        return jsonify({
            'logs': [l.to_dict() for l in logs.items],
            'total': logs.total,
            'paginas': logs.pages,
            'pagina_actual': pagina
        }), 200
    
    return render_template('logs/listar.html', 
                         logs=logs,
                         busqueda=busqueda,
                         accion_filtro=accion_filtro,
                         tabla_filtro=tabla_filtro,
                         resultado_filtro=resultado_filtro,
                         acciones_disponibles=[a[0] for a in acciones_disponibles],
                         tablas_disponibles=[t[0] for t in tablas_disponibles])

@logs_bp.route('/<int:log_id>', methods=['GET'])
def obtener(log_id):
    """Obtener detalles de un log"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    log = AuditoriaLog.query.get_or_404(log_id)
    
    if request.is_json:
        return jsonify(log.to_dict()), 200
    
    return render_template('logs/detalle.html', log=log)

@logs_bp.route('/por-usuario/<int:usuario_id>')
def por_usuario(usuario_id):
    """Obtener logs de un usuario específico"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin() and session['user_id'] != usuario_id:
        return jsonify({'error': 'No tienes permisos'}), 403
    
    pagina = request.args.get('page', 1, type=int)
    
    logs = AuditoriaLog.query.filter_by(usuario_id=usuario_id).order_by(
        AuditoriaLog.timestamp.desc()
    ).paginate(page=pagina, per_page=20)
    
    return jsonify({
        'logs': [l.to_dict() for l in logs.items],
        'total': logs.total,
        'paginas': logs.pages,
        'pagina_actual': pagina,
        'usuario_id': usuario_id
    }), 200

@logs_bp.route('/exportar')
def exportar():
    """Exportar logs a CSV"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    from datetime import datetime, timedelta
    import csv
    from io import StringIO
    from flask import make_response
    
    dias = request.args.get('dias', 30, type=int)
    desde = datetime.utcnow() - timedelta(days=dias)
    
    logs = AuditoriaLog.query.filter(
        AuditoriaLog.timestamp >= desde
    ).order_by(AuditoriaLog.timestamp.desc()).all()
    
    # Crear CSV
    output = StringIO()
    writer = csv.writer(output)
    
    # Headers
    writer.writerow(['ID', 'Usuario', 'Acción', 'Tabla', 'Registro ID', 'Descripción', 
                    'Resultado', 'Dirección IP', 'Timestamp'])
    
    # Datos
    for log in logs:
        writer.writerow([
            log.id,
            log.usuario.username if log.usuario else 'Sistema',
            log.accion,
            log.tabla_afectada,
            log.registro_id,
            log.descripcion,
            log.resultado,
            log.direccion_ip,
            log.timestamp.isoformat() if log.timestamp else ''
        ])
    
    response = make_response(output.getvalue())
    response.headers['Content-Disposition'] = f'attachment; filename=auditoria_logs_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.csv'
    response.headers['Content-Type'] = 'text/csv'
    
    return response

@logs_bp.route('/estadisticas')
def estadisticas():
    """Obtener estadísticas de logs"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    from datetime import datetime, timedelta
    
    # Últimas 24 horas
    desde = datetime.utcnow() - timedelta(hours=24)
    
    logs_24h = AuditoriaLog.query.filter(
        AuditoriaLog.timestamp >= desde
    ).all()
    
    # Contar por acción
    acciones = {}
    for log in logs_24h:
        acciones[log.accion] = acciones.get(log.accion, 0) + 1
    
    # Contar por tabla
    tablas = {}
    for log in logs_24h:
        tablas[log.tabla_afectada] = tablas.get(log.tabla_afectada, 0) + 1
    
    # Contar por resultado
    resultados = {}
    for log in logs_24h:
        resultados[log.resultado] = resultados.get(log.resultado, 0) + 1
    
    return jsonify({
        'total_logs_24h': len(logs_24h),
        'por_accion': acciones,
        'por_tabla': tablas,
        'por_resultado': resultados,
        'errores': sum(1 for log in logs_24h if log.resultado == 'error')
    }), 200
