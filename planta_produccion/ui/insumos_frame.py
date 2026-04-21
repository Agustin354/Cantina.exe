"""
Pantalla principal de gestión de insumos.

Es el corazón de la interfaz.  Tiene tres pestañas:

  Insumos      Lista completa con acciones sobre cada insumo.
  Movimientos  Historial global de auditoría (todas las operaciones).
  Mi Cuenta    Cambiar contraseña y ver datos del supervisor activo.

Todas las acciones modifican datos (cargar, descontar, ajustar, etc.).
El supervisor ya está autenticado desde LoginFrame — no se pide
contraseña de nuevo para cada operación.
"""

import customtkinter as ctk
from tkinter import messagebox

from config import (
    APP_TITULO,
    COLOR_SIDEBAR, COLOR_FONDO, COLOR_CARD, COLOR_CARD_ALT,
    COLOR_BORDE, COLOR_TEXTO, COLOR_MUTED,
    COLOR_PRIMARIO, COLOR_EXITO, COLOR_PELIGRO, COLOR_ALERTA, COLOR_INFO,
    COLOR_POR_MOVIMIENTO, UNIDADES,
)
from services import insumo_service, auth_service


class InsumosFrame(ctk.CTkFrame):
    """
    Frame principal post-login.
    Recibe el dict del supervisor activo y el callback de logout.
    """

    def __init__(self, master, supervisor: dict, on_logout):
        super().__init__(master, fg_color=COLOR_FONDO)

        self._supervisor = supervisor   # dict con id, nombre_completo, usuario
        self._on_logout  = on_logout

        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)

        self._construir_topbar()
        self._construir_cuerpo()

    # ─────────────────────────────────────────────────────────────
    # TOPBAR
    # ─────────────────────────────────────────────────────────────

    def _construir_topbar(self):
        """Barra fija superior con nombre de la app, supervisor activo y controles."""
        bar = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, height=56, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text=APP_TITULO.upper(),
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, padx=20, pady=10)

        ctk.CTkLabel(
            bar,
            text=f"  {self._supervisor['nombre_completo']}  |  "
                 f"@{self._supervisor['usuario']}",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).grid(row=0, column=1, padx=10, sticky="w")

        self._btn_modo = ctk.CTkButton(
            bar, text="Modo Oscuro",
            command=self._alternar_modo,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=110,
            font=ctk.CTkFont(size=12),
        )
        self._btn_modo.grid(row=0, column=2, padx=6)

        ctk.CTkButton(
            bar, text="Cerrar Sesion",
            command=self._on_logout,
            fg_color=COLOR_PELIGRO, hover_color="#8B2020",
            height=32, width=110,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=3, padx=(0, 16))

    # ─────────────────────────────────────────────────────────────
    # CUERPO PRINCIPAL (TABS)
    # ─────────────────────────────────────────────────────────────

    def _construir_cuerpo(self):
        """Crea el CTkTabview con las tres pestañas del sistema."""
        tabs = ctk.CTkTabview(self)
        tabs.grid(row=1, column=0, sticky="nsew", padx=10, pady=10)

        tabs.add("Insumos")
        tabs.add("Movimientos")
        tabs.add("Mi Cuenta")

        self._construir_tab_insumos(tabs.tab("Insumos"))
        self._construir_tab_movimientos(tabs.tab("Movimientos"))
        self._construir_tab_cuenta(tabs.tab("Mi Cuenta"))

    def _alternar_modo(self):
        """Cambia entre modo claro y oscuro."""
        nuevo = "Dark" if ctk.get_appearance_mode() == "Light" else "Light"
        ctk.set_appearance_mode(nuevo)
        self._btn_modo.configure(
            text="Modo Claro" if nuevo == "Dark" else "Modo Oscuro"
        )

    # ─────────────────────────────────────────────────────────────
    # TAB: INSUMOS
    # ─────────────────────────────────────────────────────────────

    def _construir_tab_insumos(self, parent):
        """
        Pestaña principal de gestión de insumos.
        Estructura: barra de herramientas arriba + lista scrollable abajo.
        """
        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # ── Barra de herramientas ────────────────────────────────
        barra = ctk.CTkFrame(parent, fg_color="transparent")
        barra.grid(row=0, column=0, sticky="ew", padx=2, pady=(4, 8))
        barra.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            barra,
            text="Gestión de Insumos",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLOR_TEXTO,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            barra,
            text="Todas las operaciones quedan registradas en el historial.",
            font=ctk.CTkFont(size=10),
            text_color=COLOR_MUTED,
        ).grid(row=1, column=0, sticky="w")

        ctk.CTkButton(
            barra,
            text="+ Nuevo Insumo",
            command=self._dialogo_nuevo_insumo,
            fg_color=COLOR_EXITO, hover_color="#2D6646",
            height=36, width=140,
            font=ctk.CTkFont(size=12, weight="bold"),
            corner_radius=8,
        ).grid(row=0, column=1, rowspan=2, padx=(12, 0))

        # ── Lista scrollable ─────────────────────────────────────
        self._scroll_insumos = ctk.CTkScrollableFrame(
            parent,
            fg_color=("#F1F5F9", "#0F172A"),
            label_text="",
        )
        self._scroll_insumos.grid(row=1, column=0, sticky="nsew")
        self._scroll_insumos.grid_columnconfigure(0, weight=1)

        self._refrescar_lista_insumos()

    def _refrescar_lista_insumos(self):
        """Limpia y repopula la lista de insumos desde la base de datos."""
        for widget in self._scroll_insumos.winfo_children():
            widget.destroy()

        insumos = insumo_service.listar_insumos(solo_activos=False)

        if not insumos:
            ctk.CTkLabel(
                self._scroll_insumos,
                text="Sin insumos registrados.\nUsá '+ Nuevo Insumo' para agregar el primero.",
                text_color=COLOR_MUTED,
                font=ctk.CTkFont(size=12),
                justify="center",
            ).pack(pady=48)
            return

        # Encabezados de columna
        self._fila_encabezado(self._scroll_insumos)

        # Una tarjeta por insumo
        for insumo in insumos:
            self._tarjeta_insumo(self._scroll_insumos, insumo)

    def _fila_encabezado(self, parent):
        """Encabezados de la tabla de insumos."""
        hdr = ctk.CTkFrame(parent, fg_color="transparent")
        hdr.pack(fill="x", padx=6, pady=(6, 2))

        columnas = [
            ("Insumo",     0,   "w"),
            ("Stock",      90,  "center"),
            ("Unidad",     70,  "center"),
            ("Minimo",     70,  "center"),
            ("Estado",     70,  "center"),
            ("Operaciones", 300, "center"),
        ]

        for texto, ancho, anchor in columnas:
            ctk.CTkLabel(
                hdr,
                text=texto,
                font=ctk.CTkFont(size=10, weight="bold"),
                text_color=COLOR_MUTED,
                width=ancho if ancho else 0,
                anchor=anchor,
            ).pack(side="left", padx=6 if ancho else 0, fill="x" if ancho == 0 else None,
                   expand=(ancho == 0))

    def _tarjeta_insumo(self, parent, insumo: dict):
        """
        Renderiza una fila con toda la información y acciones de un insumo.

        La fila se colorea de rojo si el stock está por debajo del mínimo
        configurado (y el mínimo es > 0).
        """
        activo     = bool(insumo["activo"])
        bajo_stock = (
            insumo["stock_minimo"] > 0
            and insumo["stock_actual"] <= insumo["stock_minimo"]
            and activo
        )

        # Color de fondo según estado
        if not activo:
            color_fondo = ("#F1F5F9", "#1A1A2E")
            opacidad    = COLOR_MUTED
        elif bajo_stock:
            color_fondo = ("#FFF1F1", "#2D1515")
            opacidad    = COLOR_PELIGRO
        else:
            color_fondo = COLOR_CARD

            opacidad    = None

        fila = ctk.CTkFrame(
            parent,
            fg_color=color_fondo,
            corner_radius=8,
            border_width=1,
            border_color=COLOR_BORDE if not bajo_stock else (COLOR_PELIGRO, COLOR_PELIGRO),
        )
        fila.pack(fill="x", padx=6, pady=3)

        # ── Nombre e indicador de baja ───────────────────────────
        nombre_text = insumo["nombre"]
        if not activo:
            nombre_text += "  [BAJA]"

        ctk.CTkLabel(
            fila,
            text=nombre_text,
            font=ctk.CTkFont(size=12, weight="bold" if activo else "normal"),
            text_color=COLOR_TEXTO if activo else COLOR_MUTED,
            anchor="w",
        ).pack(side="left", padx=12, pady=10, fill="x", expand=True)

        # ── Stock actual ─────────────────────────────────────────
        color_stock = COLOR_PELIGRO if bajo_stock else (COLOR_EXITO if insumo["stock_actual"] > 0 else COLOR_MUTED)
        ctk.CTkLabel(
            fila,
            text=f"{insumo['stock_actual']:g}",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=color_stock,
            width=90,
        ).pack(side="left", padx=4)

        # ── Unidad ───────────────────────────────────────────────
        ctk.CTkLabel(
            fila,
            text=insumo["unidad"],
            font=ctk.CTkFont(size=11),
            text_color=COLOR_MUTED,
            width=70,
        ).pack(side="left", padx=4)

        # ── Stock mínimo ─────────────────────────────────────────
        minimo_txt = f"{insumo['stock_minimo']:g}" if insumo["stock_minimo"] > 0 else "—"
        ctk.CTkLabel(
            fila,
            text=minimo_txt,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_MUTED,
            width=70,
        ).pack(side="left", padx=4)

        # ── Estado ───────────────────────────────────────────────
        ctk.CTkLabel(
            fila,
            text="Activo" if activo else "Baja",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_EXITO if activo else COLOR_MUTED,
            width=70,
        ).pack(side="left", padx=4)

        # ── Botones de operación ─────────────────────────────────
        acc = ctk.CTkFrame(fila, fg_color="transparent")
        acc.pack(side="right", padx=8, pady=6)

        if activo:
            ctk.CTkButton(
                acc, text="Cargar", width=72, height=30,
                fg_color=COLOR_EXITO, hover_color="#2D6646",
                font=ctk.CTkFont(size=10, weight="bold"),
                command=lambda i=insumo: self._dialogo_cargar(i),
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                acc, text="Descontar", width=80, height=30,
                fg_color=COLOR_INFO, hover_color="#0A5A8A",
                font=ctk.CTkFont(size=10, weight="bold"),
                command=lambda i=insumo: self._dialogo_descontar(i),
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                acc, text="Ajustar", width=70, height=30,
                fg_color=COLOR_ALERTA, hover_color="#6B5010",
                font=ctk.CTkFont(size=10, weight="bold"),
                command=lambda i=insumo: self._dialogo_ajustar(i),
            ).pack(side="left", padx=2)

            ctk.CTkButton(
                acc, text="Dar de Baja", width=90, height=30,
                fg_color=COLOR_PELIGRO, hover_color="#8B2020",
                font=ctk.CTkFont(size=10, weight="bold"),
                command=lambda i=insumo: self._confirmar_baja(i),
            ).pack(side="left", padx=2)
        else:
            ctk.CTkButton(
                acc, text="Reactivar", width=88, height=30,
                fg_color=COLOR_PRIMARIO, hover_color="#334155",
                font=ctk.CTkFont(size=10, weight="bold"),
                command=lambda i=insumo: self._confirmar_reactivar(i),
            ).pack(side="left", padx=2)

        ctk.CTkButton(
            acc, text="Historial", width=76, height=30,
            fg_color="#374151", hover_color="#4B5563",
            font=ctk.CTkFont(size=10),
            command=lambda i=insumo: self._ver_historial(i),
        ).pack(side="left", padx=2)

    # ─────────────────────────────────────────────────────────────
    # DIÁLOGOS DE OPERACIÓN
    # ─────────────────────────────────────────────────────────────

    def _dialogo_nuevo_insumo(self):
        """Formulario para registrar un nuevo insumo."""
        win = self._crear_ventana("Nuevo Insumo", "440x460")

        ctk.CTkLabel(win, text="Registrar Nuevo Insumo",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=COLOR_TEXTO).pack(pady=(24, 20))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=28)
        frm.grid_columnconfigure(1, weight=1)

        # Definición de campos: (etiqueta, atributo, tipo, opciones_si_combobox)
        e_nombre = self._campo_formulario(frm, 0, "Nombre del insumo:", placeholder="Ej: Harina 000")
        e_desc   = self._campo_formulario(frm, 1, "Descripcion:", placeholder="Opcional")
        e_stock  = self._campo_formulario(frm, 2, "Stock inicial:", placeholder="Ej: 10")
        e_minimo = self._campo_formulario(frm, 3, "Stock minimo:", placeholder="0 = sin minimo")

        ctk.CTkLabel(frm, text="Unidad:", font=ctk.CTkFont(size=12),
                     text_color=COLOR_MUTED).grid(row=4, column=0, sticky="w", pady=8)
        unidad_var = ctk.StringVar(value="kg")
        ctk.CTkOptionMenu(frm, values=UNIDADES, variable=unidad_var,
                          height=38).grid(row=4, column=1, sticky="ew", padx=(8, 0))

        lbl_error = self._label_error(win)

        def _guardar():
            try:
                insumo_service.crear_insumo(
                    nombre        = e_nombre.get(),
                    descripcion   = e_desc.get(),
                    unidad        = unidad_var.get(),
                    stock_inicial = float(e_stock.get() or "0"),
                    stock_minimo  = float(e_minimo.get() or "0"),
                    supervisor_id = self._supervisor["id"],
                )
                self._refrescar_lista_insumos()
                win.destroy()
            except (ValueError, Exception) as err:
                lbl_error.configure(text=str(err))

        self._boton_confirmar(win, "Guardar Insumo", _guardar, COLOR_EXITO)
        self._boton_cancelar(win, win.destroy)
        e_nombre.focus()

    def _dialogo_cargar(self, insumo: dict):
        """Formulario para sumar stock a un insumo."""
        win = self._crear_ventana("Cargar Stock", "400x300")

        ctk.CTkLabel(win, text=f"Cargar stock — {insumo['nombre']}",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLOR_TEXTO, wraplength=340).pack(pady=(20, 4))
        ctk.CTkLabel(win, text=f"Stock actual: {insumo['stock_actual']:g} {insumo['unidad']}",
                     font=ctk.CTkFont(size=11), text_color=COLOR_MUTED).pack(pady=(0, 16))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=24)
        frm.grid_columnconfigure(1, weight=1)

        e_cant  = self._campo_formulario(frm, 0, "Cantidad a agregar:", placeholder=f"En {insumo['unidad']}")
        e_motivo = self._campo_formulario(frm, 1, "Motivo:", placeholder="Ej: Compra del dia")

        lbl_error = self._label_error(win)

        def _confirmar():
            try:
                insumo_service.cargar_stock(
                    insumo_id    = insumo["id"],
                    cantidad     = float(e_cant.get()),
                    motivo       = e_motivo.get(),
                    supervisor_id = self._supervisor["id"],
                )
                self._refrescar_lista_insumos()
                win.destroy()
            except (ValueError, Exception) as err:
                lbl_error.configure(text=str(err))

        e_cant.bind("<Return>", lambda _: _confirmar())
        self._boton_confirmar(win, "Confirmar Carga", _confirmar, COLOR_EXITO)
        self._boton_cancelar(win, win.destroy)
        e_cant.focus()

    def _dialogo_descontar(self, insumo: dict):
        """Formulario para restar stock a un insumo."""
        win = self._crear_ventana("Descontar Stock", "400x300")

        ctk.CTkLabel(win, text=f"Descontar stock — {insumo['nombre']}",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLOR_TEXTO, wraplength=340).pack(pady=(20, 4))
        ctk.CTkLabel(win, text=f"Stock actual: {insumo['stock_actual']:g} {insumo['unidad']}",
                     font=ctk.CTkFont(size=11), text_color=COLOR_MUTED).pack(pady=(0, 16))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=24)
        frm.grid_columnconfigure(1, weight=1)

        e_cant   = self._campo_formulario(frm, 0, "Cantidad a descontar:", placeholder=f"En {insumo['unidad']}")
        e_motivo = self._campo_formulario(frm, 1, "Motivo (requerido):", placeholder="Ej: Uso turno manana")

        lbl_error = self._label_error(win)

        def _confirmar():
            try:
                insumo_service.descontar_stock(
                    insumo_id    = insumo["id"],
                    cantidad     = float(e_cant.get()),
                    motivo       = e_motivo.get(),
                    supervisor_id = self._supervisor["id"],
                )
                self._refrescar_lista_insumos()
                win.destroy()
            except (ValueError, Exception) as err:
                lbl_error.configure(text=str(err))

        e_cant.bind("<Return>", lambda _: _confirmar())
        self._boton_confirmar(win, "Confirmar Descuento", _confirmar, COLOR_INFO)
        self._boton_cancelar(win, win.destroy)
        e_cant.focus()

    def _dialogo_ajustar(self, insumo: dict):
        """Formulario para fijar el stock a un valor exacto (conteo físico)."""
        win = self._crear_ventana("Ajustar Stock", "400x320")

        ctk.CTkLabel(win, text=f"Ajustar stock — {insumo['nombre']}",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLOR_TEXTO, wraplength=340).pack(pady=(20, 4))
        ctk.CTkLabel(win,
                     text=f"Stock en sistema: {insumo['stock_actual']:g} {insumo['unidad']}\n"
                          "Usá esta opción solo para correcciones por conteo físico.",
                     font=ctk.CTkFont(size=11), text_color=COLOR_MUTED,
                     justify="center").pack(pady=(0, 16))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=24)
        frm.grid_columnconfigure(1, weight=1)

        e_stock  = self._campo_formulario(frm, 0, "Stock real:", placeholder="Valor del conteo fisico")
        e_motivo = self._campo_formulario(frm, 1, "Motivo:", placeholder="Ej: Conteo fisico semanal")

        lbl_error = self._label_error(win)

        def _confirmar():
            try:
                insumo_service.ajustar_stock(
                    insumo_id    = insumo["id"],
                    stock_nuevo  = float(e_stock.get()),
                    motivo       = e_motivo.get(),
                    supervisor_id = self._supervisor["id"],
                )
                self._refrescar_lista_insumos()
                win.destroy()
            except (ValueError, Exception) as err:
                lbl_error.configure(text=str(err))

        self._boton_confirmar(win, "Guardar Ajuste", _confirmar, COLOR_ALERTA)
        self._boton_cancelar(win, win.destroy)
        e_stock.focus()

    def _confirmar_baja(self, insumo: dict):
        """Diálogo de confirmación antes de dar de baja un insumo."""
        win = self._crear_ventana("Dar de Baja", "400x280")

        ctk.CTkLabel(win, text="Dar de Baja",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=COLOR_PELIGRO).pack(pady=(24, 8))

        ctk.CTkLabel(win,
                     text=f"¿Dar de baja '{insumo['nombre']}'?\n\n"
                          "El insumo quedará inactivo pero su historial\n"
                          "se conserva completo. Podés reactivarlo después.",
                     font=ctk.CTkFont(size=12),
                     text_color=COLOR_MUTED,
                     justify="center").pack(pady=(0, 16))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=24)
        frm.grid_columnconfigure(1, weight=1)
        e_motivo = self._campo_formulario(frm, 0, "Motivo:", placeholder="Por que se da de baja")

        lbl_error = self._label_error(win)

        def _confirmar():
            try:
                insumo_service.dar_de_baja(
                    insumo_id    = insumo["id"],
                    motivo       = e_motivo.get(),
                    supervisor_id = self._supervisor["id"],
                )
                self._refrescar_lista_insumos()
                win.destroy()
            except (ValueError, Exception) as err:
                lbl_error.configure(text=str(err))

        self._boton_confirmar(win, "Confirmar Baja", _confirmar, COLOR_PELIGRO)
        self._boton_cancelar(win, win.destroy)

    def _confirmar_reactivar(self, insumo: dict):
        """Reactiva un insumo dado de baja tras confirmación."""
        if not messagebox.askyesno(
            "Reactivar insumo",
            f"¿Reactivar '{insumo['nombre']}'?\n"
            "Volverá a aparecer como activo en la lista.",
        ):
            return

        try:
            insumo_service.reactivar(
                insumo_id    = insumo["id"],
                supervisor_id = self._supervisor["id"],
            )
            self._refrescar_lista_insumos()
        except ValueError as err:
            messagebox.showerror("Error", str(err))

    def _ver_historial(self, insumo: dict):
        """Ventana con el historial completo de movimientos de un insumo."""
        win = self._crear_ventana(f"Historial — {insumo['nombre']}", "620x460")

        ctk.CTkLabel(win,
                     text=f"Historial de movimientos: {insumo['nombre']}",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=COLOR_TEXTO).pack(pady=(16, 8))

        scroll = ctk.CTkScrollableFrame(win, fg_color=("#F8FAFC", "#1E1E2E"))
        scroll.pack(fill="both", expand=True, padx=16, pady=(0, 16))

        movimientos = insumo_service.historial_insumo(insumo["id"])

        if not movimientos:
            ctk.CTkLabel(scroll, text="Sin movimientos registrados.",
                         text_color=COLOR_MUTED).pack(pady=20)
            return

        for mv in movimientos:
            self._fila_movimiento(scroll, mv, mostrar_insumo=False)

    # ─────────────────────────────────────────────────────────────
    # TAB: MOVIMIENTOS (AUDITORÍA GLOBAL)
    # ─────────────────────────────────────────────────────────────

    def _construir_tab_movimientos(self, parent):
        """
        Pestaña de auditoría: muestra los últimos 100 movimientos de todos
        los insumos en orden cronológico inverso (más reciente primero).
        """
        parent.grid_rowconfigure(1, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # Encabezado y botón de actualizar
        top = ctk.CTkFrame(parent, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=2, pady=(4, 8))
        top.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(top, text="Historial Global de Operaciones",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=COLOR_TEXTO).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(top,
                     text="Registro inmutable de todas las acciones realizadas sobre los insumos.",
                     font=ctk.CTkFont(size=10), text_color=COLOR_MUTED).grid(row=1, column=0, sticky="w")

        ctk.CTkButton(
            top, text="Actualizar",
            command=self._refrescar_movimientos,
            fg_color=COLOR_PRIMARIO, hover_color="#334155",
            height=34, width=100,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=1, rowspan=2, padx=(12, 0))

        self._scroll_movimientos = ctk.CTkScrollableFrame(
            parent, fg_color=("#F1F5F9", "#0F172A"), label_text=""
        )
        self._scroll_movimientos.grid(row=1, column=0, sticky="nsew")
        self._scroll_movimientos.grid_columnconfigure(0, weight=1)

        self._refrescar_movimientos()

    def _refrescar_movimientos(self):
        """Recarga el historial global desde la base de datos."""
        for widget in self._scroll_movimientos.winfo_children():
            widget.destroy()

        movimientos = insumo_service.historial_global(limite=100)

        if not movimientos:
            ctk.CTkLabel(self._scroll_movimientos,
                         text="Sin movimientos registrados aun.",
                         text_color=COLOR_MUTED,
                         font=ctk.CTkFont(size=12)).pack(pady=48)
            return

        for mv in movimientos:
            self._fila_movimiento(self._scroll_movimientos, mv, mostrar_insumo=True)

    def _fila_movimiento(self, parent, mv: dict, mostrar_insumo: bool):
        """
        Renderiza una fila del historial de movimientos.
        Si mostrar_insumo=True, incluye el nombre del insumo (para la vista global).
        """
        fila = ctk.CTkFrame(
            parent,
            fg_color=COLOR_CARD,
            corner_radius=6,
            border_width=1,
            border_color=COLOR_BORDE,
        )
        fila.pack(fill="x", padx=6, pady=2)

        color_tipo = COLOR_POR_MOVIMIENTO.get(mv["tipo"], COLOR_MUTED)

        # Timestamp formateado (quita la parte de microsegundos)
        ts = mv["timestamp"][:16].replace("T", "  ")

        ctk.CTkLabel(fila, text=ts, font=ctk.CTkFont(size=10),
                     text_color=COLOR_MUTED, width=120).pack(side="left", padx=8, pady=8)

        ctk.CTkLabel(fila, text=mv["tipo"], font=ctk.CTkFont(size=10, weight="bold"),
                     text_color=color_tipo, width=100).pack(side="left", padx=4)

        if mostrar_insumo:
            ctk.CTkLabel(fila, text=mv.get("insumo_nombre", ""),
                         font=ctk.CTkFont(size=11), anchor="w").pack(
                side="left", padx=4, fill="x", expand=True)

        ctk.CTkLabel(
            fila,
            text=f"{mv['stock_anterior']:g} → {mv['stock_nuevo']:g} {mv.get('insumo_unidad', '')}",
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXTO,
            width=160,
        ).pack(side="left", padx=8)

        ctk.CTkLabel(fila, text=mv.get("supervisor_nombre", ""),
                     font=ctk.CTkFont(size=10), text_color=COLOR_MUTED,
                     width=120).pack(side="left", padx=4)

        if mv.get("motivo"):
            ctk.CTkLabel(fila, text=mv["motivo"],
                         font=ctk.CTkFont(size=10), text_color=COLOR_MUTED,
                         anchor="w", wraplength=200).pack(side="left", padx=8)

    # ─────────────────────────────────────────────────────────────
    # TAB: MI CUENTA
    # ─────────────────────────────────────────────────────────────

    def _construir_tab_cuenta(self, parent):
        """
        Pestaña personal: muestra los datos del supervisor activo y
        permite cambiar su contraseña.
        """
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        contenedor = ctk.CTkFrame(parent, fg_color="transparent")
        contenedor.place(relx=0.5, rely=0.3, anchor="center")

        ctk.CTkLabel(contenedor, text="Mi Cuenta",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=COLOR_TEXTO).pack(pady=(0, 4))

        # Datos del supervisor activo
        info = ctk.CTkFrame(contenedor, fg_color=COLOR_CARD,
                            corner_radius=10, border_width=1, border_color=COLOR_BORDE)
        info.pack(pady=16, fill="x")

        datos = [
            ("Nombre completo",  self._supervisor["nombre_completo"]),
            ("Usuario",          self._supervisor["usuario"]),
            ("Slot",             f"Supervisor {self._supervisor['id']}"),
            ("Ultimo acceso",    (self._supervisor.get("ultimo_acceso") or "—")[:16].replace("T", "  ")),
        ]
        for etiqueta, valor in datos:
            fila = ctk.CTkFrame(info, fg_color="transparent")
            fila.pack(fill="x", padx=16, pady=4)
            ctk.CTkLabel(fila, text=etiqueta + ":", font=ctk.CTkFont(size=11),
                         text_color=COLOR_MUTED, width=130, anchor="w").pack(side="left")
            ctk.CTkLabel(fila, text=valor, font=ctk.CTkFont(size=12, weight="bold"),
                         text_color=COLOR_TEXTO, anchor="w").pack(side="left")

        # Botón para cambiar contraseña
        ctk.CTkButton(
            contenedor,
            text="Cambiar Contrasena",
            command=self._dialogo_cambiar_password,
            fg_color=COLOR_PRIMARIO, hover_color="#334155",
            height=40, width=240,
            font=ctk.CTkFont(size=12),
            corner_radius=8,
        ).pack(pady=(8, 0))

    def _dialogo_cambiar_password(self):
        """Formulario para cambiar la contraseña del supervisor activo."""
        win = self._crear_ventana("Cambiar Contrasena", "400x340")

        ctk.CTkLabel(win, text="Cambiar Contrasena",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=COLOR_TEXTO).pack(pady=(24, 20))

        frm = ctk.CTkFrame(win, fg_color="transparent")
        frm.pack(fill="x", padx=24)
        frm.grid_columnconfigure(1, weight=1)

        e_actual  = self._campo_formulario(frm, 0, "Contrasena actual:", oculto=True)
        e_nueva   = self._campo_formulario(frm, 1, "Contrasena nueva:", oculto=True)
        e_confirm = self._campo_formulario(frm, 2, "Confirmar nueva:", oculto=True)

        lbl_error = self._label_error(win)

        def _guardar():
            try:
                auth_service.cambiar_password(
                    supervisor_id    = self._supervisor["id"],
                    password_actual  = e_actual.get(),
                    password_nueva   = e_nueva.get(),
                    confirmacion     = e_confirm.get(),
                )
                win.destroy()
                messagebox.showinfo("Contrasena actualizada",
                                    "Tu contrasena fue cambiada correctamente.")
            except ValueError as err:
                lbl_error.configure(text=str(err))

        self._boton_confirmar(win, "Guardar Contrasena", _guardar, COLOR_EXITO)
        self._boton_cancelar(win, win.destroy)

    # ─────────────────────────────────────────────────────────────
    # HELPERS DE UI (reutilizables dentro de este módulo)
    # ─────────────────────────────────────────────────────────────

    def _crear_ventana(self, titulo: str, size: str) -> ctk.CTkToplevel:
        """Crea una ventana modal con los atributos estándar del sistema."""
        win = ctk.CTkToplevel(self)
        win.title(titulo)
        win.geometry(size)
        win.grab_set()
        win.resizable(False, False)
        return win

    def _campo_formulario(
        self,
        parent,
        fila: int,
        etiqueta: str,
        placeholder: str = "",
        oculto: bool = False,
    ) -> ctk.CTkEntry:
        """
        Crea un par label + entry en el grid del formulario.
        Devuelve el Entry para que el llamador pueda leer su valor.
        """
        ctk.CTkLabel(parent, text=etiqueta, font=ctk.CTkFont(size=12),
                     text_color=COLOR_MUTED).grid(
            row=fila, column=0, sticky="w", pady=8)

        entry = ctk.CTkEntry(
            parent, height=38,
            show="●" if oculto else "",
            placeholder_text=placeholder,
            font=ctk.CTkFont(size=12),
            border_color=COLOR_BORDE,
        )
        entry.grid(row=fila, column=1, sticky="ew", padx=(8, 0))
        return entry

    def _label_error(self, parent) -> ctk.CTkLabel:
        """Label de error inicialmente vacío, para mostrar mensajes de validación."""
        lbl = ctk.CTkLabel(parent, text="", font=ctk.CTkFont(size=11),
                           text_color=COLOR_PELIGRO, wraplength=360)
        lbl.pack(pady=(8, 0))
        return lbl

    def _boton_confirmar(self, parent, texto: str, comando, color: str):
        """Botón principal de acción de un formulario."""
        ctk.CTkButton(parent, text=texto, command=comando,
                      fg_color=color, height=42, width=360,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      corner_radius=8).pack(padx=24, pady=(8, 6), fill="x")

    def _boton_cancelar(self, parent, comando):
        """Botón secundario de cancelar."""
        ctk.CTkButton(parent, text="Cancelar", command=comando,
                      fg_color="#374151", hover_color="#4B5563",
                      height=36, width=360,
                      font=ctk.CTkFont(size=12),
                      corner_radius=8).pack(padx=24, fill="x")
