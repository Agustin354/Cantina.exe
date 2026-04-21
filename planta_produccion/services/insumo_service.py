"""
Servicio de gestión de insumos.

Este es el núcleo del negocio: aquí viven todas las reglas que determinan
qué está permitido hacer con los insumos y cómo se registra cada acción.

Principio fundamental de este sistema:
  TODA operación sobre un insumo (crear, cargar, descontar, ajustar,
  dar de baja, reactivar) se registra en la tabla 'movimientos'.
  No existe manera de modificar un insumo sin dejar rastro.
  Esto es intencional: el dueño puede auditar cualquier cambio, ver quién
  lo hizo y cuándo, sin posibilidad de que alguien lo borre.
"""

import sqlite3

from config import (
    MOVIMIENTO_ALTA,
    MOVIMIENTO_BAJA,
    MOVIMIENTO_CARGA,
    MOVIMIENTO_DESCUENTO,
    MOVIMIENTO_AJUSTE,
    MOVIMIENTO_REACTIVACION,
)
from repositories import insumo_repo


# ─────────────────────────────────────────────────────────────────────────────
# CREACIÓN DE INSUMOS
# ─────────────────────────────────────────────────────────────────────────────

def crear_insumo(
    nombre: str,
    descripcion: str,
    unidad: str,
    stock_inicial: float,
    stock_minimo: float,
    supervisor_id: int,
) -> None:
    """
    Crea un nuevo insumo y registra el movimiento de ALTA.

    Args:
        nombre: Nombre identificatorio (ej: "Jamón cocido").
        descripcion: Detalle adicional (ej: "Marca X, corte grueso").
        unidad: Unidad de medida del stock (ej: "kg").
        stock_inicial: Con cuánto stock arranca.
        stock_minimo: Alerta visual cuando el stock baje de este valor.
        supervisor_id: Quién está creando el insumo.

    Raises:
        ValueError: Si el nombre está vacío o el stock inicial es negativo.
        ValueError: Si ya existe un insumo con ese nombre.
    """
    nombre = nombre.strip()

    if not nombre:
        raise ValueError("El nombre del insumo no puede estar vacío.")
    if stock_inicial < 0:
        raise ValueError("El stock inicial no puede ser negativo.")
    if stock_minimo < 0:
        raise ValueError("El stock mínimo no puede ser negativo.")

    try:
        nuevo_id = insumo_repo.crear_insumo(
            nombre, descripcion, unidad,
            stock_inicial, stock_minimo, supervisor_id,
        )
    except sqlite3.IntegrityError:
        raise ValueError(f"Ya existe un insumo con el nombre '{nombre}'.")

    # Registrar el movimiento de creación
    insumo_repo.registrar_movimiento(
        insumo_id      = nuevo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_ALTA,
        stock_anterior = 0.0,
        stock_nuevo    = stock_inicial,
        cantidad       = stock_inicial,
        motivo         = "Creación del insumo",
    )


# ─────────────────────────────────────────────────────────────────────────────
# OPERACIONES DE STOCK
# ─────────────────────────────────────────────────────────────────────────────

def cargar_stock(
    insumo_id: int,
    cantidad: float,
    motivo: str,
    supervisor_id: int,
) -> None:
    """
    Suma una cantidad al stock actual del insumo.
    Ejemplo de uso: "Llegaron 20 kg de harina".

    Args:
        insumo_id: Insumo al que se le agrega stock.
        cantidad: Cuánto se agrega.  Debe ser > 0.
        motivo: Justificación (ej: "Compra del día", "Reposición semanal").
        supervisor_id: Quién autorizó la operación.

    Raises:
        ValueError: Si la cantidad es cero o negativa, o el insumo no existe.
    """
    insumo = _obtener_insumo_activo_o_error(insumo_id)

    if cantidad <= 0:
        raise ValueError("La cantidad a cargar debe ser mayor a cero.")

    stock_anterior = insumo["stock_actual"]
    stock_nuevo    = stock_anterior + cantidad

    insumo_repo.actualizar_stock(insumo_id, stock_nuevo)
    insumo_repo.registrar_movimiento(
        insumo_id      = insumo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_CARGA,
        stock_anterior = stock_anterior,
        stock_nuevo    = stock_nuevo,
        cantidad       = cantidad,
        motivo         = motivo,
    )


def descontar_stock(
    insumo_id: int,
    cantidad: float,
    motivo: str,
    supervisor_id: int,
) -> None:
    """
    Resta una cantidad del stock actual.
    Ejemplo de uso: "Se usaron 5 kg de harina en el turno de la mañana".

    Args:
        insumo_id: Insumo al que se le descuenta stock.
        cantidad: Cuánto se descuenta.  Debe ser > 0.
        motivo: Justificación obligatoria para operaciones de descuento.
        supervisor_id: Quién autorizó la operación.

    Raises:
        ValueError: Si la cantidad supera el stock disponible.
    """
    insumo = _obtener_insumo_activo_o_error(insumo_id)

    if cantidad <= 0:
        raise ValueError("La cantidad a descontar debe ser mayor a cero.")
    if cantidad > insumo["stock_actual"]:
        raise ValueError(
            f"No hay suficiente stock. Disponible: {insumo['stock_actual']:g} "
            f"{insumo['unidad']}. Se intenta descontar: {cantidad:g}."
        )

    stock_anterior = insumo["stock_actual"]
    stock_nuevo    = stock_anterior - cantidad

    insumo_repo.actualizar_stock(insumo_id, stock_nuevo)
    insumo_repo.registrar_movimiento(
        insumo_id      = insumo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_DESCUENTO,
        stock_anterior = stock_anterior,
        stock_nuevo    = stock_nuevo,
        cantidad       = cantidad,
        motivo         = motivo,
    )


