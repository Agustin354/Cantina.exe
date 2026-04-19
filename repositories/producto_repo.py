from datetime import datetime
from database import get_conn


def _row_to_dict(row) -> dict:
    return dict(row) if row else None


def listar_activos() -> list[dict]:
    cur = get_conn().execute(
        "SELECT * FROM productos WHERE activo=1 ORDER BY nombre"
    )
    return [dict(r) for r in cur.fetchall()]


def listar_todos() -> list[dict]:
    cur = get_conn().execute("SELECT * FROM productos ORDER BY nombre")
    return [dict(r) for r in cur.fetchall()]


def obtener_por_id(producto_id: int) -> dict | None:
    cur = get_conn().execute("SELECT * FROM productos WHERE id=?", (producto_id,))
    return _row_to_dict(cur.fetchone())


def buscar_por_nombre(nombre: str) -> dict | None:
    cur = get_conn().execute(
        "SELECT * FROM productos WHERE LOWER(nombre)=LOWER(?)", (nombre,)
    )
    return _row_to_dict(cur.fetchone())


def insertar_producto(nombre: str, precio: int, precio_gs: int,
                      stock: int, categoria: str, rango: str) -> int:
    conn = get_conn()
    now  = datetime.now().isoformat()
    cur  = conn.execute(
        """INSERT INTO productos
           (nombre, precio, precio_guaranies, stock, categoria, rango, activo, fecha_creacion)
           VALUES (?,?,?,?,?,?,1,?)""",
        (nombre, precio, precio_gs, stock, categoria, rango, now),
    )
    conn.commit()
    return cur.lastrowid


def actualizar_precio(producto_id: int, nuevo_precio: int,
                      nuevo_precio_gs: int, nuevo_rango: str) -> None:
    conn = get_conn()
    conn.execute(
        """UPDATE productos
           SET precio=?, precio_guaranies=?, rango=?
           WHERE id=?""",
        (nuevo_precio, nuevo_precio_gs, nuevo_rango, producto_id),
    )
    conn.commit()


def actualizar_stock(producto_id: int, cantidad: int) -> None:
    conn = get_conn()
    conn.execute(
        "UPDATE productos SET stock = stock - ? WHERE id=?",
        (cantidad, producto_id),
    )
    conn.commit()


def desactivar_producto(producto_id: int) -> None:
    conn = get_conn()
    conn.execute("UPDATE productos SET activo=0 WHERE id=?", (producto_id,))
    conn.commit()


def activar_producto(producto_id: int) -> None:
    conn = get_conn()
    conn.execute("UPDATE productos SET activo=1 WHERE id=?", (producto_id,))
    conn.commit()


def actualizar_stock_directo(producto_id: int, nuevo_stock: int) -> None:
    conn = get_conn()
    conn.execute("UPDATE productos SET stock=? WHERE id=?", (nuevo_stock, producto_id))
    conn.commit()
