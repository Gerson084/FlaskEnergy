# EnergyGrid - Sistema de Simulación de Consumo de Energía con Flask

## Descripción del Proyecto

EnergyGrid es una aplicación web construida con **Flask** que simula y gestiona el consumo de energía en diferentes distritos y subestaciones eléctricas. El sistema permite:

- **Monitoreo de consumo** en tiempo real
- **Redistribución automática y manual** de energía entre distritos
- **Gestión de usuarios** con roles de admin, operador y usuario
- **Panel de administración** completo
- **Auditoría y logs** de todas las acciones
- **Filtros y búsqueda** avanzada en todas las secciones

## Requisitos Cumplidos

✅ **Framework**: Flask  
✅ **Tablas**: 6 tablas (Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog)  
✅ **Campos**: +40 campos distribuidos en las tablas  
✅ **CRUD Completo**: Crear, Leer, Actualizar, Eliminar para cada tabla  
✅ **Filtros de búsqueda**: En todas las vistas principales  
✅ **Validaciones**: Tanto frontend como backend  
✅ **Auditoría**: Registro completo de todas las acciones en `auditoria_logs`  

## Estructura del Proyecto

```
Energy-Grid FLask/
├── run.py                      # Punto de entrada
├── requirements.txt            # Dependencias
├── .env.example               # Variables de entorno
├── app/
│   ├── __init__.py
│   ├── database.py            # Configuración de BD
│   ├── models.py              # Modelos SQLAlchemy
│   ├── validators.py          # Validaciones
│   ├── routes/                # Blueprints
│   │   ├── __init__.py
│   │   ├── main.py           # Dashboard principal
│   │   ├── auth.py           # Autenticación
│   │   ├── admin.py          # Panel admin
│   │   ├── usuarios.py       # CRUD Usuarios
│   │   ├── distritos.py      # CRUD Distritos
│   │   ├── subestaciones.py  # CRUD Subestaciones
│   │   ├── consumo.py        # Consumo temporal
│   │   ├── redistribuciones.py # Redistribuciones
│   │   └── logs.py           # Auditoría
│   ├── static/               # Archivos estáticos (CSS, JS, imágenes)
│   └── templates/            # Plantillas HTML
└── energy_grid.db            # Base de datos (se crea automáticamente)
```

## Instalación

### 1. Clonar o descargar el proyecto

```bash
cd "Energy-Grid FLask"
```

### 2. Crear entorno virtual

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 4. Configurar variables de entorno

```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env con tu configuración
```

### 5. Inicializar base de datos

```bash
python
>>> from run import create_app, db
>>> app = create_app()
>>> with app.app_context():
>>>     db.create_all()
>>> exit()
```

O simplemente ejecutar la aplicación y se crearán las tablas automáticamente:

```bash
python run.py
```

## Ejecución de la Aplicación

### Modo desarrollo

```bash
python run.py
```

La aplicación estará disponible en: **http://localhost:5000**

### Modo producción

