"""Admin panel routes"""
from flask import Blueprint, render_template, session, redirect, url_for, jsonify, request
from app.database import db
from app.models import Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def es_admin():
    """Verifica si el usuario es admin"""
    return session.get('rol') == 'admin'

@admin_bp.route('/')
def dashboard():
    """Panel de administración principal"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    if not es_admin():
        return redirect(url_for('main.index'))
    
    # Estadísticas generales
    total_usuarios = Usuario.query.count()
    usuarios_activos = Usuario.query.filter_by(activo=True).count()
    total_distritos = Distrito.query.count()
    total_subestaciones = Subestacion.query.count()
    total_consumos = ConsumoTemporal.query.count()
    total_redistribuciones = Redistribucion.query.count()
    
    # Últimos logs
    ultimos_logs = AuditoriaLog.query.order_by(AuditoriaLog.timestamp.desc()).limit(10).all()
    
    # Usuarios recientemente creados
    usuarios_recientes = Usuario.query.order_by(Usuario.created_at.desc()).limit(5).all()
    
    # Preparar diccionario de estadísticas
    stats = {
        'usuarios_activos': usuarios_activos,
        'usuarios_totales': total_usuarios,
        'distritos_totales': total_distritos,
        'subestaciones_totales': total_subestaciones,
        'registros_consumo': total_consumos,
        'redistribuciones_totales': total_redistribuciones,
        'actividad_reciente': ultimos_logs
    }
    
    return render_template('admin/dashboard.html', stats=stats)

@admin_bp.route('/estadisticas')
def estadisticas():
    """Endpoint API para estadísticas del admin"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    if not es_admin():
        return jsonify({'error': 'No tienes permisos'}), 403
    
    from datetime import datetime, timedelta
    
    # Últimas 24 horas
    desde = datetime.utcnow() - timedelta(hours=24)
    
    usuarios_nuevos_24h = Usuario.query.filter(
        Usuario.created_at >= desde
    ).count()
    
    consumos_24h = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp >= desde
    ).count()
    
    sobrecarga_24h = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp >= desde,
        ConsumoTemporal.tipo_evento == 'sobrecarga'
    ).count()
    
    redistribuciones_24h = Redistribucion.query.filter(
        Redistribucion.timestamp_inicio >= desde
    ).count()
    
    logs_24h = AuditoriaLog.query.filter(
        AuditoriaLog.timestamp >= desde
    ).count()
    
    return jsonify({
        'usuarios_nuevos_24h': usuarios_nuevos_24h,
        'consumos_registrados_24h': consumos_24h,
        'sobrecarga_24h': sobrecarga_24h,
        'redistribuciones_24h': redistribuciones_24h,
        'logs_24h': logs_24h,
        'usuarios_totales': Usuario.query.count(),
        'distritos_totales': Distrito.query.count(),
        'subestaciones_totales': Subestacion.query.count()
    }), 200
