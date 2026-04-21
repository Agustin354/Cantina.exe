import customtkinter as ctk
from config import USUARIOS, APP_TITLE, COLOR_PRIMARY, COLOR_DANGER


class LoginFrame(ctk.CTkFrame):
    """Pantalla de inicio de sesión."""

    def __init__(self, master, on_login_success):
        super().__init__(master, fg_color="#18181B")
        self._on_login_success = on_login_success
        self._build()

    def _build(self):
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Tarjeta central
        card = ctk.CTkFrame(self, fg_color=("#FFFFFF", "#1E1E2E"), corner_radius=16,
                            width=380, height=420)
        card.grid(row=1, column=0, padx=20, pady=20)
        card.grid_propagate(False)
        card.grid_rowconfigure((0,1,2,3,4,5,6), weight=1)
        card.grid_columnconfigure(0, weight=1)

        # Título
        ctk.CTkLabel(
            card, text=APP_TITLE,
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
        ).grid(row=0, column=0, pady=(30, 4))

        ctk.CTkLabel(
            card, text="Sistema de Cantina",
            font=ctk.CTkFont(size=14),
            text_color="#64748B",
        ).grid(row=1, column=0, pady=(0, 20))

        # Usuario
        ctk.CTkLabel(card, text="Usuario", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=("#374151", "#E2E8F0"), anchor="w").grid(
            row=2, column=0, padx=40, sticky="w"
        )
        self._usuario_var = ctk.StringVar(value="Ventas")
        usuario_menu = ctk.CTkOptionMenu(
            card,
            values=list(USUARIOS.keys()),
            variable=self._usuario_var,
            fg_color=("#F1F5F9", "#2B2B3B"),
            button_color=COLOR_PRIMARY,
            button_hover_color="#334155",
            text_color=("#0F172A", "#F1F5F9"),
            font=ctk.CTkFont(size=13),
            height=40,
        )
        usuario_menu.grid(row=3, column=0, padx=40, pady=(4, 12), sticky="ew")

        # Contraseña
        ctk.CTkLabel(card, text="Contrasena", font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=("#374151", "#E2E8F0"), anchor="w").grid(
            row=4, column=0, padx=40, sticky="w"
        )
        self._pass_entry = ctk.CTkEntry(
            card, placeholder_text="Contrasena",
            show="*", height=40,
            fg_color=("#F1F5F9", "#2B2B3B"), border_color=("#CBD5E1", "#475569"),
            text_color=("#0F172A", "#F1F5F9"),
            font=ctk.CTkFont(size=13),
        )
        self._pass_entry.grid(row=5, column=0, padx=40, pady=(4, 8), sticky="ew")
        self._pass_entry.bind("<Return>", lambda _: self._login())

        # Mensaje de error
        self._error_label = ctk.CTkLabel(
            card, text="", text_color=COLOR_DANGER,
            font=ctk.CTkFont(size=12),
        )
        self._error_label.grid(row=6, column=0, pady=(0, 4))

        # Botón ingresar
        ctk.CTkButton(
            card, text="Ingresar",
            command=self._login,
            fg_color=COLOR_PRIMARY,
            hover_color="#334155",
            height=44,
            font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=7, column=0, padx=40, pady=(0, 30), sticky="ew")

    def _login(self):
        usuario  = self._usuario_var.get()
        password = self._pass_entry.get()

        info = USUARIOS.get(usuario)
        if info and info["password"] == password:
            self._error_label.configure(text="")
            self._on_login_success(usuario, info["role"])
        else:
            self._error_label.configure(text="Contrasena incorrecta")
            self._pass_entry.delete(0, "end")
