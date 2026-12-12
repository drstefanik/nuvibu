"""Validate animation briefs and older photo stories without extracting paths."""
from __future__ import annotations

from pathlib import Path
from typing import BinaryIO, Literal
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile
from zlib import error as ZlibError

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, TypeAdapter

from ..emma_looks import EMMA_LOOKS
from ..schemas import EpisodeCreate
from .prompts import lyric_sections, scene_durations


class StoryCue(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    word: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=3, max_length=800)
    lyric_cue: str = Field(min_length=1, max_length=300)
    shot: str = Field(min_length=3, max_length=300)


class EpisodeDraft(BaseModel):
    episode: EpisodeCreate
    lyrics: str = Field(min_length=20, max_length=4000)
    scenes: list[StoryCue] = Field(min_length=2, max_length=23)


class PhotoStory(EpisodeDraft):
    version: Literal[1]
    cover: int = Field(default=1, ge=1)


class CartoonBrief(EpisodeDraft):
    version: Literal[2]
    emma_look_id: str


_STORY = TypeAdapter(PhotoStory | CartoonBrief)


def _read(archive: ZipFile, name: str, limit: int) -> bytes:
    entry = archive.getinfo(name)
    if not 0 < entry.file_size <= limit or entry.compress_type not in (ZIP_DEFLATED, ZIP_STORED):
        raise ValueError("Invalid size or compression")
    with archive.open(entry) as stream:
        data = stream.read(limit + 1)
    if len(data) != entry.file_size:
        raise ValueError("Invalid file length")
    return data


def unpack_story(source: BinaryIO, staging: Path) -> PhotoStory | CartoonBrief:
    if source.seek(0, 2) > 30 * 1024**2:
        raise ValueError("Il pacchetto può pesare al massimo 30 MB.")
    try:
        with ZipFile(source) as archive:
            names = archive.namelist()
            if len(names) > 40 or len(set(names)) != len(names):
                raise ValueError("Unexpected entries")
            draft = _STORY.validate_json(_read(archive, "episodio.json", 65536))
            count = len(draft.scenes)
            seconds = draft.episode.duration_seconds
            lines = {line for _, group in lyric_sections(draft.lyrics) for line in group}
            if (
                seconds > 180 or count != len(scene_durations(seconds))
                or not all(cue.lyric_cue in lines for cue in draft.scenes)
            ):
                raise ValueError("Inconsistent scenes")
            if isinstance(draft, CartoonBrief):
                if draft.emma_look_id not in {look.id for look in EMMA_LOOKS}:
                    raise ValueError("Invalid catalog look")
                images = ["reference/friends.png", "reference/world.png"]
                if any(n.lower().startswith("scene/") for n in names):
                    raise ValueError("Ambiguous draft")
            else:
                if draft.cover > count:
                    raise ValueError("Invalid cover")
                images = [f"scene/{n:02d}.png" for n in range(1, count + 1)]
            remaining = 32 * 1024**2
            for entry_name in images:
                name = Path(entry_name).name
                raw = _read(archive, entry_name, min(remaining, 6 * 1024**2))
                remaining -= len(raw)
                path = staging / name
                path.write_bytes(raw)
                with Image.open(path, formats=("PNG",)) as image:
                    if not (320 <= image.width <= 4096 and 180 <= image.height <= 2304
                            and abs(image.width / image.height - 16 / 9) <= 0.02 and image.n_frames == 1):
                        raise ValueError("Expected one landscape frame")
                    image.verify()
                with Image.open(path, formats=("PNG",)) as image:
                    image.load()
            return draft
    except (OSError, KeyError, ValueError, RuntimeError, BadZipFile, EOFError,
            Image.DecompressionBombError, SyntaxError, ZlibError) as exc:
        raise ValueError(
            "Controlla il pacchetto Nuvibù. Servono episodio.json e i PNG 16∶9 "
            "degli amici e dello sfondo per un cartone, oppure uno per ogni scena fotografica."
        ) from exc
