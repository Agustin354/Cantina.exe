"""
Capa de acceso a la base de datos SQLite.

Este módulo tiene dos responsabilidades y solo dos:
  1. Proveer una única conexión compartida (patrón Singleton).
  2. Crear las tablas si no existen (idempotente: se puede llamar
     múltiples veces sin romper nada ni borrar datos).

Diseño de las tablas
─────────────────────
  supervisores   Cuentas de acceso.  Solo existen dos.  Las contraseñas
                 se guardan como hash PBKDF2 con salt individual — nunca
                 en texto plano.

  insumos        Materias primas de la planta (harina, jamón, queso, etc.)
                 con su stock actual y su estado (activo / de baja).

  movimientos    Registro histórico de CADA cambio sobre los insumos.
                 Ninguna operación borra ni modifica este registro —
                 solo se agregan filas nuevas.  Es la pista de auditoría.
"""

import sqlite3
import os

from config import DB_PATH


# ─────────────────────────────────────────────────────────────────────────────
# CONEXIÓN SINGLETON
# Se crea una sola vez al primer uso y se reutiliza en toda la ejecución.
# check_same_thread=False es seguro aquí porque toda la UI corre en el hilo
# principal de Tkinter — no hay concurrencia real.
# ─────────────────────────────────────────────────────────────────────────────

_conexion: sqlite3.Connection | None = None


def obtener_conexion() -> sqlite3.Connection:
    """
    Devuelve la conexión activa a la base de datos.
    Si todavía no existe, la crea y configura.

    Returns:
        La conexión SQLite lista para usar.
    """
    global _conexion

    if _conexion is None:
        directorio = os.path.dirname(DB_PATH)
        if directorio:
            os.makedirs(directorio, exist_ok=True)

        _conexion = sqlite3.connect(DB_PATH, check_same_thread=False)

        # Row como dict: permite acceder columnas por nombre (row["nombre"])
        _conexion.row_factory = sqlite3.Row

        # WAL = Write-Ahead Logging: lecturas y escrituras no se bloquean entre sí.
        _conexion.execute("PRAGMA journal_mode=WAL")

        # Activar claves foráneas (SQLite las ignora por defecto).
        _conexion.execute("PRAGMA foreign_keys=ON")

    return _conexion


# ─────────────────────────────────────────────────────────────────────────────
# INICIALIZACIÓN DE TABLAS
# ─────────────────────────────────────────────────────────────────────────────

def inicializar_base_de_datos() -> None:
    """
    Crea todas las tablas necesarias si no existen.

    Es seguro llamar esto en cada arranque de la aplicación:
    el comando CREATE TABLE IF NOT EXISTS no toca los datos existentes.
    """
    conn = obtener_conexion()
    cur  = conn.cursor()

    # ── Tabla: supervisores ──────────────────────────────────────────────────
    # Guarda las dos cuentas de acceso al sistema.
    # CHECK (id IN (1, 2)) garantiza a nivel de base de datos que jamás
    # pueda existir un tercer supervisor — es una restricción de negocio
    # que vive en la capa más baja posible.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS supervisores (
            id              INTEGER PRIMARY KEY CHECK (id IN (1, 2)),
            nombre_completo TEXT    NOT NULL,
            usuario         TEXT    NOT NULL UNIQUE,
            password_hash   TEXT    NOT NULL,
            salt            TEXT    NOT NULL,
            activo          INTEGER NOT NULL DEFAULT 1,
            fecha_creacion  TEXT    NOT NULL,
            ultimo_acceso   TEXT    DEFAULT NULL
        )
    """)

    # ── Tabla: insumos ───────────────────────────────────────────────────────
    # Materias primas.  'stock_actual' es REAL para permitir fracciones
    # (ej: 2.5 kg).  'stock_minimo' es opcional (0 = sin mínimo).
    cur.execute("""
        CREATE TABLE IF NOT EXISTS insumos (
            id                    INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre                TEXT    NOT NULL UNIQUE,
            descripcion           TEXT    DEFAULT '',
            unidad                TEXT    NOT NULL DEFAULT 'kg',
            stock_actual          REAL    NOT NULL DEFAULT 0.0,
            stock_minimo          REAL    NOT NULL DEFAULT 0.0,
            activo                INTEGER NOT NULL DEFAULT 1,
            fecha_creacion        TEXT    NOT NULL,
            supervisor_id_creacion INTEGER NOT NULL REFERENCES supervisores(id)
        )
    """)

    # ── Tabla: movimientos ───────────────────────────────────────────────────
    # Registro de auditoría.  NUNCA se actualiza ni elimina — solo INSERT.
    # Guardar stock_anterior y stock_nuevo permite reconstruir el historial
    # completo sin depender de cálculos acumulativos.
    cur.execute("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            insumo_id       INTEGER NOT NULL REFERENCES insumos(id),
            supervisor_id   INTEGER NOT NULL REFERENCES supervisores(id),
            tipo            TEXT    NOT NULL,
            stock_anterior  REAL    NOT NULL,
            stock_nuevo     REAL    NOT NULL,
            cantidad        REAL    NOT NULL,
            motivo          TEXT    DEFAULT '',
            timestamp       TEXT    NOT NULL
        )
    """)

    conn.commit()
