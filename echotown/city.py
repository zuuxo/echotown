from __future__ import annotations

import random
from collections import defaultdict

import networkx as nx

from .agent import Agent
from .config import SimulationConfig
from .names import FIRST_NAMES, INTERESTS, LAST_NAMES, TRAITS
from .utils import clamp


DISTRICT_NAMES = [
    "North End",
    "Old Town",
    "Riverside",
    "Hill Quarter",
    "Glass Market",
    "South Gate",
    "Harbor",
    "Foundry",
]


class City:
    def __init__(self, config: SimulationConfig, rng: random.Random) -> None:
        self.config = config
        self.rng = rng
        self.districts = DISTRICT_NAMES[: config.district_count]
        self.graph = nx.Graph()
        self.agents: dict[int, Agent] = {}
        self._build()

    def _build(self) -> None:
        self._create_agents()
        self._create_social_graph()

    def _create_agents(self) -> None:
        used_names: set[str] = set()
        for agent_id in range(self.config.population):
            name = self._unique_name(used_names)
            district = self.rng.choice(self.districts)
            trait = self.rng.choice(TRAITS)

            trustfulness = self.rng.uniform(0.15, 0.95)
            skepticism = 1.0 - trustfulness * self.rng.uniform(0.6, 1.0)
            sociability = self.rng.uniform(0.2, 1.0)
            anxiety = self.rng.uniform(0.1, 0.95)
            influence = self.rng.uniform(0.05, 0.95)
            distortion = self.rng.uniform(0.0, 0.8)
            memory = self.rng.uniform(0.35, 0.98)

            if trait == "skeptical":
                skepticism = clamp(skepticism + 0.2)
                trustfulness = clamp(trustfulness - 0.15)
            elif trait == "dramatic":
                anxiety = clamp(anxiety + 0.2)
                distortion = clamp(distortion + 0.2)
            elif trait == "calm":
                anxiety = clamp(anxiety - 0.2)
            elif trait == "social":
                sociability = clamp(sociability + 0.2)
            elif trait == "influential":
                influence = clamp(influence + 0.25)
            elif trait == "paranoid":
                anxiety = clamp(anxiety + 0.15)
                trustfulness = clamp(trustfulness + 0.05)

            interests = self.rng.sample(INTERESTS, k=self.rng.randint(2, 5))

            agent = Agent(
                agent_id=agent_id,
                name=name,
                district=district,
                trustfulness=trustfulness,
                skepticism=skepticism,
                sociability=sociability,
                anxiety=anxiety,
                influence=influence,
                distortion=distortion,
                memory=memory,
                interests=interests,
            )
            self.agents[agent_id] = agent
            self.graph.add_node(agent_id, district=district, name=name)

    def _unique_name(self, used_names: set[str]) -> str:
        while True:
            name = f"{self.rng.choice(FIRST_NAMES)} {self.rng.choice(LAST_NAMES)}"
            if name not in used_names:
                used_names.add(name)
                return name

    def _create_social_graph(self) -> None:
        district_members: dict[str, list[int]] = defaultdict(list)
        for agent_id, agent in self.agents.items():
            district_members[agent.district].append(agent_id)

        # Stronger local ties inside districts.
        for members in district_members.values():
            for a in members:
                targets = self.rng.sample(members, k=min(len(members), self.rng.randint(2, 6)))
                for b in targets:
                    if a != b:
                        self.graph.add_edge(a, b)

        # Random cross-district ties.
        all_ids = list(self.agents)
        desired_edges = self.config.population * self.config.average_degree // 2
        while self.graph.number_of_edges() < desired_edges:
            a, b = self.rng.sample(all_ids, 2)
            self.graph.add_edge(a, b)

        # Make a few hub residents for more interesting spread.
        hubs = self.rng.sample(all_ids, k=max(2, self.config.population // 40))
        for hub in hubs:
            extra_links = self.rng.sample(all_ids, k=min(len(all_ids), self.rng.randint(10, 25)))
            for other in extra_links:
                if hub != other:
                    self.graph.add_edge(hub, other)
                    self.agents[hub].influence = clamp(self.agents[hub].influence + 0.05)

    def neighbors(self, agent_id: int) -> list[int]:
        return list(self.graph.neighbors(agent_id))
