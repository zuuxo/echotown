from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def weighted_bool(probability: float, rng: random.Random) -> bool:
    return rng.random() < clamp(probability)


ADJECTIVES = [
    "strange", "secret", "urgent", "hidden", "unconfirmed", "shocking", "odd", "dangerous",
    "suspicious", "massive", "quiet", "forbidden", "rare", "weird", "explosive",
]

INTENSIFIERS = [
    "maybe", "definitely", "reportedly", "allegedly", "apparently", "everyone says", "sources claim",
]

TWISTS = [
    "near the river", "downtown", "in the north district", "last night", "this morning",
    "according to a friend", "according to city workers", "according to a leaked message",
    "and nobody is explaining it", "and people are starting to panic",
]


def mutate_text(text: str, rng: random.Random) -> str:
    words = text.split()
    if not words:
        return text

    mode = rng.choice(["insert_adj", "insert_intensifier", "append_twist", "replace_word", "trim"])

    if mode == "insert_adj" and len(words) >= 2:
        idx = rng.randrange(0, len(words))
        words.insert(idx, rng.choice(ADJECTIVES))
        return " ".join(words)

    if mode == "insert_intensifier":
        return f"{rng.choice(INTENSIFIERS).capitalize()}, {text}"

    if mode == "append_twist":
        return f"{text} {rng.choice(TWISTS)}"

    if mode == "replace_word" and words:
        idx = rng.randrange(0, len(words))
        words[idx] = rng.choice(ADJECTIVES)
        return " ".join(words)

    if mode == "trim" and len(words) > 4:
        start = rng.randrange(0, 2)
        end = len(words) - rng.randrange(0, 2)
        return " ".join(words[start:end])

    return text


def save_json(data: dict[str, Any], path: str | Path) -> None:
    path = Path(path)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
