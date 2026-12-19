#!/usr/bin/env python3
"""Merge this vault's graph colour groups into an existing .obsidian/graph.json.

    python3 scripts/merge_graph_groups.py /path/to/vault/.obsidian/graph.json

Keeps every existing group and setting; adds the groups below (or updates the colour of a group
with the same query). Close Obsidian first, or reload it afterwards, because Obsidian rewrites
graph.json from memory when it closes.
"""
import json
import sys
from pathlib import Path

OURS = json.load(open(Path(__file__).resolve().parent.parent / ".obsidian" / "graph.json"))["colorGroups"]


def main(path):
    p = Path(path)
    data = json.loads(p.read_text()) if p.exists() else {}
    groups = data.get("colorGroups", [])
    by_query = {g["query"]: g for g in groups}
    for g in OURS:
        if g["query"] in by_query:
            by_query[g["query"]]["color"] = g["color"]
        else:
            groups.append(g)
    data["colorGroups"] = groups
    p.write_text(json.dumps(data, indent=2))
    print(f"{len(groups)} colour groups in {p}")


if __name__ == "__main__":
    main(sys.argv[1])
