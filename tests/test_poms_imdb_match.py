"""Regression tests for matching POMS results on the IMDb ID of their page."""

import unittest
from unittest.mock import Mock, patch

import poms_client
from models import VPROFilm


def _film(title: str, year: int, imdb_id) -> VPROFilm:
    return VPROFilm(title=title, year=year, description="Een beschrijving.", imdb_id=imdb_id)


def _search(films, **kwargs):
    client = Mock()
    client.search.return_value = [object()] * len(films)
    client.parse_item.side_effect = films
    with patch.object(poms_client, "POMSAPIClient", return_value=client):
        return poms_client.search_poms_api(**kwargs)


class POMSImdbMatchTests(unittest.TestCase):
    def test_imdb_id_on_the_page_matches_despite_a_different_title(self) -> None:
        found = _search(
            [_film("The Vampire Happening", 1971, "tt0066519"),
             _film("Dance of the Vampires", 1967, "tt0061655")],
            title="The Fearless Vampire Killers", year=1967, imdb_id="tt0061655",
        )
        self.assertIsNotNone(found)
        self.assertEqual(found.title, "Dance of the Vampires")

    def test_other_title_without_matching_imdb_id_is_still_rejected(self) -> None:
        found = _search(
            [_film("Dance of the Vampires", 1967, None),
             _film("The Vampire Happening", 1971, "tt0066519")],
            title="The Fearless Vampire Killers", year=1967, imdb_id="tt0061655",
        )
        self.assertIsNone(found)

    def test_exact_title_still_matches_without_a_page_imdb_id(self) -> None:
        found = _search(
            [_film("Cinema Paradiso", 1988, None)],
            title="Cinema Paradiso", year=1988, imdb_id="tt0095765",
        )
        self.assertIsNotNone(found)


if __name__ == "__main__":
    unittest.main()
