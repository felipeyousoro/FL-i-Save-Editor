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
