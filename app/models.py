"""
Database models for EnergyGrid application
Incluye: Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog
"""
from datetime import datetime
from app.database import db

class Usuario(db.Model):
    """Tabla de Usuarios - Gestión de usuarios del sistema"""
    __tablename__ = 'usuarios'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    email = db.Column(db.String(100), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    nombre_completo = db.Column(db.String(100), nullable=False)
    rol = db.Column(db.String(20), default='usuario', nullable=False)  # 'admin', 'operador', 'usuario'
    activo = db.Column(db.Boolean, default=True)
    telefono = db.Column(db.String(20))
    departamento = db.Column(db.String(100))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    logs = db.relationship('AuditoriaLog', backref='usuario', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'nombre_completo': self.nombre_completo,
            'rol': self.rol,
            'activo': self.activo,
            'telefono': self.telefono,
            'departamento': self.departamento,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Distrito(db.Model):
    """Tabla de Distritos - Zonas geográficas"""
    __tablename__ = 'distritos'
    
    id = db.Column(db.String(50), primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, unique=True, index=True)
    latitud = db.Column(db.Float, nullable=False)
    longitud = db.Column(db.Float, nullable=False)
    descripcion = db.Column(db.Text)
    poblacion_estimada = db.Column(db.Integer, default=0)
    demanda_pico_kw = db.Column(db.Float, default=0)
    activo = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    subestaciones = db.relationship('Subestacion', backref='distrito_ref', lazy=True, cascade='all, delete-orphan')
    consumos = db.relationship('ConsumoTemporal', backref='distrito_ref', lazy=True)
    redistribuciones_origen = db.relationship('Redistribucion', foreign_keys='Redistribucion.distrito_origen_id', backref='distrito_origen', lazy=True)
    redistribuciones_destino = db.relationship('Redistribucion', foreign_keys='Redistribucion.distrito_destino_id', backref='distrito_destino', lazy=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'latitud': self.latitud,
            'longitud': self.longitud,
            'descripcion': self.descripcion,
            'poblacion_estimada': self.poblacion_estimada,
            'demanda_pico_kw': self.demanda_pico_kw,
            'activo': self.activo,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class Subestacion(db.Model):
    """Tabla de Subestaciones - Puntos de distribución eléctrica"""
    __tablename__ = 'subestaciones'
    
    id = db.Column(db.String(50), primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, index=True)
    distrito = db.Column(db.String(50), db.ForeignKey('distritos.id'), nullable=False, index=True)
    capacidad_kw = db.Column(db.Float, nullable=False)
    latitud = db.Column(db.Float, nullable=False)
    longitud = db.Column(db.Float, nullable=False)
    voltaje = db.Column(db.String(50), default='13.8 kV')  # Voltaje nominal
    frecuencia = db.Column(db.String(10), default='60 Hz')
    ano_instalacion = db.Column(db.Integer)
    estado_operativo = db.Column(db.String(50), default='activa')  # 'activa', 'inactiva', 'mantenimiento'
    activa = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    consumos = db.relationship('ConsumoTemporal', backref='subestacion_ref', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'nombre': self.nombre,
            'distrito': self.distrito,
            'capacidad_kw': self.capacidad_kw,
            'latitud': self.latitud,
            'longitud': self.longitud,
            'voltaje': self.voltaje,
            'frecuencia': self.frecuencia,
            'ano_instalacion': self.ano_instalacion,
            'estado_operativo': self.estado_operativo,
            'activa': self.activa,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
        }


class ConsumoTemporal(db.Model):
    """Tabla de Consumo Temporal - Registros de consumo de energía"""
    __tablename__ = 'consumo_temporal'
    
    id = db.Column(db.Integer, primary_key=True)
    distrito_id = db.Column(db.String(50), db.ForeignKey('distritos.id'), nullable=False, index=True)
    subestacion_id = db.Column(db.String(50), db.ForeignKey('subestaciones.id'), nullable=False, index=True)
    consumo_kw = db.Column(db.Float, nullable=False)
    capacidad_kw = db.Column(db.Float, nullable=False)
    porcentaje_uso = db.Column(db.Float, default=0)
    temperatura = db.Column(db.Float)  # Temperatura operativa
    tipo_evento = db.Column(db.String(50), default='normal')  # 'normal', 'pico', 'sobrecarga'
    anomalia = db.Column(db.Boolean, default=False)
    notas = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        return {
            'id': self.id,
            'distrito_id': self.distrito_id,
            'subestacion_id': self.subestacion_id,
            'consumo_kw': self.consumo_kw,
            'capacidad_kw': self.capacidad_kw,
            'porcentaje_uso': round(self.porcentaje_uso, 2) if self.porcentaje_uso else 0,
            'temperatura': self.temperatura,
            'tipo_evento': self.tipo_evento,
            'anomalia': self.anomalia,
            'notas': self.notas,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class Redistribucion(db.Model):
    """Tabla de Redistribuciones - Registro de redistribuciones de energía"""
    __tablename__ = 'redistribuciones'
    
    id = db.Column(db.Integer, primary_key=True)
    distrito_origen_id = db.Column(db.String(50), db.ForeignKey('distritos.id'), nullable=False, index=True)
    distrito_destino_id = db.Column(db.String(50), db.ForeignKey('distritos.id'), nullable=False, index=True)
    subestacion_origen_id = db.Column(db.String(50), db.ForeignKey('subestaciones.id'), nullable=False)
    subestacion_destino_id = db.Column(db.String(50), db.ForeignKey('subestaciones.id'), nullable=False)
    energia_redistribuida_kw = db.Column(db.Float, nullable=False)
    porcentaje_redistribuido = db.Column(db.Float, default=0)
    tipo_redistribucion = db.Column(db.String(50), default='manual')  # 'manual', 'automatica'
    razon = db.Column(db.Text, nullable=False)  # Motivo de la redistribución
    estado = db.Column(db.String(50), default='activa')  # 'activa', 'pausada', 'completada'
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    consumo_origen_antes = db.Column(db.Float)
    consumo_destino_antes = db.Column(db.Float)
    consumo_origen_despues = db.Column(db.Float)
    consumo_destino_despues = db.Column(db.Float)
    timestamp_inicio = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    timestamp_fin = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    usuario = db.relationship('Usuario', foreign_keys=[usuario_id])
    subestacion_origen = db.relationship('Subestacion', foreign_keys=[subestacion_origen_id])
    subestacion_destino = db.relationship('Subestacion', foreign_keys=[subestacion_destino_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'distrito_origen_id': self.distrito_origen_id,
            'distrito_destino_id': self.distrito_destino_id,
            'subestacion_origen_id': self.subestacion_origen_id,
            'subestacion_destino_id': self.subestacion_destino_id,
            'energia_redistribuida_kw': self.energia_redistribuida_kw,
            'porcentaje_redistribuido': round(self.porcentaje_redistribuido, 2) if self.porcentaje_redistribuido else 0,
            'tipo_redistribucion': self.tipo_redistribucion,
            'razon': self.razon,
            'estado': self.estado,
            'usuario_id': self.usuario_id,
            'consumo_origen_antes': self.consumo_origen_antes,
            'consumo_destino_antes': self.consumo_destino_antes,
            'consumo_origen_despues': self.consumo_origen_despues,
            'consumo_destino_despues': self.consumo_destino_despues,
            'timestamp_inicio': self.timestamp_inicio.isoformat() if self.timestamp_inicio else None,
            'timestamp_fin': self.timestamp_fin.isoformat() if self.timestamp_fin else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }


class AuditoriaLog(db.Model):
    """Tabla de Auditoría - Registro de todas las acciones en el sistema"""
    __tablename__ = 'auditoria_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'))
    accion = db.Column(db.String(100), nullable=False, index=True)  # 'crear', 'actualizar', 'eliminar', 'ver'
    tabla_afectada = db.Column(db.String(50), nullable=False, index=True)  # Nombre de la tabla
    registro_id = db.Column(db.String(255))  # ID del registro modificado
    descripcion = db.Column(db.Text)
    valores_anteriores = db.Column(db.JSON)  # JSON con valores anteriores
    valores_nuevos = db.Column(db.JSON)  # JSON con valores nuevos
    direccion_ip = db.Column(db.String(50))
    user_agent = db.Column(db.Text)
    resultado = db.Column(db.String(20), default='exitoso')  # 'exitoso', 'error'
    mensaje_error = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def to_dict(self):
        return {
            'id': self.id,
            'usuario_id': self.usuario_id,
            'usuario': self.usuario.username if self.usuario else 'Sistema',
            'accion': self.accion,
            'tabla_afectada': self.tabla_afectada,
            'registro_id': self.registro_id,
            'descripcion': self.descripcion,
            'valores_anteriores': self.valores_anteriores,
            'valores_nuevos': self.valores_nuevos,
            'direccion_ip': self.direccion_ip,
            'resultado': self.resultado,
            'mensaje_error': self.mensaje_error,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
        }
