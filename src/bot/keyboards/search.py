from aiogram.types import InlineKeyboardMarkup

from src.core.constants.pagination import PER_PAGE
from src.types.data.track import TrackData

from src.bot.keyboards.tracks import tracks_keyboard

def search_keyboard(
    tracks: list[TrackData],
    page: int,
    total: int,
    search_id: str,
) -> InlineKeyboardMarkup:
    return tracks_keyboard(
        tracks,
        page,
        total,
        item_prefix=f"srch:{search_id}",
        page_prefix=f"spage:{search_id}"
    )