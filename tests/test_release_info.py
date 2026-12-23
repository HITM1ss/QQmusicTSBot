import unittest
from unittest.mock import AsyncMock, patch

import httpx

from backend import main, version


REAL_CLIENT = httpx.AsyncClient


def mock_release_transport(body="", tag="v0.1.18", status_code=200):
    def handle(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == version.RELEASES_URL
        return httpx.Response(status_code, json={"tag_name": tag, "body": body})

    return httpx.MockTransport(handle)


class LatestReleaseNotesTests(unittest.IsolatedAsyncioTestCase):
    async def test_latest_release_includes_release_notes(self):
        notes = "### 新功能\n\n- add channel welcome message (`3b189e4`)"
        transport = mock_release_transport(body=notes)
        with patch.object(
            version.httpx, "AsyncClient", side_effect=lambda **kwargs: REAL_CLIENT(transport=transport, **kwargs)
        ):
            release = await version.latest_release()

        self.assertEqual("v0.1.18", release["version"])
        self.assertEqual("https://github.com/HITM1ss/QQmusicTSBot/releases/tag/v0.1.18", release["url"])
        self.assertEqual(notes, release["notes"])

    async def test_missing_or_non_string_body_returns_empty_notes(self):
        for body in (None, 123, ["text"], ""):
            transport = mock_release_transport(body=body)
            with patch.object(
                version.httpx, "AsyncClient", side_effect=lambda **kwargs: REAL_CLIENT(transport=transport, **kwargs)
            ):
                release = await version.latest_release()
            self.assertEqual("", release["notes"])

    async def test_oversized_release_notes_are_truncated(self):
        transport = mock_release_transport(body="x" * (version.MAX_RELEASE_NOTES_LENGTH + 100))
        with patch.object(
            version.httpx, "AsyncClient", side_effect=lambda **kwargs: REAL_CLIENT(transport=transport, **kwargs)
        ):
            release = await version.latest_release()

        self.assertLessEqual(
            len(release["notes"]),
            version.MAX_RELEASE_NOTES_LENGTH + len(version.RELEASE_NOTES_TRUNCATED_SUFFIX) + 2,
        )
        self.assertTrue(release["notes"].endswith(version.RELEASE_NOTES_TRUNCATED_SUFFIX))


class UpdateCheckNotesTests(unittest.IsolatedAsyncioTestCase):
    async def test_update_check_returns_latest_release_notes(self):
        notes = "### 问题修复\n\n- **voice-service**: report channel occupancy (`ac6155e`)"
        latest = {
            "version": "v0.1.18",
            "url": "https://github.com/HITM1ss/QQmusicTSBot/releases/tag/v0.1.18",
            "notes": notes,
        }
        with (
            patch.object(main, "_require_admin_token"),
            patch.object(main, "latest_release", AsyncMock(return_value=latest)),
            patch.object(main, "build_info", return_value={"version": "v0.1.17", "revision": "ac6155e"}),
        ):
            result = await main.admin_check_update(object())

        self.assertTrue(result["update_available"])
        self.assertEqual(notes, result["latest"]["notes"])

    async def test_update_check_works_without_notes(self):
        latest = {
            "version": "v0.1.17",
            "url": "https://github.com/HITM1ss/QQmusicTSBot/releases/tag/v0.1.17",
        }
        with (
            patch.object(main, "_require_admin_token"),
            patch.object(main, "latest_release", AsyncMock(return_value=latest)),
            patch.object(main, "build_info", return_value={"version": "v0.1.17", "revision": "ac6155e"}),
        ):
            result = await main.admin_check_update(object())

        self.assertFalse(result["update_available"])
        self.assertNotIn("notes", result["latest"])


if __name__ == "__main__":
    unittest.main()
