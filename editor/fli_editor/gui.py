from __future__ import annotations

import os
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import __version__, container, icons, paths, safety, steam, theme
from .savefile import S32_MAX, SaveFile

TAB_NAMES = ("Player", "Lives", "Ginormosia", "Settings")

def format_play_time(seconds: int) -> str:
    h, rem = divmod(max(0, int(seconds)), 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m {s}s"

class TabHost:
    def __init__(self, parent: ctk.CTkFrame, on_change) -> None:
        self._current = TAB_NAMES[0]
        self._on_change = on_change
        self.bar = ctk.CTkFrame(parent, fg_color=theme.CARD, corner_radius=theme.RADIUS, border_width=1, border_color=theme.BORDER)
        self._buttons: dict[str, ctk.CTkButton] = {}
        self._underlines: dict[str, ctk.CTkFrame] = {}
        for name in TAB_NAMES:
            cell = ctk.CTkFrame(self.bar, fg_color="transparent")
            cell.pack(side="left", fill="both", expand=True, padx=4, pady=(6, 0))
            btn = ctk.CTkButton(
                cell,
                text=name,
                command=lambda n=name: self.set(n),
                fg_color="transparent",
                hover_color=theme.INPUT,
                text_color=theme.MUTED,
                corner_radius=theme.RADIUS_SM,
                height=32,
            )
            btn.pack(fill="x")
            line = ctk.CTkFrame(cell, height=3, fg_color="transparent")
            line.pack(fill="x", pady=(4, 0))
            self._buttons[name] = btn
            self._underlines[name] = line
        self.bar.pack(fill="x")
        self.pages = {
            name: ctk.CTkFrame(parent, fg_color="transparent")
            for name in TAB_NAMES
        }
        self._paint()

    def get(self) -> str:
        return self._current

    def set(self, name: str) -> None:
        if name not in self.pages:
            raise KeyError(name)
        self._current = name
        self._paint()
        self._on_change(name)

    def tab(self, name: str) -> ctk.CTkFrame:
        return self.pages[name]

    def _paint(self) -> None:
        for name, page in self.pages.items():
            page.pack_forget()
            active = name == self._current
            self._buttons[name].configure(text_color=theme.GOLD if active else theme.MUTED)
            self._underlines[name].configure(fg_color=theme.GOLD if active else "transparent")
        self.pages[self._current].pack(fill="both", expand=True, pady=(8, 0))

class EditorApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"FL-i Save Editor v{__version__}")
        self.geometry("1100x760")
        self.minsize(900, 600)
        self.configure(fg_color=theme.BG)
        self.save: SaveFile | None = None
        self._chrome: list[ctk.CTkImage] = []
        self._images: list[ctk.CTkImage] = []
        self.gold_entry: ctk.CTkEntry | None = None
        self.name_entry: ctk.CTkEntry | None = None
        self.island_entry: ctk.CTkEntry | None = None
        self.play_entry: ctk.CTkEntry | None = None
        self.play_human: ctk.CTkLabel | None = None
        self.level_entries: dict[str, ctk.CTkEntry] = {}
        self.exp_entries: dict[str, ctk.CTkEntry] = {}
        self.rank_entries: dict[str, ctk.CTkEntry] = {}
        self.area_now: dict[str, ctk.CTkEntry] = {}
        self.area_release: dict[str, ctk.CTkEntry] = {}
        self.area_points: dict[str, ctk.CTkEntry] = {}

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        self._build_top_bar()
        self._build_status_banner()
        self._build_config()
        self._build_tabs()
        self._build_footer()
        self._set_status("Open a *gamedata*.bin to edit.")

    def _ctk_icon(self, name: str, size: int = 28, *, keep: bool = False) -> ctk.CTkImage:
        img = icons.image(name)
        cimg = ctk.CTkImage(light_image=img, dark_image=img, size=(size, size))
        (self._chrome if keep else self._images).append(cimg)
        return cimg

    def _card(self, parent, **kw) -> ctk.CTkFrame:
        opts = dict(fg_color=theme.CARD, corner_radius=theme.RADIUS, border_width=1, border_color=theme.BORDER)
        opts.update(kw)
        return ctk.CTkFrame(parent, **opts)

    def _entry(self, parent, width: int = 200) -> ctk.CTkEntry:
        return ctk.CTkEntry(
            parent,
            width=width,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_SM,
        )

    def _primary(self, parent, text, command, image=None, width: int = 150, **kw) -> ctk.CTkButton:
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            image=image,
            compound="left",
            width=width,
            fg_color=theme.PRIMARY,
            hover_color=theme.PRIMARY_HOVER,
            text_color="#ffffff",
            corner_radius=theme.RADIUS_SM,
            **kw,
        )

    def _secondary(self, parent, text, command, image=None, width: int = 120, **kw) -> ctk.CTkButton:
        return ctk.CTkButton(
            parent,
            text=text,
            command=command,
            image=image,
            compound="left",
            width=width,
            fg_color=theme.INPUT,
            hover_color=theme.BORDER,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_SM,
            **kw,
        )

    def _muted(self, parent, text: str, **kw) -> ctk.CTkLabel:
        return ctk.CTkLabel(parent, text=text, text_color=theme.MUTED, **kw)

    def _heading(self, parent, text: str) -> ctk.CTkLabel:
        return ctk.CTkLabel(parent, text=text, font=ctk.CTkFont(size=16, weight="bold"), text_color=theme.TEXT, anchor="w")

    def _build_top_bar(self) -> None:
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="ew", padx=16, pady=(16, 8))
        self._primary(bar, "Open Save File", self.open_save, image=self._ctk_icon("folder", 18, keep=True), width=170).pack(
            side="left"
        )
        self._primary(
            bar, "Open Steam Save", self.open_steam_save, image=self._ctk_icon("steam", 18, keep=True), width=180
        ).pack(side="left", padx=(8, 0))

    def _pill(self, parent, text: str) -> ctk.CTkLabel:
        wrap = ctk.CTkFrame(parent, fg_color=theme.INPUT, corner_radius=12, border_width=1, border_color=theme.BORDER)
        wrap.pack(side="left", padx=(8, 0))
        lab = ctk.CTkLabel(wrap, text=text, text_color=theme.TEXT, padx=10, pady=4)
        lab.pack()
        return lab

    def _build_status_banner(self) -> None:
        banner = self._card(self)
        banner.grid(row=1, column=0, sticky="ew", padx=16, pady=4)
        self.file_label = ctk.CTkLabel(banner, text="No save loaded", anchor="w", text_color=theme.TEXT)
        self.file_label.pack(side="left", padx=14, pady=12)
        pills = ctk.CTkFrame(banner, fg_color="transparent")
        pills.pack(side="right", padx=12)
        self.version_label = self._pill(pills, "Save Ver: —")
        self.engine_label = self._pill(pills, "Engine: —")
        self.class_label = self._pill(pills, "Class: —")

    def _build_config(self) -> None:
        wrap = self._card(self)
        wrap.grid(row=2, column=0, sticky="ew", padx=16, pady=4)
        remembered = container.remembered_aes_key_text()
        exe = steam.remembered_shipping_exe()
        self._config_open = not (bool(remembered) and bool(exe))

        header = ctk.CTkFrame(wrap, fg_color="transparent")
        header.pack(fill="x", padx=8, pady=6)
        self._config_toggle = ctk.CTkButton(
            header,
            text="",
            command=self._toggle_config,
            fg_color="transparent",
            hover_color=theme.INPUT,
            anchor="w",
            text_color=theme.TEXT,
            font=ctk.CTkFont(size=14, weight="bold"),
        )
        self._config_toggle.pack(fill="x")

        self._config_body = ctk.CTkFrame(wrap, fg_color="transparent")
        row_k = ctk.CTkFrame(self._config_body, fg_color="transparent")
        row_k.pack(fill="x", padx=12, pady=(0, 8))
        self._muted(row_k, "AES Save Key (32 ASCII / 64 hex)").pack(anchor="w")
        key_row = ctk.CTkFrame(row_k, fg_color="transparent")
        key_row.pack(fill="x", pady=(4, 0))
        self.key_entry = self._entry(key_row, width=480)
        self.key_entry.pack(side="left", fill="x", expand=True)
        if remembered:
            self.key_entry.insert(0, remembered)
        self._secondary(key_row, "Extract from EXE", self.extract_key, width=150).pack(side="left", padx=(8, 0))

        row_g = ctk.CTkFrame(self._config_body, fg_color="transparent")
        row_g.pack(fill="x", padx=12, pady=(0, 12))
        self._muted(row_g, "Game EXE").pack(anchor="w")
        game_row = ctk.CTkFrame(row_g, fg_color="transparent")
        game_row.pack(fill="x", pady=(4, 0))
        self.game_entry = self._entry(game_row, width=420)
        self.game_entry.pack(side="left", fill="x", expand=True)
        if exe:
            self.game_entry.insert(0, str(exe))
        self._secondary(game_row, "Browse...", self.locate_game, width=100).pack(side="left", padx=(8, 0))
        self._sync_config()

    def _toggle_config(self) -> None:
        self._config_open = not self._config_open
        self._sync_config()

    def _sync_config(self) -> None:
        mark = "v" if self._config_open else ">"
        self._config_toggle.configure(text=f"  {mark}  Configuration")
        if self._config_open:
            self._config_body.pack(fill="x")
        else:
            self._config_body.pack_forget()

    def _build_tabs(self) -> None:
        host = ctk.CTkFrame(self, fg_color="transparent")
        host.grid(row=3, column=0, sticky="nsew", padx=16, pady=4)
        host.grid_rowconfigure(1, weight=1)
        host.grid_columnconfigure(0, weight=1)
        self.tabs = TabHost(host, self._on_tab)
        self.tabs._buttons["Lives"].configure(image=self._ctk_icon("life0003", 16, keep=True), compound="left")
        self.tabs._buttons["Player"].configure(image=self._ctk_icon("name", 16, keep=True), compound="left")
        self.tabs._buttons["Ginormosia"].configure(image=self._ctk_icon("island", 16, keep=True), compound="left")
        self.tabs._buttons["Settings"].configure(image=self._ctk_icon("gear", 16, keep=True), compound="left")
        self.player_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Player"), fg_color="transparent")
        self.player_scroll.pack(fill="both", expand=True)
        self.lives_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Lives"), fg_color="transparent")
        self.lives_scroll.pack(fill="both", expand=True)
        self.gin_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Ginormosia"), fg_color="transparent")
        self.gin_scroll.pack(fill="both", expand=True)
        self.settings_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Settings"), fg_color="transparent")
        self.settings_scroll.pack(fill="both", expand=True)
        self.fields = self.player_scroll
        self._fill_settings()
        self._empty_player()

    def _on_tab(self, name: str) -> None:
        del name

    def _fill_settings(self) -> None:
        for w in self.settings_scroll.winfo_children():
            w.destroy()
        card = self._card(self.settings_scroll)
        card.pack(fill="x", pady=8, padx=4)
        self._heading(card, "Backups").pack(anchor="w", padx=14, pady=(12, 4))
        self._muted(card, str(paths.BACKUP_ROOT), wraplength=720, anchor="w", justify="left").pack(
            fill="x", padx=14, pady=(0, 8)
        )
        self._secondary(
            card, "Open backup folder", self.open_backup_folder, image=self._ctk_icon("backup", 18), width=180
        ).pack(padx=14, pady=(0, 12), anchor="w")
        note = self._card(self.settings_scroll)
        note.pack(fill="x", pady=8, padx=4)
        self._muted(
            note,
            "File writes stay locked while NFL1-Win64-Shipping.exe is running. Close the game before applying changes.",
            wraplength=720,
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=14, pady=12)

    def _build_footer(self) -> None:
        footer = self._card(self)
        footer.grid(row=4, column=0, sticky="ew", padx=16, pady=(4, 16))
        self.status_label = ctk.CTkLabel(footer, text="", anchor="w", text_color=theme.MUTED)
        self.status_label.pack(side="left", padx=14, pady=10)
        actions = ctk.CTkFrame(footer, fg_color="transparent")
        actions.pack(side="right", padx=10, pady=8)
        self._secondary(
            actions, "Backup Save", self.backup_save, image=self._ctk_icon("backup", 16, keep=True), width=140
        ).pack(side="left", padx=4)
        self._primary(actions, "Apply Changes", self.apply_changes, width=140).pack(side="left", padx=4)
        self._primary(
            actions, "Save & Launch Game", self.save_and_launch, image=self._ctk_icon("steam", 16, keep=True), width=180
        ).pack(side="left", padx=4)

    def _set_status(self, text: str) -> None:
        self.status_label.configure(text=text)

    def _clear(self, frame) -> None:
        for w in frame.winfo_children():
            w.destroy()

    def _empty_player(self) -> None:
        self._muted(self.player_scroll, "Open a *gamedata*.bin to edit.", anchor="w").pack(fill="x", padx=8, pady=8)

    def _profile_label(self, parent, icon: str, text: str) -> None:
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.pack(side="left", padx=(0, 10))
        ctk.CTkLabel(wrap, text="", image=self._ctk_icon(icon), width=28).pack(side="left")
        ctk.CTkLabel(wrap, text=text, width=130, anchor="w", text_color=theme.TEXT).pack(side="left", padx=(8, 0))

    def _typed_key(self) -> str | None:
        text = self.key_entry.get().strip()
        return text or None

    def _set_key_text(self, text: str) -> None:
        self.key_entry.delete(0, "end")
        self.key_entry.insert(0, text)
        container.remember_aes_key_text(text)

    def extract_key(self) -> None:
        hint = self._game_hint()
        exe = steam.shipping_exe_from_hint(hint) if hint else None
        if exe is None and not self.locate_game():
            return
        exe = steam.shipping_exe_from_hint(self._game_hint() or Path())
        if exe is None:
            messagebox.showerror("FL-i Save Editor", "Pick NFL1-Win64-Shipping.exe first.")
            return
        if self.save is not None:
            raw = self.save.raw
        else:
            name = filedialog.askopenfilename(
                title="Pick a *gamedata*.bin so the editor can test the key",
                filetypes=[
                    ("Fantasy Life i save", "*-gamedata.bin;*gamedata*.bin;*.bin"),
                    ("All files", "*.*"),
                ],
            )
            if not name:
                return
            raw = Path(name).read_bytes()
        try:
            key = container.key_from_game(exe, raw)
        except OSError as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        if key is None:
            messagebox.showerror(
                "FL-i Save Editor",
                "No 32-byte save key in that exe decrypted this file. Pick the shipping exe, not a launcher.",
            )
            return
        self._set_key_text(container.key_as_hex(key))
        messagebox.showinfo("FL-i Save Editor", "Key extracted from the exe and pasted into the AES field.")
        self._set_status("AES key extracted from the game exe.")

    def _game_hint(self) -> Path | None:
        text = self.game_entry.get().strip()
        return Path(text) if text else None

    def _persist_keys(self) -> None:
        text = self.key_entry.get().strip()
        if text:
            container.remember_aes_key_text(text)
        hint = self._game_hint()
        if hint:
            exe = steam.shipping_exe_from_hint(hint)
            if exe:
                steam.remember_shipping_exe(exe)

    def _load(self, path: Path) -> None:
        self._persist_keys()
        try:
            self.save = SaveFile.load(path, typed_key=self._typed_key(), game_exe=self._game_hint())
        except container.ContainerError as e:
            if "encrypted" in str(e).lower() and not self._typed_key() and self.locate_game():
                try:
                    self.save = SaveFile.load(path, typed_key=self._typed_key(), game_exe=self._game_hint())
                except Exception as e2:
                    messagebox.showerror("FL-i Save Editor", str(e2))
                    self._set_status(str(e2))
                    return
            else:
                messagebox.showerror("FL-i Save Editor", str(e))
                self._set_status(str(e))
                return
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._set_key_text(container.key_as_hex(self.save.key))
        self.file_label.configure(text=f"Loaded: {path.name}")
        self.version_label.configure(text=f"Save Ver: {self.save.save_game_version}")
        self.engine_label.configure(text=f"Engine: {self.save.engine_version_string}")
        self.class_label.configure(text=f"Class: {self.save.save_class}")
        self.refresh_fields()
        self._set_status("Save file verified. All values ready to edit.")

    def refresh_fields(self) -> None:
        self._images.clear()
        self._clear(self.player_scroll)
        self._clear(self.lives_scroll)
        self._clear(self.gin_scroll)
        self.gold_entry = None
        self.name_entry = None
        self.island_entry = None
        self.play_entry = None
        self.play_human = None
        self.level_entries = {}
        self.exp_entries = {}
        self.rank_entries = {}
        self.area_now = {}
        self.area_release = {}
        self.area_points = {}
        if self.save is None:
            self._empty_player()
            return
        self._fill_player()
        self._fill_lives()
        self._fill_ginormosia()
        self._fill_settings()

    def _fill_player(self) -> None:
        body = ctk.CTkFrame(self.player_scroll, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=65)
        body.grid_columnconfigure(1, weight=35)
        profile = self._card(body)
        profile.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        summary = self._card(body)
        summary.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)

        self._heading(profile, "Character Profile").pack(anchor="w", padx=16, pady=(14, 8))

        try:
            name = self.save.character_name if self.save else None
        except Exception:
            name = None
        if name is not None:
            row = ctk.CTkFrame(profile, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=8)
            self._profile_label(row, "name", "Character Name")
            self.name_entry = self._entry(row, width=220)
            self.name_entry.insert(0, name)
            self.name_entry.pack(side="left", fill="x", expand=True)
            self._secondary(row, "Save", self.save_name, width=80).pack(side="left", padx=(8, 0))

        if self.save is not None and self.save.play is not None:
            grow = ctk.CTkFrame(profile, fg_color="transparent")
            grow.pack(fill="x", padx=16, pady=8)
            self._profile_label(grow, "gold", "Gold (Dosh)")
            self.gold_entry = self._entry(grow, width=140)
            self.gold_entry.insert(0, str(self.save.money))
            self.gold_entry.pack(side="left")
            self._secondary(grow, "+10,000", lambda: self._bump_gold(10_000), width=80).pack(side="left", padx=(8, 0))
            self._secondary(grow, "+100,000", lambda: self._bump_gold(100_000), width=90).pack(side="left", padx=(6, 0))
            self._secondary(grow, "MAX", self._max_gold, width=60).pack(side="left", padx=(6, 0))
            self._secondary(grow, "Save", self.save_gold, width=80).pack(side="left", padx=(8, 0))

            trow = ctk.CTkFrame(profile, fg_color="transparent")
            trow.pack(fill="x", padx=16, pady=(8, 4))
            self._profile_label(trow, "time", "Play Time")
            self.play_entry = self._entry(trow, width=140)
            self.play_entry.insert(0, str(self.save.play_time_seconds))
            self.play_entry.pack(side="left")
            self._secondary(trow, "Save", self.save_play_time, width=80).pack(side="left", padx=(8, 0))
            self.play_human = self._muted(profile, format_play_time(self.save.play_time_seconds), anchor="w")
            self.play_human.pack(fill="x", padx=(174, 16), pady=(0, 16))
            self.play_entry.bind("<KeyRelease>", self._on_play_time_typed)
        elif name is None:
            self._muted(profile, "Play data was not parsed.", anchor="w").pack(fill="x", padx=16, pady=12)

        self._heading(summary, "Current Life Summary").pack(anchor="w", padx=16, pady=(14, 8))
        grid = ctk.CTkFrame(summary, fg_color="transparent")
        grid.pack(fill="x", padx=12, pady=4)
        lives = []
        if self.save is not None:
            lives = [life for life in self.save.lives() if int(life["level"]) > 0]
            lives.sort(key=lambda life: int(life["level"]), reverse=True)
        if not lives:
            self._muted(grid, "No active lives to summarize.", anchor="w").pack(fill="x", padx=4, pady=8)
        else:
            for i, life in enumerate(lives[:6]):
                cell = ctk.CTkFrame(grid, fg_color=theme.INPUT, corner_radius=theme.RADIUS_SM)
                cell.grid(row=i // 2, column=i % 2, sticky="ew", padx=4, pady=4)
                ctk.CTkLabel(cell, text="", image=self._ctk_icon(life["id"], 24)).pack(side="left", padx=(8, 4), pady=8)
                ctk.CTkLabel(cell, text=life["name"], text_color=theme.TEXT, anchor="w").pack(side="left")
                ctk.CTkLabel(cell, text=f"Lv. {life['level']}", text_color=theme.MUTED).pack(side="right", padx=8)
            grid.grid_columnconfigure(0, weight=1)
            grid.grid_columnconfigure(1, weight=1)
        island = "—"
        if self.save is not None and self.save.play is not None:
            try:
                island = self.save.island_name or "—"
            except Exception:
                island = "—"
        island_row = ctk.CTkFrame(summary, fg_color="transparent")
        island_row.pack(fill="x", padx=16, pady=(8, 16))
        ctk.CTkLabel(island_row, text="", image=self._ctk_icon("island", 22)).pack(side="left")
        ctk.CTkLabel(island_row, text=f"Island: {island}", text_color=theme.TEXT, anchor="w").pack(side="left", padx=8)

    def _fill_lives(self) -> None:
        head = ctk.CTkFrame(self.lives_scroll, fg_color="transparent")
        head.pack(fill="x", pady=(4, 8), padx=4)
        self._muted(head, "", width=36).pack(side="left")
        self._muted(head, "Life", width=160, anchor="w").pack(side="left", padx=8)
        lvl = ctk.CTkFrame(head, fg_color="transparent")
        lvl.pack(side="left")
        ctk.CTkLabel(lvl, text="", image=self._ctk_icon("level", 16), width=18).pack(side="left")
        self._muted(lvl, "Level", width=62, anchor="w").pack(side="left")
        exp = ctk.CTkFrame(head, fg_color="transparent")
        exp.pack(side="left", padx=4)
        ctk.CTkLabel(exp, text="", image=self._ctk_icon("exp", 16), width=18).pack(side="left")
        self._muted(exp, "EXP", width=82, anchor="w").pack(side="left")
        rk = ctk.CTkFrame(head, fg_color="transparent")
        rk.pack(side="left", padx=4)
        ctk.CTkLabel(rk, text="", image=self._ctk_icon("rank", 16), width=18).pack(side="left")
        self._muted(rk, "Rank", width=42, anchor="w").pack(side="left")
        if self.save is None:
            return
        for i, life in enumerate(self.save.lives()):
            shade = theme.CARD if i % 2 == 0 else theme.ROW_ALT
            r = ctk.CTkFrame(self.lives_scroll, fg_color=shade, corner_radius=theme.RADIUS_SM)
            r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text="", image=self._ctk_icon(life["id"], 32), width=36).pack(side="left", padx=(6, 0), pady=6)
            ctk.CTkLabel(r, text=life["name"], width=160, anchor="w", text_color=theme.TEXT).pack(side="left", padx=8)
            e = self._entry(r, width=80)
            e.insert(0, str(life["level"]))
            e.pack(side="left")
            self.level_entries[life["id"]] = e
            exp = self.save._life_exp.get(life["id"], (0, 0))[1]
            ex = self._entry(r, width=100)
            ex.insert(0, str(exp))
            ex.pack(side="left", padx=4)
            self.exp_entries[life["id"]] = ex
            rk = self.save._life_rank.get(life["id"], (0, 0))[1]
            rr = self._entry(r, width=60)
            rr.insert(0, str(rk))
            rr.pack(side="left", padx=4)
            self.rank_entries[life["id"]] = rr
        if self.level_entries:
            self._primary(self.lives_scroll, "Save lives", self.save_levels, width=140).pack(pady=12)

    def _fill_ginormosia(self) -> None:
        island_card = self._card(self.gin_scroll)
        island_card.pack(fill="x", pady=8, padx=4)
        if self.save is not None and self.save.play is not None:
            row = ctk.CTkFrame(island_card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=14)
            self._profile_label(row, "island", "Island Name")
            self.island_entry = self._entry(row, width=240)
            self.island_entry.insert(0, self.save.island_name)
            self.island_entry.pack(side="left", fill="x", expand=True)
            self._secondary(row, "Save", self.save_island, width=80).pack(side="left", padx=(8, 0))
        else:
            self._muted(island_card, "Island name was not parsed.", anchor="w").pack(fill="x", padx=16, pady=12)

        banner = self._card(self.gin_scroll, fg_color=theme.INPUT)
        banner.pack(fill="x", pady=8, padx=4)
        self._muted(
            banner,
            "Island name and area ranks are the Ginormosia fields mapped so far.",
            wraplength=720,
            anchor="w",
            justify="left",
        ).pack(fill="x", padx=14, pady=12)

        ahead = ctk.CTkFrame(self.gin_scroll, fg_color="transparent")
        ahead.pack(fill="x", pady=(12, 8), padx=4)
        self._muted(ahead, "", width=36).pack(side="left")
        self._muted(ahead, "Area", width=220, anchor="w").pack(side="left", padx=8)
        self._muted(ahead, "Current rank", width=90, anchor="w").pack(side="left")
        self._muted(ahead, "Unlocked rank", width=110, anchor="w").pack(side="left", padx=4)
        self._muted(ahead, "Points", width=100, anchor="w").pack(side="left", padx=4)
        if self.save is None:
            return
        for i, area in enumerate(self.save.areas()):
            shade = theme.CARD if i % 2 == 0 else theme.ROW_ALT
            r = ctk.CTkFrame(self.gin_scroll, fg_color=shade, corner_radius=theme.RADIUS_SM)
            r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text="", image=self._ctk_icon(area["id"]), width=36).pack(side="left", padx=(6, 0), pady=6)
            ctk.CTkLabel(r, text=area["name"], width=220, anchor="w", text_color=theme.TEXT).pack(side="left", padx=8)
            now = self._entry(r, width=90)
            now.insert(0, str(area["now"]))
            now.pack(side="left")
            rel = self._entry(r, width=110)
            rel.insert(0, str(area["release"]))
            rel.pack(side="left", padx=4)
            pts = self._entry(r, width=100)
            pts.insert(0, str(area["points"]))
            pts.pack(side="left", padx=4)
            self.area_now[area["id"]] = now
            self.area_release[area["id"]] = rel
            self.area_points[area["id"]] = pts
        if self.area_now:
            self._primary(self.gin_scroll, "Save areas", self.save_areas, width=140).pack(pady=12)
        else:
            self._muted(self.gin_scroll, "Ginormosia area ranks were not found in this save.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )

    def _bump_gold(self, amount: int) -> None:
        if self.gold_entry is None:
            return
        try:
            cur = int(self.gold_entry.get())
        except ValueError:
            cur = 0
        self.gold_entry.delete(0, "end")
        self.gold_entry.insert(0, str(min(cur + amount, S32_MAX)))

    def _max_gold(self) -> None:
        if self.gold_entry is None:
            return
        self.gold_entry.delete(0, "end")
        self.gold_entry.insert(0, str(S32_MAX))

    def _on_play_time_typed(self, _event=None) -> None:
        if self.play_entry is None or self.play_human is None:
            return
        try:
            seconds = int(self.play_entry.get())
        except ValueError:
            self.play_human.configure(text="Enter seconds")
            return
        self.play_human.configure(text=format_play_time(seconds))

    def save_name(self) -> None:
        if self.save is None or not getattr(self, "name_entry", None):
            return
        try:
            self.save.character_name = self.name_entry.get()
            self.save.save(reason="name")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Name written.")
        self._set_status("Name written.")

    def save_island(self) -> None:
        if self.save is None or self.island_entry is None:
            return
        try:
            self.save.island_name = self.island_entry.get()
            self.save.save(reason="island")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Island name written.")
        self._set_status("Island name written.")

    def save_play_time(self) -> None:
        if self.save is None or self.play_entry is None:
            return
        try:
            self.save.play_time_seconds = int(self.play_entry.get())
            self.save.save(reason="playtime")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Play time written.")
        self._set_status("Play time written.")

    def save_gold(self) -> None:
        if self.save is None or self.gold_entry is None:
            return
        try:
            self.save.money = int(self.gold_entry.get())
            self.save.save(reason="gold")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Gold written. Keep the game closed until you load this save.")
        self._set_status("Gold written. Keep the game closed until you load this save.")

    def save_levels(self) -> None:
        if self.save is None:
            return
        try:
            for life_id, entry in self.level_entries.items():
                self.save.set_life_level(life_id, int(entry.get()))
            for life_id, entry in self.exp_entries.items():
                self.save.set_life_exp(life_id, int(entry.get()))
            for life_id, entry in self.rank_entries.items():
                self.save.set_life_rank(life_id, int(entry.get()))
            self.save.save(reason="level")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Life levels written.")
        self._set_status("Life levels written.")

    def save_areas(self) -> None:
        if self.save is None:
            return
        try:
            for area_id, now_entry in self.area_now.items():
                self.save.set_area(
                    area_id,
                    int(now_entry.get()),
                    int(self.area_release[area_id].get()),
                    int(self.area_points[area_id].get()),
                )
            self.save.save(reason="ginormosia")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Ginormosia areas written.")
        self._set_status("Ginormosia areas written.")

    def _push_visible_fields(self) -> None:
        if self.save is None:
            raise RuntimeError("No save loaded")
        if self.name_entry is not None:
            self.save.character_name = self.name_entry.get()
        if self.gold_entry is not None:
            self.save.money = int(self.gold_entry.get())
        if self.play_entry is not None:
            self.save.play_time_seconds = int(self.play_entry.get())
        for life_id, entry in self.level_entries.items():
            self.save.set_life_level(life_id, int(entry.get()))
        for life_id, entry in self.exp_entries.items():
            self.save.set_life_exp(life_id, int(entry.get()))
        for life_id, entry in self.rank_entries.items():
            self.save.set_life_rank(life_id, int(entry.get()))
        if self.island_entry is not None:
            self.save.island_name = self.island_entry.get()
        for area_id, now_entry in self.area_now.items():
            self.save.set_area(
                area_id,
                int(now_entry.get()),
                int(self.area_release[area_id].get()),
                int(self.area_points[area_id].get()),
            )

    def apply_changes(self, *, quiet: bool = False) -> bool:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return False
        try:
            self._push_visible_fields()
            self.save.save(reason="apply")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return False
        self._set_status("All visible fields written.")
        if not quiet:
            messagebox.showinfo("FL-i Save Editor", "All visible fields written.")
        return True

    def backup_save(self) -> None:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return
        try:
            dest = safety.backup(self.save.path, "manual")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._set_status(f"Backup written to {dest}")
        messagebox.showinfo("FL-i Save Editor", f"Backup written to {dest}")

    def save_and_launch(self) -> None:
        if not self.apply_changes(quiet=True):
            return
        uri = f"steam://rungameid/{paths.APP_ID}"
        try:
            os.startfile(uri)
        except OSError as e:
            self._set_status(f"Save written. Steam launch failed: {e}")
            messagebox.showerror("FL-i Save Editor", f"Save written. Steam could not start: {e}")
            return
        self._set_status("Save written. Launching the game through Steam.")

    def open_backup_folder(self) -> None:
        paths.BACKUP_ROOT.mkdir(parents=True, exist_ok=True)
        os.startfile(paths.BACKUP_ROOT)

    def open_save(self) -> None:
        name = filedialog.askopenfilename(
            title="Open a save (.bin)",
            filetypes=[
                ("Fantasy Life i save", "*-gamedata.bin;*gamedata*.bin;*.bin"),
                ("All files", "*.*"),
            ],
        )
        if name:
            self._load(Path(name))

    def locate_game(self) -> bool:
        name = filedialog.askopenfilename(
            title="Select NFL1-Win64-Shipping.exe",
            filetypes=[
                ("Fantasy Life i", "NFL1-Win64-Shipping.exe"),
                ("Executable", "*.exe"),
                ("All files", "*.*"),
            ],
        )
        if not name:
            return False
        exe = steam.shipping_exe_from_hint(Path(name))
        if exe is None:
            messagebox.showerror(
                "FL-i Save Editor",
                "Pick Game\\Binaries\\Win64\\NFL1-Win64-Shipping.exe inside the Fantasy Life i install.",
            )
            return False
        steam.remember_shipping_exe(exe)
        self.game_entry.delete(0, "end")
        self.game_entry.insert(0, str(exe))
        return True

    def open_steam_save(self) -> None:
        path = steam.default_save()
        if path is None:
            messagebox.showinfo("FL-i Save Editor", "No Steam save found. Use Open save… and pick any .bin")
            return
        self._load(path)

def run() -> None:
    ctk.set_appearance_mode("dark")
    app = EditorApp()
    app.mainloop()
