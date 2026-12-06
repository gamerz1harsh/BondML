"""JSON command-line interface; outputs stable machine-readable results."""

import argparse
from dataclasses import asdict
from datetime import date
import json
import math
from pathlib import Path
import sys

from .models import Bond, Curve
from .pricing import price_bond


def run(input_path: Path) -> list[dict]:
    payload = json.loads(input_path.read_text(encoding="utf-8"))
    curve_doc = payload["curve"]
    as_of = date.fromisoformat(curve_doc["as_of"])
    if "par_yields_percent" in curve_doc:
        yields = tuple(y / 100.0 for y in curve_doc["par_yields_percent"])
        curve = Curve.from_par_yields(tuple(curve_doc["tenors_years"]), yields, as_of,
                                      curve_doc.get("coupon_frequency", 2))
    else:
        curve = Curve(tuple(curve_doc["tenors_years"]), tuple(curve_doc["zero_rates"]), as_of)
    settlement = date.fromisoformat(payload["settlement_date"])
    output = []
    seen_ids = set()
    for doc in payload["bonds"]:
        bond = Bond(doc["bond_id"], date.fromisoformat(doc["issue_date"]),
                    date.fromisoformat(doc["maturity_date"]), doc["coupon_rate"],
                    doc.get("frequency", 2), doc.get("face", 100.0),
                    doc.get("day_count", "ACT/ACT-ICMA"),
                    doc.get("business_day", "following"))
        if bond.bond_id in seen_ids:
            raise ValueError(f"duplicate bond_id: {bond.bond_id}")
        seen_ids.add(bond.bond_id)
        priced = price_bond(bond, settlement, curve, doc.get("spread", 0.0))
        row = {key: (value.isoformat() if isinstance(value, date) else value)
               for key, value in asdict(priced).items()}
        from .elasticity import demand_quantity
        row["demand_quantity_after_2pct_price_move"] = demand_quantity(
            doc.get("base_quantity", 1000), -0.02, doc.get("elasticity", -1.0))
        output.append(row)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description="Price fixed-rate bonds from a zero curve")
    parser.add_argument("input", nargs="?", default="sample_data/evaluation.json")
    args = parser.parse_args()
    try:
        print(json.dumps(run(Path(args.input)), indent=2, sort_keys=True))
    except (ValueError, KeyError, OSError, json.JSONDecodeError) as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        raise SystemExit(2)


if __name__ == "__main__":
    main()

