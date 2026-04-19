from datetime import datetime, date
from database import get_conn


def guardar_movimiento(tipo: str, monto_gs: int, cantidad_fichas: int,
                       valor_ficha: int, observacion: str = "") -> int:
    conn = get_conn()
    now  = datetime.now()
    cur  = conn.execute(
        """INSERT INTO fichas_movimientos
           (fecha, tipo, monto_guaranies, cantidad_fichas, valor_ficha, observacion, timestamp)
           VALUES (?,?,?,?,?,?,?)""",
        (now.strftime("%Y-%m-%d"), tipo, monto_gs, cantidad_fichas,
         valor_ficha, observacion, now.isoformat()),
    )
    conn.commit()
    return cur.lastrowid


def _sum(match_tipo: str) -> int:
    cur = get_conn().execute(
        "SELECT COALESCE(SUM(cantidad_fichas),0) FROM fichas_movimientos WHERE tipo=?",
        (match_tipo,),
    )
    return cur.fetchone()[0]


def total_fichas_emitidas() -> int:
    return _sum("emision")


def total_fichas_usadas() -> int:
    return _sum("uso")


def total_ingresado_guaranies() -> int:
    cur = get_conn().execute(
        "SELECT COALESCE(SUM(monto_guaranies),0) FROM fichas_movimientos WHERE tipo='emision'"
    )
    return cur.fetchone()[0]


def todos_los_movimientos() -> list[dict]:
    cur = get_conn().execute(
        "SELECT * FROM fichas_movimientos ORDER BY timestamp DESC"
    )
    return [dict(r) for r in cur.fetchall()]


def movimientos_del_periodo(desde: str, hasta: str) -> list[dict]:
    cur = get_conn().execute(
        "SELECT * FROM fichas_movimientos WHERE fecha BETWEEN ? AND ? ORDER BY timestamp",
        (desde, hasta),
    )
    return [dict(r) for r in cur.fetchall()]


def fichas_emitidas_periodo(desde: str, hasta: str) -> int:
    cur = get_conn().execute(
        """SELECT COALESCE(SUM(cantidad_fichas),0) FROM fichas_movimientos
           WHERE tipo='emision' AND fecha BETWEEN ? AND ?""",
        (desde, hasta),
    )
    return cur.fetchone()[0]


def fichas_usadas_periodo(desde: str, hasta: str) -> int:
    cur = get_conn().execute(
        """SELECT COALESCE(SUM(cantidad_fichas),0) FROM fichas_movimientos
           WHERE tipo='uso' AND fecha BETWEEN ? AND ?""",
        (desde, hasta),
    )
    return cur.fetchone()[0]


def ingresado_periodo(desde: str, hasta: str) -> int:
    cur = get_conn().execute(
        """SELECT COALESCE(SUM(monto_guaranies),0) FROM fichas_movimientos
           WHERE tipo='emision' AND fecha BETWEEN ? AND ?""",
        (desde, hasta),
    )
    return cur.fetchone()[0]
