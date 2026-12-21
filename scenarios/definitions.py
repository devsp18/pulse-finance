"""Three named market scenarios, each a documented set of lever changes from base.

A scenario never edits segment drivers directly; it only sets Levers, so the
base case stays the single source of truth and every scenario is an
explainable delta from it. Rationale for each delta is in MODEL_METHODOLOGY.md.
"""

from __future__ import annotations

from dataclasses import dataclass

from model.drivers import Levers, ModelInputs
from model.engine import ModelResult, run_model


@dataclass(frozen=True)
class Scenario:
    key: str
    name: str
    narrative: str
    levers: Levers


SCENARIOS: tuple[Scenario, ...] = (
    Scenario(
        key="base",
        name="Base",
        narrative="Current pricing holds, volume grows with existing merchants, costs track today's run-rate.",
        levers=Levers(),
    ),
    Scenario(
        key="upside",
        name="Upside",
        narrative=(
            "Stronger consumer spend and better go-to-market: same-store transactions grow 0.15 pt/month "
            "faster, gross merchant adds rise 15%, churn falls 15%, and network-fee renegotiation trims "
            "processing cost 2%. List pricing is unchanged."
        ),
        levers=Levers(
            txn_growth_add=0.0015,
            gross_adds_mult=1.15,
            churn_mult=0.85,
            processing_cost_mult=0.98,
        ),
    ),
    Scenario(
        key="downside",
        name="Downside",
        narrative=(
            "Competitive repricing and a softer macro: effective pricing falls 3%, same-store transactions "
            "grow 0.20 pt/month slower, gross adds fall 15%, churn rises 25%, fraud losses rise 30% and "
            "card-network fee increases lift processing cost 2%."
        ),
        levers=Levers(
            price_mult=0.97,
            txn_growth_add=-0.0020,
            gross_adds_mult=0.85,
            churn_mult=1.25,
            fraud_mult=1.30,
            processing_cost_mult=1.02,
        ),
    ),
)

SCENARIO_BY_KEY: dict[str, Scenario] = {s.key: s for s in SCENARIOS}


def run_scenario(key: str, base_inputs: ModelInputs | None = None) -> ModelResult:
    inputs = base_inputs or ModelInputs()
    return run_model(inputs.with_levers(SCENARIO_BY_KEY[key].levers))


def run_all_scenarios(base_inputs: ModelInputs | None = None) -> dict[str, ModelResult]:
    return {s.key: run_scenario(s.key, base_inputs) for s in SCENARIOS}
