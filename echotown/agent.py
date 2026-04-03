from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Agent:
    agent_id: int
    name: str
    district: str
    trustfulness: float
    skepticism: float
    sociability: float
    anxiety: float
    influence: float
    distortion: float
    memory: float
    interests: list[str] = field(default_factory=list)
    heard_versions: list[str] = field(default_factory=list)
    last_heard_step: int | None = None
    rebroadcasts: int = 0

    @property
    def has_heard(self) -> bool:
        return bool(self.heard_versions)

    def remember(self, rumor_text: str, step: int, max_versions: int = 6) -> None:
        self.heard_versions.append(rumor_text)
        if len(self.heard_versions) > max_versions:
            self.heard_versions = self.heard_versions[-max_versions:]
        self.last_heard_step = step
