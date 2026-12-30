"""Select one analysis center's SINEX station coordinates for a POD arc."""
import calendar
import logging
import math
import re
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import NamedTuple

logger = logging.getLogger(__name__)


class Solution(NamedTuple):
    path: Path
    begin: datetime
    end: datetime
    epoch: datetime


def _epoch(value):
    year, day, seconds = map(int, value.split(":"))
    if year < 100:
        year += 1900 if year >= 80 else 2000
    if not 1 <= day <= 365 + calendar.isleap(year) or not 0 <= seconds <= 86400:
        raise ValueError(f"Invalid SINEX epoch: {value}")
    return datetime(year, 1, 1) + timedelta(days=day - 1, seconds=seconds)


def _shift_month(t, offset):
    year, month = divmod(t.year * 12 + t.month - 1 + offset, 12)
    return t.replace(year=year, month=month + 1,
                     day=min(t.day, calendar.monthrange(year, month + 1)[1]))


def _read_solution(path, start, sites):
    # The product prefix identifies the AC. IGS combined files have IGN in the header.
    axes = defaultdict(set)
    with path.open(encoding="ascii", errors="replace") as stream:
        header = stream.readline().split()
        if len(header) < 7 or header[0] != "%=SNX":
            raise ValueError("missing SINEX header")
        begin, end = map(_epoch, header[5:7])
        if end <= begin:
            raise ValueError("invalid solution interval")
        in_estimate = False
        for line in stream:
            if line.startswith("+SOLUTION/ESTIMATE"):
                in_estimate = True
            elif in_estimate and line.startswith("-SOLUTION/ESTIMATE"):
                break  # No need to read the covariance matrix.
            elif in_estimate and line[7:13].strip() in ("STAX", "STAY", "STAZ"):
                site = line[14:18].upper()
                if sites and site not in sites:
                    continue
                if math.isfinite(float(line[47:68])):
                    axes[site, line[19:26], line[27:39]].add(line[10])
        else:
            raise ValueError("missing or incomplete SOLUTION/ESTIMATE")
    epochs = {_epoch(key[2]) for key, values in axes.items() if len(values) == 3}
    if not epochs:
        raise ValueError("no usable station XYZ coordinates")
    nearest = min(epochs, key=lambda t: (abs(t - start), t))
    return Solution(path, begin, end, nearest)


def select_sinex(directory, start, end, ac="igs", sites=()):
    """Prefer continuous coverage. Otherwise use the closest station reference epoch."""
    ac = (ac or "").strip().lower() or "igs"
    if not re.fullmatch("[a-z0-9]{3}", ac):
        raise ValueError(f"Expected a three-character snx_ac, got {ac!r}")
    if end < start:
        raise ValueError("POD end precedes start")
    if not directory:
        raise ValueError("Missing [data] snx_dir")
    root = Path(directory)
    sites = {s.upper() for s in sites}
    lower, upper = _shift_month(start, -1), _shift_month(start, 1)
    # Support both the configured directory itself and the downloader's YYYY layout.
    folders = [root] + [root / str(y) for y in range(lower.year - 1, max(end, upper).year + 1)]
    candidates = []
    for folder in folders:
        if not folder.is_dir():
            continue
        for path in sorted(folder.iterdir()):
            name = path.name.lower()
            if not name.startswith(ac) or not name.endswith(".snx") or not path.is_file():
                continue
            try:
                candidates.append(_read_solution(path, start, sites))
            except (OSError, ValueError) as exc:
                logger.warning("Ignoring unusable SINEX %s: %s", path, exc)

    # At each boundary take the solution extending furthest, including across GPS weeks.
    cursor = start
    selected = []
    while True:
        covering = [s for s in candidates if s.begin <= cursor < s.end]
        if not covering:
            break
        best = max(covering, key=lambda s: (s.end, s.begin))
        selected.append(best.path)
        if best.end >= end:
            return selected
        cursor = best.end

    recent = [s for s in candidates if lower <= s.epoch <= upper]
    if not recent:
        raise ValueError(
            f"No usable {ac.upper()} SINEX in {root} covering {start} to {end} "
            f"or with coordinates within one calendar month of {start}"
        )
    best = min(recent, key=lambda s: (abs(s.epoch - start), s.epoch))
    logger.info("Using nearest %s SINEX %s (coordinate epoch %s, arc start %s)",
                ac.upper(), best.path, best.epoch, start)
    return [best.path]


def set_pod_sinex(xml, config, sites):
    """Set POD XML inputs from [data] snx_dir and optional [project] snx_ac."""
    if config.project_info.get("snx_files", "").strip():
        logger.warning("Ignoring legacy snx_files. Select a single [project] snx_ac instead.")
    start, end = (datetime.fromisoformat(xml.root.findtext(f"gen/{tag}").strip())
                  for tag in ("beg", "end"))
    paths = select_sinex(config.data_info.get("snx_dir"), start, end,
                         config.project_info.get("snx_ac"), sites)
    xml.set_node_text(["inputs", "snx"], " ".join(map(str, paths)))
