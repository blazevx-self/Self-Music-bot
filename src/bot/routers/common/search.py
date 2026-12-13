from html import escape
from contextlib import suppress

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from aiogram.exceptions import TelegramBadRequest

from dependency_injector.wiring import Provide, inject

from src.containers import Container
from src.configs.yaml_loader import cfg

from src.core.constants.pagination import PER_PAGE
from src.types.data.user import UserData

from src.services.common.search import SearchService
from src.services.common.downloader import DownloaderService
from src.services.common.track_cache import TrackFileCache

from src.bot.keyboards.search import search_keyboard
from src.bot.utils import send_track_to_chat

router = Router()

@router.message(F.text.regexp(r"(?i)^песня(?:\s|$)"))
@inject
async def search_text(
    message: Message,
    search_service: SearchService = Provide[Container.search_service],
):
    parts = message.text.strip().split(maxsplit=1)

    if len(parts) < 2:
        await message.answer("Напиши название после слова <b>«песня».</b>")
        return

    query = parts[1].strip()

    texts = cfg["message"]["search"]
    status = await message.answer(texts["looking"])

    tracks = await search_service.search(query)

    if not tracks:
        await status.edit_text(texts["empty"])
        return

    search_id = search_service.remember(query, tracks)
    chunk = tracks[:PER_PAGE]

    await status.edit_text(
        texts["title"].format(query=escape(query)),
        reply_markup=search_keyboard(
            chunk,
            page=0,
            total=len(tracks),
            search_id=search_id
        )
    )

@router.callback_query(F.data.startswith("srch:"))
@inject
async def send_track(
    callback: CallbackQuery,
    search_service: SearchService = Provide[Container.search_service],
    downloader: DownloaderService = Provide[Container.downloader_service],
    file_cache: TrackFileCache = Provide[Container.file_cache]
):
    parts = callback.data.split(":")

    if len(parts) != 3 or not parts[1]:
        await callback.answer(
            "Этот поиск устарел. Напиши название песни заново 🎵",
            show_alert=True
        )
        return

    search_id = parts[1]

    try:
        source_id = int(parts[2])
    except ValueError:
        await callback.answer()
        return

    track = search_service.get_remembered(search_id, source_id)

    if track is None:
        with suppress(TelegramBadRequest):
            await callback.answer(
                "😔 Поиск устарел или трек не найден, поищи ещё раз.",
                show_alert=True
            )
        return

    await send_track_to_chat(callback, track, downloader, file_cache)

@router.callback_query(F.data == "spage:noop")
async def page_noop(callback: CallbackQuery):
    await callback.answer()

@router.callback_query(F.data.startswith("spage:"))
@inject
async def search_page(
    callback: CallbackQuery,
    user: UserData,
    search_service: SearchService = Provide[Container.search_service],
):
    parts = callback.data.split(":")

    if len(parts) != 3 or not parts[1]:
        await callback.answer(
            "Этот поиск устарел. Напиши название песни заново 🎵",
            show_alert=True
        )
        return

    search_id = parts[1]
    value = parts[2]

    if value == "noop":
        await callback.answer()
        return

    try:
        page = int(value)
    except ValueError:
        await callback.answer()
        return

    result = search_service.page(search_id, page, PER_PAGE)

    if result is None:
        await callback.answer(
            "Этот поиск устарел. Напиши название песни заново 🎵",
            show_alert=True
        )
        return

    query, chunk, total = result

    if not chunk:
        await callback.answer()
        return

    await callback.answer()

    if callback.message:
        await callback.message.edit_text(
            cfg["message"]["search"]["title"].format(
                query=escape(query)
            ),
            reply_markup=search_keyboard(
                chunk,
                page=page,
                total=total,
                search_id=search_id
            )
        )