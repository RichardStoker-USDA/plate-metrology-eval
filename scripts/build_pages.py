"""Generate deterministic analytical curves and worked ledger outputs for docs/."""

import argparse
import json
import shutil
from math import cos, radians
from pathlib import Path
from statistics import fmean

from plate_metrology_eval import (
    Attempt,
    Observation,
    Portion,
    mondrian,
    opaque_upper,
    score,
)
from plate_metrology_eval.__main__ import read_row
from plate_metrology_eval.physics import vertical_height

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "docs"
ASSETS = {"index.html", "instrument.css", "instrument.js", "series.json", "plate.svg", ".nojekyll"}


def worked_example():
    raw = json.loads((ROOT / "examples" / "attempts.json").read_text(encoding="utf-8"))
    attempts = [read_row(row) for row in raw]
    result = score(attempts, draws=1000, seed=41)
    return {
        "source": "examples/attempts.json",
        "attempts": result.attempts,
        "clusters": len({a.cluster for a in attempts}),
        "accepted_n": result.accepted,
        "coverage": round(result.accepted / result.attempts, 4),
        "accepted_only": {
            "mae_g": round(result.accepted_only.mae_g.value, 4),
            "mae_g_ci": [
                round(result.accepted_only.mae_g.lower, 4)
                if result.accepted_only.mae_g.lower is not None
                else None,
                round(result.accepted_only.mae_g.upper, 4)
                if result.accepted_only.mae_g.upper is not None
                else None,
            ],
            "bias_g": round(result.accepted_only.bias_g.value, 4),
            "mae_kcal": round(result.accepted_only.mae_kcal.value, 4),
        },
        "all_attempts": {
            "mae_g": round(result.all_attempts.mae_g.value, 4),
            "mae_g_ci": [
                round(result.all_attempts.mae_g.lower, 4)
                if result.all_attempts.mae_g.lower is not None
                else None,
                round(result.all_attempts.mae_g.upper, 4)
                if result.all_attempts.mae_g.upper is not None
                else None,
            ],
            "bias_g": round(result.all_attempts.bias_g.value, 4),
            "mae_kcal": round(result.all_attempts.mae_kcal.value, 4),
        },
    }


def transfer():
    # 48 columns, density 1 g/mL, footprint 100 cm^2; deterministic geometric projection check.
    rows = []
    for tilt in range(56):
        hand = []
        corrected = []
        for i in range(48):
            truth = 100 + 4 * i
            ray = (truth / 100) / cos(radians(tilt))
            noise = 4 * (-1) ** i
            hand.append(abs(100 * ray + noise - truth))
            corrected.append(abs(100 * vertical_height(ray, tilt) + noise - truth))
        rows.append([tilt, round(fmean(hand), 6), round(fmean(corrected), 6)])
    return rows


def lids():
    return {
        str(k): [
            [n, round(100 * opaque_upper(k, n), 6), round(100 * k / n, 6)]
            for n in range(20, 301, 5)
        ]
        for k in range(3)
    }


def intervals():
    groups = {"Plate": 1, "Bowl": 2}
    cal = []
    test = []
    for group, scale in groups.items():
        for i in range(99):
            error = scale * ((37 * i) % 99 + 1) / 4
            cal.append(Observation(f"{group}-c{i}", group, 200, 200 + error))
        for i in range(60):
            error = scale * ((13 * i) % 60 + 1) * 0.4 + (6 if group == "Bowl" else 0)
            test.append(Observation(f"{group}-t{i}", group, 200, 200 + error))
    output = {group: [] for group in groups}
    for target in range(50, 100):
        for group, v in mondrian(cal, test, target=target / 100).items():
            output[group].append(
                [v.mean_width, round(100 * v.coverage, 6), target, round(v.test_n * v.coverage)]
            )
    return output


def capture():
    result = {}
    for label, seconds, accepted, loss in [
        ("Photo", 2, 60, 12),
        ("Two views", 7, 85, 14),
        ("Sweep", 16, 95, 9),
        ("Depth", 5, 75, 7),
    ]:
        rows = []
        for penalty in range(0, 121, 5):
            attempts = [
                Attempt(
                    str(i),
                    str(i),
                    Portion(200, 300),
                    Portion(200 + loss, 300) if i < accepted else None,
                    Portion(200 + penalty, 300) if i >= accepted else None,
                )
                for i in range(100)
            ]
            s = score(attempts, draws=100)
            rows.append([penalty, s.all_attempts.mae_g.value, s.accepted_only.mae_g.value])
        result[label] = {"seconds": seconds, "accepted": accepted, "rows": rows}
    return result


def dataset():
    return {
        "worked_example": worked_example(),
        "transfer": transfer(),
        "lids": lids(),
        "intervals": intervals(),
        "capture": capture(),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    body = json.dumps(dataset(), allow_nan=False, separators=(",", ":")) + "\n"
    if args.check:
        if (SITE / "series.json").read_text() != body:
            parser.error("series.json differs from the reference calculation")
    else:
        (SITE / "series.json").write_text(body)
    if {p.name for p in SITE.iterdir()} != ASSETS or any(
        p.is_symlink() or not p.is_file() for p in SITE.iterdir()
    ):
        parser.error("check the static file list")
    if args.output:
        args.output.mkdir(exist_ok=True, parents=True)
        if any(args.output.iterdir()):
            parser.error("choose an empty output directory")
        for name in sorted(ASSETS):
            shutil.copyfile(SITE / name, args.output / name)
    print(f"Verified {len(ASSETS)} static files and analytical reference report.")


if __name__ == "__main__":
    main()
