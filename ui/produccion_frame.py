import os
import subprocess
import threading
from datetime import date, timedelta
import customtkinter as ctk
from tkinter import messagebox
from config import (
    VALOR_FICHA, COLOR_PRIMARY, COLOR_SUCCESS, COLOR_DANGER,
    COLOR_WARNING, COLOR_SIDEBAR,
    REPORTS_MANUALES, REPORTS_SEMANALES, REPORTS_MENSUALES,
)
from services.estadisticas_service import calcular_stats
from services.excel_service import generar_excel


class ProduccionFrame(ctk.CTkFrame):
    """Panel de producción: estadísticas y reportes."""

    def __init__(self, master, usuario: str, on_logout):
        super().__init__(master, fg_color="transparent")
        self._usuario   = usuario
        self._on_logout = on_logout
        self._build()
        self._cargar_stats()

    # ═══════════════════════════════════════════════════════════
    # CONSTRUCCIÓN
    # ═══════════════════════════════════════════════════════════

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self._build_topbar()
        self._build_body()

    def _build_topbar(self):
        bar = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, height=56, corner_radius=0)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar, text="CANTINA — Produccion",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, padx=20, pady=10)

        ctk.CTkLabel(
            bar, text=f"Usuario: {self._usuario}",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).grid(row=0, column=1, padx=10, sticky="e")

        ctk.CTkButton(
            bar, text="Actualizar",
            command=self._cargar_stats,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=90,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=2, padx=6)

        self._btn_modo = ctk.CTkButton(
            bar, text="Modo Oscuro",
            command=self._toggle_modo,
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

    def _build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=12, pady=8)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=0)
        body.grid_rowconfigure(1, weight=1)

        # Panel de stats (izquierda)
        self._stats_frame = ctk.CTkScrollableFrame(
            body, fg_color="transparent", label_text=""
        )
        self._stats_frame.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 8))

        # Panel de reportes (derecha)
        self._build_reportes_panel(body)

    def _build_reportes_panel(self, parent):
        panel = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#1E1E2E"), width=300, corner_radius=10)
        panel.grid(row=0, column=1, rowspan=2, sticky="nsew")
        panel.grid_propagate(False)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(panel, text="Reportes Excel",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=("#1E293B", "#F1F5F9")).grid(row=0, column=0, pady=(16, 8))

        # Reporte manual
        ctk.CTkButton(
            panel, text="Generar Reporte Manual",
            command=lambda: self._generar("manual"),
            fg_color="#455A64", hover_color="#37474F",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=1, column=0, padx=16, pady=4, sticky="ew")

        # Reporte semanal
        ctk.CTkButton(
            panel, text="Reporte Semana Actual",
            command=self._generar_semanal,
            fg_color="#1565C0", hover_color="#0D47A1",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=2, column=0, padx=16, pady=4, sticky="ew")

        # Reporte mensual
        ctk.CTkButton(
            panel, text="Reporte Mes Actual",
            command=self._generar_mensual,
            fg_color="#6A1B9A", hover_color="#4A148C",
            height=40, font=ctk.CTkFont(size=12),
        ).grid(row=3, column=0, padx=16, pady=4, sticky="ew")

        self._reporte_status = ctk.CTkLabel(
            panel, text="", font=ctk.CTkFont(size=11),
            wraplength=260,
        )
        self._reporte_status.grid(row=4, column=0, padx=16, pady=8)

        # Lista de reportes
        ctk.CTkLabel(panel, text="Reportes guardados:",
                     font=ctk.CTkFont(size=12, weight="bold"),
                     text_color=("#374151", "#E2E8F0")).grid(row=5, column=0, padx=16, pady=(12, 4), sticky="w")

        self._lista_reportes = ctk.CTkScrollableFrame(panel, fg_color="transparent", height=200)
        self._lista_reportes.grid(row=6, column=0, padx=16, pady=(0, 16), sticky="nsew")
        panel.grid_rowconfigure(6, weight=1)

        self._refresh_lista_reportes()

    # ═══════════════════════════════════════════════════════════
    # ESTADÍSTICAS
    # ═══════════════════════════════════════════════════════════

    def _toggle_modo(self):
        actual = ctk.get_appearance_mode()
        nuevo = "Dark" if actual == "Light" else "Light"
        ctk.set_appearance_mode(nuevo)
        self._btn_modo.configure(text="Modo Claro" if nuevo == "Dark" else "Modo Oscuro")

    def _cargar_stats(self):
        for w in self._stats_frame.winfo_children():
            w.destroy()
        try:
            stats = calcular_stats()
            self._render_stats(stats)
        except Exception as e:
            ctk.CTkLabel(self._stats_frame, text=f"Error: {e}",
                         text_color=COLOR_DANGER).pack(pady=20)

    def _kpi_card(self, parent, titulo: str, valor: str, color: str = "#1E293B"):
        card = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#1E1E2E"), corner_radius=10,
                            border_width=1, border_color=("#E2E8F0", "#374151"))
        card.pack(fill="x", pady=4, padx=4)
        ctk.CTkLabel(card, text=titulo, font=ctk.CTkFont(size=11),
                     text_color="#64748B").pack(anchor="w", padx=12, pady=(8, 0))
        ctk.CTkLabel(card, text=valor, font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=color).pack(anchor="w", padx=12, pady=(0, 8))

    def _render_stats(self, s: dict):
        # KPIs
        ctk.CTkLabel(self._stats_frame, text="Resumen General",
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color=("#1E293B", "#F1F5F9")).pack(anchor="w", pady=(4, 8))

        color_consist = COLOR_SUCCESS if s["consistente"] else COLOR_DANGER
        estado_txt = "CONSISTENTE" if s["consistente"] else f"DIFERENCIA: {s['diferencia']:,} Gs."

        kpis = [
            ("Fichas Emitidas",     f"{s['fichas_emitidas']}",                   COLOR_PRIMARY),
            ("Fichas Usadas",       f"{s['fichas_usadas']}",                     "#6366F1"),
            ("Saldo de Fichas",     f"{s['saldo_fichas']}",                      COLOR_SUCCESS),
            ("Saldo en Guaranies",  f"{s['saldo_guaranies']:,} Gs.",             COLOR_SUCCESS),
            ("Total Ingresado",     f"{s['total_ingresado']:,} Gs.",             "#0891B2"),
            ("Total Gastado",       f"{s['total_gastado']:,} Gs.",               COLOR_WARNING),
            ("Estado de caja",      estado_txt,                                   color_consist),
        ]
        for titulo, valor, color in kpis:
            self._kpi_card(self._stats_frame, titulo, valor, color)

        # Hoy
        ctk.CTkLabel(self._stats_frame, text="Ventas del Dia",
                     font=ctk.CTkFont(size=14, weight="bold"),
                     text_color=("#1E293B", "#F1F5F9")).pack(anchor="w", pady=(16, 8))

        hoy_kpis = [
            ("Cantidad de ventas",   str(s["ventas_hoy_cantidad"]),             "#374151"),
            ("Fichas usadas hoy",    str(s["ventas_hoy_fichas"]),               COLOR_PRIMARY),
            ("Guaranies hoy",        f"{s['ventas_hoy_guaranies']:,} Gs.",      COLOR_SUCCESS),
        ]
        for titulo, valor, color in hoy_kpis:
            self._kpi_card(self._stats_frame, titulo, valor, color)

        # Top productos
        top = s.get("top_productos", [])
        if top:
            ctk.CTkLabel(self._stats_frame, text="Top 5 Productos",
                         font=ctk.CTkFont(size=14, weight="bold"),
                         text_color=("#1E293B", "#F1F5F9")).pack(anchor="w", pady=(16, 8))

            tabla = ctk.CTkFrame(self._stats_frame, fg_color=("#FFFFFF", "#1E1E2E"),
                                 corner_radius=8, border_width=1, border_color=("#E2E8F0", "#374151"))
            tabla.pack(fill="x", padx=4)
            tabla.grid_columnconfigure(0, weight=1)

            headers = ["Producto", "Cantidad", "Total fichas"]
            for col, h in enumerate(headers):
                ctk.CTkLabel(tabla, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                             text_color=("#374151", "#E2E8F0")).grid(row=0, column=col, padx=8, pady=6)

            for i, p in enumerate(top, start=1):
                ctk.CTkLabel(tabla, text=p.get("nombre", ""),
                             font=ctk.CTkFont(size=11), anchor="w").grid(
                    row=i, column=0, padx=8, pady=3, sticky="w")
                ctk.CTkLabel(tabla, text=str(p.get("total_cantidad", 0)),
                             font=ctk.CTkFont(size=11)).grid(row=i, column=1, padx=8)
                ctk.CTkLabel(tabla, text=str(p.get("total_fichas", 0)),
                             font=ctk.CTkFont(size=11)).grid(row=i, column=2, padx=8)

    # ═══════════════════════════════════════════════════════════
    # REPORTES
    # ═══════════════════════════════════════════════════════════

    def _generar(self, tipo: str, fecha_inicio: str = None, fecha_fin: str = None):
        self._reporte_status.configure(text="Generando...", text_color="#64748B")
        self.update()

        def _run():
            try:
                nombre = generar_excel(tipo, fecha_inicio, fecha_fin)
                self._reporte_status.configure(
                    text=f"Generado: {nombre}", text_color=COLOR_SUCCESS
                )
                self._refresh_lista_reportes()
            except Exception as e:
                self._reporte_status.configure(text=f"Error: {e}", text_color=COLOR_DANGER)

        threading.Thread(target=_run, daemon=True).start()

    def _generar_semanal(self):
        hoy   = date.today()
        lunes = hoy - timedelta(days=hoy.weekday())
        viernes = lunes + timedelta(days=4)
        self._generar("semanal", lunes.isoformat(), viernes.isoformat())

    def _generar_mensual(self):
        hoy    = date.today()
        inicio = hoy.replace(day=1)
        if hoy.month == 12:
            fin = hoy.replace(year=hoy.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            fin = hoy.replace(month=hoy.month + 1, day=1) - timedelta(days=1)
        self._generar("mensual", inicio.isoformat(), fin.isoformat())

    def _refresh_lista_reportes(self):
        for w in self._lista_reportes.winfo_children():
            w.destroy()

        subcarpetas = [
            ("Manual",   REPORTS_MANUALES),
            ("Semanal",  REPORTS_SEMANALES),
            ("Mensual",  REPORTS_MENSUALES),
        ]

        entradas = []
        for etiqueta, carpeta in subcarpetas:
            os.makedirs(carpeta, exist_ok=True)
            for nombre in os.listdir(carpeta):
                if nombre.endswith(".xlsx"):
                    entradas.append((etiqueta, nombre, carpeta))

        entradas.sort(key=lambda x: x[1], reverse=True)

        if not entradas:
            ctk.CTkLabel(self._lista_reportes, text="Sin reportes aún",
                         text_color="#94A3B8", font=ctk.CTkFont(size=11)).pack(pady=8)
            return

        for etiqueta, nombre, carpeta in entradas:
            fila = ctk.CTkFrame(self._lista_reportes, fg_color=("#F1F5F9", "#2B2B3B"), corner_radius=6)
            fila.pack(fill="x", pady=2)
            fila.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(fila, text=f"[{etiqueta}]", font=ctk.CTkFont(size=9, weight="bold"),
                         text_color=COLOR_PRIMARY, width=55, anchor="w").grid(
                row=0, column=0, padx=(6, 2), pady=4, sticky="w")

            ctk.CTkLabel(fila, text=nombre, font=ctk.CTkFont(size=10),
                         text_color=("#374151", "#E2E8F0"), anchor="w", wraplength=160).grid(
                row=0, column=1, padx=2, pady=4, sticky="w")

            ctk.CTkButton(fila, text="Abrir", width=50, height=24,
                          fg_color=COLOR_PRIMARY, hover_color="#1D4ED8",
                          font=ctk.CTkFont(size=10),
                          command=lambda n=nombre, c=carpeta: self._abrir_reporte(n, c),
                          ).grid(row=0, column=2, padx=4)

    def _abrir_reporte(self, nombre: str, carpeta: str):
        ruta = os.path.join(carpeta, nombre)
        if os.path.exists(ruta):
            os.startfile(ruta)
        else:
            messagebox.showerror("Error", "Archivo no encontrado")
