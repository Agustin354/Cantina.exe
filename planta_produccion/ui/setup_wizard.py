"""
Asistente de configuración inicial.

Se muestra UNA SOLA VEZ: la primera vez que se ejecuta la aplicación
cuando todavía no hay supervisores registrados.

El proceso tiene dos pasos:
  Paso 1 → Configurar Supervisor 1 (lado cantina).
  Paso 2 → Configurar Supervisor 2 (lado planta).

Cuando termina, llama al callback 'on_completado' para que App
cambie a la pantalla de login.
"""

import customtkinter as ctk
from tkinter import messagebox

from config import (
    COLOR_SIDEBAR, COLOR_TEXTO, COLOR_MUTED,
    COLOR_EXITO, COLOR_PELIGRO, COLOR_BORDE, COLOR_CARD,
)
from services.auth_service import registrar_supervisor


class SetupWizard(ctk.CTkFrame):
    """
    Frame de configuración inicial.
    Se monta en la ventana principal igual que LoginFrame y MainFrame.
    """

    def __init__(self, master, on_completado):
        super().__init__(master, fg_color="transparent")

        # Callback que se invoca cuando ambos supervisores quedan configurados
        self._on_completado = on_completado

        # Paso actual: 1 o 2
        self._paso_actual = 1

        self._construir_layout()

    # ─────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN DEL LAYOUT
    # ─────────────────────────────────────────────────────────────

    def _construir_layout(self):
        """Layout de dos columnas: panel informativo izquierdo + formulario derecho."""
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)

        self._construir_panel_izquierdo()
        self._construir_panel_derecho()

    def _construir_panel_izquierdo(self):
        """Panel oscuro con la explicación del proceso en lenguaje humano."""
        panel = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, width=360, corner_radius=0)
        panel.grid(row=0, column=0, sticky="nsew")
        panel.grid_propagate(False)
        panel.grid_rowconfigure(3, weight=1)

        ctk.CTkLabel(
            panel,
            text="Configuración\nInicial",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#FFFFFF",
            justify="left",
        ).grid(row=0, column=0, padx=36, pady=(60, 20), sticky="w")

        ctk.CTkLabel(
            panel,
            text=(
                "Este proceso se realiza una única vez.\n\n"
                "Vas a crear DOS cuentas de supervisor:\n\n"
                "  • Supervisor 1 — ubicado en la cantina\n"
                "  • Supervisor 2 — ubicado en la planta\n\n"
                "Solo estas dos personas podrán acceder\n"
                "al sistema y operar los insumos.\n\n"
                "Guardá las credenciales en un lugar\n"
                "seguro — no se pueden recuperar."
            ),
            font=ctk.CTkFont(size=13),
            text_color="#94A3B8",
            justify="left",
            wraplength=290,
        ).grid(row=1, column=0, padx=36, pady=(0, 20), sticky="w")

        # Indicador de progreso visual
        self._label_progreso = ctk.CTkLabel(
            panel,
            text="Paso 1 de 2",
            font=ctk.CTkFont(size=11),
            text_color="#64748B",
        )
        self._label_progreso.grid(row=2, column=0, padx=36, pady=(0, 20), sticky="w")

        barra_contenedor = ctk.CTkFrame(panel, fg_color="#27272A", height=6, corner_radius=3)
        barra_contenedor.grid(row=3, column=0, padx=36, pady=(0, 60), sticky="ew")

        self._barra_progreso = ctk.CTkProgressBar(
            panel, height=6, corner_radius=3, progress_color=COLOR_EXITO
        )
        self._barra_progreso.grid(row=3, column=0, padx=36, pady=(0, 60), sticky="ew")
        self._barra_progreso.set(0.5)  # Paso 1 de 2

    def _construir_panel_derecho(self):
        """Panel blanco/oscuro con el formulario de datos del supervisor."""
        self._panel_form = ctk.CTkFrame(self, fg_color=COLOR_CARD, corner_radius=0)
        self._panel_form.grid(row=0, column=1, sticky="nsew")
        self._panel_form.grid_rowconfigure(0, weight=1)
        self._panel_form.grid_columnconfigure(0, weight=1)

        self._renderizar_formulario()

    def _renderizar_formulario(self):
        """Limpia el panel derecho y lo repopula según el paso actual."""
        for widget in self._panel_form.winfo_children():
            widget.destroy()

        # Contenedor centrado
        centro = ctk.CTkFrame(self._panel_form, fg_color="transparent")
        centro.place(relx=0.5, rely=0.5, anchor="center")

        etiqueta_paso = (
            "Supervisor 1 — Lado Cantina"
            if self._paso_actual == 1
            else "Supervisor 2 — Lado Planta"
        )

        ctk.CTkLabel(
            centro,
            text=etiqueta_paso,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLOR_EXITO,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))

        ctk.CTkLabel(
            centro,
            text="Crear cuenta de supervisor",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=COLOR_TEXTO,
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(0, 32))

        # ── Campos del formulario ────────────────────────────────
        campos = [
            ("Nombre completo",  "e_nombre",  False, "Ej: Juan Carlos García"),
            ("Nombre de usuario","e_usuario",  False, "Ej: supervisor1"),
            ("Contraseña",       "e_password", True,  "Mínimo 6 caracteres"),
            ("Confirmar",        "e_confirm",  True,  "Repetir contraseña"),
        ]

        self._entradas: dict[str, ctk.CTkEntry] = {}

        for i, (etiqueta, nombre, oculto, placeholder) in enumerate(campos):
            ctk.CTkLabel(
                centro,
                text=etiqueta,
                font=ctk.CTkFont(size=12),
                text_color=COLOR_MUTED,
            ).grid(row=2 + i * 2, column=0, columnspan=2, sticky="w", pady=(8, 2))

            entry = ctk.CTkEntry(
                centro,
                width=360,
                height=42,
                show="●" if oculto else "",
                placeholder_text=placeholder,
                font=ctk.CTkFont(size=13),
                border_color=COLOR_BORDE,
            )
            entry.grid(row=3 + i * 2, column=0, columnspan=2, sticky="ew")
            self._entradas[nombre] = entry

        # ── Label de error ───────────────────────────────────────
        self._label_error = ctk.CTkLabel(
            centro,
            text="",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_PELIGRO,
            wraplength=360,
        )
        self._label_error.grid(row=11, column=0, columnspan=2, pady=(12, 0))

        # ── Botón continuar ──────────────────────────────────────
        texto_boton = (
            "Continuar al Paso 2 →"
            if self._paso_actual == 1
            else "Finalizar Configuracion"
        )
        ctk.CTkButton(
            centro,
            text=texto_boton,
            command=self._procesar_paso,
            fg_color=COLOR_EXITO, hover_color="#2D6646",
            height=48, width=360,
            font=ctk.CTkFont(size=14, weight="bold"),
            corner_radius=8,
        ).grid(row=12, column=0, columnspan=2, pady=(16, 0))

        # Focus automático en el primer campo
        self._entradas["e_nombre"].focus()

    # ─────────────────────────────────────────────────────────────
    # LÓGICA DE NAVEGACIÓN
    # ─────────────────────────────────────────────────────────────

    def _procesar_paso(self):
        """Lee el formulario, valida y avanza al paso siguiente o finaliza."""
        nombre   = self._entradas["e_nombre"].get()
        usuario  = self._entradas["e_usuario"].get()
        password = self._entradas["e_password"].get()
        confirm  = self._entradas["e_confirm"].get()

        try:
            registrar_supervisor(
                slot           = self._paso_actual,
                nombre_completo = nombre,
                usuario        = usuario,
                password       = password,
                confirmacion   = confirm,
            )
        except ValueError as error:
            self._label_error.configure(text=str(error))
            return

        if self._paso_actual == 1:
            # Avanzar al paso 2
            self._paso_actual = 2
            self._label_progreso.configure(text="Paso 2 de 2")
            self._barra_progreso.set(1.0)
            self._renderizar_formulario()
        else:
            # Configuración completa
            messagebox.showinfo(
                "Configuración completa",
                "Los dos supervisores quedaron registrados.\n\n"
                "A partir de ahora, el sistema pedirá usuario y\n"
                "contraseña cada vez que se inicie la aplicación.",
            )
            self._on_completado()
