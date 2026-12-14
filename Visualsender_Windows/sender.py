from __future__ import annotations

import base64
import hashlib
import json
import secrets
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import qrcode
from PIL import ImageTk
from tkinterdnd2 import DND_FILES, TkinterDnD

MAX_FILE_SIZE = 10 * 1024 * 1024
CHUNK_SIZE = 700
META_EVERY = 10


def make_frames(path: Path) -> list[str]:
    data = path.read_bytes()
    if len(data) > MAX_FILE_SIZE:
        raise ValueError(f"{path.name} exceeds the receiver's 10 MiB file limit")
    transfer_id = secrets.token_hex(8).upper()
    chunks = [data[i:i + CHUNK_SIZE] for i in range(0, len(data), CHUNK_SIZE)] or [b""]
    meta = {"v": 1, "k": "m", "id": transfer_id, "fn": path.name,
            "sz": len(data), "cs": CHUNK_SIZE, "tc": len(chunks),
            "sha256": hashlib.sha256(data).hexdigest()}
    compact = lambda obj: json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    frames = [compact(meta)]
    for i, chunk in enumerate(chunks):
        if i and i % META_EVERY == 0:
            frames.append(compact(meta))
        frames.append(compact({"v": 1, "k": "d", "id": transfer_id, "i": i,
                               "n": len(chunks),
                               "d": base64.urlsafe_b64encode(chunk).decode("ascii")}))
    frames.append(compact(meta))
    return frames


class Sender(TkinterDnD.Tk):
    def __init__(self):
        super().__init__()
        self.title("Visualsender · VQR1")
        self.geometry("720x760")
        self.files: list[Path] = []
        self.frame_sets: list[list[str]] = []
        self.file_index = self.frame_index = 0
        self.running = False
        self.fullscreen = False
        self.qr_image = None
        self.after_id = None
        self._build()

    def _build(self):
        root = ttk.Frame(self, padding=12); root.pack(fill="both", expand=True)
        buttons = ttk.Frame(root); buttons.pack(fill="x")
        ttk.Button(buttons, text="Add files…", command=self.add_files).pack(side="left")
        ttk.Button(buttons, text="Remove selected", command=self.remove).pack(side="left", padx=6)
        ttk.Button(buttons, text="Start / restart", command=self.start).pack(side="left")
        ttk.Button(buttons, text="Pause / resume", command=self.toggle).pack(side="left", padx=6)
        ttk.Button(buttons, text="Full screen", command=self.toggle_full).pack(side="right")
        self.listbox = tk.Listbox(root, height=5, selectmode="extended"); self.listbox.pack(fill="x", pady=8)
        self.listbox.insert("end", "Drop files here or use Add files…")
        self.listbox.drop_target_register(DND_FILES)
        self.listbox.dnd_bind("<<Drop>>", self.drop_files)
        self.qr = ttk.Label(root, anchor="center"); self.qr.pack(fill="both", expand=True)
        row = ttk.Frame(root); row.pack(fill="x", pady=6)
        ttk.Label(row, text="Speed (FPS)").pack(side="left")
        self.fps = tk.IntVar(value=5)
        ttk.Scale(row, from_=1, to=20, variable=self.fps, orient="horizontal").pack(side="left", fill="x", expand=True, padx=8)
        self.fps_label = ttk.Label(row, text="5"); self.fps_label.pack(side="left")
        self.fps.trace_add("write", lambda *_: self.fps_label.configure(text=str(max(1, round(self.fps.get())))))
        self.progress = ttk.Progressbar(root, mode="determinate"); self.progress.pack(fill="x")
        self.status = ttk.Label(root, text="Add files to begin"); self.status.pack(anchor="w", pady=4)
        self.bind("<Escape>", lambda _: self.toggle_full(False))
        self.bind("<space>", lambda _: self.toggle())

    def add_files(self):
        for f in filedialog.askopenfilenames():
            self._add_path(Path(f))

    def drop_files(self, event):
        for f in self.tk.splitlist(event.data):
            self._add_path(Path(f))

    def _add_path(self, p):
        if not self.files and self.listbox.size() == 1:
            self.listbox.delete(0)
        if p.is_file() and p not in self.files:
            self.files.append(p); self.listbox.insert("end", p.name)

    def remove(self):
        for i in reversed(self.listbox.curselection()):
            self.listbox.delete(i); del self.files[i]

    def start(self):
        if not self.files:
            messagebox.showinfo("Visualsender", "Add one or more files first."); return
        try:
            self.frame_sets = [make_frames(p) for p in self.files]
        except (OSError, ValueError) as e:
            messagebox.showerror("Cannot prepare transfer", str(e)); return
        self.file_index = self.frame_index = 0; self.running = True
        if self.after_id is not None:
            self.after_cancel(self.after_id); self.after_id = None
        self.progress.configure(maximum=sum(map(len, self.frame_sets)), value=0)
        self._tick()

    def toggle(self):
        if not self.frame_sets: return
        self.running = not self.running
        if self.running: self._tick()
        else:
            if self.after_id is not None:
                self.after_cancel(self.after_id); self.after_id = None
            self.status.configure(text="Paused")

    def toggle_full(self, value=None):
        self.fullscreen = not self.fullscreen if value is None else value
        self.attributes("-fullscreen", self.fullscreen)

    def _tick(self):
        if not self.running or not self.frame_sets: return
        frames = self.frame_sets[self.file_index]
        payload = frames[self.frame_index]
        qr = qrcode.QRCode(version=None, error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=9, border=3)
        qr.add_data(payload); qr.make(fit=True)
        image = qr.make_image(fill_color="black", back_color="white").convert("RGB")
        image.thumbnail((620, 620))
        self.qr_image = ImageTk.PhotoImage(image); self.qr.configure(image=self.qr_image)
        total = sum(map(len, self.frame_sets))
        done = sum(len(x) for x in self.frame_sets[:self.file_index]) + self.frame_index + 1
        seconds = total / max(1, round(self.fps.get()))
        eta = f"{int(seconds // 60)}m {int(seconds % 60)}s"
        self.progress.configure(value=done)
        self.status.configure(text=f"{self.files[self.file_index].name} · frame {self.frame_index + 1}/{len(frames)} · {done}/{total} · ~{eta} per pass · looping")
        self.frame_index = (self.frame_index + 1) % len(frames)
        if self.frame_index == 0: self.file_index = (self.file_index + 1) % len(self.frame_sets)
        self.after_id = self.after(round(1000 / max(1, round(self.fps.get()))), self._tick)


if __name__ == "__main__":
    Sender().mainloop()
