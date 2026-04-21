import sqlite3
import os
from config import DB_PATH, REPORTS_MANUALES, REPORTS_SEMANALES, REPORTS_MENSUALES, DENOMINACIONES_INICIALES, PRODUCTOS_INICIALES, VALOR_FICHA, calcular_rango

_conn: sqlite3.Connection | None = None


def get_conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True) if os.path.dirname(DB_PATH) else None
        _conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        _conn.row_factory = sqlite3.Row
        _conn.execute("PRAGMA journal_mode=WAL")
        _conn.execute("PRAGMA foreign_keys=ON")
    return _conn


def init_db():
    """Crea tablas e inserta datos iniciales si la BD está vacía."""
    for carpeta in (REPORTS_MANUALES, REPORTS_SEMANALES, REPORTS_MENSUALES):
        os.makedirs(carpeta, exist_ok=True)
    conn = get_conn()
    cur  = conn.cursor()

    # ── Tabla: productos ────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre           TEXT    NOT NULL UNIQUE,
            precio           INTEGER NOT NULL,
            precio_guaranies INTEGER NOT NULL,
            stock            INTEGER NOT NULL DEFAULT 0,
            categoria        TEXT    NOT NULL DEFAULT 'general',
            rango            TEXT    NOT NULL DEFAULT 'economico',
            activo           INTEGER NOT NULL DEFAULT 1,
            fecha_creacion   TEXT    NOT NULL
        )
    """)

    # ── Tabla: ventas ───────────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS ventas (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha        TEXT    NOT NULL,
            total_fichas INTEGER NOT NULL,
            forma_pago   TEXT    NOT NULL DEFAULT 'fichas',
            timestamp    TEXT    NOT NULL
        )
    """)

    # ── Tabla: venta_items ──────────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS venta_items (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id        INTEGER NOT NULL REFERENCES ventas(id),
            producto_id     INTEGER NOT NULL,
            nombre          TEXT    NOT NULL,
            cantidad        INTEGER NOT NULL,
            precio_fichas   INTEGER NOT NULL,
            subtotal_fichas INTEGER NOT NULL
        )
    """)

    # ── Tabla: fichas_movimientos ───────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fichas_movimientos (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha            TEXT    NOT NULL,
            tipo             TEXT    NOT NULL,
            monto_guaranies  INTEGER NOT NULL,
            cantidad_fichas  INTEGER NOT NULL,
            valor_ficha      INTEGER NOT NULL,
            observacion      TEXT    DEFAULT '',
            timestamp        TEXT    NOT NULL
        )
    """)

    # ── Tabla: denominaciones ───────────────────────────────────
    cur.execute("""
        CREATE TABLE IF NOT EXISTS denominaciones (
            id       INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre   TEXT    NOT NULL,
            valor_gs INTEGER NOT NULL UNIQUE,
            color    TEXT    NOT NULL DEFAULT '#27AE60',
            activo   INTEGER NOT NULL DEFAULT 1
        )
    """)

    conn.commit()

    # ── Seed: denominaciones ────────────────────────────────────
    count = cur.execute("SELECT COUNT(*) FROM denominaciones").fetchone()[0]
    if count == 0:
        for d in DENOMINACIONES_INICIALES:
            cur.execute(
                "INSERT INTO denominaciones (nombre, valor_gs, color, activo) VALUES (?,?,?,1)",
                (d["nombre"], d["valor_gs"], d["color"]),
            )

    # ── Seed: productos ─────────────────────────────────────────
    count = cur.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
    if count == 0:
        from datetime import datetime
        now = datetime.now().isoformat()
        for p in PRODUCTOS_INICIALES:
            precio_fichas = p["precio_guaranies"] // VALOR_FICHA
            rango         = calcular_rango(p["precio_guaranies"])
            cur.execute(
                """INSERT INTO productos
                   (nombre, precio, precio_guaranies, stock, categoria, rango, activo, fecha_creacion)
                   VALUES (?,?,?,?,?,?,1,?)""",
                (p["nombre"], precio_fichas, p["precio_guaranies"],
                 p["stock"], p["categoria"], rango, now),
            )

    conn.commit()
