"""Lightweight matplotlib doubles and fixture helpers for graph unit tests."""
from __future__ import annotations

import csv
import json
import pathlib


class FakeSpine:
    def __init__(self):
        self.visible = True

    def set_visible(self, flag: bool):
        self.visible = flag


class FakeAxisGrid:
    def grid(self, *args, **kwargs):
        pass


class FakeAxes:
    """Minimal matplotlib Axes stand-in for deterministic render tests."""

    def __init__(self):
        self.bars, self.scatters, self.annotations, self.texts = [], [], [], []
        self.xticks = self.yticks = self.xlim = self.ylim = None
        self.title = ""
        self.spines = {s: FakeSpine() for s in ("top", "right", "left", "bottom")}
        self.xaxis, self.yaxis = FakeAxisGrid(), FakeAxisGrid()

    def bar(self, xs, ys, **kwargs):
        self.bars.append((list(xs), list(ys), kwargs))

    def scatter(self, xs, ys, **kwargs):
        self.scatters.append((list(xs), list(ys), kwargs))

    def annotate(self, text, xy, **kwargs):
        self.annotations.append((text, xy, kwargs))

    def text(self, x, y, s, **kwargs):
        self.texts.append((x, y, s, kwargs))

    def axvline(self, x, **kwargs):
        pass

    def set_xticks(self, ticks, labels=None, **kwargs):
        self.xticks = (list(ticks), list(labels) if labels is not None else None)

    def set_yticks(self, ticks, labels=None, **kwargs):
        self.yticks = (list(ticks), list(labels) if labels is not None else None)

    def set_xlim(self, lo, hi):
        self.xlim = (lo, hi)

    def set_ylim(self, lo, hi):
        self.ylim = (lo, hi)

    def set_xlabel(self, label):
        pass

    def set_ylabel(self, label):
        pass

    def set_axisbelow(self, flag):
        pass

    def legend(self, **kwargs):
        pass

    def set_title(self, title, **kwargs):
        self.title = title


class FakeFigure:
    def __init__(self):
        self.saved_paths = []
        self.suptitle_text = ""

    def suptitle(self, text, **kwargs):
        self.suptitle_text = text

    def tight_layout(self, **kwargs):
        pass

    def savefig(self, path, **kwargs):
        self.saved_paths.append(path)
        pathlib.Path(path).write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNG")


class FakePlt:
    def __init__(self):
        self.rcParams = {}
        self.fig, self.a1, self.a2 = FakeFigure(), FakeAxes(), FakeAxes()
        self.closed = []

    def subplots(self, *args, **kwargs):
        return self.fig, (self.a1, self.a2)

    def close(self, fig):
        self.closed.append(fig)


def write_synthetic_game(root: pathlib.Path, rows: list[dict], score_files: dict[str, dict]):
    turns_dir = root / "agent-a" / "turns"
    turns_dir.mkdir(parents=True, exist_ok=True)
    fields = ["round", "faker", "detector", "N", "caught",
              "half", "missed", "fp", "score", "appeal"]
    with (root / "scoreboard.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    for fname, payload in score_files.items():
        (turns_dir / fname).write_text(json.dumps(payload), encoding="utf-8")
