"""
Panel de producción del sistema Cantina.

Responsabilidades de este módulo:
  - Mostrar estadísticas generales del negocio (fichas, ventas, caja).
  - Generar y abrir reportes Excel (manual, semanal, mensual).

Lo que NO hace este módulo:
  - Gestión de insumos de planta — eso es competencia del sistema
    independiente ubicado en planta_produccion/.
"""

import os
import threading
from datetime import date, timedelta

import customtkinter as ctk
from tkinter import messagebox

from config import (
    COLOR_PRIMARY, COLOR_SUCCESS, COLOR_DANGER,
    COLOR_WARNING, COLOR_SIDEBAR,
    REPORTS_MANUALES, REPORTS_SEMANALES, REPORTS_MENSUALES,
)
from services.estadisticas_service import calcular_stats
from services.excel_service import generar_excel


class ProduccionFrame(ctk.CTkFrame):
    """
    Frame principal del panel de producción.

    Se monta dentro de la ventana principal (App) cuando el usuario
    inicia sesión con el rol 'produccion'.  Usa un CTkTabview con
    dos pestañas: Estadísticas y Reportes.
    """

    def __init__(self, master, usuario: str, on_logout):
        super().__init__(master, fg_color="transparent")

        self._usuario   = usuario
        self._on_logout = on_logout

        self._construir_layout()
        self._cargar_estadisticas()

    # ─────────────────────────────────────────────────────────────
    # CONSTRUCCIÓN DEL LAYOUT
    # ─────────────────────────────────────────────────────────────

    def _construir_layout(self):
        """Arma la estructura general: barra superior + área de pestañas."""
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._construir_topbar()
        self._construir_pestanas()

    def _construir_topbar(self):
        """
        Barra fija en la parte superior.
        Muestra el nombre de la app, el usuario activo y los botones
        de Actualizar, cambio de modo y Salir.
        """
        bar = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, height=56, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text="CANTINA — Produccion",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, padx=20, pady=10)

        ctk.CTkLabel(
            bar,
            text=f"Usuario: {self._usuario}",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).grid(row=0, column=1, padx=10, sticky="e")

        ctk.CTkButton(
            bar, text="Actualizar",
            command=self._cargar_estadisticas,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=90,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=2, padx=6)

        self._btn_modo = ctk.CTkButton(
            bar, text="Modo Oscuro",
            command=self._alternar_modo,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=110,
            font=ctk.CTkFont(size=12),
        )
        self._btn_modo.grid(row=0, column=3, padx=6)

        ctk.CTkButton(
            bar, text="Salir",
            command=self._on_logout,
            fg_color=COLOR_DANGER, hover_color="#B91C1C",
            height=32, width=70,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=4, padx=(6, 16))

    def _construir_pestanas(self):
        """
        Crea el CTkTabview con dos pestañas y delega la construcción
        del contenido de cada una a métodos especializados.
        """
        tabs = ctk.CTkTabview(self)
        tabs.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        tabs.add("Estadisticas")
        tabs.add("Reportes")

        self._construir_tab_estadisticas(tabs.tab("Estadisticas"))
        self._construir_tab_reportes(tabs.tab("Reportes"))

    # ─────────────────────────────────────────────────────────────
    # TAB: ESTADÍSTICAS
    # ─────────────────────────────────────────────────────────────

    def _construir_tab_estadisticas(self, parent):
        """
        Pestaña de estadísticas.
        Contiene un CTkScrollableFrame donde se renderizan las tarjetas
        de KPI y la tabla de top productos.  El contenido se regenera
        cada vez que el usuario presiona 'Actualizar'.
        """
        parent.grid_rowconfigure(0, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        self._frame_stats = ctk.CTkScrollableFrame(
            parent, fg_color="transparent", label_text=""
        )
        self._frame_stats.grid(row=0, column=0, sticky="nsew")

    def _alternar_modo(self):
        """Cambia entre modo claro y oscuro. Actualiza el texto del botón."""
        modo_actual = ctk.get_appearance_mode()
        nuevo_modo  = "Dark" if modo_actual == "Light" else "Light"
        ctk.set_appearance_mode(nuevo_modo)
        self._btn_modo.configure(
            text="Modo Claro" if nuevo_modo == "Dark" else "Modo Oscuro"
        )

    def _cargar_estadisticas(self):
        """
        Limpia el área de estadísticas y la repopula con datos frescos
        desde la base de datos.  Muestra un mensaje de error si el
        cálculo falla (ej: base de datos corrupta).
        """
        for widget in self._frame_stats.winfo_children():
            widget.destroy()

        try:
            stats = calcular_stats()
            self._renderizar_stats(stats)
        except Exception as error:
            ctk.CTkLabel(
                self._frame_stats,
                text=f"Error al cargar estadísticas: {error}",
                text_color=COLOR_DANGER,
            ).pack(pady=20)

    def _tarjeta_kpi(self, parent, titulo: str, valor: str, color: str):
        """
        Crea una tarjeta pequeña con un título descriptivo y el valor
        destacado en el color indicado.  Se usa para todos los KPIs del
        panel de estadísticas.
        """
        card = ctk.CTkFrame(
            parent,
            fg_color=("#FFFFFF", "#1E1E2E"),
            corner_radius=10,
            border_width=1,
            border_color=("#E2E8F0", "#374151"),
        )
        card.pack(fill="x", pady=4, padx=4)

        ctk.CTkLabel(
            card, text=titulo,
            font=ctk.CTkFont(size=11),
            text_color="#64748B",
        ).pack(anchor="w", padx=12, pady=(8, 0))

        ctk.CTkLabel(
            card, text=valor,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=color,
        ).pack(anchor="w", padx=12, pady=(0, 8))

    def _renderizar_stats(self, s: dict):
        """
        Construye y posiciona todas las tarjetas de KPI usando los datos
        calculados por estadisticas_service.  También renderiza la tabla
        de los 5 productos más vendidos.
        """
        # ── Resumen general ──────────────────────────────────────
        ctk.CTkLabel(
            self._frame_stats,
            text="Resumen General",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
        ).pack(anchor="w", pady=(4, 8))

        color_caja = COLOR_SUCCESS if s["consistente"] else COLOR_DANGER
        estado_txt = (
            "CONSISTENTE"
            if s["consistente"]
            else f"DIFERENCIA: {s['diferencia']:,} Gs."
        )

        kpis_generales = [
            ("Fichas Emitidas",    f"{s['fichas_emitidas']}",           COLOR_PRIMARY),
            ("Fichas Usadas",      f"{s['fichas_usadas']}",             "#6366F1"),
            ("Saldo de Fichas",    f"{s['saldo_fichas']}",              COLOR_SUCCESS),
            ("Saldo en Guaranies", f"{s['saldo_guaranies']:,} Gs.",     COLOR_SUCCESS),
            ("Total Ingresado",    f"{s['total_ingresado']:,} Gs.",     "#0891B2"),
            ("Total Gastado",      f"{s['total_gastado']:,} Gs.",       COLOR_WARNING),
            ("Estado de Caja",     estado_txt,                          color_caja),
        ]
        for titulo, valor, color in kpis_generales:
            self._tarjeta_kpi(self._frame_stats, titulo, valor, color)

        # ── Ventas del día ───────────────────────────────────────
        ctk.CTkLabel(
            self._frame_stats,
            text="Ventas del Dia",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
        ).pack(anchor="w", pady=(16, 8))

        kpis_hoy = [
            ("Cantidad de ventas", str(s["ventas_hoy_cantidad"]),           "#374151"),
            ("Fichas usadas hoy",  str(s["ventas_hoy_fichas"]),             COLOR_PRIMARY),
            ("Guaranies hoy",      f"{s['ventas_hoy_guaranies']:,} Gs.",   COLOR_SUCCESS),
        ]
        for titulo, valor, color in kpis_hoy:
            self._tarjeta_kpi(self._frame_stats, titulo, valor, color)

        # ── Top 5 productos ──────────────────────────────────────
        top = s.get("top_productos", [])
        if not top:
            return

        ctk.CTkLabel(
            self._frame_stats,
            text="Top 5 Productos",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
        ).pack(anchor="w", pady=(16, 8))

        tabla = ctk.CTkFrame(
            self._frame_stats,
            fg_color=("#FFFFFF", "#1E1E2E"),
            corner_radius=8,
            border_width=1,
            border_color=("#E2E8F0", "#374151"),
        )
        tabla.pack(fill="x", padx=4)
        tabla.grid_columnconfigure(0, weight=1)

        for col, encabezado in enumerate(["Producto", "Cantidad", "Fichas"]):
            ctk.CTkLabel(
                tabla, text=encabezado,
                font=ctk.CTkFont(size=11, weight="bold"),
                text_color=("#374151", "#E2E8F0"),
            ).grid(row=0, column=col, padx=8, pady=6)

        for fila_idx, prod in enumerate(top, start=1):
            ctk.CTkLabel(
                tabla, text=prod.get("nombre", ""),
                font=ctk.CTkFont(size=11), anchor="w",
            ).grid(row=fila_idx, column=0, padx=8, pady=3, sticky="w")
            ctk.CTkLabel(
                tabla, text=str(prod.get("total_cantidad", 0)),
                font=ctk.CTkFont(size=11),
            ).grid(row=fila_idx, column=1, padx=8)
            ctk.CTkLabel(
                tabla, text=str(prod.get("total_fichas", 0)),
                font=ctk.CTkFont(size=11),
            ).grid(row=fila_idx, column=2, padx=8)

    # ─────────────────────────────────────────────────────────────
    # TAB: REPORTES
    # ─────────────────────────────────────────────────────────────

    def _construir_tab_reportes(self, parent):
        """
        Pestaña de reportes.
        Permite generar archivos Excel (manual, semanal, mensual) y
        visualizar la lista de reportes ya generados para abrirlos
        directamente desde la app.
        """
        parent.grid_rowconfigure(2, weight=1)
        parent.grid_columnconfigure(0, weight=1)

        # ── Botones de generación ────────────────────────────────
        fila_botones = ctk.CTkFrame(parent, fg_color="transparent")
        fila_botones.grid(row=0, column=0, sticky="ew", pady=(4, 4))
        fila_botones.grid_columnconfigure((0, 1, 2), weight=1)

        ctk.CTkButton(
            fila_botones, text="Generar Reporte Manual",
            command=lambda: self._generar_reporte("manual"),
            fg_color="#52525B", hover_color="#3F3F46",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=0, column=0, padx=6, sticky="ew")

        ctk.CTkButton(
            fila_botones, text="Reporte Semana Actual",
            command=self._generar_reporte_semanal,
            fg_color="#475569", hover_color="#334155",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=0, column=1, padx=6, sticky="ew")

        ctk.CTkButton(
            fila_botones, text="Reporte Mes Actual",
            command=self._generar_reporte_mensual,
            fg_color="#3D4A5C", hover_color="#2D3748",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=0, column=2, padx=6, sticky="ew")

        # ── Label de estado (muestra "Generando…" o resultado) ───
        self._label_estado_reporte = ctk.CTkLabel(
            parent, text="",
            font=ctk.CTkFont(size=11),
            wraplength=600,
        )
        self._label_estado_reporte.grid(row=1, column=0, pady=4)

        # ── Lista de reportes guardados ──────────────────────────
        ctk.CTkLabel(
            parent, text="Reportes guardados:",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#374151", "#E2E8F0"),
        ).grid(row=1, column=0, padx=4, pady=(8, 4), sticky="w")

        self._lista_reportes = ctk.CTkScrollableFrame(
            parent, fg_color=("#F8FAFC", "#1E1E2E"), label_text=""
        )
        self._lista_reportes.grid(row=2, column=0, sticky="nsew", padx=4, pady=(0, 4))

        self._refrescar_lista_reportes()

    def _generar_reporte(
        self,
        tipo: str,
        fecha_inicio: str | None = None,
        fecha_fin: str | None = None,
    ):
        """
        Genera un reporte Excel en un hilo secundario para no bloquear
        la interfaz.  Actualiza el label de estado al terminar.

        Args:
            tipo: 'manual', 'semanal' o 'mensual'.
            fecha_inicio: Fecha ISO (YYYY-MM-DD) de inicio del período.
            fecha_fin: Fecha ISO (YYYY-MM-DD) de fin del período.
        """
        self._label_estado_reporte.configure(text="Generando...", text_color="#64748B")
        self.update()

        def _ejecutar():
            try:
                nombre_archivo = generar_excel(tipo, fecha_inicio, fecha_fin)
                self._label_estado_reporte.configure(
                    text=f"Generado: {nombre_archivo}",
                    text_color=COLOR_SUCCESS,
                )
                self._refrescar_lista_reportes()
            except Exception as error:
                self._label_estado_reporte.configure(
                    text=f"Error: {error}",
                    text_color=COLOR_DANGER,
                )

        threading.Thread(target=_ejecutar, daemon=True).start()

    def _generar_reporte_semanal(self):
        """Genera el reporte de la semana actual (lunes a viernes)."""
        hoy    = date.today()
        lunes  = hoy - timedelta(days=hoy.weekday())
        viernes = lunes + timedelta(days=4)
        self._generar_reporte("semanal", lunes.isoformat(), viernes.isoformat())

    def _generar_reporte_mensual(self):
        """Genera el reporte del mes calendario actual."""
        hoy    = date.today()
        inicio = hoy.replace(day=1)
        if hoy.month == 12:
            fin = hoy.replace(year=hoy.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            fin = hoy.replace(month=hoy.month + 1, day=1) - timedelta(days=1)
        self._generar_reporte("mensual", inicio.isoformat(), fin.isoformat())

    def _refrescar_lista_reportes(self):
        """
        Limpia y repopula la lista de reportes guardados.
        Agrupa por subcarpeta (Manual / Semanal / Mensual) y ordena
        de más reciente a más antiguo.
        """
        for widget in self._lista_reportes.winfo_children():
            widget.destroy()

        subcarpetas = [
            ("Manual",  REPORTS_MANUALES),
            ("Semanal", REPORTS_SEMANALES),
            ("Mensual", REPORTS_MENSUALES),
        ]

        entradas: list[tuple[str, str, str]] = []
        for etiqueta, carpeta in subcarpetas:
            os.makedirs(carpeta, exist_ok=True)
            for nombre in os.listdir(carpeta):
                if nombre.endswith(".xlsx"):
                    entradas.append((etiqueta, nombre, carpeta))

        entradas.sort(key=lambda x: x[1], reverse=True)

        if not entradas:
            ctk.CTkLabel(
                self._lista_reportes,
                text="Sin reportes aun. Genera uno con los botones de arriba.",
                text_color="#94A3B8",
                font=ctk.CTkFont(size=11),
            ).pack(pady=12)
            return

        for etiqueta, nombre, carpeta in entradas:
            fila = ctk.CTkFrame(
                self._lista_reportes,
                fg_color=("#F1F5F9", "#2B2B3B"),
                corner_radius=6,
            )
            fila.pack(fill="x", pady=2)
            fila.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                fila, text=f"[{etiqueta}]",
                font=ctk.CTkFont(size=9, weight="bold"),
                text_color=COLOR_PRIMARY,
                width=55, anchor="w",
            ).grid(row=0, column=0, padx=(6, 2), pady=4, sticky="w")

            ctk.CTkLabel(
                fila, text=nombre,
                font=ctk.CTkFont(size=10),
                text_color=("#374151", "#E2E8F0"),
                anchor="w", wraplength=300,
            ).grid(row=0, column=1, padx=2, pady=4, sticky="w")

            ctk.CTkButton(
                fila, text="Abrir",
                width=50, height=24,
                fg_color=COLOR_PRIMARY, hover_color="#1D4ED8",
                font=ctk.CTkFont(size=10),
                command=lambda n=nombre, c=carpeta: self._abrir_reporte(n, c),
            ).grid(row=0, column=2, padx=4)

    def _abrir_reporte(self, nombre: str, carpeta: str):
        """Abre el archivo Excel con la aplicación predeterminada del sistema."""
        ruta = os.path.join(carpeta, nombre)
        if os.path.exists(ruta):
            os.startfile(ruta)
        else:
            messagebox.showerror("Error", "Archivo no encontrado.")
