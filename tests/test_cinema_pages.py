"""Regression tests for cinema.nl page handling: film/series detection and URL slugs."""

import unittest
from unittest.mock import Mock

from text_utils import cinema_slug
from vpro_scraper import VPROPageScraper

# The site puts the word "serie" on every page (navigation, banners).
SITE_CHROME = """
    <nav>Films Series Documentaires <a>Series op televisie</a></nav>
    <footer>Stem nu op dé film en serie van 2026!</footer>
"""


def _scrape(body: str):
    response = Mock()
    response.content = f"<html><body>{body}{SITE_CHROME}</body></html>".encode("utf-8")
    session = Mock()
    session.get.return_value = response
    return VPROPageScraper(session=session).scrape("https://www.cinema.nl/db/1-x")


class MediaTypeDetectionTests(unittest.TestCase):
    def test_film_page_is_a_film_despite_serie_in_site_chrome(self) -> None:
        # No whitespace between the tags: get_text() glues title and marker.
        film = _scrape(
            "<h1>The Ministry of Ungentlemanly Warfare</h1><div>film • 2024 • 160 minuten</div>"
            "<blockquote>Regisseur Guy Ritchie verruilt zijn Londense gangsters voor "
            "een groep Britse saboteurs in de Tweede Wereldoorlog.</blockquote>"
        )
        self.assertIsNotNone(film)
        self.assertEqual(film.media_type, "film")
        self.assertEqual(film.year, 2024)

    def test_series_page_is_a_series(self) -> None:
        film = _scrape(
            "<h1>Chernobyl</h1><div>serie • 2019</div>"
            "<blockquote>Indrukwekkende reconstructie van de kernramp in vijf delen, "
            "met oog voor de mensen die de gevolgen droegen.</blockquote>"
        )
        self.assertIsNotNone(film)
        self.assertEqual(film.media_type, "series")

    def test_page_without_marker_is_a_film_despite_site_chrome(self) -> None:
        film = _scrape(
            "<h1>Oscar</h1>"
            "<blockquote>Klucht met Louis de Funès als zakenman wiens ochtend "
            "volledig uit de hand loopt.</blockquote>"
        )
        self.assertIsNotNone(film)
        self.assertEqual(film.media_type, "film")


class CinemaSlugTests(unittest.TestCase):
    def test_slugs_match_cinema_nl(self) -> None:
        # Each of these was checked against the live site (HTTP 200).
        cases = {
            "Journey's End": "journeys-end",
            "L'empire des loups": "lempire-des-loups",
            "Star Wars: Episode V - The Empire Strikes Back":
                "star-wars-episode-v--the-empire-strikes-back",
            "Rogue One: A Star Wars Story": "rogue-one-a-star-wars-story",
            "Tár": "tar",
        }
        for title, slug in cases.items():
            self.assertEqual(cinema_slug(title), slug, title)

    def test_empty_title_gives_empty_slug(self) -> None:
        self.assertEqual(cinema_slug(""), "")
        self.assertEqual(cinema_slug("!?"), "")


if __name__ == "__main__":
    unittest.main()
