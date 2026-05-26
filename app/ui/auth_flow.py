"""API setup and Telegram-style step-by-step login dialogs."""

from __future__ import annotations

import webbrowser
from collections.abc import Callable
from typing import TYPE_CHECKING

import customtkinter as ctk
from app import theme as T
from app.checker import PhoneChecker
from app.config import clear_session, credentials_configured, load_config, save_config
from app.ui.widgets import InfoCard, LabeledEntry, TelegramButton, TelegramEntry

if TYPE_CHECKING:
    from app.ui.main_window import MainWindow


OnComplete = Callable[[], None]
OnApiSaved = Callable[[bool], None]


class ApiKeysDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent: ctk.CTk,
        *,
        on_complete: OnApiSaved | None = None,
        required: bool = False,
        standalone: bool = True,
    ) -> None:
        super().__init__(parent)
        self._parent = parent
        self._on_complete = on_complete
        self._required = required
        self._standalone = standalone
        self._saved = False

        self.title("API keys" if standalone else "Step 1 · API keys")
        self.geometry("480x580")
        self.configure(fg_color=T.BG_PRIMARY)
        self.transient(parent)
        self.grab_set()

        cfg = load_config()

        scroll = ctk.CTkScrollableFrame(
            self, fg_color="transparent", scrollbar_button_color=T.SCROLLBAR
        )
        scroll.pack(fill="both", expand=True, padx=T.PAD, pady=(T.PAD, T.PAD_SM))

        ctk.CTkLabel(
            scroll,
            text="API keys" if standalone else "Connect to Telegram",
            font=T.FONT_TITLE,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        subtitle = (
            "Update your keys from my.telegram.org — no sign-in required here."
            if standalone
            else "Step 1 of 2 — add your free API keys from my.telegram.org"
        )
        ctk.CTkLabel(
            scroll,
            text=subtitle,
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
            wraplength=420,
            justify="left",
        ).pack(fill="x", pady=(0, T.PAD))

        InfoCard(
            scroll,
            text=(
                "How to get your keys\n"
                "1. Open my.telegram.org and sign in\n"
                "2. Tap «API development tools»\n"
                "3. Create an app (any name)\n"
                "4. Copy api_id and api_hash below"
            ),
        ).pack(fill="x", pady=(0, T.PAD))

        TelegramButton(
            scroll,
            text="Open my.telegram.org",
            variant="secondary",
            command=lambda: webbrowser.open("https://my.telegram.org/apps"),
        ).pack(fill="x", pady=(0, T.PAD))

        self._api_id = LabeledEntry(
            scroll,
            label="API ID",
            hint="Short number — «App api_id» on the website.",
            example="28475612",
            placeholder="Paste numeric API ID",
        )
        self._api_id.pack(fill="x", pady=(0, T.PAD))
        if cfg["api_id"]:
            self._api_id.insert(0, cfg["api_id"])

        self._api_hash = LabeledEntry(
            scroll,
            label="API Hash",
            hint="Long secret — «App api_hash» on the website.",
            example="a1b2c3d4e5f6789012345678abcdef01",
            placeholder="Paste API Hash",
        )
        self._api_hash.pack(fill="x")
        if cfg["api_hash"]:
            self._api_hash.insert(0, cfg["api_hash"])

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=T.PAD, pady=T.PAD)
        save_label = "Save" if standalone else "Continue"
        TelegramButton(btn_row, text=save_label, command=self._save).pack(fill="x")

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _save(self) -> None:
        api_id = self._api_id.get().strip()
        api_hash = self._api_hash.get().strip()
        if not api_id or not api_hash:
            self._show_error("Please paste both API ID and API Hash.")
            return
        try:
            int(api_id)
        except ValueError:
            self._show_error("API ID must be numbers only.")
            return
        if len(api_hash) < 20:
            self._show_error("API Hash looks too short — copy the full string.")
            return

        previous = load_config()
        keys_changed = (
            previous["api_id"] != api_id or previous["api_hash"] != api_hash
        )
        save_config(api_id, api_hash)
        if keys_changed:
            clear_session()
        self._saved = True
        self._finish(keys_changed=keys_changed)

    def _show_error(self, text: str) -> None:
        from tkinter import messagebox

        messagebox.showwarning("API keys", text, parent=self)

    def _on_close(self) -> None:
        if self._required and not self._saved and not credentials_configured():
            from tkinter import messagebox

            if not messagebox.askyesno(
                "API keys required",
                "API keys are required to use this app.\nQuit now?",
                parent=self,
            ):
                return
            self._parent.destroy()
            return
        self._finish()

    def _finish(self, *, keys_changed: bool = False) -> None:
        self.grab_release()
        self.destroy()
        if self._on_complete:
            self._on_complete(keys_changed)


