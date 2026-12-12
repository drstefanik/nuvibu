"""Read a portable photo storyboard. Archive names never become output paths."""
from __future__ import annotations

from pathlib import Path
from typing import BinaryIO, Literal
from zipfile import ZIP_DEFLATED, ZIP_STORED, BadZipFile, ZipFile
from zlib import error as ZlibError

from PIL import Image
from pydantic import BaseModel, ConfigDict, Field

from ..schemas import EpisodeCreate
from .prompts import lyric_sections, scene_durations


class PhotoCue(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    word: str = Field(min_length=1, max_length=100)
    action: str = Field(min_length=3, max_length=800)
    lyric_cue: str = Field(min_length=1, max_length=300)
    shot: str = Field(min_length=3, max_length=300)


class PhotoStory(BaseModel):
    version: Literal[1]
    episode: EpisodeCreate
    lyrics: str = Field(min_length=20, max_length=4000)
    scenes: list[PhotoCue] = Field(min_length=2, max_length=23)
    cover: int = Field(default=1, ge=1)


def _read(archive: ZipFile, name: str, limit: int) -> bytes:
    entry = archive.getinfo(name)
    if not 0 < entry.file_size <= limit or entry.compress_type not in (ZIP_DEFLATED, ZIP_STORED):
        raise ValueError("Invalid size or compression")
    with archive.open(entry) as stream:
        data = stream.read(limit + 1)
    if len(data) != entry.file_size:
        raise ValueError("Invalid file length")
    return data


def unpack_story(source: BinaryIO, staging: Path) -> PhotoStory:
    if source.seek(0, 2) > 30 * 1024**2:
        raise ValueError("Il pacchetto può pesare al massimo 30 MB.")
    try:
        with ZipFile(source) as archive:
            names = archive.namelist()
            if len(names) > 40 or len(set(names)) != len(names):
                raise ValueError("Unexpected entries")
            draft = PhotoStory.model_validate_json(_read(archive, "episodio.json", 65536))
            count = len(draft.scenes)
            seconds = draft.episode.duration_seconds
            lines = {line for _, group in lyric_sections(draft.lyrics) for line in group}
            if (
                seconds > 180 or count != len(scene_durations(seconds)) or draft.cover > count
                or not all(cue.lyric_cue in lines for cue in draft.scenes)
            ):
                raise ValueError("Inconsistent scenes")
            remaining = 32 * 1024**2
            for number in range(1, count + 1):
                name = f"{number:02d}.png"
                raw = _read(archive, "scene/" + name, min(remaining, 6 * 1024**2))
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
        raise ValueError("Controlla il pacchetto Nuvibù. Servono episodio.json e un PNG 16∶9 per ogni scena.") from exc
