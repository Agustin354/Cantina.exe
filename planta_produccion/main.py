"""
Punto de entrada del sistema Planta de Produccion.

Este archivo hace exactamente tres cosas y nada más:
  1. Inicializa la base de datos.
  2. Crea la ventana principal (App).
  3. Arranca el loop de eventos de Tkinter.

La lógica de navegación (qué pantalla mostrar) vive en App.
La lógica de negocio vive en services/.
El acceso a datos vive en repositories/.
La interfaz vive en ui/.

Para compilar a .exe:
    python -m pyinstaller planta.spec
"""

import customtkinter as ctk

from config import APP_TITULO, APP_VERSION, VENTANA_SIZE, VENTANA_MIN
from database import inicializar_base_de_datos
from services.auth_service import es_primera_ejecucion
from ui.setup_wizard import SetupWizard
from ui.login_frame import LoginFrame
from ui.insumos_frame import InsumosFrame


class App(ctk.CTk):
    """
    Ventana principal de la aplicación.

    Actúa como contenedor y controlador de navegación:
    intercambia frames según el estado de la sesión.

    Estados posibles:
      primera_ejecucion → SetupWizard
      sin_sesion        → LoginFrame
      con_sesion        → InsumosFrame
    """

    def __init__(self):
        super().__init__()

        self.title(f"{APP_TITULO}  —  v{APP_VERSION}")
        self.geometry(VENTANA_SIZE)
        self.minsize(*VENTANA_MIN)

        # El frame activo ocupa toda la ventana
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._frame_activo = None

        # Decidir qué pantalla mostrar al arrancar
        if es_primera_ejecucion():
            self._mostrar_setup()
        else:
            self._mostrar_login()

    # ─────────────────────────────────────────────────────────────
    # NAVEGACIÓN
    # ─────────────────────────────────────────────────────────────

    def _limpiar(self):
        """Destruye el frame activo antes de montar uno nuevo."""
        if self._frame_activo is not None:
            self._frame_activo.destroy()
            self._frame_activo = None

    def _mostrar_setup(self):
        """Muestra el asistente de configuración inicial (primera vez)."""
        self._limpiar()
        frame = SetupWizard(self, on_completado=self._mostrar_login)
        frame.grid(row=0, column=0, sticky="nsew")
        self._frame_activo = frame

    def _mostrar_login(self):
        """Muestra la pantalla de inicio de sesión."""
        self._limpiar()
        frame = LoginFrame(self, on_login_exitoso=self._on_sesion_iniciada)
        frame.grid(row=0, column=0, sticky="nsew")
        self._frame_activo = frame

    def _on_sesion_iniciada(self, supervisor: dict):
        """
        Callback invocado por LoginFrame cuando el login es exitoso.
        Reemplaza el LoginFrame por la pantalla principal.

        Args:
            supervisor: Dict con los datos del supervisor autenticado.
        """
        self._limpiar()
        frame = InsumosFrame(
            self,
            supervisor = supervisor,
            on_logout  = self._mostrar_login,
        )
        frame.grid(row=0, column=0, sticky="nsew")
        self._frame_activo = frame


# ─────────────────────────────────────────────────────────────────────────────
# ARRANQUE
# ─────────────────────────────────────────────────────────────────────────────

def main():
    """
    Función principal.  PyInstaller y los scripts de arranque llaman a esta.
    """
    # Modo claro por defecto; el usuario puede cambiarlo desde la topbar
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    inicializar_base_de_datos()

    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
