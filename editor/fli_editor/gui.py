from __future__ import annotations

import os
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import __version__, container, icons, inventory, paths, safety, steam, theme
from .fields import LIFE_GROUPS
from .savefile import S32_MAX, SaveFile

TAB_NAMES = (
    "Player",
    "Lives",
    "Inventory",
    "Workshop",
    "Appearance",
    "Events",
    "Collection",
    "Island",
    "Ginormosia",
    "Records",
    "Backups",
)
TAB_ICONS = {
    "Player": "name",
    "Lives": "life0003",
    "Inventory": "gold",
    "Workshop": "gear",
    "Appearance": "name",
    "Events": "area",
    "Collection": "rank",
    "Island": "island",
    "Ginormosia": "area",
    "Records": "exp",
    "Backups": "backup",
}


def format_play_time(seconds: int) -> str:
    h, rem = divmod(max(0, int(seconds)), 3600)
    m, s = divmod(rem, 60)
    return f"{h}h {m}m {s}s"


def short_save(path: Path) -> str:
    parts = path.parts
    if len(parts) >= 3:
        return str(Path(*parts[-3:]))
    return path.name


class EditorApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title(f"FL-i Save Editor v{__version__}")
        self.geometry("1180x760")
        self.minsize(960, 620)
        self.configure(fg_color=theme.BG)
        self.save: SaveFile | None = None
        self._chrome: list[ctk.CTkImage] = []
        self._images: list[ctk.CTkImage] = []
        self._dirty = False
        self._page = TAB_NAMES[0]
        self._save_paths: list[Path] = []
        self.gold_entry: ctk.CTkEntry | None = None
        self.name_entry: ctk.CTkEntry | None = None
        self.island_entry: ctk.CTkEntry | None = None
        self.play_entry: ctk.CTkEntry | None = None
        self.play_hours: ctk.CTkEntry | None = None
        self.play_mins: ctk.CTkEntry | None = None
        self.play_human: ctk.CTkLabel | None = None
        self.level_entries: dict[str, ctk.CTkEntry] = {}
        self.exp_entries: dict[str, ctk.CTkEntry] = {}
        self.rank_entries: dict[str, ctk.CTkEntry] = {}
        self._selected_life: str | None = None
        self._life_edits: dict[str, tuple[int, int, int]] = {}
        self.area_now: dict[str, ctk.CTkEntry] = {}
        self.area_release: dict[str, ctk.CTkEntry] = {}
        self.area_points: dict[str, ctk.CTkEntry] = {}
        self.record_entries: dict[str, ctk.CTkEntry] = {}
        self._item_names = inventory.load_item_names()
        self._inv_pocket = "invConsume"
        self._inv_filter = ""
        self._inv_show_empty = False
        self._inv_selected: tuple[str, int] | None = None
        self.inv_qty: ctk.CTkEntry | None = None
        self.inv_add_search: ctk.CTkEntry | None = None
        self.inv_add_qty: ctk.CTkEntry | None = None
        self.work_title: ctk.CTkEntry | None = None
        self.work_quality: ctk.CTkEntry | None = None
        self.work_skills: list[ctk.CTkEntry] = []
        self._work_selected: tuple[str, int] | None = None
        self.appear_entries: dict[str, ctk.CTkEntry] = {}
        self.weather_entries: dict[int, ctk.CTkEntry] = {}
        self.event_entries: dict[str, ctk.CTkEntry] = {}
        self.island_map_entries: dict[tuple[str, int], ctk.CTkEntry] = {}
        self.buddy_cmd_entries: dict[int, ctk.CTkEntry] = {}
        self._nav: dict[str, ctk.CTkButton] = {}
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._build()
        self._fill_save_list()
        self._tick_lock()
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
        e = ctk.CTkEntry(
            parent,
            width=width,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            corner_radius=theme.RADIUS_SM,
        )
        e.bind("<KeyRelease>", lambda _e: self._mark_dirty())
        return e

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

    def _build(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, sticky="nsew", padx=(0, 16), pady=16)
        main.grid_rowconfigure(2, weight=1)
        main.grid_columnconfigure(0, weight=1)
        self._build_header(main)
        self._build_config(main)
        self._build_pages(main)
        self._build_footer(main)

    def _build_sidebar(self) -> None:
        rail = self._card(self)
        rail.grid(row=0, column=0, sticky="ns", padx=(16, 8), pady=16)
        ctk.CTkLabel(
            rail,
            text="FL-i Save Editor",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=theme.TEXT,
        ).pack(padx=12, pady=(12, 8), anchor="w")
        for name in TAB_NAMES:
            btn = ctk.CTkButton(
                rail,
                text=name,
                image=self._ctk_icon(TAB_ICONS[name], 18, keep=True),
                compound="left",
                anchor="w",
                command=lambda n=name: self.set_page(n),
                fg_color="transparent",
                hover_color=theme.INPUT,
                text_color=theme.MUTED,
                corner_radius=theme.RADIUS_SM,
                height=36,
                width=160,
            )
            btn.pack(fill="x", padx=8, pady=2)
            self._nav[name] = btn
        self._paint_nav()

    def _paint_nav(self) -> None:
        for name, btn in self._nav.items():
            active = name == self._page
            btn.configure(
                fg_color=theme.INPUT if active else "transparent",
                text_color=theme.GOLD if active else theme.MUTED,
            )

    def set_page(self, name: str) -> None:
        if name not in self.pages:
            raise KeyError(name)
        self._page = name
        self._paint_nav()
        self.screen_title.configure(text=name)
        for n, page in self.pages.items():
            page.pack_forget()
        self.pages[name].pack(fill="both", expand=True)

    def _pill(self, parent, text: str) -> ctk.CTkLabel:
        wrap = ctk.CTkFrame(parent, fg_color=theme.INPUT, corner_radius=12, border_width=1, border_color=theme.BORDER)
        wrap.pack(side="left", padx=(8, 0))
        lab = ctk.CTkLabel(wrap, text=text, text_color=theme.TEXT, padx=10, pady=4)
        lab.pack()
        return lab

    def _build_header(self, parent) -> None:
        banner = self._card(parent)
        banner.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        left = ctk.CTkFrame(banner, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True, padx=14, pady=10)
        self.screen_title = ctk.CTkLabel(
            left, text="Player", font=ctk.CTkFont(size=16, weight="bold"), text_color=theme.TEXT, anchor="w"
        )
        self.screen_title.pack(side="left")
        self.file_label = ctk.CTkLabel(left, text="No save loaded", anchor="w", text_color=theme.MUTED)
        self.file_label.pack(side="left", padx=(12, 0))
        pills = ctk.CTkFrame(banner, fg_color="transparent")
        pills.pack(side="right", padx=12, pady=8)
        self.lock_label = self._pill(pills, "Writes: —")
        self.dosh_label = self._pill(pills, "Dosh: —")
        self.version_label = self._pill(pills, "Save Ver: —")
        self.engine_label = self._pill(pills, "Engine: —")
        self.class_label = self._pill(pills, "Class: —")

    def _build_config(self, parent) -> None:
        wrap = self._card(parent)
        wrap.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        exe = steam.remembered_shipping_exe()
        self._config_open = not bool(exe)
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
        row = ctk.CTkFrame(self._config_body, fg_color="transparent")
        row.pack(fill="x", padx=12, pady=(0, 8))
        self._muted(row, "Save").pack(anchor="w")
        save_row = ctk.CTkFrame(row, fg_color="transparent")
        save_row.pack(fill="x", pady=(4, 0))
        self.save_menu = ctk.CTkComboBox(
            save_row,
            values=["(no saves found)"],
            command=self._on_save_picked,
            fg_color=theme.INPUT,
            border_color=theme.BORDER,
            button_color=theme.PRIMARY,
            text_color=theme.TEXT,
            dropdown_fg_color=theme.CARD,
            dropdown_text_color=theme.TEXT,
            width=420,
        )
        self.save_menu.pack(side="left", fill="x", expand=True)
        self._secondary(save_row, "Open file…", self.open_save, image=self._ctk_icon("folder", 16, keep=True), width=110).pack(
            side="left", padx=(8, 0)
        )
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
        self._config_toggle.configure(text=f"  {mark}  Files")
        if self._config_open:
            self._config_body.pack(fill="x")
        else:
            self._config_body.pack_forget()

    def _build_pages(self, parent) -> None:
        host = ctk.CTkFrame(parent, fg_color="transparent")
        host.grid(row=2, column=0, sticky="nsew")
        host.grid_rowconfigure(0, weight=1)
        host.grid_columnconfigure(0, weight=1)
        self.pages = {name: ctk.CTkFrame(host, fg_color="transparent") for name in TAB_NAMES}
        self.player_scroll = ctk.CTkScrollableFrame(self.pages["Player"], fg_color="transparent")
        self.player_scroll.pack(fill="both", expand=True)
        self.lives_scroll = ctk.CTkScrollableFrame(self.pages["Lives"], fg_color="transparent")
        self.lives_scroll.pack(fill="both", expand=True)
        self.inv_scroll = ctk.CTkScrollableFrame(self.pages["Inventory"], fg_color="transparent")
        self.inv_scroll.pack(fill="both", expand=True)
        self.work_scroll = ctk.CTkScrollableFrame(self.pages["Workshop"], fg_color="transparent")
        self.work_scroll.pack(fill="both", expand=True)
        self.appear_scroll = ctk.CTkScrollableFrame(self.pages["Appearance"], fg_color="transparent")
        self.appear_scroll.pack(fill="both", expand=True)
        self.events_scroll = ctk.CTkScrollableFrame(self.pages["Events"], fg_color="transparent")
        self.events_scroll.pack(fill="both", expand=True)
        self.coll_scroll = ctk.CTkScrollableFrame(self.pages["Collection"], fg_color="transparent")
        self.coll_scroll.pack(fill="both", expand=True)
        self.island_scroll = ctk.CTkScrollableFrame(self.pages["Island"], fg_color="transparent")
        self.island_scroll.pack(fill="both", expand=True)
        self.gin_scroll = ctk.CTkScrollableFrame(self.pages["Ginormosia"], fg_color="transparent")
        self.gin_scroll.pack(fill="both", expand=True)
        self.records_scroll = ctk.CTkScrollableFrame(self.pages["Records"], fg_color="transparent")
        self.records_scroll.pack(fill="both", expand=True)
        self.backup_scroll = ctk.CTkScrollableFrame(self.pages["Backups"], fg_color="transparent")
        self.backup_scroll.pack(fill="both", expand=True)
        self.fields = self.player_scroll
        self.set_page("Player")
        self._fill_backups()
        self._empty_player()

    def _build_footer(self, parent) -> None:
        footer = self._card(parent)
        footer.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        self.status_label = ctk.CTkLabel(footer, text="", anchor="w", text_color=theme.MUTED)
        self.status_label.pack(side="left", padx=14, pady=10)
        actions = ctk.CTkFrame(footer, fg_color="transparent")
        actions.pack(side="right", padx=10, pady=8)
        self.discard_btn = self._secondary(actions, "Discard", self.discard, width=110)
        self.discard_btn.pack(side="left", padx=4)
        self.write_btn = self._primary(actions, "Write save", self.write_save, width=130)
        self.write_btn.pack(side="left", padx=4)
        self._primary(
            actions, "Write & launch", self.save_and_launch, image=self._ctk_icon("steam", 16, keep=True), width=160
        ).pack(side="left", padx=4)
        self._paint_write()

    def _paint_write(self) -> None:
        dirty = self._has_unsaved()
        locked = bool(safety.running_game_processes())
        self.write_btn.configure(fg_color=theme.PRIMARY if dirty and not locked else theme.INPUT)
        self.write_btn.configure(state="normal" if dirty and not locked else "disabled")
        self.discard_btn.configure(state="normal" if dirty else "disabled")

    def _has_unsaved(self) -> bool:
        if self._dirty:
            return True
        return bool(self.save and self.save.dirty)

    def _mark_dirty(self) -> None:
        self._dirty = True
        self._paint_write()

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

    def _game_hint(self) -> Path | None:
        text = self.game_entry.get().strip()
        return Path(text) if text else None

    def _persist_game(self) -> None:
        hint = self._game_hint()
        if hint:
            exe = steam.shipping_exe_from_hint(hint)
            if exe:
                steam.remember_shipping_exe(exe)

    def _confirm_discard(self) -> bool:
        if not self._has_unsaved():
            return True
        return messagebox.askyesno("FL-i Save Editor", "Discard unsaved edits?")

    def _on_close(self) -> None:
        if self._has_unsaved() and not messagebox.askyesno("FL-i Save Editor", "Close and discard unsaved edits?"):
            return
        self.destroy()

    def _fill_save_list(self) -> None:
        found = steam.find_saves()
        self._save_paths = [s.path for s in found]
        labels = [short_save(p) for p in self._save_paths] or ["(no saves found)"]
        current = str(self.save.path) if self.save else ""
        self.save_menu.configure(values=labels)
        if current:
            for i, p in enumerate(self._save_paths):
                if str(p) == current:
                    self.save_menu.set(labels[i])
                    return
        self.save_menu.set(labels[0])

    def _on_save_picked(self, label: str) -> None:
        for path, name in zip(self._save_paths, [short_save(p) for p in self._save_paths]):
            if name == label:
                if self.save and path.resolve() == self.save.path.resolve():
                    return
                if not self._confirm_discard():
                    self._fill_save_list()
                    return
                self._load(path)
                return

    def _load(self, path: Path) -> None:
        self._persist_game()
        try:
            self.save = SaveFile.load(path, game_exe=self._game_hint())
        except container.ContainerError as e:
            if "encrypted" in str(e).lower() and self.locate_game():
                try:
                    self.save = SaveFile.load(path, game_exe=self._game_hint())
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
        self._dirty = False
        self.file_label.configure(text=path.name)
        self.version_label.configure(text=f"Save Ver: {self.save.save_game_version}")
        self.engine_label.configure(text=f"Engine: {self.save.engine_version_string}")
        self.class_label.configure(text=f"Class: {self.save.save_class}")
        self.refresh_fields()
        self._fill_save_list()
        self._set_status("Save file verified. All values ready to edit.")
        self._paint_write()
        self._tick_lock()

    def refresh_fields(self) -> None:
        self._images.clear()
        self._clear(self.player_scroll)
        self._clear(self.lives_scroll)
        self._clear(self.inv_scroll)
        self._clear(self.work_scroll)
        self._clear(self.appear_scroll)
        self._clear(self.events_scroll)
        self._clear(self.coll_scroll)
        self._clear(self.island_scroll)
        self._clear(self.gin_scroll)
        self._clear(self.records_scroll)
        self.gold_entry = None
        self.name_entry = None
        self.island_entry = None
        self.play_entry = None
        self.play_hours = None
        self.play_mins = None
        self.play_human = None
        self.level_entries = {}
        self.exp_entries = {}
        self.rank_entries = {}
        self._life_edits = {}
        self.area_now = {}
        self.area_release = {}
        self.area_points = {}
        self.record_entries = {}
        if self.save is None:
            self._empty_player()
            self._fill_records()
            self._fill_backups()
            return
        self._fill_player()
        self._fill_lives()
        self._fill_inventory()
        self._fill_workshop()
        self._fill_appearance()
        self._fill_events()
        self._fill_collection()
        self._fill_island()
        self._fill_ginormosia()
        self._fill_records()
        self._fill_backups()
        self._refresh_dosh()

    def _refresh_dosh(self) -> None:
        if self.save is None or self.save.play is None:
            self.dosh_label.configure(text="Dosh: —")
            return
        try:
            self.dosh_label.configure(text=f"Dosh: {self.save.money:,}")
        except Exception:
            self.dosh_label.configure(text="Dosh: —")

    def _held_lives(self) -> int:
        if self.save is None:
            return 0
        return sum(1 for life_id, (_off, rank) in self.save._life_rank.items() if life_id != "life0000" and rank > 0)

    def _top_life(self) -> dict | None:
        if self.save is None:
            return None
        lives = sorted(self.save.lives(), key=lambda life: int(life["level"]), reverse=True)
        return lives[0] if lives else None

    def _play_seconds_from_fields(self) -> int:
        if self.play_hours is None or self.play_mins is None:
            if self.play_entry is not None:
                return int(self.play_entry.get())
            raise RuntimeError("no play time fields")
        hours = int(self.play_hours.get() or 0)
        mins = int(self.play_mins.get() or 0)
        if hours < 0 or not 0 <= mins <= 59:
            raise ValueError("play time hours must be 0+ and minutes 0..59")
        return hours * 3600 + mins * 60

    def _fill_player(self) -> None:
        body = ctk.CTkFrame(self.player_scroll, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=40)
        body.grid_columnconfigure(1, weight=60)
        portrait = self._card(body)
        portrait.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        profile = self._card(body)
        profile.grid(row=0, column=1, sticky="nsew", padx=(8, 0), pady=4)
        top = self._top_life()
        if top is not None:
            ctk.CTkLabel(portrait, text="", image=self._ctk_icon(top["id"], 96)).pack(pady=(24, 8))
            ctk.CTkLabel(portrait, text=top["name"], text_color=theme.TEXT, font=ctk.CTkFont(size=16, weight="bold")).pack()
            self._muted(portrait, f"Lv. {top['level']}").pack(pady=(4, 24))
        else:
            self._muted(portrait, "No life data.", anchor="w").pack(fill="x", padx=16, pady=24)
        self._heading(profile, "Player").pack(anchor="w", padx=16, pady=(14, 8))
        try:
            name = self.save.character_name if self.save else None
        except Exception:
            name = None
        if name is not None:
            row = ctk.CTkFrame(profile, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=8)
            self._profile_label(row, "name", "Name")
            self.name_entry = self._entry(row, width=220)
            self.name_entry.insert(0, name)
            self.name_entry.pack(side="left", fill="x", expand=True)
        if self.save is not None and self.save.play is not None:
            grow = ctk.CTkFrame(profile, fg_color="transparent")
            grow.pack(fill="x", padx=16, pady=8)
            self._profile_label(grow, "gold", "Dosh")
            self.gold_entry = self._entry(grow, width=140)
            self.gold_entry.insert(0, str(self.save.money))
            self.gold_entry.pack(side="left")
            self._secondary(grow, "+10,000", lambda: self._bump_gold(10_000), width=80).pack(side="left", padx=(8, 0))
            self._secondary(grow, "+100,000", lambda: self._bump_gold(100_000), width=90).pack(side="left", padx=(6, 0))
            self._secondary(grow, "MAX", self._max_gold, width=60).pack(side="left", padx=(6, 0))
            irow = ctk.CTkFrame(profile, fg_color="transparent")
            irow.pack(fill="x", padx=16, pady=8)
            self._profile_label(irow, "island", "Island")
            self.island_entry = self._entry(irow, width=240)
            self.island_entry.insert(0, self.save.island_name)
            self.island_entry.pack(side="left", fill="x", expand=True)
            trow = ctk.CTkFrame(profile, fg_color="transparent")
            trow.pack(fill="x", padx=16, pady=8)
            self._profile_label(trow, "time", "Play time")
            seconds = self.save.play_time_seconds
            hours, rem = divmod(seconds, 3600)
            mins = rem // 60
            self.play_hours = self._entry(trow, width=70)
            self.play_hours.insert(0, str(hours))
            self.play_hours.pack(side="left")
            self._muted(trow, "h").pack(side="left", padx=6)
            self.play_mins = self._entry(trow, width=70)
            self.play_mins.insert(0, str(mins))
            self.play_mins.pack(side="left")
            self._muted(trow, "m").pack(side="left", padx=6)
            held = ctk.CTkFrame(profile, fg_color="transparent")
            held.pack(fill="x", padx=16, pady=(8, 4))
            self._muted(held, f"Lives held: {self._held_lives()}", anchor="w").pack(fill="x")
        elif name is None:
            self._muted(profile, "Play data was not parsed.", anchor="w").pack(fill="x", padx=16, pady=12)
        self._primary(profile, "Apply", self.apply_player, width=100).pack(anchor="e", padx=16, pady=(8, 14))

    def _life_by_id(self, life_id: str) -> dict | None:
        if self.save is None:
            return None
        for life in self.save.lives():
            if life["id"] == life_id:
                return life
        return None

    def _stash_life_widgets(self) -> None:
        for life_id in set(self.level_entries) | set(self.exp_entries) | set(self.rank_entries):
            try:
                level = int(self.level_entries[life_id].get()) if life_id in self.level_entries else 0
                exp = int(self.exp_entries[life_id].get()) if life_id in self.exp_entries else 0
                rank = int(self.rank_entries[life_id].get()) if life_id in self.rank_entries else 0
            except (ValueError, KeyError):
                continue
            self._life_edits[life_id] = (level, exp, rank)

    def _select_life(self, life_id: str) -> None:
        self._stash_life_widgets()
        self._selected_life = life_id
        self._fill_lives()

    def _fill_lives(self) -> None:
        self._clear(self.lives_scroll)
        self.level_entries = {}
        self.exp_entries = {}
        self.rank_entries = {}
        if self.save is None:
            self._muted(self.lives_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        by_id = {life["id"]: life for life in self.save.lives()}
        if self._selected_life not in by_id:
            self._selected_life = next(iter(by_id), None)
        body = ctk.CTkFrame(self.lives_scroll, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        grid = ctk.CTkFrame(body, fg_color="transparent")
        grid.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        side = self._card(body)
        side.grid(row=0, column=1, sticky="nsew")
        for group, ids in LIFE_GROUPS:
            self._muted(grid, group, anchor="w").pack(fill="x", padx=4, pady=(8, 4))
            row = ctk.CTkFrame(grid, fg_color="transparent")
            row.pack(fill="x", padx=4)
            for i, life_id in enumerate(ids):
                life = by_id.get(life_id)
                if life is None:
                    continue
                selected = life_id == self._selected_life
                rank = int(life["rank"])
                card = ctk.CTkFrame(
                    row,
                    fg_color=theme.INPUT if selected else theme.CARD,
                    corner_radius=theme.RADIUS_SM,
                    border_width=2,
                    border_color=theme.GOLD if selected else theme.BORDER,
                )
                card.grid(row=i // 3, column=i % 3, padx=4, pady=4, sticky="nsew")
                btn = ctk.CTkButton(
                    card,
                    text="",
                    image=self._ctk_icon(life_id, 36),
                    fg_color="transparent",
                    hover_color=theme.INPUT,
                    command=lambda lid=life_id: self._select_life(lid),
                    width=36,
                    height=36,
                )
                btn.pack(pady=(8, 0))
                ctk.CTkLabel(card, text=life["name"], text_color=theme.TEXT).pack()
                badge = "No rank" if rank == 0 and life_id != "life0000" else f"Rank {rank}"
                self._muted(card, f"{badge} · Lv {life['level']}").pack(pady=(0, 8))
                row.grid_columnconfigure(i % 3, weight=1)
        sel = by_id.get(self._selected_life or "")
        if sel is None:
            return
        if sel["id"] in self._life_edits:
            level, exp, rank = self._life_edits[sel["id"]]
            sel = {**sel, "level": level, "exp": exp, "rank": rank}
        ctk.CTkLabel(side, text="", image=self._ctk_icon(sel["id"], 48)).pack(pady=(16, 4))
        ctk.CTkLabel(side, text=sel["name"], text_color=theme.TEXT, font=ctk.CTkFont(size=16, weight="bold")).pack()
        form = ctk.CTkFrame(side, fg_color="transparent")
        form.pack(fill="x", padx=16, pady=12)
        for label, key, value, store in (
            ("Level", "level", sel["level"], self.level_entries),
            ("Exp", "exp", sel["exp"], self.exp_entries),
            ("Rank", "rank", sel["rank"], self.rank_entries),
        ):
            r = ctk.CTkFrame(form, fg_color="transparent")
            r.pack(fill="x", pady=4)
            self._muted(r, label, width=60, anchor="w").pack(side="left")
            e = self._entry(r, width=100)
            e.insert(0, str(value))
            e.pack(side="left")
            store[sel["id"]] = e
        self._primary(side, "Apply", self.apply_lives, width=100).pack(pady=(4, 8))
        if self.save.flag_arrays is not None:
            self._secondary(side, "Skills", self._fill_skills, width=100).pack(pady=(0, 16))

    def _fill_skills(self) -> None:
        from . import flags as flagmod

        if self.save is None or self.save.flag_arrays is None:
            return
        self._clear(self.lives_scroll)
        bits = self.save.skill_bits()
        labels = flagmod.skill_labels(len(bits))
        learned = sum(1 for b in bits if b)
        card = self._card(self.lives_scroll)
        card.pack(fill="both", expand=True, padx=4, pady=8)
        self._heading(card, "Skill boards").pack(anchor="w", padx=14, pady=(12, 4))
        self._muted(card, f"{learned} / {len(bits)} learned. Names are numbered; the skill list length is {len(flagmod.load_skill_names())}.", anchor="w").pack(
            fill="x", padx=14
        )
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=8)
        self._secondary(row, "Learn all", lambda: self._skills_all(True), width=100).pack(side="left", padx=2)
        self._secondary(row, "Clear", lambda: self._skills_all(False), width=80).pack(side="left", padx=2)
        self._secondary(row, "Reset", self._skills_reset, width=80).pack(side="left", padx=2)
        self._secondary(row, "Back to lives", self._fill_lives, width=120).pack(side="left", padx=8)
        idx_row = ctk.CTkFrame(card, fg_color="transparent")
        idx_row.pack(fill="x", padx=14, pady=4)
        self._muted(idx_row, "Bit", width=40, anchor="w").pack(side="left")
        self._skill_index = self._entry(idx_row, width=80)
        self._skill_index.pack(side="left")
        self._primary(idx_row, "Learn", lambda: self._skill_set(True), width=80).pack(side="left", padx=4)
        self._secondary(idx_row, "Clear bit", lambda: self._skill_set(False), width=90).pack(side="left")
        shown = 0
        for i, bit in enumerate(bits):
            if not bit:
                continue
            self._muted(card, f"{i}: {labels[i] if i < len(labels) else i}", anchor="w").pack(fill="x", padx=14)
            shown += 1
            if shown >= 80:
                self._muted(card, "…", anchor="w").pack(fill="x", padx=14, pady=(0, 8))
                break
        if shown == 0:
            self._muted(card, "No learned panel bits.", anchor="w").pack(fill="x", padx=14, pady=8)

    def _skills_all(self, learned: bool) -> None:
        if self.save is None:
            return
        self.save.set_all_skill_bits(learned)
        self._mark_dirty()
        self._fill_skills()

    def _skills_reset(self) -> None:
        if self.save is None:
            return
        try:
            self.save.reset_skill_bits()
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        self._mark_dirty()
        self._fill_skills()

    def _skill_set(self, learned: bool) -> None:
        if self.save is None or not getattr(self, "_skill_index", None):
            return
        try:
            self.save.set_skill_bit(int(self._skill_index.get()), learned)
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        self._mark_dirty()
        self._fill_skills()

    def _item_label(self, item_id: str) -> str:
        return self._item_names.get(item_id, item_id)

    def _fill_inventory(self) -> None:
        self._clear(self.inv_scroll)
        self.inv_qty = None
        if self.save is None:
            self._muted(self.inv_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        if self.save.inventory is None:
            self._muted(
                self.inv_scroll,
                "Inventory pockets did not round-trip on this save.",
                anchor="w",
            ).pack(fill="x", padx=8, pady=8)
            return
        chips = ctk.CTkFrame(self.inv_scroll, fg_color="transparent")
        chips.pack(fill="x", padx=4, pady=(8, 4))
        for name, _kind, label in inventory.POCKETS:
            if name not in self.save.inventory.pockets:
                continue
            btn = ctk.CTkButton(
                chips,
                text=label,
                width=110,
                height=28,
                command=lambda n=name: self._select_pocket(n),
                fg_color=theme.INPUT if name == self._inv_pocket else "transparent",
                hover_color=theme.BORDER,
                text_color=theme.GOLD if name == self._inv_pocket else theme.MUTED,
                border_width=1,
                border_color=theme.BORDER,
                corner_radius=theme.RADIUS_SM,
            )
            btn.pack(side="left", padx=2, pady=2)
        tools = ctk.CTkFrame(self.inv_scroll, fg_color="transparent")
        tools.pack(fill="x", padx=8, pady=4)
        self._muted(tools, "Filter", width=50, anchor="w").pack(side="left")
        filt = self._entry(tools, width=220)
        filt.insert(0, self._inv_filter)
        filt.pack(side="left", padx=6)

        def _apply_filter(_e=None) -> None:
            self._inv_filter = filt.get().strip()
            self._fill_inventory()

        filt.bind("<Return>", _apply_filter)
        self._secondary(tools, "Search", lambda: _apply_filter(), width=80).pack(side="left", padx=4)
        empty_txt = "Hide empty" if self._inv_show_empty else "Show empty"
        self._secondary(tools, empty_txt, self._toggle_empty_slots, width=110).pack(side="left", padx=4)
        stacks = [
            s
            for s in self.save.stacks()
            if s["pocket"] == self._inv_pocket and (self._inv_show_empty or not s["empty"])
        ]
        needle = self._inv_filter.lower()
        if needle:
            stacks = [
                s
                for s in stacks
                if needle in s["id"].lower() or needle in self._item_label(s["id"]).lower()
            ]
        grid = ctk.CTkFrame(self.inv_scroll, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=4, pady=8)
        if not stacks:
            self._muted(grid, "No stacks in this pocket.", anchor="w").pack(fill="x", padx=8, pady=8)
        for i, stack in enumerate(stacks[:400]):
            col = i % 8
            row = i // 8
            selected = self._inv_selected == (stack["pocket"], stack["index"])
            cell = ctk.CTkButton(
                grid,
                text=str(stack["stock"] if stack["kind"] == "stack" else stack["index"]),
                image=self._ctk_icon(stack["id"], 28),
                compound="top",
                width=72,
                height=72,
                command=lambda s=stack: self._select_stack(s["pocket"], s["index"]),
                fg_color=theme.INPUT if selected else theme.CARD,
                hover_color=theme.BORDER,
                text_color=theme.TEXT,
                border_width=1,
                border_color=theme.GOLD if selected else theme.BORDER,
            )
            cell.grid(row=row, column=col, padx=3, pady=3)
        detail = self._card(self.inv_scroll)
        detail.pack(fill="x", padx=4, pady=(4, 12))
        if self._inv_selected is None and stacks:
            self._inv_selected = (stacks[0]["pocket"], stacks[0]["index"])
        chosen = None
        if self._inv_selected:
            for s in self.save.stacks():
                if (s["pocket"], s["index"]) == self._inv_selected:
                    chosen = s
                    break
        if chosen is None:
            self._muted(detail, "Select a stack.", anchor="w").pack(fill="x", padx=14, pady=12)
            return
        self._heading(detail, self._item_label(chosen["id"])).pack(anchor="w", padx=14, pady=(12, 2))
        self._muted(detail, f"{chosen['label']} · slot {chosen['index']} · {chosen['id']}", anchor="w").pack(
            fill="x", padx=14
        )
        if chosen["kind"] == "stack":
            row = ctk.CTkFrame(detail, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=8)
            self._muted(row, "Quantity", width=80, anchor="w").pack(side="left")
            self.inv_qty = self._entry(row, width=100)
            self.inv_qty.insert(0, str(chosen["stock"]))
            self.inv_qty.pack(side="left")
            self._primary(row, "Apply", self.apply_inventory, width=100).pack(side="left", padx=8)
        else:
            extra = f"grade {chosen.get('title')} · quality {chosen.get('quality')}"
            self._muted(detail, extra, anchor="w").pack(fill="x", padx=14, pady=(0, 12))
        add = ctk.CTkFrame(detail, fg_color="transparent")
        add.pack(fill="x", padx=14, pady=(0, 12))
        self._muted(add, "Add by name", width=90, anchor="w").pack(side="left")
        self.inv_add_search = self._entry(add, width=200)
        self.inv_add_search.pack(side="left", padx=4)
        self.inv_add_qty = self._entry(add, width=70)
        self.inv_add_qty.insert(0, "1")
        self.inv_add_qty.pack(side="left", padx=4)
        self._primary(add, "Add to pocket", self.add_inventory_item, width=130).pack(side="left", padx=4)

    def _select_pocket(self, name: str) -> None:
        self._inv_pocket = name
        self._inv_selected = None
        self._fill_inventory()

    def _toggle_empty_slots(self) -> None:
        self._inv_show_empty = not self._inv_show_empty
        self._fill_inventory()

    def _select_stack(self, pocket: str, index: int) -> None:
        self._inv_selected = (pocket, index)
        self._fill_inventory()

    def _fill_workshop(self) -> None:
        self.work_title = None
        self.work_quality = None
        self.work_skills = []
        if self.save is None or self.save.inventory is None:
            self._muted(self.work_scroll, "Inventory must parse before workshop edits.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )
            return
        gear = [
            s
            for s in self.save.stacks()
            if s["kind"] == "equip" and not s["empty"] and s["pocket"] in ("invWeapon", "invArmor", "invLifeTools", "invShield", "invMount")
        ]
        if self._work_selected is None and gear:
            self._work_selected = (gear[0]["pocket"], gear[0]["index"])
        listc = self._card(self.work_scroll)
        listc.pack(fill="x", padx=4, pady=8)
        self._heading(listc, "Equipment slots").pack(anchor="w", padx=14, pady=(12, 4))
        for stack in gear[:40]:
            label = f"{self._item_label(stack['id'])} · {stack['label']} {stack['index']}"
            btn = ctk.CTkButton(
                listc,
                text=label,
                anchor="w",
                command=lambda s=stack: self._select_work(s["pocket"], s["index"]),
                fg_color=theme.INPUT if self._work_selected == (stack["pocket"], stack["index"]) else "transparent",
                text_color=theme.TEXT,
                hover_color=theme.BORDER,
            )
            btn.pack(fill="x", padx=12, pady=2)
        chosen = next((s for s in gear if (s["pocket"], s["index"]) == self._work_selected), None)
        form = self._card(self.work_scroll)
        form.pack(fill="x", padx=4, pady=8)
        if chosen is None:
            self._muted(form, "Select a filled equipment slot.", anchor="w").pack(fill="x", padx=14, pady=12)
            return
        self._heading(form, self._item_label(chosen["id"])).pack(anchor="w", padx=14, pady=(12, 4))
        row = ctk.CTkFrame(form, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=4)
        self._muted(row, "Grade", width=70, anchor="w").pack(side="left")
        self.work_title = self._entry(row, width=80)
        self.work_title.insert(0, str(chosen.get("title") or 0))
        self.work_title.pack(side="left")
        self._muted(row, "Quality", width=70, anchor="w").pack(side="left", padx=(12, 0))
        self.work_quality = self._entry(row, width=80)
        self.work_quality.insert(0, str(chosen.get("quality") or 0))
        self.work_quality.pack(side="left")
        for skill in chosen.get("skills") or []:
            srow = ctk.CTkFrame(form, fg_color="transparent")
            srow.pack(fill="x", padx=14, pady=2)
            self._muted(srow, "Skill", width=70, anchor="w").pack(side="left")
            e = self._entry(srow, width=280)
            e.insert(0, skill or "")
            e.pack(side="left", fill="x", expand=True)
            self.work_skills.append(e)
        self._primary(form, "Apply", self.apply_workshop, width=100).pack(anchor="e", padx=14, pady=12)

    def _select_work(self, pocket: str, index: int) -> None:
        self._work_selected = (pocket, index)
        self._clear(self.work_scroll)
        self._fill_workshop()

    def apply_workshop(self) -> None:
        if self.save is None or self._work_selected is None:
            return
        pocket, index = self._work_selected
        try:
            skills = [e.get() or "None" for e in self.work_skills]
            self.save.set_equip_craft(
                pocket,
                index,
                title=int(self.work_title.get()) if self.work_title else None,
                quality=int(self.work_quality.get()) if self.work_quality else None,
                skills=skills or None,
            )
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Workshop fields kept in memory. Write save to put them on disk.")

    def _fill_appearance(self) -> None:
        self.appear_entries = {}
        if self.save is None:
            self._muted(self.appear_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        looks = self.save.appearance()
        if not looks:
            self._muted(self.appear_scroll, "Appearance did not round-trip on this save.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )
            return
        body = ctk.CTkFrame(self.appear_scroll, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(1, weight=1)
        preview = self._card(body)
        preview.grid(row=0, column=0, sticky="n", padx=(0, 8), pady=4)
        form = self._card(body)
        form.grid(row=0, column=1, sticky="nsew", pady=4)
        top = self._top_life()
        icon = top["id"] if top else "name"
        ctk.CTkLabel(preview, text="", image=self._ctk_icon(icon, 96)).pack(padx=24, pady=24)
        self._heading(form, "Appearance").pack(anchor="w", padx=16, pady=(14, 8))
        for key, value in looks.items():
            row = ctk.CTkFrame(form, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=3)
            self._muted(row, key, width=160, anchor="w").pack(side="left")
            e = self._entry(row, width=220)
            e.insert(0, value)
            e.pack(side="left", fill="x", expand=True)
            self.appear_entries[key] = e
        self._primary(form, "Apply", self.apply_appearance, width=100).pack(anchor="e", padx=16, pady=12)

    def apply_appearance(self) -> None:
        if self.save is None:
            return
        try:
            for key, entry in self.appear_entries.items():
                self.save.set_appearance(key, entry.get())
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Appearance kept in memory. Write save to put it on disk.")

    def _fill_events(self) -> None:
        self.weather_entries = {}
        self.event_entries = {}
        if self.save is None:
            self._muted(self.events_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        weather = self.save.weather()
        events = self.save.map_events()
        if not weather and not events:
            self._muted(self.events_scroll, "Weather and map events were not found.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )
            return
        wcard = self._card(self.events_scroll)
        wcard.pack(fill="x", padx=4, pady=8)
        self._heading(wcard, "Weather").pack(anchor="w", padx=14, pady=(12, 4))
        for i, wtype in enumerate(weather):
            row = ctk.CTkFrame(wcard, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            self._muted(row, f"Slot {i}", width=80, anchor="w").pack(side="left")
            e = self._entry(row, width=80)
            e.insert(0, str(wtype))
            e.pack(side="left")
            self.weather_entries[i] = e
        ecard = self._card(self.events_scroll)
        ecard.pack(fill="both", expand=True, padx=4, pady=8)
        self._heading(ecard, "Map events").pack(anchor="w", padx=14, pady=(12, 4))
        self._muted(ecard, "Ginormosia area ranks stay on their page.", anchor="w").pack(fill="x", padx=14)
        for ev in events:
            row = ctk.CTkFrame(ecard, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            self._muted(row, ev["id"], width=280, anchor="w").pack(side="left")
            e = self._entry(row, width=80)
            e.insert(0, str(ev["count"]))
            e.pack(side="left")
            self.event_entries[ev["id"]] = e
        self._primary(self.events_scroll, "Apply", self.apply_events, width=100).pack(anchor="e", padx=8, pady=8)

    def apply_events(self) -> None:
        if self.save is None:
            return
        try:
            for i, entry in self.weather_entries.items():
                self.save.set_weather(i, int(entry.get()))
            for event_id, entry in self.event_entries.items():
                self.save.set_map_event(event_id, int(entry.get()))
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Events kept in memory. Write save to put them on disk.")

    def _fill_collection(self) -> None:
        if self.save is None:
            self._muted(self.coll_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        recipes = self.save.recipes()
        card = self._card(self.coll_scroll)
        card.pack(fill="both", expand=True, padx=4, pady=8)
        self._heading(card, "Collection").pack(anchor="w", padx=14, pady=(12, 4))
        if not recipes:
            self._muted(
                card,
                "recipeInfoMap is empty on this save, so recipe bitFlag unlocks have nothing to patch. Library flag bits are 2048 long and are not mapped to encyclopedia rows.",
                anchor="w",
                wraplength=640,
                justify="left",
            ).pack(fill="x", padx=14, pady=8)
            held = [s for s in self.save.stacks() if s["pocket"] == "invRecipe" and not s["empty"]]
            self._muted(card, f"Recipe pocket already holds {len(held)} ids.", anchor="w").pack(
                fill="x", padx=14, pady=(0, 12)
            )
            return
        for rec in recipes:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            self._muted(row, rec["id"], width=280, anchor="w").pack(side="left")
            self._muted(row, str(rec["bitFlag"]), width=80, anchor="w").pack(side="left")

    def _fill_island(self) -> None:
        self.island_map_entries = {}
        self.buddy_cmd_entries = {}
        if self.save is None:
            self._muted(self.island_scroll, "Open a save first.", anchor="w").pack(fill="x", padx=8, pady=8)
            return
        areas = self.save.island_areas()
        buddies = self.save.island_buddies()
        if not areas and not buddies:
            self._muted(self.island_scroll, "Island layout did not round-trip on this save.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )
            return
        acard = self._card(self.island_scroll)
        acard.pack(fill="x", padx=4, pady=8)
        self._heading(acard, "Placed areas").pack(anchor="w", padx=14, pady=(12, 4))
        self._muted(acard, "Ginormosia ranks stay on their page. Names keep their stored length.", anchor="w").pack(
            fill="x", padx=14
        )
        for area in areas:
            row = ctk.CTkFrame(acard, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            self._muted(row, f"{area['list']}[{area['index']}] · {area['objects']} objects", width=280, anchor="w").pack(
                side="left"
            )
            e = self._entry(row, width=160)
            e.insert(0, str(area.get("mapId") or ""))
            e.pack(side="left")
            self.island_map_entries[(area["list"], area["index"])] = e
        bcard = self._card(self.island_scroll)
        bcard.pack(fill="both", expand=True, padx=4, pady=8)
        self._heading(bcard, "Buddies and houses").pack(anchor="w", padx=14, pady=(12, 4))
        for buddy in buddies:
            row = ctk.CTkFrame(bcard, fg_color="transparent")
            row.pack(fill="x", padx=14, pady=2)
            if buddy.get("kind") == "house":
                self._muted(row, f"House quest {buddy.get('questId')}", anchor="w").pack(fill="x")
                continue
            self._muted(row, f"{buddy.get('mapId')} buddy {buddy['index']}", width=180, anchor="w").pack(side="left")
            e = self._entry(row, width=160)
            e.insert(0, str(buddy.get("CommandID") or ""))
            e.pack(side="left")
            self.buddy_cmd_entries[buddy["index"]] = e
        self._primary(self.island_scroll, "Apply", self.apply_island, width=100).pack(anchor="e", padx=8, pady=8)

    def apply_island(self) -> None:
        if self.save is None:
            return
        try:
            for (list_name, index), entry in self.island_map_entries.items():
                self.save.set_island_area_name(list_name, index, "mapId", entry.get())
            for index, entry in self.buddy_cmd_entries.items():
                self.save.set_buddy_command(index, entry.get())
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Island layout kept in memory. Write save to put it on disk.")

    def _fill_ginormosia(self) -> None:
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
            self._primary(self.gin_scroll, "Apply", self.apply_areas, width=100).pack(pady=12)
        else:
            self._muted(self.gin_scroll, "Ginormosia area ranks were not found in this save.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )

    def _fill_records(self) -> None:
        self._clear(self.records_scroll)
        self.record_entries = {}
        card = self._card(self.records_scroll)
        card.pack(fill="x", pady=8, padx=4)
        self._heading(card, "Play records").pack(anchor="w", padx=14, pady=(12, 4))
        if self.save is None or self.save.play is None:
            self._muted(card, "Play data was not parsed.", anchor="w").pack(fill="x", padx=14, pady=12)
            return
        times = self.save.play_datetimes()
        if times:
            started = times.get("startDateTime", 0)
            saved = times.get("saveDateTime", 0)
            self._muted(card, f"startDateTime {started} · saveDateTime {saved}", anchor="w").pack(
                fill="x", padx=14, pady=(0, 8)
            )
        rows = self.save.records()
        if not rows:
            self._muted(card, "No playCountData fields on this save.", anchor="w").pack(fill="x", padx=14, pady=12)
            return
        for rec in rows:
            r = ctk.CTkFrame(card, fg_color="transparent")
            r.pack(fill="x", padx=14, pady=2)
            self._muted(r, rec["name"], width=220, anchor="w").pack(side="left")
            e = self._entry(r, width=120)
            e.insert(0, str(rec["value"]))
            e.pack(side="left")
            self.record_entries[rec["id"]] = e
        self._primary(card, "Apply", self.apply_records, width=100).pack(anchor="e", padx=14, pady=12)

    def _fill_backups(self) -> None:
        self._clear(self.backup_scroll)
        body = ctk.CTkFrame(self.backup_scroll, fg_color="transparent")
        body.pack(fill="both", expand=True)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)
        listing = self._card(body)
        listing.grid(row=0, column=0, sticky="nsew", padx=(0, 8), pady=4)
        side = self._card(body)
        side.grid(row=0, column=1, sticky="nsew", pady=4)
        self._heading(listing, "Automatic backups").pack(anchor="w", padx=14, pady=(12, 4))
        self._muted(listing, str(paths.BACKUP_ROOT), wraplength=520, anchor="w", justify="left").pack(
            fill="x", padx=14, pady=(0, 8)
        )
        rows = safety.list_backups()
        if not rows:
            self._muted(listing, "No backups yet.", anchor="w").pack(fill="x", padx=14, pady=8)
        for item in rows[:40]:
            row = ctk.CTkFrame(listing, fg_color=theme.INPUT, corner_radius=theme.RADIUS_SM)
            row.pack(fill="x", padx=12, pady=3)
            intact = "matches SHA-256" if item["intact"] else ("no SHA-256 record" if item["intact"] is None else "hash mismatch")
            ctk.CTkLabel(
                row,
                text=f"{item['name']}\n{item.get('reason', '')} · {intact}",
                anchor="w",
                justify="left",
                text_color=theme.TEXT,
            ).pack(side="left", padx=10, pady=8)
            self._secondary(
                row, "Restore", lambda p=item["path"]: self.restore_backup(p), width=90
            ).pack(side="right", padx=8)
        self._heading(side, "This save").pack(anchor="w", padx=14, pady=(12, 4))
        self._primary(side, "Back up now", self.backup_save, width=180).pack(padx=14, pady=6, anchor="w")
        self._secondary(side, "Open folder", self.open_backup_folder, width=180).pack(padx=14, pady=6, anchor="w")
        self._secondary(side, "Save a copy to…", self.backup_copy_to, width=180).pack(padx=14, pady=6, anchor="w")
        self._secondary(side, "Restore from file…", self.restore_from_file, width=180).pack(
            padx=14, pady=(6, 16), anchor="w"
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
        self._mark_dirty()

    def _max_gold(self) -> None:
        if self.gold_entry is None:
            return
        self.gold_entry.delete(0, "end")
        self.gold_entry.insert(0, str(S32_MAX))
        self._mark_dirty()

    def _on_play_time_typed(self, _event=None) -> None:
        self._mark_dirty()

    def _push_visible_fields(self) -> None:
        if self.save is None:
            raise RuntimeError("No save loaded")
        if self.name_entry is not None:
            self.save.character_name = self.name_entry.get()
        if self.gold_entry is not None:
            self.save.money = int(self.gold_entry.get())
        if self.play_hours is not None or self.play_entry is not None:
            self.save.play_time_seconds = self._play_seconds_from_fields()
        self._stash_life_widgets()
        for life_id, (level, exp, rank) in self._life_edits.items():
            self.save.set_life_level(life_id, level)
            self.save.set_life_exp(life_id, exp)
            self.save.set_life_rank(life_id, rank)
        if self.island_entry is not None:
            self.save.island_name = self.island_entry.get()
        for area_id, now_entry in self.area_now.items():
            self.save.set_area(
                area_id,
                int(now_entry.get()),
                int(self.area_release[area_id].get()),
                int(self.area_points[area_id].get()),
            )
        for rec_id, entry in self.record_entries.items():
            self.save.set_record(rec_id, int(entry.get()))
        if self.inv_qty is not None and self._inv_selected is not None:
            pocket, index = self._inv_selected
            self.save.set_stock(pocket, index, int(self.inv_qty.get()))
        for key, entry in self.appear_entries.items():
            self.save.set_appearance(key, entry.get())

    def apply_player(self) -> None:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return
        try:
            if self.name_entry is not None:
                self.save.character_name = self.name_entry.get()
            if self.gold_entry is not None:
                self.save.money = int(self.gold_entry.get())
            if self.play_hours is not None or self.play_entry is not None:
                self.save.play_time_seconds = self._play_seconds_from_fields()
            if self.island_entry is not None:
                self.save.island_name = self.island_entry.get()
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._refresh_dosh()
        self._set_status("Player fields kept in memory. Write save to put them on disk.")

    def apply_lives(self) -> None:
        if self.save is None:
            return
        try:
            self._stash_life_widgets()
            for life_id, (level, exp, rank) in self._life_edits.items():
                self.save.set_life_level(life_id, level)
                self.save.set_life_exp(life_id, exp)
                self.save.set_life_rank(life_id, rank)
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Life fields kept in memory. Write save to put them on disk.")

    def apply_inventory(self) -> None:
        if self.save is None or self.inv_qty is None or self._inv_selected is None:
            return
        pocket, index = self._inv_selected
        try:
            self.save.set_stock(pocket, index, int(self.inv_qty.get()))
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Stack quantity kept in memory. Write save to put it on disk.")

    def add_inventory_item(self) -> None:
        if self.save is None or self.inv_add_search is None:
            return
        query = self.inv_add_search.get().strip().lower()
        if not query:
            messagebox.showinfo("FL-i Save Editor", "Type an item name or id.")
            return
        matches = [
            item_id
            for item_id, label in self._item_names.items()
            if query == item_id.lower() or query in label.lower()
        ]
        if not matches:
            messagebox.showinfo("FL-i Save Editor", "No item name matched that search.")
            return
        item_id = matches[0]
        try:
            qty = int(self.inv_add_qty.get()) if self.inv_add_qty is not None else 1
            index = self.save.add_item(self._inv_pocket, item_id, qty)
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._inv_selected = (self._inv_pocket, index)
        self._mark_dirty()
        self._fill_inventory()
        self._set_status(f"Added {self._item_label(item_id)} in slot {index}. Write save to put it on disk.")

    def apply_areas(self) -> None:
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
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Ginormosia fields kept in memory. Write save to put them on disk.")

    def apply_records(self) -> None:
        if self.save is None:
            return
        try:
            for rec_id, entry in self.record_entries.items():
                self.save.set_record(rec_id, int(entry.get()))
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._mark_dirty()
        self._set_status("Record fields kept in memory. Write save to put them on disk.")

    def write_save(self, *, quiet: bool = False) -> bool:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return False
        try:
            self._push_visible_fields()
            self.save.save(reason="write")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return False
        self._dirty = False
        self._paint_write()
        self._refresh_dosh()
        self._set_status("Save written.")
        if not quiet:
            messagebox.showinfo("FL-i Save Editor", "Save written.")
        return True

    def apply_changes(self, *, quiet: bool = False) -> bool:
        return self.write_save(quiet=quiet)

    def discard(self) -> None:
        if self.save is None:
            return
        if not self._confirm_discard():
            return
        self._load(self.save.path)

    def restore_backup(self, backup_path: Path) -> None:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return
        if not messagebox.askyesno("FL-i Save Editor", "Replace the current save with this backup?"):
            return
        try:
            safety.restore(self.save.path, backup_path)
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._load(self.save.path)
        self._set_status("Backup restored.")

    def backup_copy_to(self) -> None:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return
        name = filedialog.asksaveasfilename(
            title="Save a copy",
            defaultextension=".bin",
            initialfile=self.save.path.name,
            filetypes=[("Fantasy Life i save", "*.bin"), ("All files", "*.*")],
        )
        if not name:
            return
        try:
            dest = safety.copy_save(self.save.path, Path(name))
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._set_status(f"Copy written to {dest}")

    def restore_from_file(self) -> None:
        if self.save is None:
            messagebox.showinfo("FL-i Save Editor", "Open a save first.")
            return
        name = filedialog.askopenfilename(
            title="Restore from file",
            filetypes=[("Fantasy Life i save", "*-gamedata.bin;*gamedata*.bin;*.bin"), ("All files", "*.*")],
        )
        if not name:
            return
        if not messagebox.askyesno("FL-i Save Editor", "Replace the current save with that file?"):
            return
        try:
            safety.restore(self.save.path, Path(name))
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            self._set_status(str(e))
            return
        self._load(self.save.path)
        self._set_status("File restored.")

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
        self._fill_backups()

    def save_and_launch(self) -> None:
        if not self.write_save(quiet=True):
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
        if not self._confirm_discard():
            return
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
            messagebox.showinfo("FL-i Save Editor", "No Steam save found. Use Open file… and pick any .bin")
            return
        self._load(path)

    def _tick_lock(self) -> None:
        if not self.winfo_exists():
            return
        running = safety.running_game_processes()
        if running:
            self.lock_label.configure(text="Writes locked")
        else:
            self.lock_label.configure(text="Game closed")
        self._paint_write()
        self.after(2000, self._tick_lock)


def run() -> None:
    ctk.set_appearance_mode("dark")
    app = EditorApp()
    app.mainloop()
