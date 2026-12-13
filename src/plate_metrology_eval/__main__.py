"""Read an attempt ledger and emit aggregate statistics only."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .metrics import Attempt, Portion, score


def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("duplicate key")
    return row


def read_row(row: object) -> Attempt:
    if not isinstance(row, dict) or set(row) not in (
        {"key", "cluster", "truth", "estimate"},
        {"key", "cluster", "truth", "fallback"},
    ):
        raise ValueError("unexpected fields")
    return Attempt(
        row["key"],
        row["cluster"],
        Portion(**row["truth"]),
        Portion(**row["estimate"]) if "estimate" in row else None,
        Portion(**row["fallback"]) if "fallback" in row else None,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--draws", type=int, default=4000)
    parser.add_argument("--level", type=float, default=0.95)
    args = parser.parse_args()
    try:
        data = json.loads(args.ledger.read_text(encoding="utf-8"), object_pairs_hook=unique)
        if not isinstance(data, list):
            raise ValueError("expected list")
        result = score(map(read_row, data), level=args.level, draws=args.draws, seed=args.seed)
        print(
            json.dumps(
                {"level": args.level, "seed": args.seed, "draws": args.draws, **asdict(result)},
                allow_nan=False,
                indent=2,
            )
        )
    except (OSError, TypeError, ValueError, OverflowError):
        parser.error("Check the UTF-8 ledger, unique attempt keys, portions and sampling options.")


if __name__ == "__main__":
    main()
