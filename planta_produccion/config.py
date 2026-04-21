"""
Configuración central del sistema Planta de Producción.

REGLA DE ORO: Este es el único archivo donde viven las constantes.
Si necesitás cambiar un path, un color, un texto fijo o cualquier
valor que se usa en más de un lugar, lo cambiás ACÁ y listo.
Nunca escribir valores mágicos dispersos por el código.
"""

import os
import sys

# ─────────────────────────────────────────────────────────────────────────────
# RUTAS DEL SISTEMA
# Detecta si está corriendo como .exe compilado (PyInstaller) o como .py
# normal.  BASE_DIR apunta siempre al directorio donde vive el ejecutable.
# ─────────────────────────────────────────────────────────────────────────────

if getattr(sys, "frozen", False):
    # Modo .exe: sys.executable es la ruta del .exe
    BASE_DIR = os.path.dirname(sys.executable)
else:
    # Modo desarrollo: __file__ es este config.py
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Base de datos SQLite.  Vive junto al .exe para que sea portable.
DB_PATH = os.path.join(BASE_DIR, "planta.db")

# ─────────────────────────────────────────────────────────────────────────────
# METADATOS DE LA APLICACIÓN
# ─────────────────────────────────────────────────────────────────────────────

APP_TITULO   = "Planta de Produccion"
APP_VERSION  = "1.0.0"
VENTANA_SIZE = "1100x700"
VENTANA_MIN  = (860, 560)

# ─────────────────────────────────────────────────────────────────────────────
# SEGURIDAD
# Número de iteraciones para PBKDF2.  200.000 iteraciones toma ~0.3 s en
# hardware moderno — lo suficientemente lento para dificultar ataques de
# fuerza bruta, pero transparente para el usuario.
# ─────────────────────────────────────────────────────────────────────────────

PBKDF2_ITERACIONES = 200_000
PBKDF2_ALGORITMO   = "sha256"

# ─────────────────────────────────────────────────────────────────────────────
# UNIDADES DE MEDIDA DISPONIBLES PARA INSUMOS
# ─────────────────────────────────────────────────────────────────────────────

UNIDADES = ["kg", "g", "L", "ml", "unidades", "paquetes", "cajas", "bolsas"]

# ─────────────────────────────────────────────────────────────────────────────
# TIPOS DE MOVIMIENTO (valores que se guardan en la columna 'tipo' de la BD)
# Se definen como constantes para evitar typos y facilitar búsquedas.
# ─────────────────────────────────────────────────────────────────────────────

MOVIMIENTO_CARGA       = "CARGA"         # Se agrega stock al insumo
MOVIMIENTO_DESCUENTO   = "DESCUENTO"     # Se reduce stock del insumo
MOVIMIENTO_AJUSTE      = "AJUSTE"        # Corrección a valor exacto (conteo físico)
MOVIMIENTO_ALTA        = "ALTA"          # Insumo creado por primera vez
MOVIMIENTO_BAJA        = "BAJA"          # Insumo marcado como inactivo
MOVIMIENTO_REACTIVACION = "REACTIVACION" # Insumo vuelto a activar

# ─────────────────────────────────────────────────────────────────────────────
# COLORES DE LA INTERFAZ (modo claro / modo oscuro como tupla)
# CustomTkinter acepta tuplas (claro, oscuro) para adaptarse automáticamente.
# ─────────────────────────────────────────────────────────────────────────────

COLOR_SIDEBAR    = "#18181B"                    # barra superior
COLOR_FONDO      = "transparent"                # fondo general de frames
COLOR_CARD       = ("#FFFFFF",   "#1E1E2E")     # tarjetas y filas
COLOR_CARD_ALT   = ("#F8FAFC",   "#1E293B")     # filas alternadas
COLOR_BORDE      = ("#E2E8F0",   "#374151")     # bordes sutiles
COLOR_TEXTO      = ("#1E293B",   "#F1F5F9")     # texto principal
COLOR_MUTED      = "#64748B"                    # texto secundario/apagado

COLOR_PRIMARIO   = "#475569"                    # acciones neutras
COLOR_EXITO      = "#3F7D58"                    # cargar / agregar
COLOR_PELIGRO    = "#A34040"                    # baja / eliminar
COLOR_ALERTA     = "#8B6914"                    # ajuste / advertencia
COLOR_INFO       = "#0E6FA3"                    # información / descuento

# ─────────────────────────────────────────────────────────────────────────────
# COLORES POR TIPO DE MOVIMIENTO (para el historial de auditoría)
# ─────────────────────────────────────────────────────────────────────────────

COLOR_POR_MOVIMIENTO = {
    MOVIMIENTO_CARGA:        COLOR_EXITO,
    MOVIMIENTO_DESCUENTO:    COLOR_INFO,
    MOVIMIENTO_AJUSTE:       COLOR_ALERTA,
    MOVIMIENTO_ALTA:         "#6366F1",
    MOVIMIENTO_BAJA:         COLOR_PELIGRO,
    MOVIMIENTO_REACTIVACION: "#0891B2",
}
