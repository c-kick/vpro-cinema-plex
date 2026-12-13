"""
Own descriptions: hand-written summaries served when VPRO Cinema has none.

One plain UTF-8 text file per film, named after its IMDb ID:

    <OWN_DESCRIPTIONS_DIR>/tt1234567.txt

The directory defaults to ``own-descriptions`` inside the cache directory, so
it lives on the volume that is already mounted. Files are read on every
request: a new or changed description needs no restart and no cache clear.

VPRO Cinema always wins. An own description is used only for a film that has
no VPRO description.
"""

import logging
import os
import re
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

_IMDB_ID_PATTERN = re.compile(r"^tt\d+$")


def own_descriptions_dir() -> Path:
    """Directory that holds the own descriptions."""
    configured = os.environ.get("OWN_DESCRIPTIONS_DIR", "").strip()
    if configured:
        return Path(configured)
    return Path(os.environ.get("CACHE_DIR", "./cache")) / "own-descriptions"


def get_own_description(imdb_id: Optional[str]) -> Optional[str]:
    """
    Return the own description for an IMDb ID, or None.

    Whitespace, line breaks included, is collapsed to single spaces. An ID that
    is not of the form tt<digits> is refused, so it can never name another file.
    """
    if not imdb_id or not _IMDB_ID_PATTERN.match(imdb_id):
        return None

    path = own_descriptions_dir() / f"{imdb_id}.txt"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    except (OSError, UnicodeDecodeError) as error:
        logger.warning(f"Could not read own description {path}: {error}")
        return None

    text = " ".join(text.split())
    return text or None
