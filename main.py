import sys
import customtkinter as ctk
from database import init_db
from config import APP_TITLE
from ui.login_frame import LoginFrame
from ui.ventas_frame import VentasFrame
from ui.produccion_frame import ProduccionFrame


ctk.set_appearance_mode("light")
ctk.set_default_color_theme("blue")


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("1280x780")
        self.minsize(900, 600)
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._frame_actual = None
        self._mostrar_login()

    # ── Navegación ──────────────────────────────────────────────

    def _limpiar(self):
        if self._frame_actual:
            self._frame_actual.destroy()
            self._frame_actual = None

    def _mostrar_login(self):
        self._limpiar()
        frame = LoginFrame(self, on_login_success=self._on_login)
        frame.grid(row=0, column=0, sticky="nsew")
        self._frame_actual = frame

    def _on_login(self, usuario: str, role: str):
        self._limpiar()
        if role == "ventas":
            frame = VentasFrame(self, usuario=usuario, on_logout=self._mostrar_login)
        else:
            frame = ProduccionFrame(self, usuario=usuario, on_logout=self._mostrar_login)
        frame.grid(row=0, column=0, sticky="nsew")
        self._frame_actual = frame


def main():
    init_db()
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
