@echo off
REM Script de inicio para EnergyGrid en Windows con MySQL
REM Asegúrate de que XAMPP MySQL está ejecutándose antes de iniciar este script

echo.
echo ============================================
echo   EnergyGrid - Flask + MySQL Starter
echo ============================================
echo.
echo IMPORTANTE: Verifica que XAMPP MySQL esté iniciado
echo.

REM Verificar si Python está instalado
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python no está instalado o no está en el PATH
    pause
    exit /b 1
)

REM Crear entorno virtual si no existe
if not exist "venv" (
    echo Creando entorno virtual...
    python -m venv venv
)

REM Activar entorno virtual
echo Activando entorno virtual...
call venv\Scripts\activate.bat

REM Instalar dependencias
echo Instalando/Actualizando dependencias...
pip install -r requirements.txt -q

REM Inicializar base de datos
echo.
echo ============================================
echo Inicializando Base de Datos MySQL
echo ============================================
echo.
python init_db.py

if errorlevel 1 (
    echo.
    echo ERROR: No se pudo inicializar la base de datos
    echo Verifica que:
    echo - XAMPP MySQL esté ejecutándose
    echo - Las credenciales en .env sean correctas
    echo.
    pause
    exit /b 1
)

REM Iniciar aplicación
echo.
echo ============================================
echo Iniciando EnergyGrid en http://localhost:5000
echo Presiona Ctrl+C para detener
echo ============================================
echo.

python run.py

pause
