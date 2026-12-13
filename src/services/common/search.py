from secrets import token_urlsafe
from cachetools import TTLCache

from src.services.external.deezer import DeezerClient
from src.types.data.track import TrackData

class SearchService:
    def __init__(self, deezer: DeezerClient) -> None:
        self.deezer = deezer
        self._searches: TTLCache = TTLCache(maxsize=1000, ttl=3600)

    def remember(self, query: str, tracks: list[TrackData]) -> str:
        search_id = token_urlsafe(6)

        while search_id in self._searches:
            search_id = token_urlsafe(6)

        self._searches[search_id] = {
            "query": query,
            "tracks": tracks,
            "by_id": {t.source_id: t for t in tracks}
        }

        return search_id

    def page(
        self,
        search_id: str,
        page: int,
        per_page: int = 10
    ) -> tuple[str, list[TrackData], int] | None:
        entry = self._searches.get(search_id)

        if entry is None or page < 0:
            return None

        tracks = entry["tracks"]
        start = page * per_page
        chunk = tracks[start:start + per_page]

        return entry["query"], chunk, len(tracks)

    def get_remembered(self, search_id: str, source_id: int) -> TrackData | None:
        entry = self._searches.get(search_id)

        if entry is None:
            return None

        return entry["by_id"].get(source_id)

    async def search(self, query: str) -> list[TrackData]:
        return await self.deezer.search_tracks(query)