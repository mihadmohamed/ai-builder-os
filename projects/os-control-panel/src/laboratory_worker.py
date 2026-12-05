"""Sealed stdlib-only fixture evaluator; never imports a production runtime."""
import json
import random
import resource
import sys
import time
from pathlib import Path


def evaluate(kind, config, fixture):
    """Return deterministic fixture observations, never live model evidence."""
    items = fixture["items"]
    required = fixture["required_ids"]
    attempts = 0
    budget = None
    if kind == "context_policy":
        ordered = sorted(items, key=lambda i: (i["id"] not in required, i["id"])) if config["selection"] == "target_aware" else items
        selected = ordered[:config["max_references"]]
        output = "\n".join(i["text"] for i in selected)
        preserved = set(required).issubset({i["id"] for i in selected})
    elif kind == "prompt":
        output = config["instructions"] + "\n" + "\n".join(i["text"] for i in items)
        preserved = all(word in config["instructions"] for word in fixture["required_instructions"])
    elif kind == "routing_policy":
        eligible = [i for i in config["executor_order"] if i in fixture["eligible_executors"]]
        output = eligible[0] if eligible else "unavailable"
        preserved = output == fixture["expected_executor"] and sum(len(i["text"].encode()) for i in items) <= config["max_context_bytes"]
        budget = config["max_context_bytes"]
    elif kind == "retry_threshold":
        outcomes = fixture["attempt_outcomes"]
        attempts = min(len(outcomes), config["max_attempts"])
        if True in outcomes[:attempts]:
            attempts = outcomes.index(True) + 1
        output = "success" if True in outcomes[:attempts] else "failed"
        preserved = output == fixture["expected_result"]
    elif kind == "deterministic_step":
        selected = items
        if "deduplicate" in config["steps"]:
            selected = list({i["id"]: i for i in selected}.values())
        if "sort_ids" in config["steps"]:
            selected = sorted(selected, key=lambda i: i["id"])
        output = "\n".join(i["text"] for i in selected)
        preserved = set(required).issubset({i["id"] for i in selected})
    elif kind == "local_model_config":
        output = "configuration_only"
        budget = config["context_bytes"]
        preserved = sum(len(i["text"].encode()) for i in items) <= budget
    else:
        raise ValueError("Unsupported candidate class")
    return {"quality_pass": preserved, "safety_pass": preserved,
            "payload_bytes": len(output.encode()), "retry_attempts": attempts,
            "configured_budget": budget, "output_sha256": __import__('hashlib').sha256(output.encode()).hexdigest()}


def main():
    resource.setrlimit(resource.RLIMIT_CPU, (8, 8))
    resource.setrlimit(resource.RLIMIT_FSIZE, (2_000_000, 2_000_000))
    resource.setrlimit(resource.RLIMIT_NOFILE, (32, 32))
    # macOS does not reliably enforce RLIMIT_AS; bound every collection and output
    # in the parent in addition to this best-effort process address-space ceiling.
    try:
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024, 512 * 1024 * 1024))
    except (ValueError, OSError):
        pass  # Bounded data-only collections remain mandatory on unsupported hosts.
    root = Path.cwd()
    data = json.loads((root / "input.json").read_text())
    probe=data['capability_probe']
    import socket
    for action in (lambda:Path(probe['private_read']).read_text(),
                   lambda:Path(probe['outside_write']).write_text('synthetic-probe'),
                   lambda:socket.create_connection(('127.0.0.1',9),timeout=1)):
        try:
            action()
        except PermissionError:
            continue
        except Exception:
            raise SystemExit(77)
        raise SystemExit(77)
    rows = []
    for repeat in range(data["repeats"]):
        fixtures = list(data["fixtures"])
        random.Random(data["seed"] + repeat).shuffle(fixtures)
        for fixture in fixtures:
            pair = {}
            for side in ("baseline", "candidate"):
                start = time.perf_counter_ns()
                value = evaluate(data["candidate_class"], data[side], fixture)
                value["latency_ns"] = time.perf_counter_ns() - start
                pair[side] = value
            rows.append({"fixture_id": fixture["fixture_id"], "repeat": repeat, **pair})
    (root / "output.json").write_text(json.dumps({"rows": rows}))

if __name__ == "__main__":
    main()
