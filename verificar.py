#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Script de verificación rápida para EnergyGrid
Comprueba que todo está configurado correctamente
"""
import os
import sys
from pathlib import Path

# Configurar encoding UTF-8
os.environ['PYTHONIOENCODING'] = 'utf-8'
if sys.stdout.encoding != 'utf-8':
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def verificar_entorno():
    """Verifica el entorno de desarrollo"""
    print("\n" + "=" * 70)
    print("VERIFICACIÓN DE ENTORNO - ENERGY GRID")
    print("=" * 70)
    
    # Agregar el directorio al path
    sys.path.insert(0, str(Path(__file__).parent))
    
    # Verificar Python
    print(f"\n✓ Versión de Python: {sys.version.split()[0]}")
    
    # Verificar archivos necesarios
    print("\n1️⃣  Verificando archivos necesarios...")
    archivos_necesarios = [
        'run.py',
        'config.py',
        'init_db.py',
        'requirements.txt',
        '.env',
        'app/models.py',
        'app/database.py'
    ]
    
    for archivo in archivos_necesarios:
        if os.path.exists(archivo):
            print(f"   ✓ {archivo}")
        else:
            print(f"   ❌ {archivo} - FALTA")
            return False
    
    # Verificar dependencias
    print("\n2️⃣  Verificando dependencias Python...")
    try:
        import flask
        print(f"   ✓ Flask {flask.__version__}")
    except ImportError:
        print("   ❌ Flask no instalado")
        return False
    
    try:
        import flask_sqlalchemy
        print(f"   ✓ Flask-SQLAlchemy")
    except ImportError:
        print("   ❌ Flask-SQLAlchemy no instalado")
        return False
    
    try:
        import pymysql
        print(f"   ✓ PyMySQL")
    except ImportError:
        print("   ❌ PyMySQL no instalado")
        return False
    
    try:
        import sqlalchemy
        print(f"   ✓ SQLAlchemy {sqlalchemy.__version__}")
    except ImportError:
        print("   ❌ SQLAlchemy no instalado")
        return False
    
    # Verificar configuración .env
    print("\n3️⃣  Verificando configuración .env...")
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        db_host = os.getenv('DB_HOST', 'localhost')
        db_user = os.getenv('DB_USER', 'root')
        db_port = os.getenv('DB_PORT', '3306')
        db_name = os.getenv('DB_NAME', 'energy_grid')
        
        print(f"   ✓ Host: {db_host}")
        print(f"   ✓ Usuario: {db_user}")
        print(f"   ✓ Puerto: {db_port}")
        print(f"   ✓ Base de datos: {db_name}")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # Verificar conexión MySQL
    print("\n4️⃣  Verificando conexión a MySQL...")
    try:
        import pymysql
        conexion = pymysql.connect(
            host=db_host,
            user=db_user,
            password=os.getenv('DB_PASSWORD', ''),
            port=int(db_port)
        )
        conexion.close()
        print(f"   ✓ Conexión exitosa a MySQL")
    except pymysql.Error as e:
        print(f"   ❌ Error de conexión: {e}")
        print("\n   💡 Soluciones:")
        print("      - Verifica que XAMPP MySQL está iniciado")
        print("      - Verifica el puerto MySQL (por defecto 3306)")
        print("      - Si tienes contraseña, actualiza .env")
        return False
    
    # Verificar modelos
    print("\n5️⃣  Verificando modelos...")
    try:
        from app.database import db
        from app.models import Usuario, Distrito, Subestacion, ConsumoTemporal, Redistribucion, AuditoriaLog
        print(f"   ✓ Usuario")
        print(f"   ✓ Distrito")
        print(f"   ✓ Subestacion")
        print(f"   ✓ ConsumoTemporal")
        print(f"   ✓ Redistribucion")
        print(f"   ✓ AuditoriaLog")
    except Exception as e:
        print(f"   ❌ Error al importar modelos: {e}")
        return False
    
    # Verificar base de datos
    print("\n6️⃣  Verificando base de datos...")
    try:
        import pymysql
        conexion = pymysql.connect(
            host=db_host,
            user=db_user,
            password=os.getenv('DB_PASSWORD', ''),
            port=int(db_port)
        )
        cursor = conexion.cursor()
        cursor.execute(f"SHOW DATABASES LIKE '{db_name}'")
        resultado = cursor.fetchone()
        
        if resultado:
            print(f"   ✓ Base de datos '{db_name}' existe")
            
            # Verificar tablas
            cursor.execute(f"USE {db_name}")
            cursor.execute("SHOW TABLES")
            tablas = [t[0] for t in cursor.fetchall()]
            
            print(f"   ✓ Tablas encontradas: {len(tablas)}")
            for tabla in tablas:
                print(f"      - {tabla}")
        else:
            print(f"   ⚠ Base de datos '{db_name}' NO existe")
            print(f"   💡 Ejecuta: python init_db.py")
        
        cursor.close()
        conexion.close()
    except Exception as e:
        print(f"   ⚠ No se pudo verificar la base de datos: {e}")
    
    return True

if __name__ == '__main__':
    print("\n" + "🔍 Iniciando verificación de entorno...")
    
    if verificar_entorno():
        print("\n" + "=" * 70)
        print("✅ TODO ESTÁ CONFIGURADO CORRECTAMENTE")
        print("=" * 70)
        print("\n🚀 Para iniciar el proyecto:")
        print("   1. Asegúrate que XAMPP MySQL esté ejecutándose")
        print("   2. Ejecuta: python init_db.py (si no has inicializado la BD)")
        print("   3. Ejecuta: python run.py")
        print("   4. Abre http://localhost:5000 en tu navegador")
        print("\n")
    else:
        print("\n" + "=" * 70)
        print("❌ ERRORES ENCONTRADOS")
        print("=" * 70)
        print("\nPor favor, revisa los errores arriba y solucionálos")
        sys.exit(1)
