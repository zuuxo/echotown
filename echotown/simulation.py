from __future__ import annotations

import argparse
import random
from collections import Counter
from dataclasses import asdict

from .city import City
from .config import SimulationConfig
from .rumor import Rumor
from .utils import clamp, mutate_text, save_json, weighted_bool
from .visualization import plot_city


class EchoTownSimulation:
    def __init__(self, config: SimulationConfig, initial_rumor: str) -> None:
        self.config = config
        self.rng = random.Random(config.seed)
        self.city = City(config, self.rng)
        self.initial_rumor = initial_rumor
        self.log: list[dict] = []
        self.active_variants: Counter[str] = Counter()
        self.heard_agents: set[int] = set()
        self.panic_score: float = 0.0
        self.rumor: Rumor | None = None
        self.sources: list[int] = []

    def seed_rumor(self) -> None:
        self.sources = self.rng.sample(list(self.city.agents), k=self.config.initial_sources)
        origin = self.sources[0]
        self.rumor = Rumor(
            text=self.initial_rumor,
            origin_agent_id=origin,
            credibility=self.rng.uniform(0.35, 0.7),
            emotional_charge=self.rng.uniform(0.4, 0.8),
        )
        self.rumor.add_variant(self.initial_rumor)
        self.active_variants[self.initial_rumor] += len(self.sources)

        for source_id in self.sources:
            source = self.city.agents[source_id]
            source.remember(self.initial_rumor, step=0)
            self.heard_agents.add(source_id)
            self.log.append(
                {
                    "step": 0,
                    "type": "seed",
                    "from": source.name,
                    "agent_id": source_id,
                    "text": self.initial_rumor,
                }
            )

    def run(self) -> dict:
        if self.rumor is None:
            self.seed_rumor()

        for step in range(1, self.config.steps + 1):
            self._run_step(step)
            if self.rumor and self.rumor.current_strength <= 0.02:
                break

        return self.summary()

    def _run_step(self, step: int) -> None:
        assert self.rumor is not None
        transmissions: list[tuple[int, int, str]] = []

        broadcasters = [
            agent for agent in self.city.agents.values()
            if agent.has_heard and self._will_broadcast(agent, step)
        ]

        self.rng.shuffle(broadcasters)

        for agent in broadcasters:
            neighbors = self.city.neighbors(agent.agent_id)
            if not neighbors:
                continue

            speak_count = max(1, int(len(neighbors) * agent.sociability * self.rng.uniform(0.1, 0.4)))
            targets = self.rng.sample(neighbors, k=min(len(neighbors), speak_count))

            base_variant = agent.heard_versions[-1]
            variant = self._maybe_mutate(agent, base_variant)

            if variant != base_variant:
                self.rumor.add_variant(variant)
                self.active_variants[variant] += 1

            for target_id in targets:
                if self._accept_rumor(agent.agent_id, target_id, variant):
                    transmissions.append((agent.agent_id, target_id, variant))
                    agent.rebroadcasts += 1

        for from_id, to_id, variant in transmissions:
            receiver = self.city.agents[to_id]
            receiver.remember(variant, step=step)
            self.heard_agents.add(to_id)
            self.active_variants[variant] += 1
            delta_panic = self._panic_delta(receiver, variant)
            self.panic_score += delta_panic
            self.log.append(
                {
                    "step": step,
                    "type": "share",
                    "from": self.city.agents[from_id].name,
                    "to": receiver.name,
                    "from_id": from_id,
                    "to_id": to_id,
                    "text": variant,
                    "panic_delta": round(delta_panic, 4),
                }
            )

        self.rumor.weaken(self.config.rumor_strength_decay + len(transmissions) * 0.0004)
        self._decay_memories(step)

    def _will_broadcast(self, agent, step: int) -> bool:
        freshness_bonus = 0.2 if agent.last_heard_step is not None and step - agent.last_heard_step <= 2 else 0.0
        chance = (
            self.config.rebroadcast_chance * 0.55
            + agent.sociability * 0.25
            + agent.anxiety * 0.15
            + agent.influence * 0.1
            + freshness_bonus
        )
        return weighted_bool(chance, self.rng)

    def _maybe_mutate(self, agent, text: str) -> str:
        mutation_chance = self.config.mutation_rate + agent.distortion * 0.35 + agent.anxiety * 0.1
        if weighted_bool(mutation_chance, self.rng):
            return mutate_text(text, self.rng)
        return text

    def _accept_rumor(self, from_id: int, to_id: int, text: str) -> bool:
        sender = self.city.agents[from_id]
        receiver = self.city.agents[to_id]
        novelty_bonus = 0.15 if text not in receiver.heard_versions else -0.18
        local_bonus = 0.1 if sender.district == receiver.district else 0.0
        influence_bonus = sender.influence * 0.2
        anxiety_bonus = receiver.anxiety * 0.15
        skepticism_penalty = receiver.skepticism * 0.25
        trust_bonus = receiver.trustfulness * 0.25

        probability = 0.18 + novelty_bonus + local_bonus + influence_bonus + anxiety_bonus + trust_bonus - skepticism_penalty
        return weighted_bool(probability, self.rng)

    def _panic_delta(self, receiver, text: str) -> float:
        alarming_words = ["dangerous", "urgent", "shocking", "panic", "secret", "forbidden", "explosive"]
        text_lower = text.lower()
        signal = sum(1 for word in alarming_words if word in text_lower) / max(1, len(alarming_words))
        return (receiver.anxiety * 0.7 + signal * 0.8) * self.config.panic_sensitivity

    def _decay_memories(self, step: int) -> None:
        for agent in self.city.agents.values():
            if not agent.has_heard or agent.last_heard_step is None:
                continue
            age = step - agent.last_heard_step
            forgetting_chance = clamp(age * self.config.retention_decay * (1 - agent.memory))
            if weighted_bool(forgetting_chance, self.rng) and agent.heard_versions:
                forgotten = agent.heard_versions.pop(0)
                self.log.append(
                    {
                        "step": step,
                        "type": "forget",
                        "agent": agent.name,
                        "agent_id": agent.agent_id,
                        "text": forgotten,
                    }
                )

    def summary(self) -> dict:
        top_spreaders = sorted(
            self.city.agents.values(),
            key=lambda a: a.rebroadcasts,
            reverse=True,
        )[:10]
        district_heard = Counter(self.city.agents[i].district for i in self.heard_agents)
        unique_variants = len(set(self.active_variants))

        return {
            "config": asdict(self.config),
            "initial_rumor": self.initial_rumor,
            "sources": [self.city.agents[s].name for s in self.sources],
            "population": self.config.population,
            "heard_count": len(self.heard_agents),
            "heard_ratio": round(len(self.heard_agents) / self.config.population, 4),
            "panic_score": round(self.panic_score, 3),
            "unique_variants": unique_variants,
            "top_variants": self.active_variants.most_common(10),
            "district_heard": dict(district_heard),
            "top_spreaders": [
                {
                    "name": a.name,
                    "district": a.district,
                    "rebroadcasts": a.rebroadcasts,
                    "influence": round(a.influence, 3),
                }
                for a in top_spreaders
            ],
            "log_length": len(self.log),
            "log": self.log,
        }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="EchoTown rumor simulation")
    parser.add_argument("--population", type=int, default=300, help="Population size")
    parser.add_argument("--steps", type=int, default=20, help="Simulation steps")
    parser.add_argument("--degree", type=int, default=8, help="Average degree of social graph")
    parser.add_argument("--districts", type=int, default=6, help="District count")
    parser.add_argument("--seed", type=int, default=None, help="Random seed")
    parser.add_argument("--sources", type=int, default=1, help="Initial rumor sources")
    parser.add_argument("--rumor", type=str, required=True, help="Initial rumor text")
    parser.add_argument("--export", type=str, default=None, help="Path to export JSON summary")
    parser.add_argument("--plot", action="store_true", help="Plot the town graph after simulation")
    return parser



