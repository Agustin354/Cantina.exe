"""
Repositorio de insumos y movimientos.

Responsabilidad única: todo el SQL que toca las tablas 'insumos' y
'movimientos'.  No valida reglas de negocio — eso es trabajo de
services/insumo_service.py.

Convención de nomenclatura en este módulo:
  - Las funciones que solo leen datos empiezan con 'obtener_'.
  - Las funciones que escriben datos empiezan con el verbo de la acción.
"""

from datetime import datetime
from database import obtener_conexion


# ─────────────────────────────────────────────────────────────────────────────
# INSUMOS
# ─────────────────────────────────────────────────────────────────────────────

def obtener_insumos(solo_activos: bool = False) -> list[dict]:
    """
    Devuelve la lista de insumos ordenada alfabéticamente.

    Args:
        solo_activos: Si es True, filtra los que están dados de baja.

    Returns:
        Lista de dicts, uno por insumo.
    """
    if solo_activos:
        query = "SELECT * FROM insumos WHERE activo = 1 ORDER BY nombre"
    else:
        query = "SELECT * FROM insumos ORDER BY nombre"

    rows = obtener_conexion().execute(query).fetchall()
    return [dict(r) for r in rows]


def obtener_insumo_por_id(insumo_id: int) -> dict | None:
    """
    Devuelve un insumo por su ID, o None si no existe.

    Args:
        insumo_id: Clave primaria del insumo.
    """
    row = obtener_conexion().execute(
        "SELECT * FROM insumos WHERE id = ?", (insumo_id,)
    ).fetchone()
    return dict(row) if row else None


def crear_insumo(
    nombre: str,
    descripcion: str,
    unidad: str,
    stock_inicial: float,
    stock_minimo: float,
    supervisor_id: int,
) -> int:
    """
    Inserta un nuevo insumo y devuelve su ID recién creado.

    Args:
        nombre: Nombre único del insumo (ej: "Harina 000").
        descripcion: Descripción opcional.
        unidad: Unidad de medida (ej: "kg").
        stock_inicial: Cantidad con la que arranca.
        stock_minimo: Si el stock baja de este valor, se marcará en rojo.
                      0 significa que no hay mínimo definido.
        supervisor_id: ID del supervisor que lo crea.

    Returns:
        ID del insumo recién insertado.

    Raises:
        sqlite3.IntegrityError: Si ya existe un insumo con ese nombre.
    """
    conn = obtener_conexion()
    cur  = conn.execute(
        """
        INSERT INTO insumos
            (nombre, descripcion, unidad, stock_actual, stock_minimo,
             activo, fecha_creacion, supervisor_id_creacion)
        VALUES (?, ?, ?, ?, ?, 1, ?, ?)
        """,
        (nombre.strip(), descripcion.strip(), unidad,
         stock_inicial, stock_minimo,
         datetime.now().isoformat(), supervisor_id),
    )
    conn.commit()
    return cur.lastrowid


def actualizar_stock(insumo_id: int, nuevo_stock: float) -> None:
    """
    Escribe el nuevo valor de stock_actual.
    Solo debe llamarse desde insumo_service, nunca desde la UI directamente.

    Args:
        insumo_id: ID del insumo a actualizar.
        nuevo_stock: Valor nuevo (ya validado por el service).
    """
    conn = obtener_conexion()
    conn.execute(
        "UPDATE insumos SET stock_actual = ? WHERE id = ?",
        (nuevo_stock, insumo_id),
    )
    conn.commit()


def desactivar_insumo(insumo_id: int) -> None:
    """Marca el insumo como inactivo (baja lógica, nunca se borra)."""
    conn = obtener_conexion()
    conn.execute("UPDATE insumos SET activo = 0 WHERE id = ?", (insumo_id,))
    conn.commit()


def reactivar_insumo(insumo_id: int) -> None:
    """Reactiva un insumo previamente dado de baja."""
    conn = obtener_conexion()
    conn.execute("UPDATE insumos SET activo = 1 WHERE id = ?", (insumo_id,))
    conn.commit()


# ─────────────────────────────────────────────────────────────────────────────
# MOVIMIENTOS (pista de auditoría — SOLO INSERT, jamás UPDATE/DELETE)
# ─────────────────────────────────────────────────────────────────────────────

def registrar_movimiento(
    insumo_id: int,
    supervisor_id: int,
    tipo: str,
    stock_anterior: float,
    stock_nuevo: float,
    cantidad: float,
    motivo: str = "",
) -> None:
    """
    Inserta una fila en la tabla de movimientos.

    Este registro es permanente: representa la evidencia de que alguien
    (supervisor_id) hizo un cambio (tipo) sobre un insumo (insumo_id)
    en un momento preciso (timestamp automático).

    Args:
        insumo_id: Insumo afectado.
        supervisor_id: Quién realizó la operación.
        tipo: Constante de config.py (MOVIMIENTO_CARGA, etc.).
        stock_anterior: Stock justo antes del cambio.
        stock_nuevo: Stock justo después del cambio.
        cantidad: Unidades agregadas, descontadas o ajustadas.
        motivo: Justificación opcional escrita por el supervisor.
    """
    conn = obtener_conexion()
    conn.execute(
        """
        INSERT INTO movimientos
            (insumo_id, supervisor_id, tipo, stock_anterior,
             stock_nuevo, cantidad, motivo, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (insumo_id, supervisor_id, tipo, stock_anterior,
         stock_nuevo, cantidad, motivo.strip(),
         datetime.now().isoformat()),
    )
    conn.commit()


def obtener_movimientos(
    insumo_id: int | None = None,
    limite: int = 50,
) -> list[dict]:
    """
    Devuelve el historial de movimientos, del más reciente al más antiguo.

    Se usa tanto para el historial de un insumo específico como para el
    log global de la pestaña 'Movimientos'.

    Args:
        insumo_id: Si se provee, filtra por ese insumo.
                   Si es None, devuelve todos.
        limite: Máximo de filas a devolver (para no saturar la pantalla).

    Returns:
        Lista de dicts que incluyen nombre del insumo y del supervisor
        (JOIN con las otras tablas).
    """
    base_query = """
        SELECT
            m.id,
            m.tipo,
            m.stock_anterior,
            m.stock_nuevo,
            m.cantidad,
            m.motivo,
            m.timestamp,
            i.nombre  AS insumo_nombre,
            i.unidad  AS insumo_unidad,
            s.nombre_completo AS supervisor_nombre
        FROM movimientos m
        JOIN insumos     i ON m.insumo_id     = i.id
        JOIN supervisores s ON m.supervisor_id = s.id
    """

    if insumo_id is not None:
        query  = base_query + " WHERE m.insumo_id = ? ORDER BY m.id DESC LIMIT ?"
        params = (insumo_id, limite)
    else:
        query  = base_query + " ORDER BY m.id DESC LIMIT ?"
        params = (limite,)

    rows = obtener_conexion().execute(query, params).fetchall()
    return [dict(r) for r in rows]
