"""Versioned, opt-in historical scope for documentary exports only."""
from pathlib import PurePosixPath
import re

POLICY = "koa.doc-server.document-scope.v1"
_RUN = re.compile(r"^run_\d{8}_\d{6}(?:$|_)", re.I)


def historical_option(request: dict) -> bool:
    value = request.get("include_history", False)
    if type(value) is not bool:
        raise ValueError("Invalid include_history option (expected boolean)")
    return value


def directory_reason(relative: str) -> str | None:
    parts = tuple(x.casefold() for x in PurePosixPath(relative).parts)
    if parts[:3] == ("docs", "publications", "releases"):
        return "GENERATED_PUBLICATION_HISTORY"
    # Only raw/detail subtrees inside dated diagnostic runs; keep summary and
    # AI_READY, and ordinary architecture/test documentation elsewhere.
    if any(_RUN.match(x) for x in parts[:-1]) and parts[-1:] in (("raw",), ("details",)):
        return "HISTORICAL_RAW_DIAGNOSTICS"
    return None


def file_reason(relative: str) -> str | None:
    path = PurePosixPath(relative)
    if any(_RUN.match(x) for x in path.parts[:-1]) and path.name.casefold().endswith((".err.txt", ".out.txt", ".scan.txt")):
        return "HISTORICAL_RAW_DIAGNOSTICS"
    return None


def record(relative: str, reason: str, kind: str) -> dict:
    return {"path": relative, "reason": reason, "kind": kind}
