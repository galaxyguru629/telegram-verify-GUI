import asyncio
import random
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable

from telethon import TelegramClient
from telethon.errors import FloodWaitError, RPCError, SessionPasswordNeededError
from telethon.tl.functions.contacts import DeleteContactsRequest, ImportContactsRequest
from telethon.tl.types import InputPhoneContact, InputUser, User

from app.config import SESSION_DIR, get_api_credentials, session_path
from app.phone_utils import api_phone
from app.user_display import display_name, format_username


class PhoneStatus(str, Enum):
    REGISTERED = "registered"
    NOT_REGISTERED = "not_registered"
    ERROR = "error"


@dataclass
class CheckResult:
    phone: str
    status: PhoneStatus
    detail: str = ""
    display_name: str = ""
    username: str = ""
    avatar_path: str | None = None


ProgressCallback = Callable[[int, int, str], None]
ResultCallback = Callable[[CheckResult], None]


class PhoneChecker:
    BATCH_SIZE = 40

    def __init__(self) -> None:
        api_id, api_hash = get_api_credentials()
        self._client = TelegramClient(session_path(), api_id, api_hash)

    async def connect(self) -> None:
        await self._client.connect()

    async def disconnect(self) -> None:
        if self._client.is_connected():
            await self._client.disconnect()

    async def is_authorized(self) -> bool:
        await self.connect()
        return await self._client.is_user_authorized()

    async def send_code(self, phone: str):
        """Request login code; returns Telethon result (includes phone_code_hash)."""
        return await self._client.send_code_request(phone)

    async def sign_in_with_code(
        self, phone: str, code: str, phone_code_hash: str
    ) -> bool:
        """Sign in with SMS/app code. Returns True if 2FA password is required next."""
        try:
            await self._client.sign_in(
                phone=phone,
                code=code,
                phone_code_hash=phone_code_hash,
            )
            return False
        except SessionPasswordNeededError:
            return True

    async def sign_in_with_password(self, password: str) -> None:
        await self._client.sign_in(password=password)

    async def check_phones(
        self,
        phones: list[str],
        on_progress: ProgressCallback | None = None,
        on_result: ResultCallback | None = None,
        delay_seconds: float = 0.35,
    ) -> list[CheckResult]:
        if not await self._client.is_user_authorized():
            raise RuntimeError("Not logged in to Telegram.")

        results: list[CheckResult] = []
        total = len(phones)
        done = 0

        for offset in range(0, total, self.BATCH_SIZE):
            batch = phones[offset : offset + self.BATCH_SIZE]
            batch_results, users_to_remove = await self._check_batch(batch)
            results.extend(batch_results)

            for item in batch_results:
                if on_result:
                    on_result(item)

            if users_to_remove:
                await self._cleanup_contacts(users_to_remove)

            done += len(batch)
            if on_progress:
                on_progress(done, total, f"Checked {done} of {total}")

            if offset + self.BATCH_SIZE < total and delay_seconds > 0:
                await asyncio.sleep(delay_seconds)

        return results

    async def _check_batch(
        self, phones: list[str]
    ) -> tuple[list[CheckResult], list[User]]:
        client_ids: dict[int, str] = {}
        contacts: list[InputPhoneContact] = []

        for phone in phones:
            cid = random.randint(1, 2_000_000_000)
            while cid in client_ids:
                cid = random.randint(1, 2_000_000_000)
            client_ids[cid] = phone
            suffix = phone[-4:] if len(phone) >= 4 else phone
            contacts.append(
                InputPhoneContact(
                    client_id=cid,
                    phone=api_phone(phone),
                    first_name=".",
                    last_name=suffix,
                )
            )

        users_to_delete: list[User] = []
        users_by_id = {}
        results: list[CheckResult] = []

        try:
            response = await self._client(ImportContactsRequest(contacts))
        except FloodWaitError as exc:
            await asyncio.sleep(exc.seconds + 1)
            response = await self._client(ImportContactsRequest(contacts))
        except RPCError as exc:
            for phone in phones:
                results.append(
                    CheckResult(
                        phone=phone,
                        status=PhoneStatus.ERROR,
                        detail=str(exc),
                        display_name=phone,
                    )
                )
            return results, []

        for user in response.users or []:
            if isinstance(user, User):
                users_by_id[user.id] = user

        imported_by_client = {item.client_id: item for item in response.imported}
        retry_set = set(response.retry_contacts or [])

        for cid, phone in client_ids.items():
            if cid in retry_set:
                results.append(
                    CheckResult(
                        phone=phone,
                        status=PhoneStatus.ERROR,
                        detail="Rate limited — retry later",
                        display_name=phone,
                    )
                )
                continue

            imported = imported_by_client.get(cid)
            if imported is None:
                results.append(
                    CheckResult(
                        phone=phone,
                        status=PhoneStatus.NOT_REGISTERED,
                        detail="No account",
                        display_name=phone,
                    )
                )
                continue

            if imported.user_id == 0:
                results.append(
                    CheckResult(
                        phone=phone,
                        status=PhoneStatus.NOT_REGISTERED,
                        detail="Not on Telegram",
                        display_name=phone,
                    )
                )
            else:
                user = users_by_id.get(imported.user_id)
                avatar_path = None
                if user:
                    users_to_delete.append(user)
                    avatar_path = await self._download_avatar(user)
                results.append(
                    CheckResult(
                        phone=phone,
                        status=PhoneStatus.REGISTERED,
                        detail="On Telegram",
                        display_name=display_name(user, phone),
                        username=format_username(user),
                        avatar_path=avatar_path,
                    )
                )

        return results, users_to_delete

    async def _download_avatar(self, user: User) -> str | None:
        if not user.photo:
            return None
        avatar_dir = SESSION_DIR / "avatars"
        avatar_dir.mkdir(parents=True, exist_ok=True)
        dest = avatar_dir / f"{user.id}.jpg"
        try:
            path = await self._client.download_profile_photo(user, file=str(dest))
            if path and Path(path).is_file():
                return str(path)
        except (RPCError, OSError, ValueError):
            pass
        if dest.is_file():
            return str(dest)
        return None

    async def _cleanup_contacts(self, users: list[User]) -> None:
        try:
            inputs = [
                InputUser(user.id, user.access_hash)
                for user in users
                if user.access_hash
            ]
            if inputs:
                await self._client(DeleteContactsRequest(id=inputs))
        except RPCError:
            pass
