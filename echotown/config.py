from dataclasses import dataclass


@dataclass(slots=True)
class SimulationConfig:
    population: int = 300
    steps: int = 20
    average_degree: int = 8
    initial_sources: int = 1
    mutation_rate: float = 0.22
    rebroadcast_chance: float = 0.35
    panic_sensitivity: float = 1.0
    retention_decay: float = 0.04
    rumor_strength_decay: float = 0.03
    district_count: int = 6
    seed: int | None = None
