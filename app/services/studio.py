"""Local defaults for creating a guided episode from a single idea."""
from __future__ import annotations

import re
from dataclasses import dataclass

from ..emma_looks import NEW_EPISODE_DEFAULT_LOOK_ID
from ..schemas import EpisodeCreate
from .lyrics_engine import ANIMAL_SOUNDS, FORMAT_LABELS
from .safety import FORMAT_BPM_RANGES


@dataclass(frozen=True)
class Format:
    bpm: int
    direction: str
    clues: str


FORMATS = {
    "nanna": Format(
        72, "Ninna nanna con pianoforte morbido, carillon e archi caldi. Voce principale femminile adulta, intima e rassicurante. Dinamica uniforme e finale dolce.",
        r"nanna|ninnananna|dorm\w*|addorment\w*|buonanotte|sonno|culla|bedtime|sleep\w*|lullaby",
    ),
    "baby_dance": Format(
        140, "Dance-pop energico, beat immediato, synth e basso elastico. Voce principale femminile adulta, strofe ritmiche, ritornello e stop musicale.",
        r"danza\w*|ball[aoie]\w*|dance|dancing|coreografia|ballett\w*",
    ),
    "cucu_e_sorpresa": Format(
        104, "Pop acustico con xilofono, pause brevi e piccole sorprese. Voce principale femminile adulta, alterna domande e risposte.",
        r"cuc[uù]|nascond\w*|sorpres\w*|peekaboo|hide",
    ),
    "colori_e_trasformazioni": Format(
        112, "Pop luminoso con xilofono, basso elastico e battiti di mani. Voce principale femminile adulta e ritornello melodico.",
        r"color\w*|colour\w*|arcobaleno|rainbow|trasform\w*",
    ),
    "animali_e_versi": Format(
        110, "Pop acustico giocoso, percussioni leggere e xilofono. Voce principale femminile adulta, pause per imitare i versi e risposte brevi.",
        r"animal\w*|versi|fattoria|farm|cat|dog|cow|sheep|" + "|".join(ANIMAL_SOUNDS),
    ),
    "storia_musicale": Format(
        108, "Pop acustico con pianoforte e percussioni leggere. Voce principale femminile adulta, strofe narrative e ritornello cantabile.",
        r".+",
    ),
}


@dataclass(frozen=True)
class Starter:
    label: str
    idea: str
    title: str
    theme: str
    look: str
    words: str
    cast: str
    words_en: str
    cast_en: str


STARTERS = {
    "la-fattoria-v1": Starter(
        "La fattoria", "Emma riconosce i versi del gatto, del cane, della mucca e della pecora in fattoria.",
        "I versi della fattoria", "animali_e_versi", "emma-mint-pinafore-v1",
        "gatto, cane, mucca, pecora", "Gatto, Cane, Mucca, Pecora, Nuvi",
        "cat, dog, cow, sheep", "Cat, Dog, Cow, Sheep, Nuvi",
    ),
    "nanna-arcobaleno-v1": Starter(
        "Nanna arcobaleno", "Emma e Nuvi spengono le luci del cielo e cantano la ninna nanna sotto l’arcobaleno.",
        "Nanna arcobaleno", "nanna", "emma-starry-bedtime-v1",
        "stella, luna, culla, arcobaleno", "Nuvi",
        "star, moon, cradle, rainbow", "Nuvi",
    ),
    "wimbledon-tennis-v1": Starter(
        "Tennis con Ace", "Emma fa rimbalzare Ace sulla racchetta e lo manda oltre la rete del campo da tennis.",
        "Tennis con Ace", "baby_dance", "emma-wimbledon-tennis-v1",
        "rimbalza, salta, gira, tennis", "Ace", "bounce, swing, serve, tennis", "Ace",
    ),
}

FILLER = set("""
    emma nuvi nuvibù per che con una uno del della dei degli delle dalla alla alle nelle nella nel sul
    sulla suoi sue gli fra tra oggi poi insieme anche nuovo nuova mentre suo sua come cosa vuole questa
    questo piccolo piccola piccoli amici amico amica tutti tutto tutta canta balla impara scopre trova
    incontra cerca gioca parte arriva porta vede ascolta saluta va viaggio canzone storia episodio crea
    facciamo faccia fai vorrei the and with her she from plays learns sing sings song about meet meets
""".split())


