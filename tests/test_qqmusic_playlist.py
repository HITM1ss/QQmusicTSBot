import json
import unittest
from unittest.mock import AsyncMock

from backend.qqmusic import QQMusicClient


def playlist_page(
    *,
    code: int = 0,
    title: str = "热门搜索",
    songs: list[dict] | None = None,
    hasmore: int = 0,
    total_song_num: int | None = None,
    dirinfo: dict | None = None,
) -> dict:
    info = {
        "id": 211169,
        "title": title,
        "picurl": "https://qpic.y.qq.com/music_cover/example/600",
        "desc": "大家都在听的热门歌曲",
        "ctime": 1594171119,
        "listennum": 717471936,
        "host_nick": "QQ音乐官方歌单",
        "songnum": len(songs or []),
    }
    info.update(dirinfo or {})
    return {
        "code": 0,
        "req": {
            "data": {
                "code": code,
                "subcode": 0,
                "msg": "get diss info from tmem error" if code else "",
                "dirinfo": info,
                "songlist": songs or [],
                "total_song_num": len(songs or []) if total_song_num is None else total_song_num,
                "hasmore": hasmore,
            }
        },
    }


class QQMusicPlaylistTests(unittest.IsolatedAsyncioTestCase):
    def client(self, *responses: dict) -> QQMusicClient:
        client = QQMusicClient()
        client.set_cookie("uin=123; qm_keyst=test")
        client._post = AsyncMock(side_effect=list(responses))
        return client

    async def test_uses_musicu_dissinfo_and_maps_playlist_fields(self) -> None:
        songs = [
            {
                "mid": "001swsnT3wEyK9",
                "name": "Memories",
                "singer": [{"name": "TRA$H"}],
                "album": {"mid": "0037gDcv0096AO", "name": "Memories"},
                "interval": 153,
            }
        ]
        client = self.client(playlist_page(songs=songs))

        data = await client.get_song_list("211169")

        self.assertEqual("https://u.y.qq.com/cgi-bin/musicu.fcg", client._post.await_args.args[0])
        request = json.loads(client._post.await_args.args[1])
        self.assertEqual("music.srfDissInfo.aiDissInfo", request["req"]["module"])
        self.assertEqual("uniform_get_Dissinfo", request["req"]["method"])
        self.assertEqual(211169, request["req"]["param"]["disstid"])
        self.assertEqual(0, request["req"]["param"]["song_begin"])
        self.assertEqual(client._PLAYLIST_PAGE_SIZE, request["req"]["param"]["song_num"])
        self.assertEqual(
            {
                "disstid": "211169",
                "dissname": "热门搜索",
                "logo": "https://qpic.y.qq.com/music_cover/example/600",
                "listennum": 717471936,
                "nickname": "QQ音乐官方歌单",
                "desc": "大家都在听的热门歌曲",
                "create_time": 1594171119000,
                "songnum": 1,
                "songlist": songs,
            },
            data["cdlist"][0],
        )

    async def test_paginates_until_all_songs_are_collected(self) -> None:
        first = [{"mid": f"mid{i}", "name": f"歌曲{i}"} for i in range(2)]
        second = [{"mid": "mid2", "name": "歌曲2"}]
        client = self.client(
            playlist_page(songs=first, hasmore=1, total_song_num=3),
            playlist_page(songs=second, hasmore=0, total_song_num=3),
        )

        data = await client.get_song_list("211169")

        self.assertEqual(2, client._post.await_count)
        self.assertEqual(2, json.loads(client._post.await_args_list[1].args[1])["req"]["param"]["song_begin"])
        self.assertEqual(["mid0", "mid1", "mid2"], [song["mid"] for song in data["cdlist"][0]["songlist"]])

    async def test_stops_when_a_repeated_page_adds_no_new_songs(self) -> None:
        repeated = playlist_page(songs=[{"mid": "mid0", "name": "歌曲0"}], hasmore=1, total_song_num=10)
        client = self.client(repeated, repeated)

        data = await client.get_song_list("211169")

        self.assertEqual(2, client._post.await_count)
        self.assertEqual(["mid0"], [song["mid"] for song in data["cdlist"][0]["songlist"]])

    async def test_returns_empty_cdlist_for_invalid_playlist(self) -> None:
        invalid = playlist_page(
            code=-100006,
            title="",
            dirinfo={"id": 1, "ctime": 0, "listennum": 0, "host_nick": "", "desc": "", "picurl": "", "songnum": 0},
            total_song_num=0,
        )
        client = self.client(invalid, invalid, invalid)

        data = await client.get_song_list("1")

        self.assertEqual(-100006, data["code"])
        self.assertEqual([], data["cdlist"])
        self.assertEqual([], await client.get_song_list_simple("1"))
        self.assertIsNone(await client.get_song_list_name_simple("1"))

    async def test_returns_empty_cdlist_when_title_is_missing(self) -> None:
        missing_title = playlist_page(title="", songs=[])
        data = await self.client(missing_title).get_song_list("211169")

        self.assertEqual([], data["cdlist"])

    async def test_malformed_response_is_treated_as_empty_playlist(self) -> None:
        data = await self.client({}).get_song_list("211169")

        self.assertEqual({"code": 0, "subcode": 0, "cdlist": []}, data)

    async def test_simple_helpers_read_new_response(self) -> None:
        songs = [{"mid": "001swsnT3wEyK9", "name": "Memories"}]
        client = self.client(playlist_page(songs=songs), playlist_page(songs=songs))

        self.assertEqual(songs, await client.get_song_list_simple("211169"))
        self.assertEqual("热门搜索", await client.get_song_list_name_simple("211169"))
