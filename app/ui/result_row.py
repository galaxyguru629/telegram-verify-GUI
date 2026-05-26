"""Telegram-style result list row with avatar."""

from __future__ import annotations

from pathlib import Path

import customtkinter as ctk

from app import theme as T
from app.checker import CheckResult, PhoneStatus
from app.user_display import avatar_color, initials


class ResultListRow(ctk.CTkFrame):
    AVATAR_SIZE = 44

    def __init__(self, master, result: CheckResult, **kwargs) -> None:
        super().__init__(
            master,
            fg_color=T.BG_SECONDARY,
            corner_radius=T.CORNER_RADIUS_SM,
            **kwargs,
        )
        self._result = result
        self._avatar_image: ctk.CTkImage | None = None
        self._build()

    def _build(self) -> None:
        inner = ctk.CTkFrame(self, fg_color="transparent")
        inner.pack(fill="x", padx=8, pady=8)
        inner.grid_columnconfigure(1, weight=1)

        self._avatar_frame = ctk.CTkFrame(
            inner,
            width=self.AVATAR_SIZE,
            height=self.AVATAR_SIZE,
            corner_radius=self.AVATAR_SIZE // 2,
            fg_color=avatar_color(self._seed()),
        )
        self._avatar_frame.grid(row=0, column=0, rowspan=2, padx=(0, 12), sticky="n")
        self._avatar_frame.grid_propagate(False)

        self._avatar_label = ctk.CTkLabel(
            self._avatar_frame,
            text=initials(self._result.display_name or self._result.phone),
            font=(T.FONT_FAMILY, 15, "bold"),
            text_color=T.TEXT_PRIMARY,
        )
        self._avatar_label.place(relx=0.5, rely=0.5, anchor="center")

        if self._result.avatar_path and Path(self._result.avatar_path).is_file():
            self._set_photo(self._result.avatar_path)

        title = self._result.display_name or self._result.phone
        ctk.CTkLabel(
            inner,
            text=title,
            font=T.FONT_BODY,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).grid(row=0, column=1, sticky="ew")

        sub = self._subtitle()
        ctk.CTkLabel(
            inner,
            text=sub,
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        ).grid(row=1, column=1, sticky="ew", pady=(2, 0))

        status_color, status_text = self._status_style()
        status_col = ctk.CTkFrame(inner, fg_color="transparent")
        status_col.grid(row=0, column=2, rowspan=2, padx=(8, 0), sticky="e")

        dot = ctk.CTkFrame(
            status_col, width=8, height=8, corner_radius=4, fg_color=status_color
        )
        dot.pack(side="left", padx=(0, 6))
        ctk.CTkLabel(
            status_col,
            text=status_text,
            font=T.FONT_SMALL,
            text_color=status_color,
        ).pack(side="left")

    def _seed(self) -> str:
        return self._result.display_name or self._result.phone

    def _subtitle(self) -> str:
        if self._result.status == PhoneStatus.REGISTERED:
            if self._result.username:
                return f"{self._result.username}  ·  {self._result.phone}"
            return self._result.phone
        if self._result.detail:
            return self._result.detail
        return self._result.phone

    def _status_style(self) -> tuple[str, str]:
        if self._result.status == PhoneStatus.REGISTERED:
            return T.SUCCESS, "On Telegram"
        if self._result.status == PhoneStatus.NOT_REGISTERED:
            return T.DANGER, "Not found"
        return T.WARNING, "Error"

    def _set_photo(self, path: str) -> None:
        try:
            self._avatar_image = ctk.CTkImage(
                light_image=path,
                dark_image=path,
                size=(self.AVATAR_SIZE, self.AVATAR_SIZE),
            )
            self._avatar_label.configure(image=self._avatar_image, text="")
        except Exception:
            pass
