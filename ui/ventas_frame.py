import threading
import customtkinter as ctk
from tkinter import messagebox
from config import (
    VALOR_FICHA, COLOR_PRIMARY, COLOR_SUCCESS, COLOR_DANGER,
    COLOR_WARNING, COLOR_SIDEBAR, COLOR_CARD,
)
from services.producto_service import (
    obtener_productos, obtener_todos_productos,
    agregar_producto, actualizar_precio_producto,
    actualizar_stock_producto, dar_baja_producto, reactivar_producto,
    verificar_y_descontar_stock,
)
from services.ficha_service import emitir_fichas, saldo_fichas_disponibles, registrar_uso_fichas
from services.balance_service import calcular_balance
from repositories.denominacion_repo import listar_activas
from repositories.venta_repo import guardar_venta


CATEGORIA_COLORES = {
    "salado":  "#8C7560",   # taupe cálido
    "dulce":   "#9B8B9C",   # malva suave
    "bebida":  "#5F7A8B",   # azul-acero muted
    "general": "#78909C",   # gris azulado
}


class VentasFrame(ctk.CTkFrame):
    """Panel principal de ventas."""

    def __init__(self, master, usuario: str, on_logout):
        super().__init__(master, fg_color="transparent")
        self._usuario   = usuario
        self._on_logout = on_logout
        self._carrito: list[dict] = []
        self._productos: list[dict] = []
        self._build()
        self._cargar_productos()
        self._actualizar_balance()

    # ═══════════════════════════════════════════════════════════
    # CONSTRUCCIÓN DE UI
    # ═══════════════════════════════════════════════════════════

    def _build(self):
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)

        self._build_topbar()
        self._build_productos_panel()
        self._build_carrito_panel()

    def _build_topbar(self):
        bar = ctk.CTkFrame(self, fg_color=COLOR_SIDEBAR, height=56, corner_radius=0)
        bar.grid(row=0, column=0, columnspan=2, sticky="ew")
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar, text="CANTINA — Ventas",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#FFFFFF",
        ).grid(row=0, column=0, padx=20, pady=10)

        self._balance_label = ctk.CTkLabel(
            bar, text="",
            font=ctk.CTkFont(size=13),
            text_color="#94A3B8",
        )
        self._balance_label.grid(row=0, column=1, padx=10)

        ctk.CTkLabel(
            bar, text=f"Usuario: {self._usuario}",
            font=ctk.CTkFont(size=12),
            text_color="#94A3B8",
        ).grid(row=0, column=2, padx=10)

        btn_fichas = ctk.CTkButton(
            bar, text="Emitir Fichas",
            command=self._abrir_emisor,
            fg_color=COLOR_PRIMARY, hover_color="#334155",
            height=32, width=110,
            font=ctk.CTkFont(size=12),
        )
        btn_fichas.grid(row=0, column=3, padx=6)

        btn_gestion = ctk.CTkButton(
            bar, text="Gestionar",
            command=self._abrir_gestion,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=90,
            font=ctk.CTkFont(size=12),
        )
        btn_gestion.grid(row=0, column=4, padx=6)

        self._btn_modo = ctk.CTkButton(
            bar, text="Modo Oscuro",
            command=self._toggle_modo,
            fg_color="#374151", hover_color="#4B5563",
            height=32, width=110,
            font=ctk.CTkFont(size=12),
        )
        self._btn_modo.grid(row=0, column=5, padx=6)

        ctk.CTkButton(
            bar, text="Salir",
            command=self._on_logout,
            fg_color=COLOR_DANGER, hover_color="#B91C1C",
            height=32, width=70,
            font=ctk.CTkFont(size=12),
        ).grid(row=0, column=6, padx=(6, 16))

    def _build_productos_panel(self):
        panel = ctk.CTkFrame(self, fg_color="transparent")
        panel.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        # Filtros
        filtros = ctk.CTkFrame(panel, fg_color="transparent")
        filtros.grid(row=0, column=0, sticky="ew", pady=(0, 6))

        self._filtro_var = ctk.StringVar(value="todos")
        for i, (texto, valor) in enumerate([
            ("Todos", "todos"), ("Salado", "salado"),
            ("Dulce", "dulce"), ("Bebida", "bebida"),
        ]):
            ctk.CTkRadioButton(
                filtros, text=texto, variable=self._filtro_var, value=valor,
                command=self._filtrar_productos,
                font=ctk.CTkFont(size=12),
            ).grid(row=0, column=i, padx=8)

        # Grid de productos (scroll)
        self._scroll_productos = ctk.CTkScrollableFrame(
            panel, fg_color="transparent", label_text=""
        )
        self._scroll_productos.grid(row=1, column=0, sticky="nsew")

    def _build_carrito_panel(self):
        panel = ctk.CTkFrame(self, fg_color=("#FFFFFF", "#1E1E2E"), width=300, corner_radius=10)
        panel.grid(row=1, column=1, sticky="nsew", padx=(0, 8), pady=8)
        panel.grid_propagate(False)
        panel.grid_rowconfigure(1, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            panel, text="Carrito",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
        ).grid(row=0, column=0, pady=(12, 4))

        self._scroll_carrito = ctk.CTkScrollableFrame(
            panel, fg_color=("#FFFFFF", "#1E1E2E"), label_text=""
        )
        self._scroll_carrito.grid(row=1, column=0, sticky="nsew", padx=8)

        # Total
        total_frame = ctk.CTkFrame(panel, fg_color=("#F1F5F9", "#2B2B3B"), corner_radius=8)
        total_frame.grid(row=2, column=0, sticky="ew", padx=8, pady=6)
        total_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(total_frame, text="Total fichas:",
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color=("#374151", "#E2E8F0")).grid(row=0, column=0, padx=8, pady=4)
        self._total_fichas_label = ctk.CTkLabel(
            total_frame, text="0",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_PRIMARY,
        )
        self._total_fichas_label.grid(row=0, column=1, padx=4)

        ctk.CTkLabel(total_frame, text="Gs.:",
                     font=ctk.CTkFont(size=12), text_color="#64748B").grid(row=1, column=0, padx=8)
        self._total_gs_label = ctk.CTkLabel(
            total_frame, text="0",
            font=ctk.CTkFont(size=13), text_color="#64748B",
        )
        self._total_gs_label.grid(row=1, column=1)

        ctk.CTkButton(
            panel, text="Limpiar",
            command=self._limpiar_carrito,
            fg_color="#64748B", hover_color="#475569",
            height=36, font=ctk.CTkFont(size=12),
        ).grid(row=3, column=0, padx=8, pady=(0, 4), sticky="ew")

        ctk.CTkButton(
            panel, text="Confirmar Venta",
            command=self._confirmar_venta,
            fg_color=COLOR_SUCCESS, hover_color="#15803D",
            height=44, font=ctk.CTkFont(size=14, weight="bold"),
        ).grid(row=4, column=0, padx=8, pady=(0, 12), sticky="ew")

    # ═══════════════════════════════════════════════════════════
    # LÓGICA DE PRODUCTOS
    # ═══════════════════════════════════════════════════════════

    def _cargar_productos(self):
        self._productos = obtener_productos()
        self._filtrar_productos()

    def _filtrar_productos(self):
        filtro = self._filtro_var.get()
        for w in self._scroll_productos.winfo_children():
            w.destroy()

        lista = [p for p in self._productos if filtro == "todos" or p["categoria"] == filtro]

        cols = 4
        for idx, prod in enumerate(lista):
            fila = idx // cols
            col  = idx % cols
            self._scroll_productos.grid_columnconfigure(col, weight=1)
            self._crear_card_producto(prod, fila, col)

    def _crear_card_producto(self, prod: dict, fila: int, col: int):
        color_cat = CATEGORIA_COLORES.get(prod.get("categoria", "general"), "#6366F1")
        stock     = prod.get("stock", 0)
        color_stock = COLOR_SUCCESS if stock > 5 else (COLOR_WARNING if stock > 0 else COLOR_DANGER)

        card = ctk.CTkFrame(
            self._scroll_productos,
            fg_color=("#FFFFFF", "#1E1E2E"), corner_radius=10,
            border_width=2, border_color=("#E2E8F0", "#374151"),
        )
        card.grid(row=fila, column=col, padx=5, pady=5, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)

        # Barra de categoría
        ctk.CTkFrame(card, fg_color=color_cat, height=4, corner_radius=0).grid(
            row=0, column=0, sticky="ew"
        )

        ctk.CTkLabel(
            card, text=prod["nombre"],
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=("#1E293B", "#F1F5F9"),
            wraplength=130,
        ).grid(row=1, column=0, padx=8, pady=(6, 2))

        ctk.CTkLabel(
            card,
            text=f"{prod['precio']} fichas\n{prod['precio_guaranies']:,} Gs.",
            font=ctk.CTkFont(size=11),
            text_color=("#374151", "#E2E8F0"),
        ).grid(row=2, column=0, pady=2)

        ctk.CTkLabel(
            card, text=f"Stock: {stock}",
            font=ctk.CTkFont(size=10),
            text_color=color_stock,
        ).grid(row=3, column=0, pady=2)

        if stock > 0:
            ctk.CTkButton(
                card, text="+ Agregar",
                command=lambda p=prod: self._agregar_al_carrito(p),
                fg_color=COLOR_PRIMARY, hover_color="#334155",
                height=30, font=ctk.CTkFont(size=11),
            ).grid(row=4, column=0, padx=8, pady=(4, 8), sticky="ew")
        else:
            ctk.CTkLabel(card, text="Sin stock", text_color=COLOR_DANGER,
                         font=ctk.CTkFont(size=11)).grid(row=4, column=0, pady=(4, 8))

    # ═══════════════════════════════════════════════════════════
    # CARRITO
    # ═══════════════════════════════════════════════════════════

    def _agregar_al_carrito(self, prod: dict):
        for item in self._carrito:
            if item["producto_id"] == prod["id"]:
                item["cantidad"] += 1
                item["subtotal_fichas"] = item["cantidad"] * item["precio_fichas"]
                self._render_carrito()
                return

        self._carrito.append({
            "producto_id":     prod["id"],
            "nombre":          prod["nombre"],
            "cantidad":        1,
            "precio_fichas":   prod["precio"],
            "subtotal_fichas": prod["precio"],
        })
        self._render_carrito()

    def _render_carrito(self):
        for w in self._scroll_carrito.winfo_children():
            w.destroy()

        total_fichas = 0
        for i, item in enumerate(self._carrito):
            total_fichas += item["subtotal_fichas"]
            fila = ctk.CTkFrame(self._scroll_carrito, fg_color=("#F8FAFC", "#2B2B3B"), corner_radius=6)
            fila.grid(row=i, column=0, sticky="ew", pady=2)
            fila.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(
                fila, text=item["nombre"],
                font=ctk.CTkFont(size=11),
                text_color=("#1E293B", "#F1F5F9"),
                anchor="w", wraplength=140,
            ).grid(row=0, column=0, columnspan=3, padx=6, sticky="w")

            ctk.CTkButton(fila, text="-", width=24, height=24,
                          fg_color="#EF4444", hover_color="#DC2626",
                          font=ctk.CTkFont(size=12),
                          command=lambda idx=i: self._cambiar_cantidad(idx, -1),
                          ).grid(row=1, column=0, padx=(6, 2), pady=2)

            ctk.CTkLabel(
                fila,
                text=f"Cant: {item['cantidad']}",
                font=ctk.CTkFont(size=10), text_color=("#475569", "#CBD5E1"),
            ).grid(row=1, column=1, pady=2)

            ctk.CTkButton(fila, text="+", width=24, height=24,
                          fg_color=COLOR_SUCCESS, hover_color="#15803D",
                          font=ctk.CTkFont(size=12),
                          command=lambda idx=i: self._cambiar_cantidad(idx, 1),
                          ).grid(row=1, column=2, padx=(2, 6), pady=2)

        self._total_fichas_label.configure(text=str(total_fichas))
        self._total_gs_label.configure(text=f"{total_fichas * VALOR_FICHA:,} Gs.")

    def _cambiar_cantidad(self, idx: int, delta: int):
        item = self._carrito[idx]
        nueva_cantidad = item["cantidad"] + delta
        if nueva_cantidad <= 0:
            self._carrito.pop(idx)
        else:
            item["cantidad"]        = nueva_cantidad
            item["subtotal_fichas"] = nueva_cantidad * item["precio_fichas"]
        self._render_carrito()

    def _limpiar_carrito(self):
        self._carrito.clear()
        self._render_carrito()

    def _confirmar_venta(self):
        if not self._carrito:
            messagebox.showwarning("Carrito vacío", "Agrega productos antes de confirmar.")
            return

        total_fichas = sum(i["subtotal_fichas"] for i in self._carrito)
        saldo        = saldo_fichas_disponibles()

        if saldo < total_fichas:
            messagebox.showerror(
                "Fichas insuficientes",
                f"Saldo disponible: {saldo} fichas\nNecesario: {total_fichas} fichas"
            )
            return

        try:
            verificar_y_descontar_stock(self._carrito)
            registrar_uso_fichas(total_fichas, f"Venta: {len(self._carrito)} producto(s)")
            guardar_venta(self._carrito, total_fichas)
            messagebox.showinfo(
                "Venta registrada",
                f"Total: {total_fichas} fichas ({total_fichas * VALOR_FICHA:,} Gs.)"
            )
            self._limpiar_carrito()
            self._cargar_productos()
            self._actualizar_balance()
        except ValueError as e:
            messagebox.showerror("Error de stock", str(e))
        except Exception as e:
            messagebox.showerror("Error", f"No se pudo registrar la venta:\n{e}")

    # ═══════════════════════════════════════════════════════════
    # BALANCE
    # ═══════════════════════════════════════════════════════════

    def _toggle_modo(self):
        actual = ctk.get_appearance_mode()
        nuevo = "Dark" if actual == "Light" else "Light"
        ctk.set_appearance_mode(nuevo)
        self._btn_modo.configure(text="Modo Claro" if nuevo == "Dark" else "Modo Oscuro")

    def _actualizar_balance(self):
        try:
            b = calcular_balance()
            self._balance_label.configure(
                text=f"Saldo: {b['saldo_fichas']} fichas | {b['saldo_guaranies']:,} Gs."
            )
        except Exception:
            pass

    # ═══════════════════════════════════════════════════════════
    # EMISIÓN DE FICHAS
    # ═══════════════════════════════════════════════════════════

    def _abrir_emisor(self):
        win = ctk.CTkToplevel(self)
        win.title("Emitir Fichas")
        win.geometry("500x580")
        win.grab_set()

        ctk.CTkLabel(win, text="Emitir Fichas",
                     font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=("#1E293B", "#F1F5F9")).pack(pady=(16, 8))

        denom_activas = listar_activas()
        entradas: dict[int, ctk.CTkEntry] = {}

        scroll = ctk.CTkScrollableFrame(win, fg_color=("#F8FAFC", "#1E1E2E"))
        scroll.pack(fill="both", expand=True, padx=16, pady=4)

        for denom in denom_activas:
            fila = ctk.CTkFrame(scroll, fg_color=("#FFFFFF", "#1E1E2E"), corner_radius=8)
            fila.pack(fill="x", pady=4, padx=4)
            fila.grid_columnconfigure(1, weight=1)

            indicador = ctk.CTkFrame(fila, fg_color=denom.get("color", "#27AE60"),
                                     width=12, height=40, corner_radius=4)
            indicador.grid(row=0, column=0, padx=(8, 12), pady=6)

            ctk.CTkLabel(fila, text=f"{denom['nombre']}  ({denom['valor_gs']:,} Gs.)",
                         font=ctk.CTkFont(size=13), text_color=("#1E293B", "#F1F5F9"),
                         anchor="w").grid(row=0, column=1, sticky="w")

            entry = ctk.CTkEntry(fila, placeholder_text="0",
                                 width=70, height=32,
                                 justify="center")
            entry.grid(row=0, column=2, padx=8)
            entradas[denom["valor_gs"]] = entry

        estado_label = ctk.CTkLabel(win, text="", font=ctk.CTkFont(size=12))
        estado_label.pack(pady=4)

        def _emitir():
            total_fichas = 0
            total_gs     = 0
            errores      = []
            for valor_gs, entry in entradas.items():
                txt = entry.get().strip()
                if not txt or txt == "0":
                    continue
                try:
                    cantidad = int(txt)
                    if cantidad <= 0:
                        continue
                    res = emitir_fichas(valor_gs, cantidad)
                    total_fichas += res["cantidad_fichas"]
                    total_gs     += res["monto_guaranies"]
                except ValueError as e:
                    errores.append(str(e))

            if errores:
                estado_label.configure(text="\n".join(errores), text_color=COLOR_DANGER)
                return

            if total_fichas == 0:
                estado_label.configure(text="Ingresa al menos una cantidad.", text_color=COLOR_WARNING)
                return

            estado_label.configure(
                text=f"Emitidas {total_fichas} fichas ({total_gs:,} Gs.)",
                text_color=COLOR_SUCCESS,
            )
            self._actualizar_balance()
            for e in entradas.values():
                e.delete(0, "end")

        ctk.CTkButton(win, text="Confirmar Emisión",
                      command=_emitir,
                      fg_color=COLOR_PRIMARY, hover_color="#334155",
                      height=42, font=ctk.CTkFont(size=13, weight="bold"),
                      ).pack(padx=16, pady=(4, 16), fill="x")

    # ═══════════════════════════════════════════════════════════
    # GESTIÓN DE PRODUCTOS
    # ═══════════════════════════════════════════════════════════

    def _abrir_gestion(self):
        win = ctk.CTkToplevel(self)
        win.title("Gestionar Productos")
        win.geometry("780x600")
        win.grab_set()

        ctk.CTkLabel(win, text="Gestionar Productos",
                     font=ctk.CTkFont(size=18, weight="bold")).pack(pady=(16, 4))

        tabs = ctk.CTkTabview(win)
        tabs.pack(fill="both", expand=True, padx=12, pady=4)
        tabs.add("Productos")
        tabs.add("Agregar Producto")

        # ── Tab: lista de productos ──────────────────────────
        self._render_tabla_productos(tabs.tab("Productos"))
        self._render_form_agregar(tabs.tab("Agregar Producto"), win)

    def _render_tabla_productos(self, parent):
        scroll = ctk.CTkScrollableFrame(parent, fg_color=("#F8FAFC", "#1E1E2E"))
        scroll.pack(fill="both", expand=True, padx=4, pady=4)

        headers = ["Nombre", "Precio", "Stock", "Cat.", "Estado", "Acciones"]
        anchos  = [180, 90, 60, 70, 70, 200]
        for col, (h, w) in enumerate(zip(headers, anchos)):
            lbl = ctk.CTkLabel(scroll, text=h, font=ctk.CTkFont(size=12, weight="bold"),
                               width=w, text_color=("#374151", "#E2E8F0"))
            lbl.grid(row=0, column=col, padx=4, pady=4)

        todos = obtener_todos_productos()
        for fila, prod in enumerate(todos, start=1):
            estado = "Activo" if prod["activo"] else "Inactivo"
            color  = COLOR_SUCCESS if prod["activo"] else "#94A3B8"

            ctk.CTkLabel(scroll, text=prod["nombre"],
                         font=ctk.CTkFont(size=11), width=180,
                         anchor="w").grid(row=fila, column=0, padx=4, pady=2, sticky="w")
            ctk.CTkLabel(scroll, text=f"{prod['precio_guaranies']:,} Gs.",
                         font=ctk.CTkFont(size=11), width=90).grid(row=fila, column=1, padx=4)
            ctk.CTkLabel(scroll, text=str(prod["stock"]),
                         font=ctk.CTkFont(size=11), width=60).grid(row=fila, column=2, padx=4)
            ctk.CTkLabel(scroll, text=prod.get("categoria", ""),
                         font=ctk.CTkFont(size=11), width=70).grid(row=fila, column=3, padx=4)
            ctk.CTkLabel(scroll, text=estado, text_color=color,
                         font=ctk.CTkFont(size=11), width=70).grid(row=fila, column=4, padx=4)

            acciones = ctk.CTkFrame(scroll, fg_color="transparent")
            acciones.grid(row=fila, column=5, padx=4)

            ctk.CTkButton(acciones, text="Stock", width=55, height=26,
                          fg_color="#0891B2", hover_color="#0E7490",
                          font=ctk.CTkFont(size=10),
                          command=lambda p=prod, sc=scroll: self._dlg_stock(p, sc)
                          ).pack(side="left", padx=2)

            ctk.CTkButton(acciones, text="Precio", width=55, height=26,
                          fg_color=COLOR_WARNING, hover_color="#B45309",
                          font=ctk.CTkFont(size=10),
                          command=lambda p=prod, sc=scroll: self._dlg_precio(p, sc)
                          ).pack(side="left", padx=2)

            if prod["activo"]:
                ctk.CTkButton(acciones, text="Baja", width=50, height=26,
                              fg_color=COLOR_DANGER, hover_color="#B91C1C",
                              font=ctk.CTkFont(size=10),
                              command=lambda p=prod, sc=scroll: self._toggle_baja(p, sc, False)
                              ).pack(side="left", padx=2)
            else:
                ctk.CTkButton(acciones, text="Activar", width=60, height=26,
                              fg_color=COLOR_SUCCESS, hover_color="#15803D",
                              font=ctk.CTkFont(size=10),
                              command=lambda p=prod, sc=scroll: self._toggle_baja(p, sc, True)
                              ).pack(side="left", padx=2)

    def _dlg_stock(self, prod: dict, scroll):
        dlg = ctk.CTkInputDialog(text=f"Nuevo stock para '{prod['nombre']}':", title="Actualizar Stock")
        val = dlg.get_input()
        if val is None:
            return
        try:
            actualizar_stock_producto(prod["id"], int(val))
            self._cargar_productos()
            for w in scroll.winfo_children():
                w.destroy()
            self._render_tabla_productos(scroll.master)
        except (ValueError, Exception) as e:
            messagebox.showerror("Error", str(e))

    def _dlg_precio(self, prod: dict, scroll):
        dlg = ctk.CTkInputDialog(text=f"Nuevo precio (Gs.) para '{prod['nombre']}':", title="Actualizar Precio")
        val = dlg.get_input()
        if val is None:
            return
        try:
            actualizar_precio_producto(prod["id"], int(val))
            self._cargar_productos()
            for w in scroll.winfo_children():
                w.destroy()
            self._render_tabla_productos(scroll.master)
        except (ValueError, Exception) as e:
            messagebox.showerror("Error", str(e))

    def _toggle_baja(self, prod: dict, scroll, activar: bool):
        try:
            if activar:
                reactivar_producto(prod["id"])
            else:
                dar_baja_producto(prod["id"])
            self._cargar_productos()
            for w in scroll.winfo_children():
                w.destroy()
            self._render_tabla_productos(scroll.master)
        except Exception as e:
            messagebox.showerror("Error", str(e))

    def _render_form_agregar(self, parent, win):
        form = ctk.CTkFrame(parent, fg_color=("#FFFFFF", "#1E293B"), corner_radius=12)
        form.pack(fill="both", expand=True, padx=20, pady=20)
        form.grid_columnconfigure(1, weight=1)

        campos = [
            ("Nombre del producto:", "nombre"),
            ("Precio (Gs.):",        "precio"),
            ("Stock inicial:",       "stock"),
        ]
        entries = {}
        for i, (lbl, key) in enumerate(campos):
            ctk.CTkLabel(form, text=lbl, font=ctk.CTkFont(size=12),
                         text_color=("#374151", "#E2E8F0")).grid(row=i, column=0, padx=12, pady=8, sticky="w")
            e = ctk.CTkEntry(form, height=36)
            e.grid(row=i, column=1, padx=12, pady=8, sticky="ew")
            entries[key] = e

        ctk.CTkLabel(form, text="Categoría:", font=ctk.CTkFont(size=12),
                     text_color=("#374151", "#E2E8F0")).grid(row=3, column=0, padx=12, pady=8, sticky="w")
        cat_var = ctk.StringVar(value="salado")
        ctk.CTkOptionMenu(form, values=["salado", "dulce", "bebida", "general"],
                          variable=cat_var, height=36).grid(row=3, column=1, padx=12, pady=8, sticky="ew")

        msg_label = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12))
        msg_label.grid(row=4, column=0, columnspan=2, pady=4)

        def _guardar():
            try:
                nombre   = entries["nombre"].get().strip()
                precio   = int(entries["precio"].get().strip())
                stock    = int(entries["stock"].get().strip())
                categoria = cat_var.get()
                agregar_producto(nombre, precio, stock, categoria)
                msg_label.configure(text="Producto agregado correctamente", text_color=COLOR_SUCCESS)
                for e in entries.values():
                    e.delete(0, "end")
                self._cargar_productos()
            except ValueError as e:
                msg_label.configure(text=str(e), text_color=COLOR_DANGER)
            except Exception as e:
                msg_label.configure(text=f"Error: {e}", text_color=COLOR_DANGER)

        ctk.CTkButton(form, text="Agregar Producto",
                      command=_guardar,
                      fg_color=COLOR_PRIMARY, hover_color="#334155",
                      height=40, font=ctk.CTkFont(size=13, weight="bold"),
                      ).grid(row=5, column=0, columnspan=2, padx=12, pady=16, sticky="ew")
