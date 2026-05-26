import customtkinter as ctk

from app import theme as T


class TelegramButton(ctk.CTkButton):
    def __init__(self, master, text="", variant="primary", **kwargs):
        colors = {
            "primary": (T.ACCENT, T.ACCENT_HOVER, T.ACCENT_PRESSED),
            "secondary": (T.BG_SECONDARY, T.BG_HOVER, T.BG_INPUT),
            "danger": (T.DANGER, "#c62828", "#b71c1c"),
        }
        fg, hover, pressed = colors.get(variant, colors["primary"])
        text_color = T.TEXT_PRIMARY if variant != "secondary" else T.TEXT_PRIMARY
        super().__init__(
            master,
            text=text,
            fg_color=fg,
            hover_color=hover,
            text_color=text_color,
            corner_radius=T.CORNER_RADIUS_SM,
            font=T.FONT_BODY,
            height=40,
            **kwargs,
        )
        self.configure(border_width=0)


class TelegramEntry(ctk.CTkEntry):
    def __init__(self, master, placeholder="", show=None, **kwargs):
        super().__init__(
            master,
            placeholder_text=placeholder,
            fg_color=T.BG_INPUT,
            border_color=T.BORDER,
            text_color=T.TEXT_PRIMARY,
            placeholder_text_color=T.TEXT_SECONDARY,
            corner_radius=T.CORNER_RADIUS_SM,
            font=T.FONT_BODY,
            height=42,
            show=show,
            **kwargs,
        )


class TelegramTextbox(ctk.CTkTextbox):
    def __init__(self, master, **kwargs):
        super().__init__(
            master,
            fg_color=T.BG_INPUT,
            border_color=T.BORDER,
            text_color=T.TEXT_PRIMARY,
            corner_radius=T.CORNER_RADIUS_SM,
            font=T.FONT_MONO,
            border_width=1,
            **kwargs,
        )


class InfoCard(ctk.CTkFrame):
    """Muted instruction panel."""

    def __init__(self, master, text: str, **kwargs):
        super().__init__(master, fg_color=T.BG_SECONDARY, corner_radius=T.CORNER_RADIUS_SM, **kwargs)
        ctk.CTkLabel(
            self,
            text=text,
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            justify="left",
            anchor="w",
            wraplength=420,
        ).pack(fill="x", padx=T.PAD, pady=T.PAD_SM)


class LabeledEntry(ctk.CTkFrame):
    """Input with visible label, hint, and example."""

    def __init__(
        self,
        master,
        label: str,
        hint: str = "",
        example: str = "",
        placeholder: str = "",
        show: str | None = None,
        **kwargs,
    ):
        super().__init__(master, fg_color="transparent", **kwargs)

        ctk.CTkLabel(
            self,
            text=label,
            font=T.FONT_BODY,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")

        if hint:
            ctk.CTkLabel(
                self,
                text=hint,
                font=T.FONT_SMALL,
                text_color=T.TEXT_SECONDARY,
                anchor="w",
                justify="left",
                wraplength=420,
            ).pack(fill="x", pady=(2, 6))

        self.entry = TelegramEntry(self, placeholder=placeholder, show=show)
        self.entry.pack(fill="x")

        if example:
            ctk.CTkLabel(
                self,
                text=f"Example: {example}",
                font=T.FONT_SMALL,
                text_color=T.TEXT_MUTED,
                anchor="w",
            ).pack(fill="x", pady=(6, 0))

    def get(self) -> str:
        return self.entry.get()

    def insert(self, index, text: str) -> None:
        self.entry.insert(index, text)

    def delete(self, first, last=None) -> None:
        self.entry.delete(first, last)


class SectionLabel(ctk.CTkLabel):
    def __init__(self, master, text="", muted=False, **kwargs):
        super().__init__(
            master,
            text=text,
            text_color=T.TEXT_SECONDARY if muted else T.TEXT_PRIMARY,
            font=T.FONT_SMALL if muted else T.FONT_HEADING,
            anchor="w",
            **kwargs,
        )


class StatusBadge(ctk.CTkFrame):
    def __init__(self, master, status: str, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        colors = {
            "registered": (T.SUCCESS, "On Telegram"),
            "not_registered": (T.DANGER, "Not on Telegram"),
            "error": (T.WARNING, "Error"),
            "invalid": (T.TEXT_MUTED, "Invalid"),
        }
        color, default_label = colors.get(status, (T.TEXT_MUTED, status))
        self._dot = ctk.CTkFrame(self, width=8, height=8, corner_radius=4, fg_color=color)
        self._dot.pack(side="left", padx=(0, 8))
        self._label = ctk.CTkLabel(
            self,
            text=default_label,
            text_color=color,
            font=T.FONT_SMALL,
        )
        self._label.pack(side="left")

    def set_text(self, text: str) -> None:
        self._label.configure(text=text)
