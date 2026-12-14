import json
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path("docs")
DATA = json.loads((ROOT / "series.json").read_text())


def test_measurements_are_reproducible_from_examples():
    worked = DATA["worked_example"]
    assert worked["attempts"] == 4
    assert worked["clusters"] == 3
    assert worked["accepted_n"] == 3
    assert worked["accepted_only"]["mae_g"] == pytest.approx(8.0)
    assert worked["all_attempts"]["mae_g"] == pytest.approx(18.5)
    assert DATA["transfer"][0] == [0, 4, 4]
    assert DATA["transfer"][35][1] == pytest.approx(42.831, abs=0.01)
    assert DATA["lids"]["0"][8][1] == pytest.approx(100 * (1 - 0.05 ** (1 / 60)))
    assert DATA["intervals"]["Bowl"][40] == [90, 80, 90, 48]
    assert DATA["intervals"]["Plate"][40][-1] == 56
    for method in DATA["capture"].values():
        p = method["accepted"] / 100
        for penalty, all_mae, conditional in method["rows"]:
            assert all_mae == pytest.approx(p * conditional + (1 - p) * penalty)


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = set()
        self.names = set()
        self.tags = set()
        self.csp = ""

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        assert not any(k.startswith("on") or k == "style" for k in a)
        if tag == "input":
            assert a.get("type") != "range", "No toy range sliders in the evaluation specification"
        if "id" in a:
            assert a["id"] not in self.names
            self.names.add(a["id"])
        if a.get("http-equiv") == "Content-Security-Policy":
            self.csp = a["content"]
        for k in ("href", "src"):
            if k in a and not a[k].startswith("#"):
                self.assets.add(a[k])


def test_site_is_self_contained():
    page = Page()
    page.feed((ROOT / "index.html").read_text())
    assert page.assets == {"plate.svg", "instrument.css", "instrument.js", "series.json"}
    assert all((ROOT / p).is_file() for p in page.assets)
    for fig_id in ("fig-transfer", "fig-lids", "fig-intervals", "fig-capture", "worked-rows"):
        assert fig_id in page.names
    for directive in (
        "default-src 'none'",
        "connect-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
    ):
        assert directive in page.csp
    assert "unsafe-" not in page.csp
    js = (ROOT / "instrument.js").read_text()
    assert set(re.findall(r'el\("([\w-]+)"\)', js)) <= page.names
    assert (ROOT / ".nojekyll").is_file()


def luminance(hex_value):
    rgb = [int(hex_value[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return sum(a * b for a, b in zip(linear, [0.2126, 0.7152, 0.0722], strict=True))


def test_both_themes_keep_text_and_focus_visible():
    css = (ROOT / "instrument.css").read_text()
    assert re.search(r"prefers-reduced-motion:\s*reduce[^}]*transition:\s*none", css)
    themes = re.findall(r":root[^{}]*\{([^}]+)\}", css)
    assert len(themes) == 2
    palette = {}
    for block in themes:
        for name, value in re.findall(r"--([\w-]+): #([0-9a-f]+);", block):
            palette[name] = luminance("".join(2 * c for c in value) if len(value) == 3 else value)
        for surface in ("paper", "panel"):
            for role in ("ink", "title", "quiet", "trace", "focus", "reference", "cursor"):
                low, high = sorted([palette[role], palette[surface]])
                assert (high + 0.05) / (low + 0.05) >= (
                    3 if role in ("focus", "reference", "cursor") else 4.5
                )
