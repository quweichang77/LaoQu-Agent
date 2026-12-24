"""Genetic-algorithm parameter evolution constrained by the Iron Law."""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import Callable

from .config import TradingConfig


@dataclass(frozen=True)
class Genome:
    stop_loss_pct: float
    position_pct: float
    expected_edge_bias: float
    confidence_bias: float

    def as_dict(self) -> dict[str, float]:
        return {
            "stop_loss_pct": round(self.stop_loss_pct, 4),
            "position_pct": round(self.position_pct, 4),
            "expected_edge_bias": round(self.expected_edge_bias, 5),
            "confidence_bias": round(self.confidence_bias, 4),
        }


class GeneticOptimizer:
    """Small, reproducible GA over paper-trading fitness only."""

    def __init__(self, config: TradingConfig, fitness_fn: Callable[[Genome], float]) -> None:
        self.config = config
        self.fitness_fn = fitness_fn
        self.rng = random.Random(config.seed)

    def _random_genome(self) -> Genome:
        c = self.config
        return Genome(
            stop_loss_pct=round(self.rng.uniform(c.min_stop_loss_pct, 0.10), 4),
            position_pct=round(self.rng.uniform(0.01, c.max_position_pct), 4),
            expected_edge_bias=round(self.rng.uniform(-0.002, 0.003), 5),
            confidence_bias=round(self.rng.uniform(-0.05, 0.10), 4),
        )

    def _crossover(self, a: Genome, b: Genome) -> Genome:
        pick = lambda x, y: x if self.rng.random() < 0.5 else y
        return Genome(
            stop_loss_pct=pick(a.stop_loss_pct, b.stop_loss_pct),
            position_pct=pick(a.position_pct, b.position_pct),
            expected_edge_bias=pick(a.expected_edge_bias, b.expected_edge_bias),
            confidence_bias=pick(a.confidence_bias, b.confidence_bias),
        )

    def _mutate(self, g: Genome) -> Genome:
        c = self.config
        return Genome(
            stop_loss_pct=min(
                0.10, max(c.min_stop_loss_pct, g.stop_loss_pct + self.rng.gauss(0, 0.005))
            ),
            position_pct=min(
                c.max_position_pct, max(0.01, g.position_pct + self.rng.gauss(0, 0.01))
            ),
            expected_edge_bias=max(-0.005, min(0.005, g.expected_edge_bias + self.rng.gauss(0, 0.0005))),
            confidence_bias=max(-0.10, min(0.15, g.confidence_bias + self.rng.gauss(0, 0.02))),
        )

    def evolve(
        self, generations: int = 5, population_size: int = 12, elites: int = 3
    ) -> tuple[Genome, float, list[float]]:
        population = [self._random_genome() for _ in range(population_size)]
        history: list[float] = []
        best_genome = population[0]
        best_score = float("-inf")

        for _ in range(generations):
            scored = sorted(
                ((self.fitness_fn(g), g) for g in population),
                key=lambda pair: pair[0],
                reverse=True,
            )
            generation_best, generation_genome = scored[0]
            history.append(round(generation_best, 6))
            if generation_best > best_score:
                best_score, best_genome = generation_best, generation_genome

            parents = [g for _, g in scored[:elites]]
            children = []
            while len(children) < population_size - elites:
                a, b = self.rng.sample(parents, 2)
                children.append(self._mutate(self._crossover(a, b)))
            population = parents + children

        return best_genome, round(best_score, 6), history
