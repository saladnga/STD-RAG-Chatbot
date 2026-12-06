"""frontend/src/lib/frames.ts is written by hand; this fails if it no longer matches api/frames.py."""

import re
import typing
from pathlib import Path

from api import frames

FRAMES_TS = Path(__file__).parents[2] / "frontend" / "src" / "lib" / "frames.ts"


def _ts_frames(union_name: str) -> dict[str, set[str]]:
    """{frame type: its field names} for one exported union in frames.ts."""
    source = FRAMES_TS.read_text()
    union = re.search(rf"export type {union_name} =(.*?);\n\n|export type {union_name} =(.*?);\s*$", source, re.S)
    assert union, f"{union_name} not found in frames.ts"
    body = union.group(1) or union.group(2)
    result = {}
    for members in re.findall(r"\{([^}]*)\}", body):
        fields = dict(re.findall(r"(\w+)\??:\s*([^;]+)", members))  # `text?:` is an optional field
        result[fields["type"].strip().strip('"')] = set(fields)
    return result


def _py_frames(models) -> dict[str, set[str]]:
    return {typing.get_args(m.model_fields["type"].annotation)[0]: set(m.model_fields) for m in models}


def test_client_frames_match():
    models = typing.get_args(typing.get_args(frames.ClientFrame)[0])
    assert _ts_frames("ClientFrame") == _py_frames(models)


def test_server_frames_match():
    assert _ts_frames("ServerFrame") == _py_frames(typing.get_args(frames.ServerFrame))
