import csv
import sys
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk

from app import theme as T
from app.async_runner import AsyncRunner
from app.checker import CheckResult, PhoneChecker, PhoneStatus
from app.config import credentials_configured
from app.phone_utils import parse_phone_list
from app.ui.auth_flow import ApiKeysDialog, TelegramLoginDialog, run_onboarding
from app.ui.result_row import ResultListRow
from app.ui.widgets import SectionLabel, TelegramButton, TelegramTextbox


class MainWindow(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        self.title("Telegram Phone Verify")
        self.geometry("960x720")
        self.minsize(820, 640)
        self.configure(fg_color=T.BG_PRIMARY)
        self._apply_window_icon()

        self._running = False
        self._results: list[CheckResult] = []
        self._default_region = tk.StringVar(value="US")

        self._build_layout()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(300, lambda: run_onboarding(self))

    def _apply_window_icon(self) -> None:
        if getattr(sys, "frozen", False):
            base = Path(sys._MEIPASS)
        else:
            base = Path(__file__).resolve().parents[2]
        ico = base / "assets" / "app_icon.ico"
        if ico.is_file():
            try:
                self.iconbitmap(default=str(ico))
            except tk.TclError:
                pass

    def _build_layout(self) -> None:
        self._header = ctk.CTkFrame(self, fg_color=T.BG_DEEP, corner_radius=0, height=64)
        self._header.pack(fill="x")
        self._header.pack_propagate(False)

        title = ctk.CTkLabel(
            self._header,
            text="Telegram Phone Verify",
            font=T.FONT_TITLE,
            text_color=T.TEXT_PRIMARY,
        )
        title.pack(side="left", padx=T.PAD)

        subtitle = ctk.CTkLabel(
            self._header,
            text="Check if numbers are registered on Telegram",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
        )
        subtitle.pack(side="left")

        self._settings_btn = TelegramButton(
            self._header,
            text="API keys",
            variant="secondary",
            width=100,
            command=self._open_settings,
        )
        self._settings_btn.pack(side="right", padx=T.PAD)

        self._login_btn = TelegramButton(
            self._header,
            text="Account",
            variant="secondary",
            width=100,
            command=self._open_login,
        )
        self._login_btn.pack(side="right", padx=(0, 4))

        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=T.PAD, pady=T.PAD)
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = ctk.CTkFrame(body, fg_color=T.BG_SECONDARY, corner_radius=T.CORNER_RADIUS)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, T.PAD_SM), pady=0)
        left.grid_rowconfigure(2, weight=1)
        left.grid_columnconfigure(0, weight=1)

        SectionLabel(left, text="Phone numbers").grid(
            row=0, column=0, sticky="w", padx=T.PAD, pady=(T.PAD, 4)
        )
        hint = ctk.CTkLabel(
            left,
            text="One per line · international format (+1…, +44…)",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        )
        hint.grid(row=1, column=0, sticky="ew", padx=T.PAD, pady=(0, T.PAD_SM))

        self._input = TelegramTextbox(left, wrap="none")
        self._input.grid(row=2, column=0, sticky="nsew", padx=T.PAD, pady=(0, T.PAD_SM))
        self._input.insert(
            "1.0",
            "# Paste numbers below\n# +12025550123\n# +447700900123\n",
        )

        region_row = ctk.CTkFrame(left, fg_color="transparent")
        region_row.grid(row=3, column=0, sticky="ew", padx=T.PAD, pady=(0, T.PAD_SM))
        ctk.CTkLabel(
            region_row,
            text="Default region (no + prefix):",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
        ).pack(side="left")
        ctk.CTkEntry(
            region_row,
            textvariable=self._default_region,
            width=56,
            fg_color=T.BG_INPUT,
            border_color=T.BORDER,
            text_color=T.TEXT_PRIMARY,
        ).pack(side="left", padx=(8, 0))

        actions = ctk.CTkFrame(left, fg_color="transparent")
        actions.grid(row=4, column=0, sticky="ew", padx=T.PAD, pady=(0, T.PAD))
        actions.grid_columnconfigure(0, weight=1)

        self._check_btn = TelegramButton(
            actions, text="Start verification", command=self._start_check
        )
        self._check_btn.grid(row=0, column=0, sticky="ew", pady=(0, T.PAD_SM))

        row2 = ctk.CTkFrame(actions, fg_color="transparent")
        row2.grid(row=1, column=0, sticky="ew")
        row2.grid_columnconfigure((0, 1), weight=1)

        TelegramButton(
            row2, text="Load .txt", variant="secondary", command=self._load_file
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))
        TelegramButton(
            row2, text="Clear", variant="secondary", command=self._clear_input
        ).grid(row=0, column=1, sticky="ew", padx=(4, 0))

        right = ctk.CTkFrame(body, fg_color=T.BG_SECONDARY, corner_radius=T.CORNER_RADIUS)
        right.grid(row=0, column=1, sticky="nsew", padx=(T.PAD_SM, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(2, weight=1)

        stats_row = ctk.CTkFrame(right, fg_color="transparent")
        stats_row.grid(row=0, column=0, sticky="ew", padx=T.PAD, pady=(T.PAD, T.PAD_SM))
        SectionLabel(stats_row, text="Results").pack(side="left")

        self._stats_label = ctk.CTkLabel(
            stats_row,
            text="0 total",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
        )
        self._stats_label.pack(side="right")

        export_row = ctk.CTkFrame(right, fg_color="transparent")
        export_row.grid(row=1, column=0, sticky="ew", padx=T.PAD, pady=(0, T.PAD_SM))
        TelegramButton(
            export_row, text="Export CSV", variant="secondary", command=self._export_csv
        ).pack(side="right")
        TelegramButton(
            export_row, text="Clear results", variant="secondary", command=self._clear_results
        ).pack(side="right", padx=(0, 8))

        self._results_frame = ctk.CTkScrollableFrame(
            right,
            fg_color=T.BG_INPUT,
            corner_radius=T.CORNER_RADIUS_SM,
            scrollbar_button_color=T.SCROLLBAR,
            scrollbar_button_hover_color=T.BG_HOVER,
        )
        self._results_frame.grid(
            row=2, column=0, sticky="nsew", padx=T.PAD, pady=(0, T.PAD)
        )

        self._status_bar = ctk.CTkFrame(self, fg_color=T.BG_DEEP, corner_radius=0, height=36)
        self._status_bar.pack(fill="x", side="bottom")
        self._status_bar.pack_propagate(False)
        self._status_text = ctk.CTkLabel(
            self._status_bar,
            text="Ready",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        )
        self._status_text.pack(side="left", padx=T.PAD)
        self._progress = ctk.CTkProgressBar(
            self._status_bar,
            width=180,
            height=8,
            progress_color=T.ACCENT,
            fg_color=T.BG_SECONDARY,
        )
        self._progress.pack(side="right", padx=T.PAD, pady=12)
        self._progress.set(0)

    def _set_status(self, text: str) -> None:
        self._status_text.configure(text=text)

    def _open_settings(self) -> None:
        def on_done(keys_changed: bool) -> None:
            if keys_changed:
                self._set_status(
                    "API keys updated · previous login cleared · use Account to sign in"
                )
            else:
                self._set_status("API keys saved")

        ApiKeysDialog(self, on_complete=on_done, required=False, standalone=True)

    def _open_login(self) -> None:
        if not credentials_configured():
            messagebox.showinfo(
                "Account",
                "Add your API keys first.",
                parent=self,
            )
            self._open_settings()
            return

        TelegramLoginDialog(
            self,
            on_complete=lambda: self._set_status("Logged in · ready to verify"),
            required=False,
        )

    def _load_file(self) -> None:
        path = filedialog.askopenfilename(
            parent=self,
            filetypes=[("Text files", "*.txt"), ("CSV files", "*.csv"), ("All", "*.*")],
        )
        if not path:
            return
        try:
            content = Path(path).read_text(encoding="utf-8", errors="replace")
            self._input.delete("1.0", "end")
            self._input.insert("1.0", content)
            self._set_status(f"Loaded {Path(path).name}")
        except OSError as exc:
            messagebox.showerror("Load file", str(exc), parent=self)

    def _clear_input(self) -> None:
        self._input.delete("1.0", "end")

    def _clear_results(self) -> None:
        self._results.clear()
        for child in self._results_frame.winfo_children():
            child.destroy()
        self._update_stats()
        self._progress.set(0)

    def _update_stats(self) -> None:
        reg = sum(1 for r in self._results if r.status == PhoneStatus.REGISTERED)
        not_reg = sum(1 for r in self._results if r.status == PhoneStatus.NOT_REGISTERED)
        err = len(self._results) - reg - not_reg
        self._stats_label.configure(
            text=f"{len(self._results)} total · {reg} on TG · {not_reg} not · {err} other"
        )

    def _append_result_row(self, result: CheckResult) -> None:
        if not result.display_name:
            result.display_name = result.phone
        row = ResultListRow(self._results_frame, result)
        row.pack(fill="x", padx=6, pady=4)

    def _start_check(self) -> None:
        if self._running:
            return
        if not credentials_configured():
            messagebox.showinfo(
                "Verify",
                "Configure API credentials first.",
                parent=self,
            )
            self._open_settings()
            return

        text = self._input.get("1.0", "end")
        region = self._default_region.get().strip() or "US"
        valid, invalid = parse_phone_list(text, region)

        if not valid and not invalid:
            messagebox.showwarning("Verify", "Add at least one phone number.", parent=self)
            return

        self._clear_results()
        for raw in invalid:
            self._results.append(
                CheckResult(
                    raw,
                    PhoneStatus.ERROR,
                    "Invalid phone format",
                    display_name=raw,
                )
            )
            self._append_result_row(self._results[-1])

        if not valid:
            self._update_stats()
            return

        self._running = True
        self._check_btn.configure(state="disabled", text="Verifying…")
        self._progress.set(0)
        self._set_status(f"Checking {len(valid)} numbers…")

        def on_progress(done: int, total: int, msg: str) -> None:
            self.after(0, lambda: self._progress.set(done / total if total else 0))
            self.after(0, lambda: self._set_status(msg))

        def on_result(item: CheckResult) -> None:
            self.after(0, lambda: self._handle_result(item))

        async def task() -> None:
            checker = PhoneChecker()
            try:
                await checker.connect()
                if not await checker.is_authorized():
                    self.after(
                        0,
                        lambda: messagebox.showinfo(
                            "Verify",
                            "Log in to Telegram first (Account button).",
                            parent=self,
                        ),
                    )
                    return
                await checker.check_phones(
                    valid,
                    on_progress=lambda d, t, m: on_progress(d, t, m),
                    on_result=on_result,
                )
            except Exception as exc:
                self.after(
                    0,
                    lambda: messagebox.showerror("Verify", str(exc), parent=self),
                )
            finally:
                await checker.disconnect()
                self.after(0, self._finish_check)

        self._run_bg(task())

    def _handle_result(self, item: CheckResult) -> None:
        self._results.append(item)
        self._append_result_row(item)
        self._update_stats()

    def _finish_check(self) -> None:
        self._running = False
        self._check_btn.configure(state="normal", text="Start verification")
        self._progress.set(1)
        self._set_status(f"Done · {len(self._results)} results")

    def _export_csv(self) -> None:
        if not self._results:
            messagebox.showinfo("Export", "No results to export.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"telegram_verify_{datetime.now():%Y%m%d_%H%M%S}.csv",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                writer.writerow(
                    ["phone", "status", "name", "username", "detail"]
                )
                for r in self._results:
                    writer.writerow(
                        [
                            r.phone,
                            r.status.value,
                            r.display_name,
                            r.username,
                            r.detail,
                        ]
                    )
            self._set_status(f"Exported to {Path(path).name}")
        except OSError as exc:
            messagebox.showerror("Export", str(exc), parent=self)

    def _run_bg(self, coro) -> None:
        """Run async work on the app's single Telethon event loop."""
        AsyncRunner.instance().submit(coro)

    def _on_close(self) -> None:
        self.destroy()


def run_app() -> None:
    app = MainWindow()
    app.mainloop()
