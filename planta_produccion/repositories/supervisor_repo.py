"""
Repositorio de supervisores.

Responsabilidad única: todo lo que toca la tabla 'supervisores' en la BD.
No contiene lógica de negocio — eso va en services/auth_service.py.

Seguridad de contraseñas
──────────────────────────
Se usa PBKDF2-HMAC-SHA256 con salt aleatorio de 32 bytes y 200.000
iteraciones.  Cada supervisor tiene su propio salt, de modo que dos
supervisores con la misma contraseña producen hashes completamente
distintos.

Por qué PBKDF2 y no SHA-256 simple:
  - SHA-256(password) se puede atacar con tablas arcoíris precalculadas.
  - PBKDF2 con salt hace que cada hash sea único e irrompible sin fuerza
    bruta iteración por iteración, lo cual es computacionalmente caro.
"""

import binascii
import hashlib
import hmac
import os
from datetime import datetime

from config import PBKDF2_ITERACIONES, PBKDF2_ALGORITMO
from database import obtener_conexion


# ─────────────────────────────────────────────────────────────────────────────
# FUNCIONES INTERNAS DE HASHING (privadas a este módulo)
# ─────────────────────────────────────────────────────────────────────────────

def _generar_hash(password: str) -> tuple[str, str]:
    """
    Hashea una contraseña usando PBKDF2-HMAC-SHA256 con salt aleatorio.

    Args:
        password: Contraseña en texto plano.

    Returns:
        Tupla (salt_hex, hash_hex) — ambos como strings hexadecimales
        listos para guardar en la base de datos.
    """
    salt_bytes = os.urandom(32)
    dk = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITMO,
        password.encode("utf-8"),
        salt_bytes,
        PBKDF2_ITERACIONES,
    )
    return (
        binascii.hexlify(salt_bytes).decode("ascii"),
        binascii.hexlify(dk).decode("ascii"),
    )


def _verificar_hash(password: str, salt_hex: str, hash_hex: str) -> bool:
    """
    Compara una contraseña en texto plano contra un hash almacenado.

    Usa hmac.compare_digest en lugar de == para evitar ataques de
    temporización (timing attacks): ambas cadenas siempre tardan
    exactamente lo mismo en compararse, independientemente de cuántos
    caracteres coincidan.

    Args:
        password: Contraseña ingresada por el usuario.
        salt_hex: Salt almacenado (hexadecimal).
        hash_hex: Hash almacenado (hexadecimal).

    Returns:
        True si la contraseña es correcta, False en caso contrario.
    """
    salt = binascii.unhexlify(salt_hex)
    dk = hashlib.pbkdf2_hmac(
        PBKDF2_ALGORITMO,
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERACIONES,
    )
    hash_calculado = binascii.hexlify(dk).decode("ascii")
    return hmac.compare_digest(hash_calculado, hash_hex)


# ─────────────────────────────────────────────────────────────────────────────
# OPERACIONES PÚBLICAS
# ─────────────────────────────────────────────────────────────────────────────

def contar_supervisores() -> int:
    """
    Devuelve cuántos supervisores hay registrados en la base de datos.
    Se usa al arrancar la app para detectar si es la primera ejecución.
    """
    row = obtener_conexion().execute(
        "SELECT COUNT(*) FROM supervisores"
    ).fetchone()
    return row[0]


def crear_supervisor(
    slot: int,
    nombre_completo: str,
    usuario: str,
    password: str,
) -> None:
    """
    Registra un nuevo supervisor en el slot indicado (1 o 2).

    Args:
        slot: Número de supervisor (1 = cantina, 2 = planta).
        nombre_completo: Nombre real de la persona.
        usuario: Nombre de usuario para iniciar sesión.
        password: Contraseña en texto plano (se hashea aquí mismo).

    Raises:
        ValueError: Si el slot no es 1 ni 2, o si el usuario ya existe.
    """
    if slot not in (1, 2):
        raise ValueError(f"El slot debe ser 1 o 2. Se recibió: {slot}")

    salt_hex, hash_hex = _generar_hash(password)
    conn = obtener_conexion()

    conn.execute(
        """
        INSERT INTO supervisores
            (id, nombre_completo, usuario, password_hash, salt, activo, fecha_creacion)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (slot, nombre_completo.strip(), usuario.strip(),
         hash_hex, salt_hex, datetime.now().isoformat()),
    )
    conn.commit()


def autenticar(usuario: str, password: str) -> dict | None:
    """
    Verifica las credenciales de un supervisor.

    Args:
        usuario: Nombre de usuario ingresado.
        password: Contraseña ingresada en texto plano.

    Returns:
        Diccionario con los datos del supervisor si las credenciales son
        correctas, None si son incorrectas o el supervisor está inactivo.
    """
    row = obtener_conexion().execute(
        "SELECT * FROM supervisores WHERE usuario = ? AND activo = 1",
        (usuario.strip(),),
    ).fetchone()

    if row is None:
        return None

    if not _verificar_hash(password, row["salt"], row["password_hash"]):
        return None

    # Actualizar timestamp de último acceso
    obtener_conexion().execute(
        "UPDATE supervisores SET ultimo_acceso = ? WHERE id = ?",
        (datetime.now().isoformat(), row["id"]),
    )
    obtener_conexion().commit()

    return dict(row)


def cambiar_password(supervisor_id: int, password_nueva: str) -> None:
    """
    Reemplaza la contraseña de un supervisor.
    Genera un salt nuevo para cada cambio.

    Args:
        supervisor_id: ID del supervisor (1 o 2).
        password_nueva: Nueva contraseña en texto plano.
    """
    salt_hex, hash_hex = _generar_hash(password_nueva)
    conn = obtener_conexion()
    conn.execute(
        "UPDATE supervisores SET password_hash = ?, salt = ? WHERE id = ?",
        (hash_hex, salt_hex, supervisor_id),
    )
    conn.commit()


def obtener_todos() -> list[dict]:
    """
    Devuelve los dos supervisores sin incluir datos sensibles.
    Se usa en la pantalla de configuración para mostrar información.

    Returns:
        Lista de dicts con id, nombre_completo, usuario, activo,
        fecha_creacion y ultimo_acceso.  Nunca incluye hash ni salt.
    """
    rows = obtener_conexion().execute(
        """
        SELECT id, nombre_completo, usuario, activo,
               fecha_creacion, ultimo_acceso
        FROM supervisores
        ORDER BY id
        """
    ).fetchall()
    return [dict(r) for r in rows]
