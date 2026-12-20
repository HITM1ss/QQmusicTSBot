import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from backend import main


class ChannelOccupancyTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        main._channel_occupant_count = 0

    async def test_first_occupant_starts_shuffle_playback_when_idle(self) -> None:
        with (
            patch.object(main, "new_session", return_value=MagicMock()),
            patch.object(main, "get_value", return_value=True),
            patch.object(main, "_set_shuffle_enabled", AsyncMock()) as shuffle,
            patch.object(main.voice, "get_status", AsyncMock(return_value=SimpleNamespace(state="STATE_IDLE"))),
            patch.object(main, "_auto_play_next_from_queue", AsyncMock()) as auto_play,
        ):
            await main._handle_channel_occupancy(1)

        shuffle.assert_awaited_once_with(True)
        auto_play.assert_awaited_once()

    async def test_last_occupant_leaving_stops_playback(self) -> None:
        main._channel_occupant_count = 1
        with (
            patch.object(main, "new_session", return_value=MagicMock()),
            patch.object(main, "get_value", return_value=True),
            patch.object(main, "_invalidate_play_requests", AsyncMock()) as invalidate,
            patch.object(main, "_set_now_playing_queue_item", AsyncMock()) as clear_now,
            patch.object(main.voice, "stop", AsyncMock()) as stop,
        ):
            await main._handle_channel_occupancy(0)

        invalidate.assert_awaited_once()
        clear_now.assert_awaited_once_with(None)
        stop.assert_awaited_once()

    async def test_additional_occupant_does_not_restart_playback(self) -> None:
        main._channel_occupant_count = 1
        with (
            patch.object(main, "new_session", return_value=MagicMock()),
            patch.object(main, "get_value", return_value=True),
            patch.object(main, "_set_shuffle_enabled", AsyncMock()) as shuffle,
            patch.object(main, "_auto_play_next_from_queue", AsyncMock()) as auto_play,
        ):
            await main._handle_channel_occupancy(2)

        shuffle.assert_not_awaited()
        auto_play.assert_not_awaited()


if __name__ == "__main__":
    unittest.main()
