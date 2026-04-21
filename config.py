import os
import sys

# ═══════════════════════════════════════════════════════════════
# CONFIGURACIÓN CANTINA
# ═══════════════════════════════════════════════════════════════

APP_TITLE   = "Cantina"
APP_VERSION = "1.0.0"

# Ruta base (funciona en .py y en .exe compilado)
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

DB_PATH = os.path.join(BASE_DIR, "cantina.db")

_docs        = os.path.join(os.path.expanduser("~"), "Documents")
REPORTS_DIR       = os.path.join(_docs, "reportes")
REPORTS_MANUALES  = os.path.join(_docs, "reportes", "manuales")
REPORTS_SEMANALES = os.path.join(_docs, "reportes", "semanales")
REPORTS_MENSUALES = os.path.join(_docs, "reportes", "mensuales")

# ── Sistema de fichas ───────────────────────────────────────────
VALOR_FICHA      = 500
DENOMINACIONES   = [
   500, 1000,  2000,  3000,  4000,  5000,
    6000,  7000,  8000,  9000, 10000,
   11000, 12000, 13000, 14000, 15000,
   16000, 17000, 18000, 19000, 20000,
]
PRECIO_MINIMO_GS = 500
PRECIO_MULTIPLO  = 500

RANGO_ECONOMICO_MAX = 2000
RANGO_ESTANDAR_MAX  = 4000


def calcular_rango(precio_guaranies: int) -> str:
    if precio_guaranies < 3000:
        return "economico"
    if precio_guaranies <= 4000:
        return "estandar"
    return "premium"


# ── Usuarios y roles ────────────────────────────────────────────
USUARIOS = {
    "Ventas":     {"password": "123456",     "role": "ventas"},
    "Produccion": {"password": "123456", "role": "produccion"},
}

# ── Denominaciones de fichas iniciales ──────────────────────────
DENOMINACIONES_INICIALES = [
    {"nombre": "Ficha 0",  "valor_gs":   500, "color": "#6C7374"},
    {"nombre": "Ficha 1",  "valor_gs":  1000, "color": "#95A5A6"},
    {"nombre": "Ficha 2",  "valor_gs":  2000, "color": "#7F8C8D"},
    {"nombre": "Ficha 3",  "valor_gs":  3000, "color": "#2ECC71"},
    {"nombre": "Ficha 4",  "valor_gs":  4000, "color": "#27AE60"},
    {"nombre": "Ficha 5",  "valor_gs":  5000, "color": "#1ABC9C"},
    {"nombre": "Ficha 6",  "valor_gs":  6000, "color": "#16A085"},
    {"nombre": "Ficha 7",  "valor_gs":  7000, "color": "#3498DB"},
    {"nombre": "Ficha 8",  "valor_gs":  8000, "color": "#2980B9"},
    {"nombre": "Ficha 9",  "valor_gs":  9000, "color": "#9B59B6"},
    {"nombre": "Ficha 10", "valor_gs": 10000, "color": "#8E44AD"},
    {"nombre": "Ficha 11", "valor_gs": 11000, "color": "#E74C3C"},
    {"nombre": "Ficha 12", "valor_gs": 12000, "color": "#C0392B"},
    {"nombre": "Ficha 13", "valor_gs": 13000, "color": "#E67E22"},
    {"nombre": "Ficha 14", "valor_gs": 14000, "color": "#D35400"},
    {"nombre": "Ficha 15", "valor_gs": 15000, "color": "#F39C12"},
    {"nombre": "Ficha 16", "valor_gs": 16000, "color": "#F1C40F"},
    {"nombre": "Ficha 17", "valor_gs": 17000, "color": "#1E8BC3"},
    {"nombre": "Ficha 18", "valor_gs": 18000, "color": "#2C3E50"},
    {"nombre": "Ficha 19", "valor_gs": 19000, "color": "#34495E"},
    {"nombre": "Ficha 20", "valor_gs": 20000, "color": "#BDC3C7"},
]

# ── Productos iniciales ─────────────────────────────────────────
PRODUCTOS_INICIALES = [
    {"nombre": "Chipa",                   "precio_guaranies": 2000, "stock": 50,  "categoria": "salado"},
    {"nombre": "Sandwich Verdura",        "precio_guaranies": 3000, "stock": 30,  "categoria": "salado"},
    {"nombre": "Sandwich Milanesa Carne", "precio_guaranies": 6000, "stock": 20,  "categoria": "salado"},
    {"nombre": "Sandwich Milanesa Pollo", "precio_guaranies": 6000, "stock": 20,  "categoria": "salado"},
    {"nombre": "Bauru Primavera",         "precio_guaranies": 3000, "stock": 30,  "categoria": "salado"},
    {"nombre": "Empanada Carne",          "precio_guaranies": 3000, "stock": 50,  "categoria": "salado"},
    {"nombre": "Empanada JyQ",            "precio_guaranies": 3000, "stock": 50,  "categoria": "salado"},
    {"nombre": "Empanada Pollo",          "precio_guaranies": 3000, "stock": 50,  "categoria": "salado"},
    {"nombre": "Mixto JyQ",               "precio_guaranies": 4000, "stock": 30,  "categoria": "salado"},
    {"nombre": "Arrolladito JyQ",         "precio_guaranies": 4000, "stock": 30,  "categoria": "salado"},
    {"nombre": "Arrolladito Pachao",      "precio_guaranies": 4000, "stock": 30,  "categoria": "salado"},
    {"nombre": "Pizza",                   "precio_guaranies": 4000, "stock": 20,  "categoria": "salado"},
    {"nombre": "Mix Frutas",              "precio_guaranies": 7000, "stock": 15,  "categoria": "dulce"},
    {"nombre": "Sandia en Trozos",        "precio_guaranies": 5000, "stock": 15,  "categoria": "dulce"},
    {"nombre": "Ensalada de Frutas",      "precio_guaranies": 4000, "stock": 20,  "categoria": "dulce"},
    {"nombre": "Marmolada",               "precio_guaranies": 4000, "stock": 20,  "categoria": "dulce"},
    {"nombre": "Torta de Banana",         "precio_guaranies": 3000, "stock": 20,  "categoria": "dulce"},
    {"nombre": "Villarboa Huevo",         "precio_guaranies": 3000, "stock": 20,  "categoria": "dulce"},
    {"nombre": "Jugo Natural",            "precio_guaranies": 3000, "stock": 30,  "categoria": "bebida"},
    {"nombre": "Cafe Negro",              "precio_guaranies": 4000, "stock": 40,  "categoria": "bebida"},
    {"nombre": "Cafe c/ Leche",           "precio_guaranies": 4000, "stock": 40,  "categoria": "bebida"},
    {"nombre": "Cocido Negro",            "precio_guaranies": 3000, "stock": 40,  "categoria": "bebida"},
    {"nombre": "Cocido c/ Leche",         "precio_guaranies": 4000, "stock": 40,  "categoria": "bebida"},
]

# ── Colores UI ──────────────────────────────────────────────────
COLOR_PRIMARY   = "#475569"   # slate-600
COLOR_SECONDARY = "#334155"   # slate-700 (hover)
COLOR_SUCCESS   = "#3F7D58"   # verde muted
COLOR_DANGER    = "#A34040"   # rojo muted
COLOR_WARNING   = "#8B6914"   # ámbar muted
COLOR_BG        = "#F4F4F5"   # zinc-100
COLOR_SIDEBAR   = "#18181B"   # zinc-900
COLOR_CARD      = "#FFFFFF"
COLOR_TEXT      = "#18181B"   # zinc-900
COLOR_MUTED     = "#71717A"   # zinc-500
