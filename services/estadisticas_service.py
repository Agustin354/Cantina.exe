from config import VALOR_FICHA
from repositories import ficha_repo, venta_repo


def calcular_stats() -> dict:
    emitidas     = ficha_repo.total_fichas_emitidas()
    usadas       = ficha_repo.total_fichas_usadas()
    saldo_fichas = emitidas - usadas
    saldo_gs     = saldo_fichas * VALOR_FICHA
    ingresado    = ficha_repo.total_ingresado_guaranies()
    gastado_gs   = venta_repo.total_ventas_guaranies()
    diferencia   = ingresado - gastado_gs
    consistente  = abs(diferencia) < 1

    ventas_hoy       = venta_repo.ventas_del_dia()
    top_prods        = venta_repo.top_productos(5)
    cant_ventas      = len(ventas_hoy)
    total_fichas_dia = sum(v.get("total_fichas", 0) for v in ventas_hoy)

    return {
        "fichas_emitidas":       emitidas,
        "fichas_usadas":         usadas,
        "saldo_fichas":          saldo_fichas,
        "saldo_guaranies":       saldo_gs,
        "total_ingresado":       ingresado,
        "total_gastado":         gastado_gs,
        "diferencia":            diferencia,
        "consistente":           consistente,
        "ventas_hoy_cantidad":   cant_ventas,
        "ventas_hoy_fichas":     total_fichas_dia,
        "ventas_hoy_guaranies":  total_fichas_dia * VALOR_FICHA,
        "top_productos":         top_prods,
        "ventas_del_dia":        ventas_hoy,
    }
