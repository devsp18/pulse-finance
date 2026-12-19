"""
PULSE — scenario analysis (base / upside / downside).

Each scenario is computed independently through the full 3-year
driver-based model (build_model.build_company_model), using the explicit
assumption deltas documented in business_assumptions.SCENARIO_DELTAS — not
a flat multiplier applied to the base case's output.

Run directly to regenerate data/scenarios.json:
    python3 model/scenarios.py
"""

from __future__ import annotations

import json
from pathlib import Path

from build_model import build_company_model, summarize_annual
from business_assumptions import SCENARIO_DELTAS

DATA_DIR = Path(__file__).parent.parent / "data"


def build_all_scenarios() -> dict:
    results = {}
    for scenario_name in ("base", "upside", "downside"):
        model = build_company_model(scenario_name)
        annual = summarize_annual(model["company_months"])
        results[scenario_name] = {
            "scenario": scenario_name,
            "description": SCENARIO_DELTAS[scenario_name]["description"],
            "assumption_deltas": {
                k: v for k, v in SCENARIO_DELTAS[scenario_name].items() if k != "description"
            },
            "annual_summary": annual,
            "company_months": model["company_months"],
            "segments_year3": {
                seg_key: {
                    "label": seg["label"],
                    "take_rate": seg["take_rate"],
                    "processing_cost_rate": seg["processing_cost_rate"],
                    "volume_growth_rate": seg["volume_growth_rate"],
                    "churn_rate": seg["churn_rate"],
                    "year3_volume": sum(mm["volume"] for mm in seg["months"][24:36]),
                    "year3_revenue": sum(mm["revenue"] for mm in seg["months"][24:36]),
                    "year3_contribution_margin": sum(mm["contribution_margin"] for mm in seg["months"][24:36]),
                }
                for seg_key, seg in model["segments"].items()
            },
        }
    return results


def main():
    DATA_DIR.mkdir(exist_ok=True)
    scenarios = build_all_scenarios()

    out_path = DATA_DIR / "scenarios.json"
    with open(out_path, "w") as f:
        json.dump(scenarios, f, indent=2)

    print(f"Wrote {out_path}")
    for name, s in scenarios.items():
        y3 = s["annual_summary"][2]
        print(
            f"{name:>9}: Y3 revenue ${y3['total_revenue']:,.0f}, "
            f"Y3 contribution margin ${y3['total_contribution_margin']:,.0f}, "
            f"Y3 contribution profit ${y3['contribution_profit']:,.0f}"
        )


if __name__ == "__main__":
    main()
