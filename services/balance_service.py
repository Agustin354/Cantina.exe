from config import VALOR_FICHA
from repositories import ficha_repo


def calcular_balance() -> dict:
    emitidas        = ficha_repo.total_fichas_emitidas()
    usadas          = ficha_repo.total_fichas_usadas()
    saldo_fichas    = emitidas - usadas
    saldo_gs        = saldo_fichas * VALOR_FICHA
    total_ingresado = emitidas * VALOR_FICHA
    total_gastado   = usadas   * VALOR_FICHA

    return {
        "fichas_emitidas":          emitidas,
        "fichas_usadas":            usadas,
        "saldo_fichas":             saldo_fichas,
        "saldo_guaranies":          saldo_gs,
        "total_ingresado_guaranies": total_ingresado,
        "total_gastado_guaranies":  total_gastado,
    }
