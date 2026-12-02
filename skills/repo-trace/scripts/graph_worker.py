"""Isolated entry point for the pinned static Graphify extractor."""
from collections import defaultdict
import json
from pathlib import Path
import re
import sys

LOCATION = re.compile(r"L?(\d+)(?:[-:]L?\d+)?\Z")


def coordinate(record):
    match = LOCATION.fullmatch(str(record.get("source_location", "")))
    path = record.get("source_file")
    if match and path and int(match[1]) > 0:
        return path, int(match[1])
    return None


def compact(data):
    """Save exact label aliases and recorded one-hop source coordinates."""
    aliases = defaultdict(set)
    nodes = {node["id"]: node for node in data["nodes"]}
    neighbors = defaultdict(set)
    for ident, node in nodes.items():
        label = node.get("label", "").removesuffix("()")
        if label:
            aliases[label].add(ident)
            aliases[re.split(r"::|\.", label)[-1]].add(ident)
    for edge in data["edges"]:
        a, b = edge.get("source"), edge.get("target")
        if a == b or a not in nodes or b not in nodes:
            continue
        site = coordinate(edge)
        for origin, other in ((a, b), (b, a)):
            for location in (coordinate(nodes[other]), site):
                if location:
                    neighbors[origin].add(location)
    return {label: sorted(set().union(*(neighbors[i] for i in ids)))
            for label, ids in aliases.items() if label}


def source_only(event, args):
    if (event.startswith(("subprocess.", "os.spawn", "os.exec", "os.posix_spawn", "socket."))
            or event in ("os.system", "os.fork", "os.forkpty", "os.startfile")):
        raise PermissionError("external processes and sockets are disabled for static extraction")


def main():
    stage = Path(sys.argv[1])
    source = stage / "source"
    from graphify.extract import _DISPATCH, extract
    sys.addaudithook(source_only)
    # Use the pinned parser's extension registry with our own committed-file policy.
    # A cache directory name or an incidental enclosing directory must not filter the snapshot.
    picked = sorted(p for p in source.rglob("*") if p.is_file()
                    and (p.suffix in _DISPATCH or p.suffix.lower() in _DISPATCH))
    graph = extract(picked, cache_root=stage / "ast-cache", root=source, parallel=False) if picked else {
        "nodes": [], "edges": []}
    (stage / "neighbors.json").write_text(json.dumps(compact(graph), sort_keys=True), encoding="utf-8")


if __name__ == "__main__":
    main()
