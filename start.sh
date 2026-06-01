#!/bin/bash

# Script de inicio rápido para EnergyGrid en Linux/Mac

echo ""
echo "============================================"
echo "  EnergyGrid - Flask Application Starter"
echo "============================================"
echo ""

# Verificar si Python está instalado
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 no está instalado"
    exit 1
fi

# Crear entorno virtual si no existe
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
fi

# Activar entorno virtual
echo "Activando entorno virtual..."
source venv/bin/activate

# Instalar dependencias
echo "Instalando dependencias..."
pip install -r requirements.txt -q

# Inicializar base de datos
echo "Inicializando base de datos..."
python3 init_db.py

# Iniciar aplicación
echo ""
echo "============================================"
echo "Iniciando EnergyGrid en http://localhost:5000"
echo "Presiona Ctrl+C para detener"
echo "============================================"
echo ""

python3 run.py