class TelegramLoginDialog(ctk.CTkToplevel):
    """Telegram-style login: phone → code → 2FA (if needed)."""

    def __init__(
        self,
        parent: MainWindow,
        *,
        on_complete: OnComplete | None = None,
        required: bool = False,
    ) -> None:
        super().__init__(parent)
        self._app = parent
        self._on_complete = on_complete
        self._required = required
        self._logged_in = False

        self._checker: PhoneChecker | None = None
        self._phone_code_hash: str | None = None
        self._login_phone: str | None = None
        self._needs_2fa = False

        self.title("Step 2 · Sign in")
        self.geometry("420x520")
        self.configure(fg_color=T.BG_PRIMARY)
        self.transient(parent)
        self.grab_set()

        self._build()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.bind("<Return>", lambda _e: self._on_action())

    def _build(self) -> None:
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=T.PAD, pady=(T.PAD, T.PAD_SM))

        ctk.CTkLabel(
            header,
            text="Sign in to Telegram",
            font=T.FONT_TITLE,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")

        self._subtitle = ctk.CTkLabel(
            header,
            text="Enter your phone number",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        )
        self._subtitle.pack(fill="x", pady=(4, 0))

        self._msg = ctk.CTkLabel(
            self,
            text="",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            wraplength=380,
            anchor="w",
            justify="left",
        )
        self._msg.pack(fill="x", padx=T.PAD, pady=(0, T.PAD_SM))

        content = ctk.CTkFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=T.PAD)

        # —— Step 1: Phone ——
        self._step_phone = ctk.CTkFrame(content, fg_color="transparent")
        self._step_phone.pack(fill="x")

        ctk.CTkLabel(
            self._step_phone,
            text="Phone number",
            font=T.FONT_BODY,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x")
        ctk.CTkLabel(
            self._step_phone,
            text="International format with country code",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        ).pack(fill="x", pady=(2, 8))

        self._phone_entry = TelegramEntry(
            self._step_phone, placeholder="+1 234 567 8901"
        )
        self._phone_entry.pack(fill="x")

        # —— Step 2: Code (hidden until sent) ——
        self._step_code = ctk.CTkFrame(content, fg_color="transparent")

        ctk.CTkLabel(
            self._step_code,
            text="Confirmation code",
            font=T.FONT_BODY,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(T.PAD, 0))
        ctk.CTkLabel(
            self._step_code,
            text="Check your Telegram app for the login code",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        ).pack(fill="x", pady=(2, 8))

        self._code_entry = TelegramEntry(self._step_code, placeholder="12345")
        self._code_entry.pack(fill="x")

        self._change_phone_btn = ctk.CTkButton(
            self._step_code,
            text="← Change phone number",
            font=T.FONT_SMALL,
            text_color=T.ACCENT,
            fg_color="transparent",
            hover_color=T.BG_SECONDARY,
            anchor="w",
            command=self._go_to_phone_step,
        )
        self._change_phone_btn.pack(anchor="w", pady=(T.PAD_SM, 0))

        # —— Step 3: 2FA (hidden until required) ——
        self._step_2fa = ctk.CTkFrame(content, fg_color="transparent")

        ctk.CTkLabel(
            self._step_2fa,
            text="Two-step verification",
            font=T.FONT_BODY,
            text_color=T.TEXT_PRIMARY,
            anchor="w",
        ).pack(fill="x", pady=(T.PAD, 0))
        ctk.CTkLabel(
            self._step_2fa,
            text="Your account has 2FA enabled — enter your password",
            font=T.FONT_SMALL,
            text_color=T.TEXT_SECONDARY,
            anchor="w",
        ).pack(fill="x", pady=(2, 8))

        self._password_entry = TelegramEntry(
            self._step_2fa, placeholder="Password", show="•"
        )
        self._password_entry.pack(fill="x")

        # —— Primary action ——
        actions = ctk.CTkFrame(self, fg_color="transparent")
        actions.pack(fill="x", padx=T.PAD, pady=T.PAD)

        self._action_btn = TelegramButton(
            actions, text="Next", command=self._on_action
        )
        self._action_btn.pack(fill="x", pady=(0, T.PAD_SM))

        TelegramButton(
            actions,
            text="Change API keys",
            variant="secondary",
            command=self._open_api_keys,
        ).pack(fill="x", pady=(0, T.PAD_SM))

        if not self._required:
            TelegramButton(
                actions,
                text="Skip for now",
                variant="secondary",
                command=self._skip_login,
            ).pack(fill="x")

    def _set_msg(self, text: str, *, error: bool = False) -> None:
        self._msg.configure(
            text=text,
            text_color=T.DANGER if error else T.TEXT_SECONDARY,
        )

    def _set_busy(self, busy: bool) -> None:
        state = "disabled" if busy else "normal"
        self._action_btn.configure(state=state)
        if self._needs_2fa:
            self._password_entry.configure(state=state)
        elif self._phone_code_hash:
            self._code_entry.configure(state=state)
        else:
            self._phone_entry.configure(state=state)

    def _show_phone_step(self) -> None:
        self._step_code.pack_forget()
        self._step_2fa.pack_forget()
        self._step_phone.pack(fill="x")
        self._subtitle.configure(text="Enter your phone number")
        self._action_btn.configure(text="Next")
        self._needs_2fa = False

    def _show_code_step(self, phone: str) -> None:
        self._step_phone.pack_forget()
        self._step_2fa.pack_forget()
        self._step_code.pack(fill="x")
        self._phone_entry.configure(state="disabled")
        self._subtitle.configure(text=f"Enter the code sent to {phone}")
        self._action_btn.configure(text="Log in")
        self._code_entry.focus_set()

    def _show_2fa_step(self) -> None:
        self._step_2fa.pack(fill="x")
        self._subtitle.configure(text="Two-step verification enabled")
        self._action_btn.configure(text="Log in")
        self._code_entry.configure(state="disabled")
        self._password_entry.focus_set()
        self._needs_2fa = True

    def _skip_login(self) -> None:
        async def task() -> None:
            await self._close_session()

        self._app._run_bg(task())
        self.grab_release()
        self.destroy()
        self._app._set_status("Not signed in · open Account when ready")

    def _open_api_keys(self) -> None:
        def on_saved(keys_changed: bool) -> None:
            async def reset() -> None:
                await self._close_session()

            self._app._run_bg(reset())
            self._go_to_phone_step()
            if keys_changed:
                self._set_msg(
                    "API keys updated. Enter your phone and tap Next to sign in again."
                )
            else:
                self._set_msg("")

        ApiKeysDialog(self, on_complete=on_saved, standalone=True)

    def _go_to_phone_step(self) -> None:
        self._phone_code_hash = None
        self._login_phone = None
        self._phone_entry.configure(state="normal")
        self._code_entry.delete(0, "end")
        self._code_entry.configure(state="normal")
        self._password_entry.delete(0, "end")
        self._show_phone_step()
        self._set_msg("")

    def _on_action(self) -> None:
        if self._needs_2fa:
            self._submit_2fa()
        elif self._phone_code_hash:
            self._submit_code()
        else:
            self._send_code()

    def _send_code(self) -> None:
        phone = self._phone_entry.get().strip()
        if not phone:
            self._set_msg("Enter your phone number.", error=True)
            return

        self._set_busy(True)
        self._set_msg("Sending code…")

        async def task() -> None:
            try:
                checker = await self._get_checker()
                sent = await checker.send_code(phone)
                self._phone_code_hash = sent.phone_code_hash
                self._login_phone = phone
                self.after(0, lambda: self._show_code_step(phone))
                self.after(
                    0,
                    lambda: self._set_msg(
                        "We sent a code to your Telegram app. Enter it above."
                    ),
                )
            except Exception as exc:
                self.after(0, lambda: self._set_msg(str(exc), error=True))
            finally:
                self.after(0, lambda: self._set_busy(False))

        self._app._run_bg(task())

    def _submit_code(self) -> None:
        phone = self._login_phone or ""
        code = self._code_entry.get().strip()
        if not code:
            self._set_msg("Enter the code from Telegram.", error=True)
            return
        if not self._phone_code_hash:
            self._set_msg("Tap Next to send a code first.", error=True)
            return

        self._set_busy(True)
        self._set_msg("Signing in…")

        async def task() -> None:
            try:
                checker = await self._get_checker()
                need_2fa = await checker.sign_in_with_code(
                    phone, code, self._phone_code_hash
                )
                if need_2fa:
                    self.after(0, self._show_2fa_step)
                    self.after(
                        0,
                        lambda: self._set_msg(
                            "Enter your two-step verification password."
                        ),
                    )
                else:
                    await self._complete_login()
            except Exception as exc:
                self.after(0, lambda: self._set_msg(str(exc), error=True))
            finally:
                self.after(0, lambda: self._set_busy(False))

        self._app._run_bg(task())

    def _submit_2fa(self) -> None:
        password = self._password_entry.get().strip()
        if not password:
            self._set_msg("Enter your two-step verification password.", error=True)
            return

        self._set_busy(True)
        self._set_msg("Verifying password…")

        async def task() -> None:
            try:
                checker = await self._get_checker()
                await checker.sign_in_with_password(password)
                await self._complete_login()
            except Exception as exc:
                self.after(0, lambda: self._set_msg(str(exc), error=True))
            finally:
                self.after(0, lambda: self._set_busy(False))

        self._app._run_bg(task())

    async def _get_checker(self) -> PhoneChecker:
        if self._checker is None:
            self._checker = PhoneChecker()
            await self._checker.connect()
        return self._checker

    async def _complete_login(self) -> None:
        await self._close_session()
        self._logged_in = True
        self.after(0, self._finish_success)

    def _finish_success(self) -> None:
        self.grab_release()
        self.destroy()
        if self._on_complete:
            self._on_complete()

    async def _close_session(self) -> None:
        if self._checker is not None:
            await self._checker.disconnect()
            self._checker = None

    def _on_close(self) -> None:
        if self._required and not self._logged_in:
            from tkinter import messagebox

            if not messagebox.askyesno(
                "Sign in required",
                "You need to sign in to verify phone numbers.\nQuit the app?",
                parent=self,
            ):
                return
            self._app.destroy()
            return

        async def task() -> None:
            await self._close_session()

        self._app._run_bg(task())
        self.grab_release()
        self.destroy()


async def is_user_logged_in() -> bool:
    if not credentials_configured():
        return False
    checker = PhoneChecker()
    try:
        await checker.connect()
        return await checker.is_authorized()
    except Exception:
        return False
    finally:
        await checker.disconnect()


def run_onboarding(app: MainWindow) -> None:
    """First launch: API keys, then optional sign-in (can skip and change keys later)."""

    def after_api(keys_changed: bool) -> None:
        app._set_status("API keys saved")
        _maybe_show_login(app, on_complete=after_login, required=False)

    def after_login() -> None:
        app._set_status("Logged in · ready to verify")

    if not credentials_configured():
        ApiKeysDialog(app, on_complete=after_api, required=True, standalone=False)
    else:
        _maybe_show_login(app, on_complete=after_login, required=False)


def _maybe_show_login(
    app: MainWindow,
    on_complete: OnComplete | None = None,
    required: bool = False,
) -> None:
    async def check() -> None:
        logged_in = await is_user_logged_in()
        if logged_in:
            if on_complete:
                app.after(0, on_complete)
            else:
                app.after(0, lambda: app._set_status("Logged in · ready to verify"))
        else:
            app.after(
                0,
                lambda: TelegramLoginDialog(
                    app, on_complete=on_complete, required=required
                ),
            )

    app._run_bg(check())
