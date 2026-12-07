"""AiTrend Calculator by SILTA — local desktop application."""
import json
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from tkinter import ttk
import webbrowser
import re

import customtkinter as ctk
from PIL import Image
from catalog import MODEL_OPTIONS, NO_TRADE, capacity_options
from emoji_art import TEMPLATE_EMOJIS, emoji_key

from core import (SettingsStore, calculate, defaults, message, money, parse_money, parse_rate, validate_template,
                  whatsapp_url)

ROOT = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
YELLOW = "#FFE500"
BG = "#0B0C0E"
PANEL = "#17191D"
MUTED = "#A7ACB5"
APP_VERSION = "1.9"


class CompactDropdown(ttk.Combobox):
    """Read-only selection with a bounded, scrollable native popup."""
    def __init__(self, parent, variable, values, *, command=None):
        self.selection_command = command
        super().__init__(parent, textvariable=variable, values=values, state="readonly",
                         height=8, style="AiTrend.TCombobox", font=("Segoe UI", 11))
        self.bind("<<ComboboxSelected>>", self.selected)

    def selected(self, _event=None):
        if self.selection_command:
            self.selection_command(self.get())

    def cget(self, key):
        if key == "command":
            return self.selection_command
        value = super().cget(key)
        return str(value) if key == "state" else value


