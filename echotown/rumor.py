from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Rumor:
    text: str
    origin_agent_id: int
    current_strength: float = 1.0
    credibility: float = 0.5
    emotional_charge: float = 0.5
    history: list[str] = field(default_factory=list)

    def add_variant(self, text: str) -> None:
        self.history.append(text)

    def weaken(self, amount: float) -> None:
        self.current_strength = max(0.0, self.current_strength - amount)
