"""Rutas principales de la aplicación"""
from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from app.database import db
from app.models import Usuario, Distrito, Subestacion, ConsumoTemporal

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Página principal del dashboard"""
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    user = Usuario.query.get(session['user_id'])
    if not user:
        return redirect(url_for('auth.login'))
    
    # Obtener estadísticas generales
    total_distritos = Distrito.query.count()
    total_subestaciones = Subestacion.query.count()
    total_usuarios = Usuario.query.count()
    
    # Último consumo registrado
    ultimo_consumo = ConsumoTemporal.query.order_by(ConsumoTemporal.timestamp.desc()).first()
    
    # Distritos con mayor consumo
    distritos_consumo = db.session.query(
        Distrito.nombre,
        db.func.avg(ConsumoTemporal.porcentaje_uso).label('promedio_uso')
    ).join(ConsumoTemporal).group_by(Distrito.id).order_by(
        db.func.avg(ConsumoTemporal.porcentaje_uso).desc()
    ).limit(5).all()
    
    return render_template('dashboard.html',
                         user=user,
                         total_distritos=total_distritos,
                         total_subestaciones=total_subestaciones,
                         total_usuarios=total_usuarios,
                         ultimo_consumo=ultimo_consumo,
                         distritos_consumo=distritos_consumo)

@main_bp.route('/api/dashboard-stats')
def dashboard_stats():
    """Endpoint API para estadísticas del dashboard"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    total_distritos = Distrito.query.count()
    total_subestaciones = Subestacion.query.count()
    total_usuarios = Usuario.query.count()
    
    # Consumo actual promedio
    ultimo_consumo = ConsumoTemporal.query.order_by(ConsumoTemporal.timestamp.desc()).first()
    consumo_promedio = db.session.query(
        db.func.avg(ConsumoTemporal.porcentaje_uso)
    ).scalar() or 0
    
    # Sobrecarga (uso > 85%)
    sobrecarga = ConsumoTemporal.query.filter(
        ConsumoTemporal.porcentaje_uso > 85
    ).count()
    
    return jsonify({
        'total_distritos': total_distritos,
        'total_subestaciones': total_subestaciones,
        'total_usuarios': total_usuarios,
        'consumo_promedio': round(float(consumo_promedio), 2),
        'sobrecarga_actual': sobrecarga,
        'ultimo_consumo': ultimo_consumo.to_dict() if ultimo_consumo else None
    })

@main_bp.route('/api/consumo-timeline')
@main_bp.route('/api/consumo-timeline/<distrito_id>')
def consumo_timeline(distrito_id=None):
    """Endpoint API para datos de consumo en tiempo real (últimos 2 minutos, sin agrupar)"""
    if 'user_id' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    from datetime import datetime, timedelta
    desde = datetime.utcnow() - timedelta(minutes=2)
    
    query = ConsumoTemporal.query.filter(
        ConsumoTemporal.timestamp >= desde
    )
    
    if distrito_id:
        query = query.filter_by(distrito_id=distrito_id)
    
    consumos = query.order_by(ConsumoTemporal.timestamp.asc()).all()
    
    timeline = [
        {
            'timestamp': c.timestamp.strftime('%H:%M:%S'),
            'promedio_uso': round(c.porcentaje_uso, 2),
            'subestacion_id': c.subestacion_id
        }
        for c in consumos
    ]
    
    return jsonify(timeline)
