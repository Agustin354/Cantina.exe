"""
Pantalla de inicio de sesión.

Es la primera pantalla que el supervisor ve después de la configuración
inicial.  Requiere usuario y contraseña para entrar al sistema.

No existe ninguna forma de saltear este login.  Si las credenciales
son incorrectas, se muestra el error y no se permite el acceso.
"""

import customtkinter as ctk

from config import (
    APP_TITULO, APP_VERSION,
    COLOR_SIDEBAR, COLOR_TEXTO, COLOR_MUTED,
    COLOR_PRIMARIO, COLOR_EXITO, COLOR_PELIGRO, COLOR_BORDE, COLOR_CARD,
)
from services.auth_service import iniciar_sesion


class LoginFrame(ctk.CTkFrame):
    """
    Frame de login.
    Se monta en la ventana principal y llama a 'on_login_exitoso'
    con el dict del supervisor cuando las credenciales son correctas.
    """

    def __init__(self, master, on_login_exitoso):
        super().__init__(master, fg_color="transparent")

        self._on_login_exitoso = on_login_exitoso

        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self._construir_panel_izquierdo()
        self._construir_panel_derecho()

    # ─────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN DEL LAYOUT
    # ─────────────────────────────────────────────────────────────

    def _construir_panel_izquierdo(self):
        """Panel de marca: nombre del sistema y versión."""
        panel = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, width=360, corner_radius=0)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_propagate(False)
        panel.grid_rowconfigure(1, weight=1)

        contenido = ctk.CTkFrame(panel, fg_color="transparent")
        contenido.place(relx=0.5, rely=0.4, anchor="center")

        ctk.CTkLabel(
            contenido,
            text=APP_TITULO,
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color="#FFFFFF",
            justify="left",
        ).pack(anchor="w")

        ctk.CTkLabel(
            contenido,
            text="Sistema de control de insumos\nde planta de producción.",
            font=ctk.CTkFont(size=13),
            text_color="#94A3B8",
            justify="left",
        ).pack(anchor="w", pady=(8, 0))

        ctk.CTkLabel(
            panel,
            text=f"v{APP_VERSION}",
            font=ctk.CTkFont(size=10),
            text_color="#52525B",
        ).place(relx=0.5, rely=0.96, anchor="center")

    def _construir_panel_derecho(self):
        """Panel de formulario: campos de usuario y contraseña."""
        panel = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=0)
        panel.grid(row=0, column=1, sticky="nsew")

        # Centrar el formulario dentro del panel
        formulario = ctk.CTkFrame(panel, fg_color="transparent")
        formulario.place(relx=0.5, rely=0.5, anchor="center")

        ctk.CTkLabel(
            formulario,
            text="Acceso al Sistema",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=0, sticky="w", pady=(0, 4))

        ctk.CTkLabel(
            formulario,
            text="Solo supervisores autorizados.",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_MUTED,
        ).grid(row=1, column=0, sticky="w", pady=(0, 32))

        # Campo usuario
        ctk.CTkLabel(
            formulario,
            text="Usuario",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_MUTED,
        ).grid(row=2, column=0, sticky="w", pady=(0, 4))

        self._entry_usuario = ctk.CTkEntry(
            formulario,
            width=360, height=44,
            placeholder_text="Nombre de usuario",
            font=ctk.CTkFont(size=13),
            border_color=COLOR_BORDE,
        )
        self._entry_usuario.grid(row=3, column=0, pady=(0, 16))

        # Campo contraseña
        ctk.CTkLabel(
            formulario,
            text="Contraseña",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_MUTED,
        ).grid(row=4, column=0, sticky="w", pady=(0, 4))

        self._entry_password = ctk.CTkEntry(
            formulario,
            width=360, height=44,
            show="●",
            placeholder_text="Contraseña",
            font=ctk.CTkFont(size=13),
            border_color=COLOR_BORDE,
        )
        self._entry_password.grid(row=5, column=0, pady=(0, 8))

        # Label de error (inicialmente vacío)
        self._label_error = ctk.CTkLabel(
            formulario,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_PELIGRO,
        )
        self._label_error.grid(row=6, column=0, pady=(0, 8))

        # Botón de ingreso
        ctk.CTkButton(
            formulario,
            text="Ingresar",
            command=self._intentar_login,
            fg_color=COLOR_PRIMARIO, hover_color="#334155",
            height=48, width=360,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8,
        ).grid(row=7, column=0)

        # Enter en el campo de contraseña también envía el formulario
        self._entry_password.bind("<Return>", lambda _: self._intentar_login())
        self._entry_usuario.bind("<Return>", lambda _: self._entry_password.focus())

        self._entry_usuario.focus()

    # ─────────────────────────────────────────────────────────────
    # LÓGICA DE LOGIN
    # ─────────────────────────────────────────────────────────────

    def _intentar_login(self):
        """
        Lee los campos, llama al service de autenticación y navega
        al frame principal si las credenciales son correctas.
        Limpia la contraseña y muestra el error si son incorrectas.
        """
        usuario  = self._entry_usuario.get()
        password = self._entry_password.get()

        try:
            supervisor = iniciar_sesion(usuario, password)
        except ValueError as error:
            self._label_error.configure(text=str(error))
            self._entry_password.delete(0, "end")
            self._entry_password.focus()
            return

        # Credenciales correctas: limpiar los campos antes de navegar
        # (por si el usuario vuelve al login con el botón "Salir")
        self._entry_usuario.delete(0, "end")
        self._entry_password.delete(0, "end")
        self._label_error.configure(text="")

        self._on_login_exitoso(supervisor)