class App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")
        super().__init__()
        self.title(f"AiTrend Calculator by SILTA • v{APP_VERSION}")
        self.geometry("1180x820")
        self.minsize(960, 680)
        self.configure(fg_color=BG)
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("AiTrend.TCombobox", fieldbackground="#101114", background="#363940",
                        foreground="white", arrowcolor=YELLOW, bordercolor="#363940",
                        lightcolor="#363940", darkcolor="#363940", padding=(9, 5))
        style.map("AiTrend.TCombobox", fieldbackground=[("readonly", "#101114"), ("disabled", "#202226")],
                  foreground=[("disabled", MUTED), ("readonly", "white")],
                  selectbackground=[("readonly", "#101114")], selectforeground=[("readonly", "white")])
        self.option_add("*TCombobox*Listbox.background", PANEL)
        self.option_add("*TCombobox*Listbox.foreground", "white")
        self.option_add("*TCombobox*Listbox.selectBackground", "#655D00")
        self.option_add("*TCombobox*Listbox.selectForeground", "white")
        self.option_add("*TCombobox*Listbox.font", ("Segoe UI", 11))
        self._icon_photos = []
        self._native_icons = None
        self._icon_timer = None
        try:
            if sys.platform == "win32":
                self.iconbitmap(str(ROOT / "assets" / "app.ico"))
                from windows_icon import WindowsIcon
                self._native_icons = WindowsIcon(self, ROOT / "assets" / "app.ico")
            else:
                icon_files = [ROOT / "assets" / f"app-icon-{size}.png" for size in (256, 128, 64, 48, 32, 24, 16)]
                self._icon_photos = [tk.PhotoImage(file=str(path)) for path in icon_files if path.exists()]
                if self._icon_photos:
                    self.iconphoto(True, *self._icon_photos)
        except tk.TclError:
            pass
        self.store = SettingsStore()
        try:
            self.data = self.store.load()
        except OSError as exc:
            messagebox.showerror("Configurações", f"Não foi possível acessar as configurações: {exc}")
            self.destroy()
            raise SystemExit(1)
        self.pending = None
        self.current_message = ""
        self.settings_window = None
        self.emoji_art, self.emoji_preview_art = {}, {}
        self._preview_photos = []
        for emoji in TEMPLATE_EMOJIS:
            path = ROOT / "assets" / "emoji" / f"{emoji_key(emoji)}.png"
            if not path.exists(): continue
            with Image.open(path) as source:
                picture = source.convert("RGBA")
            self.emoji_art[emoji_key(emoji)] = ctk.CTkImage(picture, size=(24, 24))
            self.emoji_preview_art[emoji_key(emoji)] = ctk.CTkImage(picture, size=(17, 17))
        self.vars = {k: tk.StringVar(value=v) for k, v in self.data["last"].items()}
        if not self.vars["model"].get():
            self.vars["model"].set("iPhone 16")
        self.normalize_capacity("model", "capacity")
        if not self.vars["received"].get():
            self.vars["received"].set(NO_TRADE)
        self.normalize_capacity("received", "received_capacity")
        self.debit = tk.BooleanVar(value=self.data["selection"]["debit"])
        self.selected = {n: tk.BooleanVar(value=n in self.data["selection"]["installments"]) for n in range(1, 19)}
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self.build_header()
        self.build_body()
        self.build_footer()
        for var in [*self.vars.values(), self.debit, *self.selected.values()]:
            var.trace_add("write", self.changed)
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh()
        if self._native_icons:
            self.bind("<Configure>", self.queue_icon_update, add="+")
            self.queue_icon_update()
        if self.store.notice:
            self.after(200, lambda: messagebox.showwarning("Configurações recuperadas", self.store.notice))

    def button(self, parent, text, command, primary=False, **kw):
        return ctk.CTkButton(parent, text=text, command=command, height=38,
                             fg_color=YELLOW if primary else "#2B2E34",
                             hover_color="#DDC700" if primary else "#3B3F47",
                             text_color=BG if primary else "#FFFFFF",
                             font=ctk.CTkFont(size=13, weight="bold"), **kw)

    def queue_icon_update(self, event=None):
        if event is not None and event.widget is not self:
            return
        if self._icon_timer:
            self.after_cancel(self._icon_timer)
        self._icon_timer = self.after(120, self.apply_native_icon)

    def apply_native_icon(self):
        self._icon_timer = None
        if self._native_icons:
            return self._native_icons.apply()

    def destroy(self):
        if getattr(self, "_icon_timer", None):
            self.after_cancel(self._icon_timer)
        super().destroy()
        if getattr(self, "_native_icons", None):
            self._native_icons.close()

    def build_header(self):
        header = ctk.CTkFrame(self, fg_color=BG)
        header.grid(row=0, column=0, sticky="ew", padx=26, pady=(18, 12))
        header.grid_columnconfigure(1, weight=1)
        logo = ROOT / "assets" / "store-transparent.png"
        if logo.exists():
            logo_image = Image.open(logo)
            self.logo = ctk.CTkImage(logo_image, size=(180, round(180 * logo_image.height / logo_image.width)))
            ctk.CTkLabel(header, text="", image=self.logo).grid(row=0, column=0, rowspan=2, padx=(0, 24))
        ctk.CTkLabel(header, text="CALCULATOR", font=ctk.CTkFont(size=26, weight="bold"),
                     text_color="white", anchor="w").grid(row=0, column=1, sticky="sw")
        ctk.CTkLabel(header, text="Da simulação à conversa, em poucos cliques.", text_color=MUTED,
                     anchor="w").grid(row=1, column=1, sticky="nw")
        self.button(header, "Taxas e template", self.open_settings).grid(row=0, column=2, rowspan=2)

    def field(self, parent, label, key, row, col=0):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, sticky="ew", padx=8, pady=6)
        ctk.CTkLabel(frame, text=label, text_color=MUTED, anchor="w").pack(fill="x")
        entry = ctk.CTkEntry(frame, textvariable=self.vars[key], height=38,
                             fg_color="#101114", border_color="#363940", border_width=1)
        entry.pack(fill="x")
        return entry

    def build_body(self):
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=26)
        body.grid_columnconfigure(0, weight=5, uniform="body")
        body.grid_columnconfigure(1, weight=6, uniform="body")
        body.grid_rowconfigure(0, weight=1)
        left = ctk.CTkScrollableFrame(body, fg_color=PANEL, corner_radius=16)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        left.grid_columnconfigure((0, 1), weight=1)
        ctk.CTkLabel(left, text="01  APARELHO E VALORES", text_color=YELLOW,
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 8))
        self.model_dropdown = self.dropdown(left, "Aparelho da venda *", "model", self.model_options("model"), 1,
                                            command=lambda _value: self.update_capacity("model", "capacity"))
        self.capacity_dropdown = self.dropdown(left, "Capacidade da venda", "capacity", capacity_options(self.vars["model"].get()), 1, 1)
        self.color_entry = self.field(left, "Cor do aparelho da venda", "color", 2)
        self.field(left, "Preço PIX (R$) *", "price", 2, 1)
        self.received_dropdown = self.dropdown(left, "Aparelho recebido na troca", "received", self.model_options("received"), 3,
                                               command=lambda _value: self.update_capacity("received", "received_capacity"))
        self.received_capacity_dropdown = self.dropdown(left, "Capacidade recebida", "received_capacity",
                                                        self.received_capacities(), 3, 1)
        self.received_color_entry = self.field(left, "Cor do aparelho recebido", "received_color", 4)
        self.field(left, "Desconto na troca (R$)", "discount", 4, 1)
        self.update_capacity("received", "received_capacity")
        self.balance_label = ctk.CTkLabel(left, text="Saldo PIX: —", text_color=YELLOW,
                                          font=ctk.CTkFont(size=18, weight="bold"))
        self.balance_label.grid(row=5, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 0))
        ctk.CTkLabel(left, text="02  FORMAS DE PAGAMENTO", text_color=YELLOW,
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=6, column=0, columnspan=2, sticky="w", padx=10, pady=(24, 8))
        ctk.CTkLabel(left, text="✓  PIX sempre incluído", text_color="white").grid(row=7, column=0, sticky="w", padx=10)
        ctk.CTkCheckBox(left, text="Incluir débito", variable=self.debit, fg_color=YELLOW,
                        checkmark_color=BG, hover_color="#DDC700").grid(row=7, column=1, sticky="w", padx=10)
        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.grid(row=8, column=0, columnspan=2, sticky="ew", padx=8, pady=(14, 8))
        self.button(actions, "Selecionar todas", lambda: self.select_all(True), width=150).pack(side="left", padx=(0, 8))
        self.button(actions, "Limpar parcelas", lambda: self.select_all(False), width=135).pack(side="left")
        checks = ctk.CTkFrame(left, fg_color="transparent")
        checks.grid(row=9, column=0, columnspan=2, sticky="ew", padx=10, pady=10)
        checks.grid_columnconfigure((0, 1, 2, 3, 4, 5), weight=1)
        for n, variable in self.selected.items():
            ctk.CTkCheckBox(checks, text=f"{n}x", variable=variable, width=50,
                            checkbox_width=20, checkbox_height=20, fg_color=YELLOW,
                            checkmark_color=BG, hover_color="#DDC700").grid(row=(n - 1) // 6, column=(n - 1) % 6, sticky="w", pady=10)
        ctk.CTkLabel(left, text="Multiplicadores diretos sobre o saldo.\nParcelas iguais; total = parcela × quantidade.",
                     text_color=MUTED, justify="left", wraplength=390).grid(row=10, column=0, columnspan=2, sticky="w", padx=10, pady=(12, 10))
        right = ctk.CTkFrame(body, fg_color=PANEL, corner_radius=16)
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)
        ctk.CTkLabel(right, text="03  PRÉVIA DA MENSAGEM", text_color=YELLOW,
                     font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, sticky="w", padx=22, pady=(20, 6))
        ctk.CTkLabel(right, text="Atualiza enquanto você preenche.", text_color=MUTED).grid(row=1, column=0, sticky="w", padx=22)
        self.preview = ctk.CTkTextbox(right, fg_color="#101114", font=ctk.CTkFont(size=14),
                                      wrap="word", corner_radius=10, border_width=1, border_color="#2D3036")
        self.preview.grid(row=2, column=0, sticky="nsew", padx=20, pady=14)
        self.status = ctk.CTkLabel(right, text="", text_color=MUTED, wraplength=470, justify="left", anchor="w")
        self.status.grid(row=3, column=0, sticky="ew", padx=22, pady=(0, 8))
        buttons = ctk.CTkFrame(right, fg_color="transparent")
        buttons.grid(row=4, column=0, sticky="ew", padx=20, pady=(0, 12))
        buttons.grid_columnconfigure((0, 1), weight=1)
        self.copy_button = self.button(buttons, "Copiar mensagem", self.copy_message)
        self.copy_button.grid(row=0, column=0, sticky="ew", padx=(0, 8))
        self.wa_button = self.button(buttons, "Abrir WhatsApp ↗", self.open_whatsapp, primary=True)
        self.wa_button.grid(row=0, column=1, sticky="ew")
        ctk.CTkLabel(right, text="Você escolhe o contato e confirma o envio no WhatsApp.",
                     text_color=MUTED, font=ctk.CTkFont(size=11)).grid(row=5, column=0, pady=(0, 16))

    def build_footer(self):
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=26, pady=12)
        self.version_label = ctk.CTkLabel(footer, text=f"Versão {APP_VERSION}", text_color=MUTED,
                                          font=ctk.CTkFont(size=12))
        self.version_label.pack(side="left")
        signature = ctk.CTkFrame(footer, fg_color="transparent")
        signature.pack(side="right")
        self.by_label = ctk.CTkLabel(signature, text="by", text_color="white", cursor="hand2",
                                     font=ctk.CTkFont(size=14))
        self.by_label.pack(side="left", padx=(0, 8))
        self.by_label.bind("<Button-1>", lambda _event: webbrowser.open("https://silta.com.br"))
        logo = ROOT / "assets" / "silta.png"
        if logo.exists():
            self.silta_logo = ctk.CTkImage(Image.open(logo), size=(76, 30))
            self.silta_mark = ctk.CTkLabel(signature, text="", image=self.silta_logo, cursor="hand2")
            self.silta_mark.pack(side="left")
            self.silta_mark.bind("<Button-1>", lambda _event: webbrowser.open("https://silta.com.br"))

    def model_options(self, key):
        options = ([NO_TRADE] if key == "received" else []) + MODEL_OPTIONS
        saved = self.vars[key].get()
        # Keep a previously saved custom value selectable.
        return options + ([saved] if saved and saved not in options else [])

    def received_capacities(self):
        return ["—"] if self.vars["received"].get() == NO_TRADE else capacity_options(self.vars["received"].get())

    def normalize_capacity(self, model_key, capacity_key):
        if model_key == "received" and self.vars[model_key].get() in ("", NO_TRADE):
            self.vars[capacity_key].set("—")
            return
        options = capacity_options(self.vars[model_key].get())
        if self.vars[capacity_key].get() not in options:
            self.vars[capacity_key].set(options[0])

    def update_capacity(self, model_key, capacity_key):
        self.normalize_capacity(model_key, capacity_key)
        widget = self.capacity_dropdown if model_key == "model" else self.received_capacity_dropdown
        values = capacity_options(self.vars[model_key].get()) if model_key == "model" else self.received_capacities()
        widget.configure(values=values, state="disabled" if values == ["—"] else "readonly")
        if model_key == "received":
            self.received_color_entry.configure(state="disabled" if values == ["—"] else "normal")

    def dropdown(self, parent, label, key, values, row, col=0, command=None):
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=col, sticky="ew", padx=8, pady=6)
        ctk.CTkLabel(frame, text=label, text_color=MUTED, anchor="w").pack(fill="x")
        holder = ctk.CTkFrame(frame, fg_color="transparent", height=38)
        holder.pack(fill="x")
        holder.pack_propagate(False)
        widget = CompactDropdown(holder, variable=self.vars[key], values=values, command=command)
        widget.pack(fill="both", expand=True)
        return widget

    def select_all(self, value):
        for var in self.selected.values():
            var.set(value)

    def changed(self, *_):
        if self.pending:
            self.after_cancel(self.pending)
        self.pending = self.after(180, self.refresh)

    def persist(self):
        self.data["last"] = {k: "" if v.get() in (NO_TRADE, "—") else v.get()[:500] for k, v in self.vars.items()}
        self.data["selection"] = {"debit": self.debit.get(),
                                  "installments": [n for n, v in self.selected.items() if v.get()]}
        self.store.save(self.data)

    def refresh(self):
        if self.pending:
            self.after_cancel(self.pending)
        self.pending = None
        valid = False
        self.current_message = ""
        try:
            price = parse_money(self.vars["price"].get())
            discount = parse_money(self.vars["discount"].get(), optional=True)
            balance, rows = calculate(price, discount, self.data["rates"],
                                      [n for n, v in self.selected.items() if v.get()], self.debit.get())
            self.balance_label.configure(text=f"Saldo PIX: {money(balance)}")
            text = message(self.vars["model"].get(), self.vars["capacity"].get(),
                           "" if self.vars["received"].get() == NO_TRADE else self.vars["received"].get(),
                           price, discount, balance, rows, self.data["template"],
                           "" if self.vars["received_capacity"].get() == "—" else self.vars["received_capacity"].get(),
                           color=self.vars["color"].get(),
                           received_color="" if self.vars["received"].get() == NO_TRADE else self.vars["received_color"].get())
            self.current_message = text
            valid = True
            status = f"{len(text)} caracteres • Pronto para copiar ou abrir no WhatsApp."
        except ValueError as exc:
            if self.vars["price"].get().strip():
                text = f"Não foi possível montar a mensagem.\n\nMotivo: {exc}"
            else:
                text = "Preencha os dados do aparelho para ver a mensagem aqui."
            status = str(exc)
            self.balance_label.configure(text="Saldo PIX: —")
        try:
            self.persist()
        except OSError:
            status = "Não foi possível salvar as configurações. Verifique o acesso à pasta local."
        self.preview.configure(state="normal")
        self.preview.delete("1.0", "end")
        self.preview.insert("1.0", text)
        self.paint_preview_emojis(text)
        self.preview.configure(state="disabled")
        self.status.configure(text=status, text_color=MUTED if valid else "#FFB66E")
        for button in (self.copy_button, self.wa_button):
            button.configure(state="normal" if valid else "disabled")

    def paint_preview_emojis(self, text):
        """Inline color artwork over hidden Unicode; the underlying text stays intact."""
        self._preview_photos = []
        variants = {emoji for emoji in TEMPLATE_EMOJIS} | {emoji.replace("️", "") for emoji in TEMPLATE_EMOJIS}
        pattern = "|".join(re.escape(emoji) for emoji in sorted(variants, key=len, reverse=True))
        widget = self.preview._textbox
        widget.tag_configure("emoji-source", elide=True)
        matches = []
        count = tk.IntVar(self)
        cursor = "1.0"
        while True:
            start = widget.search(pattern, cursor, regexp=True, stopindex="end", count=count)
            if not start:
                break
            length = count.get()
            line, column = str(start).split(".")
            end = f"{line}.{int(column) + length}"
            matches.append((str(start), length, widget.get(start, end)))
            cursor = end
        for index, length, emoji in reversed(matches):
            art = self.emoji_preview_art.get(emoji_key(emoji))
            if art is None:
                continue
            photo = art.create_scaled_photo_image(self.preview._get_widget_scaling(), "dark")
            self._preview_photos.append(photo)
            widget.image_create(index, image=photo, padx=1)
            line, column = index.split(".")
            widget.tag_add("emoji-source", f"{line}.{int(column) + 1}", f"{line}.{int(column) + length + 1}")

    def copy_message(self):
        self.refresh()
        if self.current_message:
            self.clipboard_clear()
            self.clipboard_append(self.current_message)
            self.update_idletasks()
            self.status.configure(text="Mensagem copiada. Cole na conversa desejada.")

    def open_whatsapp(self):
        self.refresh()
        if self.current_message:
            url = whatsapp_url(self.current_message)
            if len(url) > 8000:
                self.copy_message()
                messagebox.showinfo("Mensagem longa", "Mensagem copiada. O link ficou longo para alguns navegadores; cole diretamente no WhatsApp.")
                return
            try:
                opened = webbrowser.open(url)
            except webbrowser.Error:
                opened = False
            if not opened:
                self.copy_message()
                messagebox.showinfo("WhatsApp", "Não foi possível abrir o navegador. A mensagem foi copiada para você colar.")

    def open_settings(self):
        if self.settings_window and self.settings_window.winfo_exists():
            self.settings_window.focus()
            return
        win = self.settings_window = ctk.CTkToplevel(self)
        win.title("Taxas e template • AiTrend")
        win.geometry("760x740")
        win.minsize(650, 600)
        win.transient(self)
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(0, weight=1)
        tabs = ctk.CTkTabview(win, segmented_button_selected_color="#655D00",
                              segmented_button_selected_hover_color="#7B7000")
        win.settings_tabs = tabs
        tabs.grid(row=0, column=0, sticky="nsew", padx=16, pady=12)
        rates_tab, template_tab = tabs.add("Multiplicadores"), tabs.add("Template da mensagem")
        rates_tab.grid_columnconfigure((0, 1, 2), weight=1)
        ctk.CTkLabel(rates_tab, text="Valor final = saldo × multiplicador. Ex.: 1,03 = acréscimo de 3%.",
                     wraplength=620).grid(row=0, column=0, columnspan=3, padx=12, pady=12)
        rate_vars = {}
        for i, (key, val) in enumerate(self.data["rates"].items()):
            frame = ctk.CTkFrame(rates_tab, fg_color="transparent")
            frame.grid(row=1 + i // 3, column=i % 3, sticky="ew", padx=12, pady=6)
            ctk.CTkLabel(frame, text="Débito" if key == "debito" else f"{key}x", width=50).pack(side="left")
            rate_vars[key] = tk.StringVar(value=val)
            ctk.CTkEntry(frame, textvariable=rate_vars[key], width=125, height=34).pack(side="left")
        template_tab.grid_columnconfigure(0, weight=1)
        template_tab.grid_rowconfigure(3, weight=1)
        ctk.CTkLabel(template_tab, text="Venda: {venda_modelo}, {venda_capacidade}, {venda_cor}, {venda_preco}\n"
                                        "Troca: {troca_modelo}, {troca_capacidade}, {troca_cor}, {troca_valor}\n"
                                        "Pagamento: {pix}, {debito}, {pagamentos}\n\n"
                                        "{pix} é o valor PIX obrigatório; o texto e a posição são livres.\n"
                                        "{pagamentos}: só parcelas. {debito}: só o valor do débito.\nLinhas com todos os campos vazios são omitidas. Chaves literais: {{ e }}.",
                     justify="left", wraplength=650).grid(row=0, column=0, sticky="w", padx=12, pady=12)
        editor = win.template_editor = ctk.CTkTextbox(template_tab, wrap="word", font=ctk.CTkFont(size=14))
        editor.grid(row=3, column=0, sticky="nsew", padx=12, pady=(0, 12))
        editor.insert("1.0", self.data["template"])
        toolbar = ctk.CTkFrame(template_tab, fg_color="transparent")
        toolbar.grid(row=1, column=0, sticky="ew", padx=12, pady=(0, 8))
        emoji_panel = ctk.CTkFrame(template_tab, fg_color="#101114", corner_radius=8)
        emoji_panel.grid(row=2, column=0, sticky="ew", padx=12, pady=(0, 8))
        emoji_panel.grid_columnconfigure(tuple(range(10)), weight=1)

        def insert_emoji(emoji):
            selection = editor.tag_ranges("sel")
            if selection:
                start = str(selection[0])
                editor.delete(selection[0], selection[1])
                editor.mark_set("insert", start)
            editor.insert("insert", emoji)
            editor.see("insert")
            editor.focus_set()

        win.insert_emoji = insert_emoji
        win.emoji_buttons = {}
        for index, emoji in enumerate(TEMPLATE_EMOJIS):
            art = self.emoji_art.get(emoji_key(emoji))
            button = ctk.CTkButton(emoji_panel, text="" if art else emoji, image=art, width=40, height=36,
                                   fg_color="transparent", hover_color="#655D00",
                                   font=ctk.CTkFont(family="Segoe UI Emoji" if sys.platform == "win32" else "Arial", size=22),
                                   command=lambda value=emoji: insert_emoji(value))
            button.grid(row=index // 10, column=index % 10, sticky="ew", padx=3, pady=3)
            win.emoji_buttons[emoji] = button
        credit = ctk.CTkLabel(emoji_panel, text="Emojis: Twemoji · CC BY 4.0", cursor="hand2",
                              text_color=MUTED, font=ctk.CTkFont(size=10))
        credit.grid(row=3, column=0, columnspan=10, sticky="e", padx=8, pady=(0, 4))
        credit.bind("<Button-1>", lambda _event: webbrowser.open("https://github.com/twitter/twemoji"))

        def toggle_emojis():
            if emoji_panel.winfo_manager():
                emoji_panel.grid_remove()
                win.emoji_toggle.configure(text="Inserir emoji")
            else:
                emoji_panel.grid()
                win.emoji_toggle.configure(text="Fechar emojis")

        win.emoji_toggle = self.button(toolbar, "Inserir emoji", toggle_emojis, width=140)
        win.emoji_toggle.pack(side="left")
        ctk.CTkLabel(toolbar, text="Clique no texto e escolha um emoji.", text_color=MUTED).pack(side="left", padx=12)
        emoji_panel.grid_remove()
        bar = ctk.CTkFrame(win, fg_color="transparent")
        bar.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 16))

        def restore():
            if messagebox.askyesno("Restaurar padrões", "Restaurar taxas, template e seleção de pagamentos? Os dados do aparelho serão mantidos.", parent=win):
                base = defaults()
                for key, var in rate_vars.items():
                    var.set(base["rates"][key])
                editor.delete("1.0", "end")
                editor.insert("1.0", base["template"])
                win.restore_selection = True

        def save():
            try:
                rates = {k: str(parse_rate(v.get())) for k, v in rate_vars.items()}
                template = editor.get("1.0", "end-1c")
                validate_template(template)
                updated = dict(self.data, rates=rates, template=template)
                self.store.save(updated)
            except (ValueError, OSError) as exc:
                messagebox.showerror("Não foi possível salvar", str(exc), parent=win)
                return
            self.data = updated
            if getattr(win, "restore_selection", False):
                self.debit.set(False)
                self.select_all(True)
            self.refresh()
            win.destroy()

        self.button(bar, "Restaurar padrões", restore).pack(side="left")
        win.save_template_button = self.button(bar, "Salvar alterações", save, primary=True)
        win.save_template_button.pack(side="right")
        self.button(bar, "Cancelar", win.destroy, width=95).pack(side="right", padx=10)

    def close(self):
        try:
            self.persist()
        except OSError as exc:
            if not messagebox.askyesno("Sair sem salvar?", f"Não foi possível salvar: {exc}\nSair mesmo assim?"):
                return
        self.destroy()


