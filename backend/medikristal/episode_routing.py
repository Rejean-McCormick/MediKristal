"""Interpreter for the versioned, fictional episode workshop."""
from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlsplit


FORMAT = "medikristal.episode-routing/1"


def load_pathway(observations: set[str], tests: set[str], results: set[str]) -> dict:
    package = json.loads(Path(__file__).with_name("episode_pathway.json").read_text(encoding="utf-8"))
    if package["format"] != FORMAT or package["namespace"] != "urn:medikristal:synthetic":
        raise ValueError("Unsupported workshop pathway")
    source_url = urlsplit(package["procedure"]["documentary_reference"]["source_url"])
    if source_url.scheme != "https" or not source_url.hostname:
        raise ValueError("Invalid documentary reference URL")
    nodes = package["nodes"]
    edges = {}
    for node_id, node in nodes.items():
        kind = node["kind"]
        if kind == "observation":
            if node["code"] not in observations or set(node["branches"]) != {"present", "absent", "unknown"}:
                raise ValueError(f"Invalid observation node: {node_id}")
            targets = list(node["branches"].values())
        elif kind == "reason":
            targets = [reason["entry"] for reason in package["reasons"].values()]
            targets.append(package["missing_reason"])
        elif kind == "result":
            if node["test"] not in tests or not set(node["branches"]) <= results:
                raise ValueError(f"Invalid result node: {node_id}")
            targets = [*node["branches"].values(), node["missing"], node["fallback"]]
        elif kind == "outcome":
            if node["phase"] not in {"investigate", "review", "urgent"}:
                raise ValueError(f"Invalid outcome node: {node_id}")
            options = node.get("options", [])
            codes = [option["test"] for option in options]
            if (bool(options) != (node["phase"] == "investigate") or len(codes) != len(set(codes))
                    or not set(codes) <= tests
                    or any(type(option["confirmation"]) is not bool or
                           (option["confirmation"] and option["test"] != "screen") for option in options)):
                raise ValueError(f"Invalid investigation options: {node_id}")
            targets = []
        else:
            raise ValueError(f"Unknown node kind: {kind}")
        if any(target not in nodes for target in targets):
            raise ValueError(f"Unknown transition target in {node_id}")
        edges[node_id] = targets
    seen, active = set(), set()

    def visit(node_id: str) -> None:
        if node_id in active:
            raise ValueError(f"Routing cycle at {node_id}")
        if node_id in seen:
            return
        active.add(node_id)
        for child in edges[node_id]:
            visit(child)
        active.remove(node_id)
        seen.add(node_id)

    visit(package["entry"])
    if seen != nodes.keys():
        raise ValueError("Workshop pathway contains unreachable nodes")
    return package


def evaluate_pathway(package: dict, reason_code: str | None, observations: dict, results: dict) -> dict:
    node_id = package["entry"]
    for _ in package["nodes"]:
        node = package["nodes"][node_id]
        kind = node["kind"]
        if kind == "observation":
            answer = observations.get(node["code"], "not_assessed")
            if answer == "not_assessed":
                return {"phase": "collect", "next": node["question"], "reason": node["reason"],
                        "observation": node["code"], "hypothesis": None}
            node_id = node["branches"][answer]
        elif kind == "reason":
            selected = package["reasons"].get(reason_code)
            node_id = selected["entry"] if selected else package["missing_reason"]
        elif kind == "result":
            value = results.get(node["test"])
            node_id = node["missing"] if value is None else node["branches"].get(value, node["fallback"])
        else:
            return {"hypothesis": None, **{key: value for key, value in node.items() if key != "kind"}}
    raise ValueError("Stored workshop pathway did not reach an outcome")
