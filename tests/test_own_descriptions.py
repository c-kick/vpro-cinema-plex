"""Tests for own descriptions (fallback when VPRO Cinema has none)."""

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

_CACHE = tempfile.mkdtemp(prefix="vpro-test-cache-")
os.environ["CACHE_DIR"] = _CACHE
os.environ.pop("OWN_DESCRIPTIONS_DIR", None)

import vpro_metadata_provider as provider  # noqa: E402
from cache import CacheEntry  # noqa: E402
from own_descriptions import get_own_description, own_descriptions_dir  # noqa: E402

IMDB = "tt2340784"
KEY = f"vpro-the-last-of-the-unjust-2013-{IMDB}-m"


def _write(imdb_id: str, text: str) -> Path:
    directory = own_descriptions_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{imdb_id}.txt"
    path.write_text(text, encoding="utf-8")
    return path


def _summary(response: dict):
    items = response["MediaContainer"].get("Metadata") or []
    return items[0].get("summary") if items else None


def _title(response: dict):
    items = response["MediaContainer"].get("Metadata") or []
    return items[0].get("title") if items else None


class OwnDescriptionFileTests(unittest.TestCase):
    def setUp(self):
        for path in own_descriptions_dir().glob("*.txt"):
            path.unlink()

    def test_default_directory_is_inside_the_cache(self):
        self.assertEqual(own_descriptions_dir(), Path(_CACHE) / "own-descriptions")

    def test_missing_file_gives_none(self):
        self.assertIsNone(get_own_description(IMDB))

    def test_whitespace_is_collapsed(self):
        _write(IMDB, "Eerste regel.\n\n  Tweede   regel.\n")
        self.assertEqual(get_own_description(IMDB), "Eerste regel. Tweede regel.")

    def test_blank_file_gives_none(self):
        _write(IMDB, " \n\n")
        self.assertIsNone(get_own_description(IMDB))

    def test_only_imdb_ids_are_accepted(self):
        _write(IMDB, "Tekst.")
        for bad in (None, "", "none", "../" + IMDB, IMDB + "/..", "TT2340784", "tt"):
            self.assertIsNone(get_own_description(bad), bad)

    def test_undecodable_file_gives_none(self):
        _write(IMDB, "x").write_bytes(b"\xff\xfe\xfa")
        self.assertIsNone(get_own_description(IMDB))

    def test_configured_directory_is_used(self):
        other = tempfile.mkdtemp(prefix="vpro-test-own-")
        (Path(other) / f"{IMDB}.txt").write_text("Elders.", encoding="utf-8")
        with patch.dict(os.environ, {"OWN_DESCRIPTIONS_DIR": other}):
            self.assertEqual(get_own_description(IMDB), "Elders.")


class OwnDescriptionResponseTests(unittest.TestCase):
    def setUp(self):
        for path in own_descriptions_dir().glob("*.txt"):
            path.unlink()
        provider.cache.clear()
        self.req = provider.MetadataRequest(rating_key=KEY)

    def _entry(self, description):
        entry = CacheEntry.not_found("The Last of the Unjust", 2013, IMDB)
        entry.status = provider.CacheStatus.FOUND.value
        entry.description = description
        return entry

    def test_own_description_fills_a_film_without_vpro_text(self):
        _write(IMDB, "Eigen tekst.")
        response = provider._build_metadata_response(self.req, self._entry(None))
        self.assertEqual(_summary(response), "Eigen tekst.")
        self.assertEqual(_title(response), "The Last of the Unjust")

    def test_vpro_description_wins(self):
        _write(IMDB, "Eigen tekst.")
        response = provider._build_metadata_response(self.req, self._entry("VPRO-tekst."))
        self.assertEqual(_summary(response), "VPRO-tekst.")

    def test_no_summary_without_either(self):
        response = provider._build_metadata_response(self.req, self._entry(None))
        self.assertIsNone(_summary(response))

    def test_imdb_id_falls_back_to_the_rating_key(self):
        _write(IMDB, "Eigen tekst.")
        entry = self._entry(None)
        entry.imdb_id = None
        response = provider._build_metadata_response(self.req, entry)
        self.assertEqual(_summary(response), "Eigen tekst.")

    def test_summary_switch_off_suppresses_own_description(self):
        _write(IMDB, "Eigen tekst.")
        with patch.object(provider, "VPRO_RETURN_SUMMARY", False):
            response = provider._build_metadata_response(self.req, self._entry(None))
        self.assertIsNone(_summary(response))

    def test_cached_entry_picks_up_a_description_written_later(self):
        """The fallback is applied when answering, so no cache clear is needed."""
        provider.cache.write(KEY, self._entry(None))
        self.assertIsNone(_summary(provider.handle_metadata_request(self.req)))
        _write(IMDB, "Later geschreven.")
        self.assertEqual(
            _summary(provider.handle_metadata_request(self.req)), "Later geschreven."
        )

    def test_not_found_stays_empty_and_warns(self):
        """Without basic metadata there is no real title to attach the text to."""
        _write(IMDB, "Eigen tekst.")
        provider.cache.write(KEY, CacheEntry.not_found("the last of the unjust", 2013, IMDB))
        with self.assertLogs(provider.logger, level="WARNING") as logs:
            response = provider.handle_metadata_request(self.req)
        self.assertEqual(response["MediaContainer"].get("Metadata") or [], [])
        self.assertIn("not served", "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
