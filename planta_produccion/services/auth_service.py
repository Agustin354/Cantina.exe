"""
Servicio de autenticación.

Es el intermediario entre la UI y el repositorio de supervisores.
La UI nunca llama al repositorio directamente — siempre pasa por acá.

Por qué tener este service si el repo ya maneja el hash:
  El service es el lugar donde viven las reglas de negocio como
  "la contraseña no puede tener menos de 6 caracteres" o
  "el nombre de usuario no puede estar vacío".  El repo no sabe
  esas reglas — él solo guarda y recupera datos.
"""

from repositories import supervisor_repo


# ─────────────────────────────────────────────────────────────────────────────
# CONFIGURACIÓN INICIAL (primera ejecución)
# ─────────────────────────────────────────────────────────────────────────────

def es_primera_ejecucion() -> bool:
    """
    Indica si la aplicación no tiene supervisores configurados todavía.
    Se llama al arrancar para decidir si mostrar el asistente de
    configuración o directamente la pantalla de login.

    Returns:
        True si no hay ningún supervisor registrado.
    """
    return supervisor_repo.contar_supervisores() == 0


def registrar_supervisor(
    slot: int,
    nombre_completo: str,
    usuario: str,
    password: str,
    confirmacion: str,
) -> None:
    """
    Valida y crea un supervisor nuevo.

    Args:
        slot: 1 (cantina) o 2 (planta).
        nombre_completo: Nombre real de la persona.
        usuario: Nombre de usuario elegido.
        password: Contraseña elegida.
        confirmacion: La misma contraseña, escrita dos veces para evitar typos.

    Raises:
        ValueError: Con un mensaje claro en español si alguna validación falla.
    """
    nombre_completo = nombre_completo.strip()
    usuario         = usuario.strip()

    if not nombre_completo:
        raise ValueError("El nombre completo no puede estar vacío.")
    if not usuario:
        raise ValueError("El nombre de usuario no puede estar vacío.")
    if len(usuario) < 3:
        raise ValueError("El usuario debe tener al menos 3 caracteres.")
    if len(password) < 6:
        raise ValueError("La contraseña debe tener al menos 6 caracteres.")
    if password != confirmacion:
        raise ValueError("Las contraseñas no coinciden.")

    supervisor_repo.crear_supervisor(slot, nombre_completo, usuario, password)


# ─────────────────────────────────────────────────────────────────────────────
# LOGIN
# ─────────────────────────────────────────────────────────────────────────────

def iniciar_sesion(usuario: str, password: str) -> dict:
    """
    Autentica un supervisor.

    Args:
        usuario: Nombre de usuario.
        password: Contraseña en texto plano.

    Returns:
        Diccionario con los datos del supervisor (sin hash ni salt).

    Raises:
        ValueError: Si las credenciales son incorrectas.
    """
    if not usuario.strip() or not password:
        raise ValueError("Completá usuario y contraseña.")

    supervisor = supervisor_repo.autenticar(usuario, password)

    if supervisor is None:
        raise ValueError("Usuario o contraseña incorrectos.")

    return supervisor


# ─────────────────────────────────────────────────────────────────────────────
# CAMBIO DE CONTRASEÑA
# ─────────────────────────────────────────────────────────────────────────────

def cambiar_password(
    supervisor_id: int,
    password_actual: str,
    password_nueva: str,
    confirmacion: str,
) -> None:
    """
    Cambia la contraseña de un supervisor previa verificación de la actual.

    Args:
        supervisor_id: ID del supervisor que quiere cambiar su contraseña.
        password_actual: Contraseña actual (para confirmar identidad).
        password_nueva: Nueva contraseña deseada.
        confirmacion: Nueva contraseña escrita dos veces.

    Raises:
        ValueError: Si la contraseña actual es incorrecta o las nuevas
                    no coinciden o son demasiado cortas.
    """
    supervisores = supervisor_repo.obtener_todos()
    supervisor   = next((s for s in supervisores if s["id"] == supervisor_id), None)

    if supervisor is None:
        raise ValueError("Supervisor no encontrado.")

    # Re-autenticar con la contraseña actual antes de permitir el cambio
    if supervisor_repo.autenticar(supervisor["usuario"], password_actual) is None:
        raise ValueError("La contraseña actual es incorrecta.")

    if len(password_nueva) < 6:
        raise ValueError("La nueva contraseña debe tener al menos 6 caracteres.")

    if password_nueva != confirmacion:
        raise ValueError("Las contraseñas nuevas no coinciden.")

    supervisor_repo.cambiar_password(supervisor_id, password_nueva)


# ─────────────────────────────────────────────────────────────────────────────
# CONSULTAS
# ─────────────────────────────────────────────────────────────────────────────

def obtener_supervisores() -> list[dict]:
    """
    Devuelve los datos públicos de los dos supervisores (sin contraseñas).
    Se usa en la pantalla de configuración.
    """
    return supervisor_repo.obtener_todos()
