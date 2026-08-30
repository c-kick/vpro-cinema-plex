"""Regression tests for TMDB title discovery."""

import unittest
from unittest.mock import Mock

from poms_client import TMDBClient


class TMDBClientTitleTests(unittest.TestCase):
    """Verify titles used to bridge Plex names to Cinema.nl search names."""

    def test_prioritized_titles_include_localized_tmdb_title(self) -> None:
        """The localized TMDB title can be absent from alternative_titles."""
        client = TMDBClient.__new__(TMDBClient)
        client._get = Mock(side_effect=[
            {
                "original_title": "Sotto le nuvole",
                "title": "Pompei: Below the Clouds",
            },
            {
                "titles": [
                    {"iso_3166_1": "BR", "title": "Abaixo das Nuvens"},
                    {"iso_3166_1": "IT", "title": "Sotto le nuvole"},
                ],
            },
        ])

        titles = client._build_prioritized_titles(1474975)

        self.assertEqual(
            titles,
            [
                "Sotto le nuvole",
                "Pompei: Below the Clouds",
                "Abaixo das Nuvens",
            ],
        )


if __name__ == "__main__":
    unittest.main()
