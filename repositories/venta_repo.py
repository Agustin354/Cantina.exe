from datetime import datetime, date
from database import get_conn


def guardar_venta(items: list[dict], total_fichas: int, forma_pago: str = "fichas") -> int:
    conn = get_conn()
    now  = datetime.now()
    cur  = conn.execute(
        "INSERT INTO ventas (fecha, total_fichas, forma_pago, timestamp) VALUES (?,?,?,?)",
        (now.strftime("%Y-%m-%d"), total_fichas, forma_pago, now.isoformat()),
    )
    venta_id = cur.lastrowid
    for item in items:
        conn.execute(
            """INSERT INTO venta_items
               (venta_id, producto_id, nombre, cantidad, precio_fichas, subtotal_fichas)
               VALUES (?,?,?,?,?,?)""",
            (venta_id, item["producto_id"], item["nombre"],
             item["cantidad"], item["precio_fichas"], item["subtotal_fichas"]),
        )
    conn.commit()
    return venta_id


def ventas_del_dia(dia: str | None = None) -> list[dict]:
    if dia is None:
        dia = date.today().strftime("%Y-%m-%d")
    cur = get_conn().execute(
        "SELECT * FROM ventas WHERE fecha=? ORDER BY timestamp DESC", (dia,)
    )
    ventas = [dict(r) for r in cur.fetchall()]
    for v in ventas:
        v["items"] = _items_de_venta(v["id"])
    return ventas


def _items_de_venta(venta_id: int) -> list[dict]:
    cur = get_conn().execute(
        "SELECT * FROM venta_items WHERE venta_id=?", (venta_id,)
    )
    return [dict(r) for r in cur.fetchall()]


def total_ventas_guaranies() -> int:
    from config import VALOR_FICHA
    cur = get_conn().execute("SELECT COALESCE(SUM(total_fichas),0) FROM ventas")
    return cur.fetchone()[0] * VALOR_FICHA


def ventas_guaranies_periodo(desde: str, hasta: str) -> int:
    from config import VALOR_FICHA
    cur = get_conn().execute(
        "SELECT COALESCE(SUM(total_fichas),0) FROM ventas WHERE fecha BETWEEN ? AND ?",
        (desde, hasta),
    )
    return cur.fetchone()[0] * VALOR_FICHA


def top_productos(n: int = 5) -> list[dict]:
    cur = get_conn().execute(
        """SELECT nombre, SUM(cantidad) as total_cantidad,
                  SUM(subtotal_fichas) as total_fichas
           FROM venta_items
           GROUP BY nombre
           ORDER BY total_cantidad DESC
           LIMIT ?""",
        (n,),
    )
    return [dict(r) for r in cur.fetchall()]


def ventas_por_producto() -> list[dict]:
    cur = get_conn().execute(
        """SELECT nombre, SUM(cantidad) as total_cantidad,
                  SUM(subtotal_fichas) as total_fichas
           FROM venta_items
           GROUP BY nombre
           ORDER BY nombre"""
    )
    return [dict(r) for r in cur.fetchall()]


def ventas_por_producto_periodo(desde: str, hasta: str) -> list[dict]:
    cur = get_conn().execute(
        """SELECT vi.nombre, SUM(vi.cantidad) as total_cantidad,
                  SUM(vi.subtotal_fichas) as total_fichas
           FROM venta_items vi
           JOIN ventas v ON v.id = vi.venta_id
           WHERE v.fecha BETWEEN ? AND ?
           GROUP BY vi.nombre
           ORDER BY vi.nombre""",
        (desde, hasta),
    )
    return [dict(r) for r in cur.fetchall()]


def todas_las_ventas() -> list[dict]:
    cur = get_conn().execute("SELECT * FROM ventas ORDER BY timestamp DESC")
    ventas = [dict(r) for r in cur.fetchall()]
    for v in ventas:
        v["items"] = _items_de_venta(v["id"])
    return ventas