Para producción, usar un servidor WSGI como Gunicorn:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 "run:create_app()"
```

## Uso de la Aplicación

### 1. Crear usuario administrador (primera vez)

```bash
python
>>> from run import create_app, db
>>> from app.models import Usuario
>>> from werkzeug.security import generate_password_hash
>>> 
>>> app = create_app()
>>> with app.app_context():
>>>     admin = Usuario(
>>>         username='admin',
>>>         email='admin@example.com',
>>>         password_hash=generate_password_hash('Admin123'),
>>>         nombre_completo='Administrador',
>>>         rol='admin'
>>>     )
>>>     db.session.add(admin)
>>>     db.session.commit()
>>> exit()
```

### 2. Acceder a la aplicación

1. Ir a http://localhost:5000
2. Login con usuario creado
3. Acceder al dashboard principal

## Características Principales

### Autenticación
- Registro de nuevos usuarios
- Login con validación de credenciales
- Roles: admin, operador, usuario
- Cambio de contraseña

### Dashboard
- Estadísticas generales
- Gráficas de consumo
- Últimas acciones

### Gestión de Usuarios
- Crear, editar, eliminar usuarios
- Asignar roles
- Activar/desactivar usuarios
- Buscar y filtrar

### Gestión de Distritos
- CRUD completo de distritos
- Datos geográficos (latitud, longitud)
- Información de población y demanda

### Gestión de Subestaciones
- CRUD completo de subestaciones
- Asignación a distritos
- Datos técnicos (voltaje, frecuencia, capacidad)
- Filtrado por estado operativo

### Monitoreo de Consumo
- Registro automático de consumo desde simulador
- Historial de consumo temporal
- Cálculo automático de porcentaje de uso
- Detección de anomalías y sobrecarga

### Redistribución de Energía
- Crear redistribuciones manuales
- Pausar/reanudar/completar redistribuciones
- Registro de consumos antes/después
- Historial completo

### Panel de Administración
- Estadísticas generales
- Usuarios activos
- Últimas acciones del sistema
- Gestión de usuarios desde admin

### Auditoría y Logs
- Registro de todas las acciones
- Búsqueda y filtrado de logs
- Exportación a CSV
- Estadísticas de logs

## Validaciones Implementadas

### Frontend (HTML5)
- Campos requeridos
- Validación de email
- Validación de números positivos
- Coordenadas válidas (-90 a 90 lat, -180 a 180 lon)

### Backend (Python)
- Validación de username (3-50 caracteres)
- Contraseña fuerte (8+ caracteres, mayúscula, minúscula, número)
- Email válido (usando email-validator)
- Números positivos
- Coordenadas geográficas
- Verificación de IDs únicos
- Validación de relaciones entre tablas

## API Endpoints

### Autenticación
- `POST /auth/login` - Iniciar sesión
- `POST /auth/registro` - Registrarse
- `GET /auth/logout` - Cerrar sesión
- `GET /auth/perfil` - Ver perfil
- `POST /auth/cambiar-password` - Cambiar contraseña

### Dashboard
- `GET /` - Dashboard principal
- `GET /api/dashboard-stats` - Estadísticas del dashboard
- `GET /api/consumo-timeline` - Timeline de consumo

### Usuarios
- `GET /usuarios/` - Listar usuarios
- `POST /usuarios/crear` - Crear usuario
- `POST /usuarios/<id>/editar` - Editar usuario
- `POST /usuarios/<id>/eliminar` - Eliminar usuario
- `GET /usuarios/<id>` - Obtener detalles

### Distritos
- `GET /distritos/` - Listar distritos
- `POST /distritos/crear` - Crear distrito
- `POST /distritos/<id>/editar` - Editar distrito
- `POST /distritos/<id>/eliminar` - Eliminar distrito
- `GET /distritos/<id>` - Obtener detalles

### Subestaciones
- `GET /subestaciones/` - Listar subestaciones
- `POST /subestaciones/crear` - Crear subestación
- `POST /subestaciones/<id>/editar` - Editar subestación
- `POST /subestaciones/<id>/eliminar` - Eliminar subestación
- `GET /subestaciones/<id>` - Obtener detalles

### Consumo
- `GET /consumo/` - Listar consumos
- `POST /consumo/registrar` - Registrar consumo
- `GET /consumo/estadisticas` - Estadísticas de consumo
- `GET /consumo/timeline` - Timeline de consumo
- `GET /consumo/por-distrito/<id>` - Consumo por distrito
- `POST /consumo/limpiar-antiguos` - Limpiar registros antiguos

### Redistribuciones
- `GET /redistribuciones/` - Listar redistribuciones
- `POST /redistribuciones/crear` - Crear redistribución
- `POST /redistribuciones/<id>/completar` - Completar redistribución
- `POST /redistribuciones/<id>/pausar` - Pausar redistribución
- `POST /redistribuciones/<id>/reanudar` - Reanudar redistribución
- `GET /redistribuciones/<id>` - Obtener detalles

### Admin
- `GET /admin/` - Dashboard admin
- `GET /admin/estadisticas` - Estadísticas admin

### Logs
- `GET /logs/` - Listar logs
- `GET /logs/<id>` - Obtener detalles del log
- `GET /logs/por-usuario/<id>` - Logs de usuario
- `GET /logs/exportar` - Exportar logs a CSV
- `GET /logs/estadisticas` - Estadísticas de logs

## Integración con Simulador

El simulador puede registrar consumo enviando POST a:

```
POST /consumo/registrar
Content-Type: application/json

{
  "district_id": "SSS001",
  "substation_id": "SSS001",
  "consumo_kw": 4500,
  "capacidad_kw": 5000,
  "timestamp": "2024-01-20T10:30:00Z"
}
```

## Solución de Problemas

### "ModuleNotFoundError: No module named 'flask'"
Ejecutar: `pip install -r requirements.txt`

### "sqlite3.OperationalError: no such table"
Las tablas no existen. Ejecutar:
```python
python
>>> from run import create_app, db
>>> app = create_app()
```

### Puerto 5000 en uso
Cambiar en `.env`: `FLASK_PORT=5001`

### Base de datos corrupta
Eliminar `energy_grid.db` y reiniciar la aplicación

## Configuración para Producción

1. Cambiar `FLASK_ENV=production` en `.env`
2. Cambiar `FLASK_DEBUG=False`
3. Usar base de datos PostgreSQL en lugar de SQLite
4. Usar Gunicorn o similar
5. Configurar variables de entorno secretas

## Logs de Auditoría

Todos los cambios se registran en la tabla `auditoria_logs`:
- Quién realizó la acción
- Qué acción se realizó
- En qué tabla
- Cuándo se realizó
- Valores anteriores y nuevos
- IP del usuario
- Resultado (exitoso/error)

## Mantenimiento

### Limpiar registros de consumo antiguos

```bash
# Desde la interfaz: Admin → Logs → Limpiar antiguos
# O vía API:
POST /consumo/limpiar-antiguos
{"dias": 30}
```

### Backup de base de datos

```bash
# Linux/Mac
cp energy_grid.db energy_grid_backup_$(date +%Y%m%d_%H%M%S).db

# Windows
copy energy_grid.db energy_grid_backup_fecha.db
```

## Soporte y Contribuciones

Para reportar bugs o sugerir mejoras, contactar al equipo de desarrollo.

## Licencia

Proyecto académico - Licencia abierta.