def ajustar_stock(
    insumo_id: int,
    stock_nuevo: float,
    motivo: str,
    supervisor_id: int,
) -> None:
    """
    Corrige el stock a un valor exacto, típicamente tras un conteo físico.
    Ejemplo de uso: "Conteo físico: quedan 8.5 kg reales".

    La diferencia con cargar/descontar es que acá se fija el valor absoluto,
    no se suma ni se resta.

    Args:
        insumo_id: Insumo a corregir.
        stock_nuevo: Valor correcto según el conteo físico.
        motivo: Obligatorio — explicar por qué difiere del sistema.
        supervisor_id: Quién autorizó la corrección.

    Raises:
        ValueError: Si el nuevo stock es negativo.
    """
    insumo = _obtener_insumo_activo_o_error(insumo_id)

    if stock_nuevo < 0:
        raise ValueError("El stock ajustado no puede ser negativo.")

    stock_anterior = insumo["stock_actual"]
    diferencia     = abs(stock_nuevo - stock_anterior)

    insumo_repo.actualizar_stock(insumo_id, stock_nuevo)
    insumo_repo.registrar_movimiento(
        insumo_id      = insumo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_AJUSTE,
        stock_anterior = stock_anterior,
        stock_nuevo    = stock_nuevo,
        cantidad       = diferencia,
        motivo         = motivo or "Ajuste por conteo físico",
    )


# ─────────────────────────────────────────────────────────────────────────────
# ESTADO DEL INSUMO (baja / reactivación)
# ─────────────────────────────────────────────────────────────────────────────

def dar_de_baja(insumo_id: int, motivo: str, supervisor_id: int) -> None:
    """
    Marca el insumo como inactivo.  El insumo sigue existiendo en la BD
    y su historial se conserva intacto — nunca se borra nada.

    Args:
        insumo_id: Insumo a desactivar.
        motivo: Por qué se da de baja (ej: "Producto discontinuado").
        supervisor_id: Quién autorizó la baja.
    """
    insumo = _obtener_insumo_o_error(insumo_id)

    if not insumo["activo"]:
        raise ValueError("El insumo ya está dado de baja.")

    insumo_repo.desactivar_insumo(insumo_id)
    insumo_repo.registrar_movimiento(
        insumo_id      = insumo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_BAJA,
        stock_anterior = insumo["stock_actual"],
        stock_nuevo    = insumo["stock_actual"],
        cantidad       = 0.0,
        motivo         = motivo or "Dado de baja por supervisor",
    )


def reactivar(insumo_id: int, supervisor_id: int) -> None:
    """
    Reactiva un insumo previamente dado de baja.

    Args:
        insumo_id: Insumo a reactivar.
        supervisor_id: Quién autorizó la reactivación.
    """
    insumo = _obtener_insumo_o_error(insumo_id)

    if insumo["activo"]:
        raise ValueError("El insumo ya está activo.")

    insumo_repo.reactivar_insumo(insumo_id)
    insumo_repo.registrar_movimiento(
        insumo_id      = insumo_id,
        supervisor_id  = supervisor_id,
        tipo           = MOVIMIENTO_REACTIVACION,
        stock_anterior = insumo["stock_actual"],
        stock_nuevo    = insumo["stock_actual"],
        cantidad       = 0.0,
        motivo         = "Reactivado por supervisor",
    )


# ─────────────────────────────────────────────────────────────────────────────
# CONSULTAS
# ─────────────────────────────────────────────────────────────────────────────

def listar_insumos(solo_activos: bool = False) -> list[dict]:
    """
    Devuelve todos los insumos.

    Args:
        solo_activos: Si es True, excluye los dados de baja.
    """
    return insumo_repo.obtener_insumos(solo_activos=solo_activos)


def historial_insumo(insumo_id: int) -> list[dict]:
    """Devuelve el historial completo de movimientos de un insumo."""
    return insumo_repo.obtener_movimientos(insumo_id=insumo_id, limite=100)


def historial_global(limite: int = 100) -> list[dict]:
    """Devuelve los últimos N movimientos de todos los insumos."""
    return insumo_repo.obtener_movimientos(insumo_id=None, limite=limite)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS PRIVADOS
# ─────────────────────────────────────────────────────────────────────────────

def _obtener_insumo_o_error(insumo_id: int) -> dict:
    """Devuelve el insumo o lanza ValueError si no existe."""
    insumo = insumo_repo.obtener_insumo_por_id(insumo_id)
    if insumo is None:
        raise ValueError(f"No se encontró el insumo con ID {insumo_id}.")
    return insumo


def _obtener_insumo_activo_o_error(insumo_id: int) -> dict:
    """Devuelve el insumo o lanza ValueError si no existe o está dado de baja."""
    insumo = _obtener_insumo_o_error(insumo_id)
    if not insumo["activo"]:
        raise ValueError("Este insumo está dado de baja. Reactivalo primero.")
    return insumo
