#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de inicialización para EnergyGrid con soporte MySQL/XAMPP
Verifica/crea la base de datos, tablas, usuario admin y datos de ejemplo
"""
import os
import sys
from pathlib import Path

def check_mysql_connection(host, user, password, port=3306):
    """Verifica la conexión a MySQL"""
    try:
        import pymysql
        conexion = pymysql.connect(
            host=host,
            user=user,
            password=password or '',
            port=port
        )
        conexion.close()
        return True, "Conexión exitosa a MySQL"
    except Exception as e:
        return False, f"Error de conexión: {str(e)}"

def create_database_mysql(host, user, password, db_name, port=3306):
    """Crea la base de datos MySQL si no existe"""
    try:
        import pymysql
        conexion = pymysql.connect(
            host=host,
            user=user,
            password=password or '',
            port=port
        )
        cursor = conexion.cursor()
        
        # Verificar si la base de datos ya existe
        cursor.execute(f"SHOW DATABASES LIKE '{db_name}'")
        resultado = cursor.fetchone()
        
        if resultado:
            print(f"[OK] Base de datos '{db_name}' ya existe")
            cursor.close()
            conexion.close()
            return True, "Base de datos ya existe"
        else:
            # Crear la base de datos
            cursor.execute(f"CREATE DATABASE {db_name} CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
            conexion.commit()
            print(f"[OK] Base de datos '{db_name}' creada exitosamente")
            cursor.close()
            conexion.close()
            return True, "Base de datos creada"
    except Exception as e:
        return False, f"Error al crear base de datos: {str(e)}"

def check_and_create_tables(app, db):
    """Verifica si las tablas existen, sino las crea"""
    from app.models import Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog
    
    print("\n[INFO] Verificando tablas de la base de datos...")
    
    try:
        # Obtener todas las tablas de las que necesitamos verificar
        inspector = db.inspect(db.engine)
        tablas_existentes = inspector.get_table_names()
        
        tablas_requeridas = ['usuarios', 'distritos', 'subestaciones', 'consumo_temporal', 'redistribuciones', 'auditoria_logs']
        
        tablas_faltantes = [t for t in tablas_requeridas if t not in tablas_existentes]
        
        if tablas_faltantes:
            print(f"[INFO] Tablas faltantes: {', '.join(tablas_faltantes)}")
            print("[INFO] Creando todas las tablas...")
            db.create_all()
            print("[OK] Todas las tablas han sido creadas")
        else:
            print("[OK] Todas las tablas ya existen")
        
        return True
    except Exception as e:
        print(f"[INFO] Error al verificar tablas: {e}")
        print("[INFO] Creando todas las tablas...")
        db.create_all()
        return True

def init_database():
    """Inicializa la base de datos y crea las tablas"""
    print("\n" + "=" * 70)
    print("INICIALIZADOR DE BASE DE DATOS - ENERGY GRID")
    print("=" * 70)
    
    # Agregar el directorio al path
    sys.path.insert(0, str(Path(__file__).parent))
    
    # Cargar variables de entorno
    from dotenv import load_dotenv
    load_dotenv()
    
    # Obtener credenciales MySQL del .env
    DB_HOST = os.getenv('DB_HOST', 'localhost')
    DB_USER = os.getenv('DB_USER', 'root')
    DB_PASSWORD = os.getenv('DB_PASSWORD', '')
    DB_NAME = os.getenv('DB_NAME', 'energy_grid')
    DB_PORT = int(os.getenv('DB_PORT', '3306'))
    
    print(f"\n[CONFIG] Configuración de Base de Datos:")
    print(f"   Host: {DB_HOST}")
    print(f"   Usuario: {DB_USER}")
    print(f"   Puerto: {DB_PORT}")
    print(f"   Base de datos: {DB_NAME}")
    
    # Paso 1: Verificar conexión MySQL
    print(f"\n[PASO 1] Verificando conexión a MySQL...")
    conexion_ok, msg_conexion = check_mysql_connection(DB_HOST, DB_USER, DB_PASSWORD, DB_PORT)
    
    if not conexion_ok:
        print(f"[ERROR] {msg_conexion}")
        print("\n[AYUDA] Asegúrate de que:")
        print("   - XAMPP está ejecutándose")
        print("   - El servicio MySQL está iniciado")
        print("   - Las credenciales en .env son correctas")
        sys.exit(1)
    else:
        print(f"[OK] {msg_conexion}")
    
    # Paso 2: Crear/Verificar base de datos
    print(f"\n[PASO 2] Verificando base de datos '{DB_NAME}'...")
    db_ok, msg_db = create_database_mysql(DB_HOST, DB_USER, DB_PASSWORD, DB_NAME, DB_PORT)
    
    if not db_ok:
        print(f"[ERROR] {msg_db}")
        sys.exit(1)
    else:
        print(f"[OK] {msg_db}")
    
    # Paso 3: Inicializar aplicación Flask
    print(f"\n[PASO 3] Inicializando aplicación Flask...")
    from run import create_app
    from app.models import Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog
    from app.database import db
    from werkzeug.security import generate_password_hash
    
    try:
        app = create_app()
        print("[OK] Aplicación Flask inicializada")
    except Exception as e:
        print(f"[ERROR] Error al inicializar Flask: {e}")
        sys.exit(1)
    
    with app.app_context():
        try:
            # Paso 4: Verificar/Crear tablas
            print(f"\n[PASO 4] Verificando tablas...")
            check_and_create_tables(app, db)
            
            # Paso 5: Crear usuarios
            print(f"\n[PASO 5] Configurando usuarios del sistema...")
            
            admin_existente = Usuario.query.filter_by(username='admin').first()
            if not admin_existente:
                print("   [INFO] Creando usuario administrador...")
                admin = Usuario(
                    username='admin',
                    email='admin@example.com',
                    password_hash=generate_password_hash('Admin123'),
                    nombre_completo='Administrador del Sistema',
                    rol='admin',
                    departamento='Administración'
                )
                db.session.add(admin)
                db.session.commit()
                print("   [OK] Usuario admin creado: admin / Admin123")
            else:
                print("   [OK] Usuario admin ya existe")
            
            operador_existente = Usuario.query.filter_by(username='operador').first()
            if not operador_existente:
                print("   [INFO] Creando usuario operador...")
                operador = Usuario(
                    username='operador',
                    email='operador@example.com',
                    password_hash=generate_password_hash('Operador123'),
                    nombre_completo='Operador de Sistema',
                    rol='operador',
                    departamento='Operaciones'
                )
                db.session.add(operador)
                db.session.commit()
                print("   [OK] Usuario operador creado: operador / Operador123")
            else:
                print("   [OK] Usuario operador ya existe")
            
            # Paso 6: Crear distritos
            print(f"\n[PASO 6] Configurando distritos...")
            
            distritos_ejemplo = [
                {
                    'id': 'SSS001',
                    'nombre': 'San Salvador',
                    'latitud': 13.6929,
                    'longitud': -89.2182,
                    'descripcion': 'Capital del país',
                    'poblacion_estimada': 1000000,
                    'demanda_pico_kw': 5000
                },
                {
                    'id': 'STC001',
                    'nombre': 'Santa Tecla',
                    'latitud': 13.6875,
                    'longitud': -89.2748,
                    'descripcion': 'Zona occidental',
                    'poblacion_estimada': 150000,
                    'demanda_pico_kw': 3500
                },
                {
                    'id': 'SAN001',
                    'nombre': 'Antiguo Cuscatlán',
                    'latitud': 13.7133,
                    'longitud': -89.2333,
                    'descripcion': 'Zona oriental',
                    'poblacion_estimada': 80000,
                    'demanda_pico_kw': 3000
                },
                {
                    'id': 'SAL001',
                    'nombre': 'Soyapango',
                    'latitud': 13.6500,
                    'longitud': -89.1833,
                    'descripcion': 'Zona sur',
                    'poblacion_estimada': 350000,
                    'demanda_pico_kw': 4000
                }
            ]
            
            distritos_agregados = 0
            for dist_data in distritos_ejemplo:
                if not Distrito.query.filter_by(id=dist_data['id']).first():
                    distrito = Distrito(**dist_data)
                    db.session.add(distrito)
                    distritos_agregados += 1
            
            if distritos_agregados > 0:
                db.session.commit()
                print(f"   [OK] {distritos_agregados} distritos nuevos creados")
            else:
                print(f"   [OK] Todos los distritos ya existen")
            
            # Paso 7: Crear subestaciones
            print(f"\n[PASO 7] Configurando subestaciones...")
            
            subestaciones_ejemplo = [
                {
                    'id': 'SSS001',
                    'nombre': 'Subestación San Salvador Central',
                    'distrito': 'SSS001',
                    'capacidad_kw': 5000,
                    'latitud': 13.6929,
                    'longitud': -89.2182,
                    'voltaje': '13.8 kV',
                    'frecuencia': '60 Hz',
                    'ano_instalacion': 2015,
                    'estado_operativo': 'activa'
                },
                {
                    'id': 'SSS002',
                    'nombre': 'Subestación San Salvador Sur',
                    'distrito': 'SSS001',
                    'capacidad_kw': 4500,
                    'latitud': 13.6700,
                    'longitud': -89.2182,
                    'voltaje': '13.8 kV',
                    'frecuencia': '60 Hz',
                    'ano_instalacion': 2018,
                    'estado_operativo': 'activa'
                },
                {
                    'id': 'STC001',
                    'nombre': 'Subestación Santa Tecla',
                    'distrito': 'STC001',
                    'capacidad_kw': 3500,
                    'latitud': 13.6875,
                    'longitud': -89.2748,
                    'voltaje': '13.8 kV',
                    'frecuencia': '60 Hz',
                    'ano_instalacion': 2016,
                    'estado_operativo': 'activa'
                },
                {
                    'id': 'SAN001',
                    'nombre': 'Subestación Antiguo Cuscatlán',
                    'distrito': 'SAN001',
                    'capacidad_kw': 3000,
                    'latitud': 13.7133,
                    'longitud': -89.2333,
                    'voltaje': '13.8 kV',
                    'frecuencia': '60 Hz',
                    'ano_instalacion': 2017,
                    'estado_operativo': 'activa'
                },
                {
                    'id': 'SAL001',
                    'nombre': 'Subestación Soyapango',
                    'distrito': 'SAL001',
                    'capacidad_kw': 4000,
                    'latitud': 13.6500,
                    'longitud': -89.1833,
                    'voltaje': '13.8 kV',
                    'frecuencia': '60 Hz',
                    'ano_instalacion': 2014,
                    'estado_operativo': 'activa'
                }
            ]
            
            subestaciones_agregadas = 0
            for sub_data in subestaciones_ejemplo:
                if not Subestacion.query.filter_by(id=sub_data['id']).first():
                    subestacion = Subestacion(**sub_data)
                    db.session.add(subestacion)
                    subestaciones_agregadas += 1
            
            if subestaciones_agregadas > 0:
                db.session.commit()
                print(f"   [OK] {subestaciones_agregadas} subestaciones nuevas creadas")
            else:
                print(f"   [OK] Todas las subestaciones ya existen")
            
            # Mostrar resumen final
            print("\n" + "=" * 70)
            print("EXITO: BASE DE DATOS INICIALIZADA CORRECTAMENTE")
            print("=" * 70)
            print("\nDATA DEL SISTEMA:")
            print("\nUsuarios disponibles:")
            print("   Admin:")
            print("      Usuario: admin")
            print("      Contraseña: Admin123")
            print("      Rol: Administrador")
            print("\n   Operador:")
            print("      Usuario: operador")
            print("      Contraseña: Operador123")
            print("      Rol: Operador")
            print("\nDistritos cargados:")
            distritos_count = Distrito.query.count()
            for distrito in Distrito.query.all():
                print(f"   - {distrito.nombre} (ID: {distrito.id}, Pop: {distrito.poblacion_estimada:,})")
            
            print("\nSubestaciones cargadas:")
            subestaciones_count = Subestacion.query.count()
            for sub in Subestacion.query.all():
                print(f"   - {sub.nombre} (Capacidad: {sub.capacidad_kw} kW)")
            
            print("\nAcceso a la aplicación:")
            print("   URL: http://localhost:5000")
            print("\nBase de datos MySQL:")
            print(f"   Servidor: {DB_HOST}:{DB_PORT}")
            print(f"   Base de datos: {DB_NAME}")
            print("\n" + "=" * 70)
            print("\nAhora ejecuta: python run.py")
            print("=" * 70 + "\n")
            
        except Exception as e:
            print(f"\n[ERROR] Error durante la inicialización:")
            print(f"   {str(e)}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

if __name__ == '__main__':
    # Verificar que estamos en el directorio correcto
    if not os.path.exists('run.py'):
        print("[ERROR] Este script debe ejecutarse desde el directorio raiz del proyecto")
        sys.exit(1)
    
    try:
        init_database()
    except Exception as e:
        print(f"\n[ERROR FATAL] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
