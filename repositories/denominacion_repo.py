from database import get_conn


def listar_activas() -> list[dict]:
    cur = get_conn().execute(
        "SELECT * FROM denominaciones WHERE activo=1 ORDER BY valor_gs"
    )
    return [dict(r) for r in cur.fetchall()]


def listar_todas() -> list[dict]:
    cur = get_conn().execute("SELECT * FROM denominaciones ORDER BY valor_gs")
    return [dict(r) for r in cur.fetchall()]


def buscar_por_valor(valor_gs: int) -> dict | None:
    cur = get_conn().execute(
        "SELECT * FROM denominaciones WHERE valor_gs=?", (valor_gs,)
    )
    row = cur.fetchone()
    return dict(row) if row else None


def insertar_denominacion(nombre: str, valor_gs: int, color: str) -> int:
    conn = get_conn()
    cur  = conn.execute(
        "INSERT INTO denominaciones (nombre, valor_gs, color, activo) VALUES (?,?,?,1)",
        (nombre, valor_gs, color),
    )
    conn.commit()
    return cur.lastrowid
