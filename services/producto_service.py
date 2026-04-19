from config import VALOR_FICHA, PRECIO_MULTIPLO, calcular_rango
from repositories import producto_repo


def obtener_productos() -> list[dict]:
    return producto_repo.listar_activos()


def obtener_todos_productos() -> list[dict]:
    return producto_repo.listar_todos()


def agregar_producto(nombre: str, precio_gs: int, stock: int, categoria: str) -> int:
    nombre = nombre.strip()
    if not nombre:
        raise ValueError("El nombre es obligatorio")
    if precio_gs <= 0 or precio_gs % PRECIO_MULTIPLO != 0:
        raise ValueError(f"El precio debe ser positivo y múltiplo de {PRECIO_MULTIPLO} Gs.")
    if stock < 0:
        raise ValueError("El stock no puede ser negativo")
    if producto_repo.buscar_por_nombre(nombre):
        raise ValueError(f"Ya existe un producto con el nombre '{nombre}'")

    precio_fichas = precio_gs // VALOR_FICHA
    rango         = calcular_rango(precio_gs)
    return producto_repo.insertar_producto(nombre, precio_fichas, precio_gs, stock, categoria, rango)


def actualizar_precio_producto(producto_id: int, precio_gs: int) -> None:
    if precio_gs <= 0 or precio_gs % PRECIO_MULTIPLO != 0:
        raise ValueError(f"El precio debe ser positivo y múltiplo de {PRECIO_MULTIPLO} Gs.")
    prod = producto_repo.obtener_por_id(producto_id)
    if not prod:
        raise ValueError("Producto no encontrado")
    precio_fichas = precio_gs // VALOR_FICHA
    rango         = calcular_rango(precio_gs)
    producto_repo.actualizar_precio(producto_id, precio_fichas, precio_gs, rango)


def actualizar_stock_producto(producto_id: int, nuevo_stock: int) -> None:
    if nuevo_stock < 0:
        raise ValueError("El stock no puede ser negativo")
    prod = producto_repo.obtener_por_id(producto_id)
    if not prod:
        raise ValueError("Producto no encontrado")
    producto_repo.actualizar_stock_directo(producto_id, nuevo_stock)


def dar_baja_producto(producto_id: int) -> None:
    prod = producto_repo.obtener_por_id(producto_id)
    if not prod:
        raise ValueError("Producto no encontrado")
    producto_repo.desactivar_producto(producto_id)


def reactivar_producto(producto_id: int) -> None:
    prod = producto_repo.obtener_por_id(producto_id)
    if not prod:
        raise ValueError("Producto no encontrado")
    producto_repo.activar_producto(producto_id)


def verificar_y_descontar_stock(items: list[dict]) -> None:
    """Valida stock de todos los items y luego descuenta en un solo paso."""
    for item in items:
        prod = producto_repo.obtener_por_id(item["producto_id"])
        if not prod:
            raise ValueError(f"Producto '{item['nombre']}' no encontrado")
        if prod["stock"] < item["cantidad"]:
            raise ValueError(
                f"Stock insuficiente para '{prod['nombre']}'. "
                f"Disponible: {prod['stock']}, pedido: {item['cantidad']}"
            )
    for item in items:
        producto_repo.actualizar_stock(item["producto_id"], item["cantidad"])