def main():
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("br.com.silta.AiTrendCalculator.v1_4")
    if "--self-test" in sys.argv:
        # Headless smoke test used by the build.
        store = SettingsStore()
        data = store.load()
        balance, rows = calculate(parse_money("1.000,00"), parse_money("100"), data["rates"], [1, 3, 18], True)
        text = message("iPhone teste", "128 GB", "Aparelho teste", parse_money("1000"), parse_money("100"), balance, rows, data["template"])
        assert balance == parse_money("900")
        assert rows[-1].total == parse_money("1125")
        assert "PIX: R$ 900,00" in text
        app = App()
        app.withdraw()
        app.model_dropdown.set("iPhone 15 Pro Max")
        app.model_dropdown.cget("command")("iPhone 15 Pro Max")
        assert app.vars["capacity"].get() == "256 GB"
        app.received_dropdown.set("iPhone 11")
        app.received_dropdown.cget("command")("iPhone 11")
        app.received_capacity_dropdown.set("128 GB")
        app.vars["color"].set("Preto")
        app.vars["received_color"].set("Branco")
        app.vars["price"].set("1000")
        app.vars["discount"].set("100")
        app.refresh()
        assert app.title().endswith(f"v{APP_VERSION}")
        assert app.version_label.cget("text") == f"Versão {APP_VERSION}"
        native_icon_details = app.apply_native_icon()
        assert app.current_message
        assert "iPhone 11" in app.current_message and "128 GB" in app.current_message
        assert "Preto" in app.current_message and "Branco" in app.current_message
        assert int(app.model_dropdown.cget("height")) == 8
        app.vars["discount"].set("2000")
        app.refresh()
        assert not app.current_message
        assert "Motivo: O desconto não pode ser maior que o preço PIX." in app.preview.get("1.0", "end-1c")
        app.vars["price"].set("")
        app.refresh()
        assert app.preview.get("1.0", "end-1c") == "Preencha os dados do aparelho para ver a mensagem aqui."
        app.vars["price"].set("1000")
        app.vars["discount"].set("100")
        app.refresh()
        assert app.current_message
        app.copy_message()
        assert app.clipboard_get() == app.current_message
        app.open_settings()
        app.update()
        app.settings_window.settings_tabs.set("Template da mensagem")
        app.settings_window.template_editor.mark_set("insert", "1.0")
        app.settings_window.emoji_toggle.invoke()
        app.settings_window.emoji_buttons["📱"].invoke()
        assert app.settings_window.template_editor.get("1.0", "end-1c").startswith("📱")
        assert app.settings_window.emoji_buttons["📱"].cget("image") is not None
        app.data["template"] = "📱 {modelo} {cor}\nPIX: {pix}\n{debito}\n{pagamentos}"
        app.refresh()
        assert app.preview._textbox.image_names()
        assert app.preview.get("1.0", "end-1c") == app.current_message
        app.settings_window.destroy()
        app.destroy()
        (store.directory / "self-test-result.json").write_text(json.dumps({"ok": True, "version": APP_VERSION, "frozen": bool(getattr(sys, "frozen", False)), "native_icon": native_icon_details, "checks": ["decimal", "settings", "assets", "gui", "preview", "clipboard", "settings_window", "dropdowns", "received_capacity", "native_ico", "emoji_picker", "color_emoji_art", "unicode_preserved", "device_colors", "separate_payment_fields", "version", "preview_error_reason"]}, indent=2), encoding="utf-8")
        return
    App().mainloop()


if __name__ == "__main__":
    main()
