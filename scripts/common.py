"""Shared loaders for the CR26 consolidated rules JSON."""
import json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "cr26"

def utf8_stdout():
    """Windows consoles default to cp1252; the dataset is UTF-8. Call from any script that prints rule text."""
    for s in (sys.stdout, sys.stderr):
        try: s.reconfigure(encoding="utf-8")
        except AttributeError: pass

def load(path=None):
    p = Path(path) if path else DATA / "current.json"
    with open(p, encoding="utf-8") as f:
        return json.load(f)

def version(doc):
    return doc["info"]["version"]

# Upstream-derived names become filenames, git refs, commit messages, and CI outputs. Only these shapes pass.
#   up to 2026.11.02.01: info.version is YYYY.MM.DD.NN and is the snapshot name as-is
#   from CR26.v33 (Dec 3, 2026): info.version is two digits; FedRAMP/rules README names the release
#   info.meta.baseline + ".v" + info.version, e.g. "CR26" + "33" -> "CR26.v33"
DATE_VERSION = re.compile(r"\d{4}\.\d{2}\.\d{2}\.\d{2}")
SHORT_VERSION = re.compile(r"\d{2}")
BASELINE = re.compile(r"CR\d{2}")
SNAPSHOT_NAME = re.compile(r"(?:\d{4}\.\d{2}\.\d{2}\.\d{2}|CR\d{2}\.v\d{2})(?:\.[0-9a-f]{8})?")

def release_name(doc):
    """Safe snapshot name for a dataset, or None if its version/baseline shape is unrecognized."""
    ver = doc.get("info", {}).get("version")
    if not isinstance(ver, str):
        return None
    if DATE_VERSION.fullmatch(ver):
        return ver
    base = (doc["info"].get("meta") or {}).get("baseline")
    if SHORT_VERSION.fullmatch(ver) and isinstance(base, str) and BASELINE.fullmatch(base):
        return f"{base}.v{ver}"
    return None

def snapshot_files():
    """Stored versioned snapshots (not current.json or the schema), oldest first.
    Date names sort before CRnn.vNN names, and both sort chronologically within their scheme."""
    pre = "fedramp-consolidated-rules."
    return sorted(p for p in DATA.glob(pre + "*.json")
                  if SNAPSHOT_NAME.fullmatch(p.stem[len(pre):]))

def ksis(doc):
    """Yield (id, theme, indicator) for every KSI."""
    for theme, t in doc["KSI"].items():
        for kid, ind in t["indicators"].items():
            yield kid, theme, ind

def frr_rules(doc):
    """Yield (id, process, applicability, subset, rule)."""
    for proc, p in doc["FRR"].items():
        for app, subs in p.get("data", {}).items():
            for sub, rules in subs.items():
                for rid, r in rules.items():
                    yield rid, proc, app, sub, r

def norm_ctrl(c):
    """Normalize 'AC-02 (03)', 'ac-2.3', 'AC-2(3)' -> 'ac-2.3'."""
    c = c.strip().lower().replace(" (", ".").replace("(", ".").replace(")", "")
    c = re.sub(r"-0(\d)", r"-\1", c)
    c = re.sub(r"\.0(\d)", r".\1", c)
    return c

def class_statement(ind, cls="c"):
    if "varies_by_class" in ind:
        return ind["varies_by_class"].get(cls, {}).get("statement")
    return ind.get("statement")