def split_values(value: str) -> list[str]:
    return [word.strip() for word in value.split(",") if word.strip()]


def infer_words(idea: str, theme: str, language: str) -> list[str]:
    if theme == "baby_dance":
        return ["clap", "jump", "spin"] if language == "en" else ["batti", "salta", "gira"]
    words = list(dict.fromkeys(
        token for token in re.findall(r"[^\W\d_]{3,}", idea.casefold())
        if token not in FILLER
    ))
    if theme == "animali_e_versi":
        animals = [w for w in words if w in ANIMAL_SOUNDS or w in {"cat", "dog", "cow", "sheep"}]
        if animals:
            return animals
    if theme == "colori_e_trasformazioni":
        colors = ["red", "yellow", "blue", "green"] if language == "en" else ["rosso", "giallo", "blu", "verde"]
        return list(dict.fromkeys([w for w in words if w in colors] + colors))
    if theme == "nanna":
        return ["star", "moon", "cloud"] if language == "en" else ["stella", "luna", "nuvola"]
    return [w[:60] for w in words[:5]] or (["star"] if language == "en" else ["stella"])


def guided_brief(
    idea: str, *, starter_id: str = "", theme: str = "", title: str = "",
    target_words: str = "", featured_characters: str = "", language: str = "it",
    duration_seconds: int = 75, age_min_months: int = 9, age_max_months: int = 48,
    bpm: int | None = None, music_direction: str = "", visual_pacing: str = "gentle",
    look_id: str = "",
) -> tuple[EpisodeCreate, str]:
    idea = " ".join(idea.split())
    starter = STARTERS.get(starter_id)
    if starter_id and not starter:
        raise ValueError("Scegli una delle tre idee disponibili oppure scrivi la tua.")
    if starter:
        idea = idea or starter.idea
        theme = theme or starter.theme
        if idea == starter.idea:
            title = title or starter.title
        target_words = target_words or (starter.words_en if language == "en" else starter.words)
        featured_characters = featured_characters or (starter.cast_en if language == "en" else starter.cast)
        look_id = look_id or starter.look
    if not 3 <= len(idea) <= 220:
        raise ValueError("Scrivi un’idea di almeno 3 e al massimo 220 caratteri.")
    if not theme:
        theme = next((name for name, defaults in FORMATS.items()
                      if re.search(rf"\b(?:{defaults.clues})\b", idea, re.I)), "storia_musicale")
    if theme not in FORMATS:
        raise ValueError("Scegli un genere musicale dall’elenco.")
    defaults = FORMATS[theme]
    low, high = FORMAT_BPM_RANGES[theme]
    if bpm is not None and not low <= bpm <= high:
        raise ValueError(f"Per {FORMAT_LABELS[theme]} imposta tra {low} e {high} BPM oppure lascia il tempo automatico.")
    if age_min_months >= age_max_months:
        raise ValueError("L’età massima deve superare l’età minima.")
    auto_title = idea[:65].rsplit(" ", 1)[0] if len(idea) > 65 else idea
    auto_title = auto_title.rstrip(" ,.!?")
    words = split_values(target_words) or infer_words(idea, theme, language)
    if any(len(w) > 100 for w in words) or len(words) > 24:
        raise ValueError("Inserisci fino a 24 parole chiave di massimo 100 caratteri ciascuna.")
    cast = split_values(featured_characters)
    if not cast:
        if theme == "animali_e_versi":
            cast = [w.capitalize() for w in words[:4]]
        cast.append("Nuvi")
    if theme == "nanna":
        look_id = look_id or "emma-starry-bedtime-v1"
    return EpisodeCreate(
        title=title.strip() or (auto_title if len(auto_title) >= 3 else idea),
        hook=idea, theme=FORMAT_LABELS[theme].lower(), target_words=words,
        featured_characters=cast, age_min_months=age_min_months, age_max_months=age_max_months,
        duration_seconds=duration_seconds, language=language, bpm=bpm if bpm is not None else defaults.bpm,
        music_direction=music_direction.strip() or defaults.direction, visual_pacing=visual_pacing,
    ), look_id or NEW_EPISODE_DEFAULT_LOOK_ID