def print_summary(summary: dict) -> None:
    print("=" * 60)
    print("ECHOTOWN SIMULATION RESULT")
    print("=" * 60)
    print(f"Initial rumor: {summary['initial_rumor']}")
    print(f"Sources: {', '.join(summary['sources'])}")
    print(f"Population: {summary['population']}")
    print(f"Heard: {summary['heard_count']} ({summary['heard_ratio'] * 100:.1f}%)")
    print(f"Panic score: {summary['panic_score']}")
    print(f"Unique variants: {summary['unique_variants']}")
    print("\nTop rumor variants:")
    for text, count in summary["top_variants"][:5]:
        print(f"  - {count:>3}x | {text}")

    print("\nTop spreaders:")
    for spreader in summary["top_spreaders"][:5]:
        print(
            f"  - {spreader['name']} ({spreader['district']}), "
            f"rebroadcasts={spreader['rebroadcasts']}, influence={spreader['influence']}"
        )

    print("\nCoverage by district:")
    for district, count in summary["district_heard"].items():
        print(f"  - {district}: {count}")

    print(f"\nEvent log length: {summary['log_length']}")



def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    config = SimulationConfig(
        population=args.population,
        steps=args.steps,
        average_degree=args.degree,
        district_count=args.districts,
        initial_sources=args.sources,
        seed=args.seed,
    )

    simulation = EchoTownSimulation(config=config, initial_rumor=args.rumor)
    summary = simulation.run()
    print_summary(summary)

    if args.export:
        save_json(summary, args.export)
        print(f"\nSaved summary to: {args.export}")

    if args.plot:
        plot_city(simulation.city, infected=simulation.heard_agents, title="EchoTown rumor spread")


if __name__ == "__main__":
    main()
