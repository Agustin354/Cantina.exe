from config import VALOR_FICHA, DENOMINACIONES
from repositories import ficha_repo


def emitir_fichas(denominacion: int, cantidad: int) -> dict:
    if cantidad <= 0:
        raise ValueError("La cantidad debe ser mayor a cero")
    if denominacion not in DENOMINACIONES:
        raise ValueError("Denominación no válida")

    monto_gs       = denominacion * cantidad
    cantidad_fichas = monto_gs // VALOR_FICHA
    observacion    = f"Emisión: {cantidad}x {denominacion:,} Gs."

    mov_id = ficha_repo.guardar_movimiento(
        "emision", monto_gs, cantidad_fichas, VALOR_FICHA, observacion
    )
    return {
        "id":               mov_id,
        "monto_guaranies":  monto_gs,
        "cantidad_fichas":  cantidad_fichas,
    }


def registrar_uso_fichas(total_fichas: int, observacion: str = "Venta de productos") -> int:
    monto_gs = total_fichas * VALOR_FICHA
    return ficha_repo.guardar_movimiento(
        "uso", monto_gs, total_fichas, VALOR_FICHA, observacion
    )


def saldo_fichas_disponibles() -> int:
    return ficha_repo.total_fichas_emitidas() - ficha_repo.total_fichas_usadas()
