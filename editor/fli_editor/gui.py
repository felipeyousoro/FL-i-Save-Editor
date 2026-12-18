from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import container, icons, steam
from .savefile import SaveFile

class EditorApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("FL-i Save Editor")
        self.geometry("860x720")
        self.minsize(720, 520)
        self.save: SaveFile | None = None
        self._images: list[ctk.CTkImage] = []
        self.gold_entry: ctk.CTkEntry | None = None
        self.name_entry: ctk.CTkEntry | None = None
        self.island_entry: ctk.CTkEntry | None = None
        self.play_entry: ctk.CTkEntry | None = None
        self.level_entries: dict[str, ctk.CTkEntry] = {}
        self.exp_entries: dict[str, ctk.CTkEntry] = {}
        self.rank_entries: dict[str, ctk.CTkEntry] = {}
        self.area_now: dict[str, ctk.CTkEntry] = {}
        self.area_release: dict[str, ctk.CTkEntry] = {}
        self.area_points: dict[str, ctk.CTkEntry] = {}

        keys = ctk.CTkFrame(self)
        keys.pack(fill="x", padx=12, pady=(12, 0))
        ctk.CTkLabel(keys, text="AES save key (32 ASCII or 64 hex)").pack(anchor="w", padx=8, pady=(8, 0))
        row_k = ctk.CTkFrame(keys)
        row_k.pack(fill="x", padx=8, pady=(0, 8))
        self.key_entry = ctk.CTkEntry(row_k, width=480)
        self.key_entry.pack(side="left", fill="x", expand=True)
        ctk.CTkButton(row_k, text="Extract from exe", command=self.extract_key, width=140).pack(side="left", padx=(8, 0))
        remembered = container.remembered_aes_key_text()
        if remembered:
            self.key_entry.insert(0, remembered)
        row_g = ctk.CTkFrame(keys)
        row_g.pack(fill="x", padx=8, pady=(0, 8))
        ctk.CTkLabel(row_g, text="Game exe").pack(side="left")
        self.game_entry = ctk.CTkEntry(row_g, width=420)
        self.game_entry.pack(side="left", fill="x", expand=True, padx=8)
        exe = steam.remembered_shipping_exe()
        if exe:
            self.game_entry.insert(0, str(exe))
        ctk.CTkButton(row_g, text="Browse…", command=self.locate_game, width=90).pack(side="left")

        bar = ctk.CTkFrame(self)
        bar.pack(fill="x", padx=12, pady=12)
        ctk.CTkButton(bar, text="Open save…", command=self.open_save).pack(side="left")
        ctk.CTkButton(bar, text="Open Steam save", command=self.open_steam_save).pack(side="left", padx=8)

        self.file_label = ctk.CTkLabel(self, text="No save loaded", anchor="w")
        self.file_label.pack(fill="x", padx=16)
        self.version_label = ctk.CTkLabel(self, text="Save file version: —", anchor="w", font=ctk.CTkFont(size=18, weight="bold"))
        self.version_label.pack(fill="x", padx=16, pady=(12, 0))
        self.engine_label = ctk.CTkLabel(self, text="Engine: —", anchor="w")
        self.engine_label.pack(fill="x", padx=16)
        self.class_label = ctk.CTkLabel(self, text="Class: —", anchor="w")
        self.class_label.pack(fill="x", padx=16)

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=12)
        self.tabs.add("Player")
        self.tabs.add("Lives")
        self.tabs.add("Ginormosia")
        self.player_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Player"))
        self.player_scroll.pack(fill="both", expand=True)
        self.lives_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Lives"))
        self.lives_scroll.pack(fill="both", expand=True)
        self.gin_scroll = ctk.CTkScrollableFrame(self.tabs.tab("Ginormosia"))
        self.gin_scroll.pack(fill="both", expand=True)
        self.fields = self.player_scroll
        ctk.CTkLabel(self.player_scroll, text="Open a *gamedata*.bin to edit.", anchor="w").pack(fill="x", padx=8, pady=8)

    def _ctk_icon(self, name: str) -> ctk.CTkImage:
        img = icons.image(name)
        cimg = ctk.CTkImage(light_image=img, dark_image=img, size=(28, 28))
        self._images.append(cimg)
        return cimg

    def _clear(self, frame: ctk.CTkScrollableFrame) -> None:
        for w in frame.winfo_children():
            w.destroy()

    def _icon_label(self, parent, name: str, text: str, width: int = 160) -> None:
        wrap = ctk.CTkFrame(parent, fg_color="transparent")
        wrap.pack(side="left", padx=(4, 8))
        ctk.CTkLabel(wrap, text="", image=self._ctk_icon(name), width=28).pack(side="left")
        ctk.CTkLabel(wrap, text=text, width=width, anchor="w").pack(side="left", padx=(8, 0))

    def _field_row(self, parent, icon: str, label: str, value: str, button: str, command, width: int = 200):
        row = ctk.CTkFrame(parent)
        row.pack(fill="x", pady=6, padx=4)
        self._icon_label(row, icon, label, width=140)
        entry = ctk.CTkEntry(row, width=width)
        entry.insert(0, value)
        entry.pack(side="left")
        ctk.CTkButton(row, text=button, command=command, width=120).pack(side="left", padx=8)
        return entry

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
            return
        if key is None:
            messagebox.showerror(
                "FL-i Save Editor",
                "No 32-byte save key in that exe decrypted this file. Pick the shipping exe, not a launcher.",
            )
            return
        self._set_key_text(container.key_as_hex(key))
        messagebox.showinfo("FL-i Save Editor", "Key extracted from the exe and pasted into the AES field.")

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
                    return
            else:
                messagebox.showerror("FL-i Save Editor", str(e))
                return
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        self._set_key_text(container.key_as_hex(self.save.key))
        self.file_label.configure(text=str(path))
        self.version_label.configure(text=f"Save file version: {self.save.save_game_version}")
        self.engine_label.configure(text=f"Engine: {self.save.engine_version_string}")
        self.class_label.configure(text=f"Class: {self.save.save_class}")
        self.refresh_fields()

    def refresh_fields(self) -> None:
        self._images.clear()
        self._clear(self.player_scroll)
        self._clear(self.lives_scroll)
        self._clear(self.gin_scroll)
        self.gold_entry = None
        self.name_entry = None
        self.island_entry = None
        self.play_entry = None
        self.level_entries = {}
        self.exp_entries = {}
        self.rank_entries = {}
        self.area_now = {}
        self.area_release = {}
        self.area_points = {}
        if self.save is None:
            ctk.CTkLabel(self.player_scroll, text="Open a *gamedata*.bin to edit.", anchor="w").pack(fill="x", padx=8, pady=8)
            return

        try:
            name = self.save.character_name
        except Exception:
            name = None
        if name is not None:
            self.name_entry = self._field_row(
                self.player_scroll, "name", "Name", name, "Save name", self.save_name
            )
        if self.save.play is not None:
            self.gold_entry = self._field_row(
                self.player_scroll, "gold", "Gold (Dosh)", str(self.save.money), "Save gold", self.save_gold
            )
            self.play_entry = self._field_row(
                self.player_scroll,
                "time",
                "Play time (seconds)",
                str(self.save.play_time_seconds),
                "Save time",
                self.save_play_time,
            )
        else:
            ctk.CTkLabel(self.player_scroll, text="Play data was not parsed.", anchor="w").pack(fill="x", padx=8, pady=8)

        head = ctk.CTkFrame(self.lives_scroll)
        head.pack(fill="x", pady=(4, 8), padx=4)
        ctk.CTkLabel(head, text="", width=36).pack(side="left")
        ctk.CTkLabel(head, text="Life", width=160, anchor="w").pack(side="left", padx=8)
        ctk.CTkLabel(head, text="Level", width=80, anchor="w").pack(side="left")
        ctk.CTkLabel(head, text="EXP", width=100, anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(head, text="Rank", width=60, anchor="w").pack(side="left", padx=4)
        for life in self.save.lives():
            r = ctk.CTkFrame(self.lives_scroll)
            r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text="", image=self._ctk_icon(life["id"]), width=36).pack(side="left")
            ctk.CTkLabel(r, text=life["name"], width=160, anchor="w").pack(side="left", padx=8)
            e = ctk.CTkEntry(r, width=80)
            e.insert(0, str(life["level"]))
            e.pack(side="left")
            self.level_entries[life["id"]] = e
            exp = self.save._life_exp.get(life["id"], (0, 0))[1]
            ex = ctk.CTkEntry(r, width=100)
            ex.insert(0, str(exp))
            ex.pack(side="left", padx=4)
            self.exp_entries[life["id"]] = ex
            rk = self.save._life_rank.get(life["id"], (0, 0))[1]
            rr = ctk.CTkEntry(r, width=60)
            rr.insert(0, str(rk))
            rr.pack(side="left", padx=4)
            self.rank_entries[life["id"]] = rr
        if self.level_entries:
            ctk.CTkButton(self.lives_scroll, text="Save lives", command=self.save_levels).pack(pady=12)

        if self.save.play is not None:
            self.island_entry = self._field_row(
                self.gin_scroll, "island", "Island name", self.save.island_name, "Save island", self.save_island
            )
        else:
            ctk.CTkLabel(self.gin_scroll, text="Island name was not parsed.", anchor="w").pack(fill="x", padx=8, pady=8)

        ahead = ctk.CTkFrame(self.gin_scroll)
        ahead.pack(fill="x", pady=(12, 8), padx=4)
        ctk.CTkLabel(ahead, text="", width=36).pack(side="left")
        ctk.CTkLabel(ahead, text="Area", width=220, anchor="w").pack(side="left", padx=8)
        ctk.CTkLabel(ahead, text="Current rank", width=90, anchor="w").pack(side="left")
        ctk.CTkLabel(ahead, text="Unlocked rank", width=110, anchor="w").pack(side="left", padx=4)
        ctk.CTkLabel(ahead, text="Points", width=100, anchor="w").pack(side="left", padx=4)
        for area in self.save.areas():
            r = ctk.CTkFrame(self.gin_scroll)
            r.pack(fill="x", pady=2, padx=4)
            ctk.CTkLabel(r, text="", image=self._ctk_icon("area"), width=36).pack(side="left")
            ctk.CTkLabel(r, text=area["name"], width=220, anchor="w").pack(side="left", padx=8)
            now = ctk.CTkEntry(r, width=90)
            now.insert(0, str(area["now"]))
            now.pack(side="left")
            rel = ctk.CTkEntry(r, width=110)
            rel.insert(0, str(area["release"]))
            rel.pack(side="left", padx=4)
            pts = ctk.CTkEntry(r, width=100)
            pts.insert(0, str(area["points"]))
            pts.pack(side="left", padx=4)
            self.area_now[area["id"]] = now
            self.area_release[area["id"]] = rel
            self.area_points[area["id"]] = pts
        if self.area_now:
            ctk.CTkButton(self.gin_scroll, text="Save areas", command=self.save_areas).pack(pady=12)
        else:
            ctk.CTkLabel(self.gin_scroll, text="Ginormosia area ranks were not found in this save.", anchor="w").pack(
                fill="x", padx=8, pady=8
            )

    def save_name(self) -> None:
        if self.save is None or not getattr(self, "name_entry", None):
            return
        try:
            self.save.character_name = self.name_entry.get()
            self.save.save(reason="name")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Name written.")

    def save_island(self) -> None:
        if self.save is None:
            return
        try:
            self.save.island_name = self.island_entry.get()
            self.save.save(reason="island")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Island name written.")

    def save_play_time(self) -> None:
        if self.save is None:
            return
        try:
            self.save.play_time_seconds = int(self.play_entry.get())
            self.save.save(reason="playtime")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Play time written.")

    def save_gold(self) -> None:
        if self.save is None or self.gold_entry is None:
            return
        try:
            self.save.money = int(self.gold_entry.get())
            self.save.save(reason="gold")
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        messagebox.showinfo("FL-i Save Editor", "Gold written. Keep the game closed until you load this save.")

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
            return
        messagebox.showinfo("FL-i Save Editor", "Life levels written.")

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
            return
        messagebox.showinfo("FL-i Save Editor", "Ginormosia areas written.")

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
