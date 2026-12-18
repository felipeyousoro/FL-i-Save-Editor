from __future__ import annotations

from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from . import steam
from .savefile import SaveFile

class EditorApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        self.title("FL-i Save Editor")
        self.geometry("640x420")
        self.save: SaveFile | None = None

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

        self.fields = ctk.CTkFrame(self)
        self.fields.pack(fill="both", expand=True, padx=12, pady=12)
        self.gold_entry: ctk.CTkEntry | None = None

    def _load(self, path: Path) -> None:
        try:
            self.save = SaveFile.load(path)
        except Exception as e:
            messagebox.showerror("FL-i Save Editor", str(e))
            return
        self.file_label.configure(text=str(path))
        self.version_label.configure(text=f"Save file version: {self.save.save_game_version}")
        self.engine_label.configure(text=f"Engine: {self.save.engine_version_string}")
        self.class_label.configure(text=f"Class: {self.save.save_class}")
        self.refresh_fields()

    def refresh_fields(self) -> None:
        for w in self.fields.winfo_children():
            w.destroy()
        self.gold_entry = None
        self.level_entries: dict[str, ctk.CTkEntry] = {}
        self.exp_entries: dict[str, ctk.CTkEntry] = {}
        self.rank_entries: dict[str, ctk.CTkEntry] = {}
        if self.save is None:
            return
        try:
            row_n = ctk.CTkFrame(self.fields)
            row_n.pack(fill="x", pady=4)
            ctk.CTkLabel(row_n, text="Name").pack(side="left", padx=8)
            self.name_entry = ctk.CTkEntry(row_n, width=160)
            self.name_entry.insert(0, self.save.character_name)
            self.name_entry.pack(side="left")
            ctk.CTkButton(row_n, text="Save name", command=self.save_name).pack(side="left", padx=8)
        except Exception:
            self.name_entry = None
        if self.save.play is not None:
            row = ctk.CTkFrame(self.fields)
            row.pack(fill="x", pady=8)
            ctk.CTkLabel(row, text="Gold (Dosh)").pack(side="left", padx=8)
            self.gold_entry = ctk.CTkEntry(row, width=160)
            self.gold_entry.insert(0, str(self.save.money))
            self.gold_entry.pack(side="left")
            ctk.CTkButton(row, text="Save gold", command=self.save_gold).pack(side="left", padx=8)
            row_i = ctk.CTkFrame(self.fields)
            row_i.pack(fill="x", pady=4)
            ctk.CTkLabel(row_i, text="Island").pack(side="left", padx=8)
            self.island_entry = ctk.CTkEntry(row_i, width=160)
            self.island_entry.insert(0, self.save.island_name)
            self.island_entry.pack(side="left")
            ctk.CTkButton(row_i, text="Save island", command=self.save_island).pack(side="left", padx=8)
            row_p = ctk.CTkFrame(self.fields)
            row_p.pack(fill="x", pady=4)
            ctk.CTkLabel(row_p, text="Play time (s)").pack(side="left", padx=8)
            self.play_entry = ctk.CTkEntry(row_p, width=160)
            self.play_entry.insert(0, str(self.save.play_time_seconds))
            self.play_entry.pack(side="left")
            ctk.CTkButton(row_p, text="Save time", command=self.save_play_time).pack(side="left", padx=8)
        for life in self.save.lives():
            r = ctk.CTkFrame(self.fields)
            r.pack(fill="x", pady=2)
            ctk.CTkLabel(r, text=f"{life['name']} ({life['id']})", width=180, anchor="w").pack(side="left", padx=8)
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
            ctk.CTkButton(self.fields, text="Save levels", command=self.save_levels).pack(pady=8)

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

    def open_save(self) -> None:
        name = filedialog.askopenfilename(
            title="Open gamedata.bin",
            filetypes=[("Fantasy Life i save", "*gamedata.bin"), ("All files", "*.*")],
        )
        if name:
            self._load(Path(name))

    def open_steam_save(self) -> None:
        path = steam.default_save()
        if path is None:
            messagebox.showinfo("FL-i Save Editor", "No Steam *gamedata.bin found. Use Open save…")
            return
        self._load(path)

def run() -> None:
    ctk.set_appearance_mode("dark")
    app = EditorApp()
    app.mainloop()
