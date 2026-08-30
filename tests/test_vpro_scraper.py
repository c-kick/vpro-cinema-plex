"""Regression tests for Cinema.nl HTML decoding."""

import unittest
from unittest.mock import Mock

from vpro_scraper import VPROPageScraper


class VPROPageScraperEncodingTests(unittest.TestCase):
    """Verify Cinema.nl's UTF-8 HTML is decoded without mojibake."""

    def test_scrape_decodes_utf8_when_response_has_no_charset(self) -> None:
        """Requests otherwise defaults charset-less text/html to ISO-8859-1."""
        html = """
            <html>
              <body>
                <h1>Below the Clouds</h1>
                <div>film • 2025 • 114 minuten</div>
                <blockquote>
                  Elke scène intrigeert en voert langs de geheime gangen van
                  Pompeï, in prachtige zwart-witbeelden van de stad Napels.
                </blockquote>
                <a href="https://www.imdb.com/title/tt36874833">IMDb</a>
              </body>
            </html>
        """
        response = Mock()
        response.content = html.encode("utf-8")
        response.text = response.content.decode("iso-8859-1")
        session = Mock()
        session.get.return_value = response

        film = VPROPageScraper(session=session).scrape(
            "https://www.cinema.nl/db/16505573-below-the-clouds"
        )

        self.assertIsNotNone(film)
        self.assertIn("scène", film.description)
        self.assertIn("Pompeï", film.description)
        self.assertNotIn("Ã", film.description)


if __name__ == "__main__":
    unittest.main()
