"""Validation utilities for form and API input validation"""
import re
from email_validator import validate_email, EmailNotValidError

def validar_email(email):
    """Valida el formato de email"""
    try:
        validate_email(email)
        return True
    except EmailNotValidError:
        return False

def validar_username(username):
    """Valida el formato de username (3-50 caracteres, alphanuméricos y guiones)"""
    if not username or len(username) < 3 or len(username) > 50:
        return False, "El usuario debe tener entre 3 y 50 caracteres"
    if not re.match(r'^[a-zA-Z0-9_-]+$', username):
        return False, "El usuario solo puede contener letras, números, guiones y guiones bajos"
    return True, ""

def validar_password(password):
    """Valida contraseña: mín 8 caracteres, letra mayúscula, minúscula y número"""
    if len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    if not re.search(r'[A-Z]', password):
        return False, "La contraseña debe contener al menos una letra mayúscula"
    if not re.search(r'[a-z]', password):
        return False, "La contraseña debe contener al menos una letra minúscula"
    if not re.search(r'[0-9]', password):
        return False, "La contraseña debe contener al menos un número"
    return True, ""

def validar_numero_positivo(value, campo_nombre="valor"):
    """Valida que el valor sea un número positivo"""
    try:
        num = float(value)
        if num <= 0:
            return False, f"{campo_nombre} debe ser mayor a 0"
        return True, ""
    except (ValueError, TypeError):
        return False, f"{campo_nombre} debe ser un número válido"

def validar_coordenadas(lat, lon):
    """Valida coordenadas geográficas"""
    try:
        lat = float(lat)
        lon = float(lon)
        if not (-90 <= lat <= 90):
            return False, "Latitud debe estar entre -90 y 90"
        if not (-180 <= lon <= 180):
            return False, "Longitud debe estar entre -180 y 180"
        return True, ""
    except (ValueError, TypeError):
        return False, "Coordenadas deben ser números válidos"

def validar_nombre(nombre):
    """Valida que el nombre no esté vacío y tenga longitud apropiada"""
    if not nombre or not isinstance(nombre, str):
        return False, "Nombre es requerido"
    nombre = nombre.strip()
    if len(nombre) < 2 or len(nombre) > 100:
        return False, "El nombre debe tener entre 2 y 100 caracteres"
    return True, ""

def validar_id_codigo(codigo):
    """Valida formato de IDs y códigos (ej: SSS001)"""
    if not codigo or not isinstance(codigo, str):
        return False, "Código es requerido"
    if len(codigo) > 50:
        return False, "El código no puede exceder 50 caracteres"
    if not re.match(r'^[a-zA-Z0-9_-]+$', codigo):
        return False, "El código solo puede contener letras, números, guiones y guiones bajos"
    return True, ""
