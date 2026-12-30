"""Traditional Chinese desktop front end for the existing car music core."""

from __future__ import annotations

import os
import queue
import shutil
import subprocess
import sys
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Callable

from car_music_manager.batch import process_paths
from car_music_manager.files import discover_audio, ensure_writable_directory
from car_music_manager.models import ItemResult
from car_music_manager.reporting import write_report
from car_music_manager.verify import verify_decodable
from car_music_manager.youtube import list_youtube


STATUS = {
    "waiting": "等待處理",
    "working": "處理中",
    "completed": "轉換完成",
    "failed": "失敗",
    "skipped": "已存在／略過",
    "verified": "驗證通過",
}


def find_tools() -> tuple[str, str]:
    """Prefer the bundled tools, then PATH; require both binaries."""
    if getattr(sys, "frozen", False):
        bundled = Path(sys.executable).parent / "ffmpeg"
        names = ("ffmpeg.exe", "ffprobe.exe") if os.name == "nt" else ("ffmpeg", "ffprobe")
        paths = tuple(bundled / name for name in names)
        if all(path.is_file() for path in paths):
            return str(paths[0]), str(paths[1])
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("找不到 FFmpeg / ffprobe。請使用完整 Windows 發行包，或先安裝 FFmpeg。")
    return ffmpeg, ffprobe


def process_local(
    sources: list[Path],
    output: Path,
    emit: Callable[[str, object], None],
    *,
    verify_only: bool = False,
) -> list[ItemResult]:
    """Run the original processing core off the GUI thread, reporting each item."""
    ffmpeg, ffprobe = find_tools()
    if not verify_only:
        ensure_writable_directory(output)
    results: list[ItemResult] = []
    for i, source in enumerate(sources):
        emit("item", (str(source), "working", ""))
        try:
            if verify_only:
                verify_decodable(source, ffmpeg)
                result = ItemResult(source, "verified")
            elif source.resolve() == (output / source.name).resolve():
                # In particular, never send an input MP3 into the same path.
                result = ItemResult(source, "skipped", error="輸出與原始音檔位置相同")
            else:
                items = process_paths([source], output, ffmpeg=ffmpeg, ffprobe=ffprobe)
                result = items[0] if items else ItemResult(source, "failed", error="未產生結果")
        except Exception as error:
            result = ItemResult(source, "failed", error=str(error))
        results.append(result)
        detail = str(result.output) if result.status == "completed" else (result.error or "")
        emit("item", (str(source), result.status, detail))
        emit("progress", (i + 1, len(sources)))
    return results


class CarMusicApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("Car Music Manager")
        self.geometry("1040x730")
        self.minsize(850, 620)
        self.configure(bg="#edf2f7")
        self.option_add("*Font", ("Microsoft JhengHei UI", 10))
        self.events: queue.Queue[tuple[str, object]] = queue.Queue()
        self.sources: dict[str, str] = {}
        self.busy = False
        self.results: list[ItemResult] = []
        self.controls: list[ttk.Button] = []
        self.output = tk.StringVar(value=str(Path.home() / "Music" / "CarMusic"))
        self.status = tk.StringVar(value="請加入合法取得的音檔以開始")
        self.count = tk.StringVar(value="0 首音檔")
        self.url = tk.StringVar()
        self._style()
        self._layout()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.after(100, self._poll)

    def _style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("TFrame", background="#edf2f7")
        style.configure("TLabel", background="#edf2f7", foreground="#24364b")
        style.configure("Card.TFrame", background="#ffffff")
        style.configure("Card.TLabel", background="#ffffff", foreground="#24364b")
        style.configure("Title.TLabel", background="#edf2f7", foreground="#172c48",
                        font=("Microsoft JhengHei UI", 25, "bold"))
        style.configure("Sub.TLabel", background="#edf2f7", foreground="#64788c")
        style.configure("Accent.TButton", background="#2469bf", foreground="white", padding=(16, 10))
        style.map("Accent.TButton", background=[("active", "#1859a8"), ("disabled", "#a9b9cc")])
        style.configure("TButton", padding=(10, 7))
        style.configure("Treeview", background="#ffffff", fieldbackground="#ffffff", rowheight=30)
        style.configure("Treeview.Heading", font=("Microsoft JhengHei UI", 10, "bold"))

    def _button(self, parent: ttk.Frame, label: str, action: Callable[[], None], *,
                accent: bool = False) -> ttk.Button:
        button = ttk.Button(parent, text=label, command=action,
                            style="Accent.TButton" if accent else "TButton")
        self.controls.append(button)
        return button

    def _layout(self) -> None:
        outer = ttk.Frame(self, padding=22)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text="Car Music Manager", style="Title.TLabel").pack(anchor="w")
        ttk.Label(outer, text="車用 MP3 轉換與驗證 · 統一音量 · 保留原始檔",
                  style="Sub.TLabel").pack(anchor="w", pady=(2, 16))

        tabs = ttk.Notebook(outer)
        tabs.pack(fill="both", expand=True)
        local = ttk.Frame(tabs, padding=15)
        review = ttk.Frame(tabs, padding=15)
        tabs.add(local, text="  音樂整理  ")
        tabs.add(review, text="  網址資訊查詢  ")

        bar = ttk.Frame(local)
        bar.pack(fill="x", pady=(0, 10))
        self._button(bar, "＋ 加入音檔", self.add_files).pack(side="left", padx=(0, 5))
        self._button(bar, "加入資料夾", self.add_folder).pack(side="left", padx=5)
        self._button(bar, "移除選取", self.remove_selected).pack(side="left", padx=5)
        self._button(bar, "清空", self.clear).pack(side="left", padx=5)
        ttk.Label(bar, textvariable=self.count).pack(side="right")
        grid = ttk.Frame(local)
        grid.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(grid, columns=("name", "state", "detail"), show="headings",
                                 selectmode="extended")
        for key, title, width in (("name", "原始音檔", 320), ("state", "狀態", 120),
                                  ("detail", "結果／檔案位置", 340)):
            self.tree.heading(key, text=title)
            self.tree.column(key, width=width, minwidth=80, stretch=key != "state")
        scroll = ttk.Scrollbar(grid, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        ttk.Label(local, text="輸出資料夾").pack(anchor="w", pady=(15, 4))
        output_row = ttk.Frame(local)
        output_row.pack(fill="x")
        self.output_entry = ttk.Entry(output_row, textvariable=self.output)
        self.output_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self._button(output_row, "選擇位置", self.choose_output).pack(side="left")
        self._button(output_row, "開啟資料夾", self.open_output).pack(side="left", padx=(6, 0))
        ttk.Label(local, text="256 kbps CBR  ·  44.1 kHz  ·  Stereo  ·  -16 LUFS",
                  style="Sub.TLabel").pack(anchor="w", pady=(6, 8))

        self.progress = ttk.Progressbar(local, mode="determinate", maximum=100)
        self.progress.pack(fill="x", pady=(4, 8))
        last = ttk.Frame(local)
        last.pack(fill="x")
        self._button(last, "開始轉換", lambda: self.start(False), accent=True).pack(side="left")
        self._button(last, "驗證音檔", lambda: self.start(True)).pack(side="left", padx=8)
        self._button(last, "匯出報告", self.export_report).pack(side="left")
        ttk.Label(last, textvariable=self.status, wraplength=475).pack(side="right")

        ttk.Label(review, text="YouTube 網址資訊", font=("Microsoft JhengHei UI", 17, "bold")).pack(anchor="w")
        ttk.Label(review, text="查詢標題、頻道及時長；此功能只讀取資訊，不下載影音。").pack(anchor="w", pady=(5, 14))
        link_row = ttk.Frame(review)
        link_row.pack(fill="x")
        self.url_entry = ttk.Entry(link_row, textvariable=self.url)
        self.url_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self._button(link_row, "查詢資訊", self.lookup, accent=True).pack(side="left")
        table = ttk.Frame(review)
        table.pack(fill="both", expand=True, pady=14)
        self.link_tree = ttk.Treeview(table, columns=("title", "uploader", "duration"), show="headings")
        for key, title, width in (("title", "影片標題", 480), ("uploader", "頻道", 220),
                                  ("duration", "時長", 100)):
            self.link_tree.heading(key, text=title)
            self.link_tree.column(key, width=width, minwidth=70, stretch=key == "title")
        s = ttk.Scrollbar(table, orient="vertical", command=self.link_tree.yview)
        self.link_tree.configure(yscrollcommand=s.set)
        self.link_tree.pack(side="left", fill="both", expand=True)
        s.pack(side="right", fill="y")
        self.link_status = ttk.Label(review, text="貼上網址後按「查詢資訊」。")
        self.link_status.pack(anchor="w")

    def add_files(self) -> None:
        paths = filedialog.askopenfilenames(title="選擇音檔", filetypes=[
            ("支援的音檔", "*.mp3 *.m4a *.aac *.flac *.wav *.ogg"), ("所有檔案", "*.*")])
        self._add([Path(path) for path in paths])

    def add_folder(self) -> None:
        path = filedialog.askdirectory(title="選擇音樂資料夾")
        if path:
            self._add([Path(path)])

    def _add(self, paths: list[Path]) -> None:
        problems: list[str] = []
        for path in paths:
            try:
                files = discover_audio(path)
            except Exception as error:
                problems.append(str(error))
                continue
            for file in files:
                full = str(file.resolve())
                if full not in self.sources:
                    self.sources[full] = self.tree.insert("", "end", values=(file.name, STATUS["waiting"], full))
        self._refresh_count()
        if problems:
            messagebox.showwarning("部分來源無法加入", "\n".join(problems[:5]), parent=self)

    def _refresh_count(self) -> None:
        self.count.set(f"{len(self.sources)} 首音檔")

    def remove_selected(self) -> None:
        picked = set(self.tree.selection())
        for key, row in list(self.sources.items()):
            if row in picked:
                self.tree.delete(row)
                del self.sources[key]
        self._refresh_count()

    def clear(self) -> None:
        self.tree.delete(*self.tree.get_children())
        self.sources.clear()
        self._refresh_count()

    def choose_output(self) -> None:
        path = filedialog.askdirectory(title="選擇輸出資料夾")
        if path:
            self.output.set(path)

    def open_output(self) -> None:
        path = Path(self.output.get()).expanduser()
        if not path.is_dir():
            messagebox.showinfo("尚未建立資料夾", "選擇已存在的輸出資料夾，或先開始轉換。", parent=self)
            return
        try:
            if os.name == "nt":
                os.startfile(str(path))  # type: ignore[attr-defined]
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except OSError as error:
            messagebox.showerror("無法開啟資料夾", str(error), parent=self)

    def _set_busy(self, busy: bool) -> None:
        self.busy = busy
        for button in self.controls:
            button.state(["disabled"] if busy else ["!disabled"])
        for entry in (self.output_entry, self.url_entry):
            entry.state(["disabled"] if busy else ["!disabled"])

    def _emit(self, kind: str, value: object) -> None:
        self.events.put((kind, value))

    def start(self, verify_only: bool) -> None:
        if not self.sources:
            messagebox.showinfo("沒有音檔", "請先加入音檔或資料夾。", parent=self)
            return
        if not verify_only and not self.output.get().strip():
            messagebox.showinfo("沒有輸出位置", "請選擇輸出資料夾。", parent=self)
            return
        paths = [Path(key) for key in self.sources]
        output = Path(self.output.get()).expanduser()
        self.progress["value"] = 0
        self.status.set("正在驗證..." if verify_only else "正在準備轉換...")
        self._set_busy(True)
        def work() -> None:
            try:
                results = process_local(paths, output, self._emit, verify_only=verify_only)
                self._emit("complete", results)
            except Exception as error:
                self._emit("error", str(error))
        threading.Thread(target=work, daemon=True).start()

    def lookup(self) -> None:
        url = self.url.get().strip()
        if not url.startswith(("https://www.youtube.com/", "https://youtube.com/", "https://youtu.be/",
                               "https://m.youtube.com/")):
            messagebox.showinfo("網址格式", "請貼上有效的 YouTube HTTPS 網址。", parent=self)
            return
        self.link_status.configure(text="正在讀取資料（不下載影音）...")
        self._set_busy(True)
        def work() -> None:
            try:
                self._emit("links", list_youtube(url))
            except Exception as error:
                self._emit("link_error", str(error))
        threading.Thread(target=work, daemon=True).start()

    def _poll(self) -> None:
        try:
            while True:
                kind, value = self.events.get_nowait()
                if kind == "item":
                    key, state, detail = value
                    row = self.sources.get(key)
                    if row:
                        self.tree.item(row, values=(Path(key).name, STATUS.get(state, state), detail))
                        self.tree.see(row)
                elif kind == "progress":
                    done, total = value
                    self.progress["value"] = 100 * done / total
                    self.status.set(f"已處理 {done} / {total} 首")
                elif kind == "complete":
                    self.results = value
                    completed = sum(r.status in {"completed", "verified"} for r in value)
                    failed = sum(r.status == "failed" for r in value)
                    skipped = sum(r.status == "skipped" for r in value)
                    self.status.set(f"完成 {completed} 首 · 略過 {skipped} 首 · 失敗 {failed} 首")
                    self._set_busy(False)
                elif kind == "error":
                    self.status.set("處理失敗")
                    self._set_busy(False)
                    messagebox.showerror("處理失敗", value, parent=self)
                elif kind == "links":
                    self.link_tree.delete(*self.link_tree.get_children())
                    for entry in value:
                        duration = entry.duration_seconds
                        display = f"{int(duration)//60}:{int(duration)%60:02d}" if duration else "—"
                        self.link_tree.insert("", "end", values=(entry.title, entry.uploader or "—", display))
                    self.link_status.configure(text=f"找到 {len(value)} 筆資訊（未下載影音）")
                    self._set_busy(False)
                elif kind == "link_error":
                    self.link_status.configure(text="網址資訊查詢失敗")
                    self._set_busy(False)
                    messagebox.showerror("查詢失敗", value, parent=self)
        except queue.Empty:
            pass
        finally:
            self.after(100, self._poll)

    def export_report(self) -> None:
        if not self.results:
            messagebox.showinfo("沒有報告", "請先轉換或驗證音檔。", parent=self)
            return
        filename = filedialog.asksaveasfilename(
            title="儲存處理報告", defaultextension=".csv",
            initialfile=f"car-music-{datetime.now():%Y%m%d-%H%M}.csv",
            filetypes=[("CSV", "*.csv"), ("JSON", "*.json")])
        if filename:
            try:
                write_report(self.results, Path(filename))
                messagebox.showinfo("報告已儲存", filename, parent=self)
            except Exception as error:
                messagebox.showerror("報告儲存失敗", str(error), parent=self)

    def _close(self) -> None:
        if self.busy:
            messagebox.showinfo("正在處理", "請等目前工作完成，再關閉程式。", parent=self)
            return
        self.destroy()


def main() -> None:
    CarMusicApp().mainloop()


if __name__ == "__main__":
    main()
