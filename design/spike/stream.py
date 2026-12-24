"""Spike stream generator: seeded, reproducible, written into the case as [[casualty]] rows plus a [stream] note
(the engine reads only name, facility and casualty, so the note travels with the case and is ignored by the run)."""
from __future__ import annotations
import copy
import random


def generate(templates: list[dict], n: int, per_hour: float, seed: int, mix: dict[str, float] | None = None) -> list[dict]:
    """n casualties drawn from the template rows, exponential gaps at per_hour, priorities from mix if given."""
    rng = random.Random(seed)  # the Mersenne Twister sequence for a given seed is fixed across Python versions
    t, out = 0.0, []
    for i in range(n):
        row = copy.deepcopy(rng.choice(templates))
        row["id"] = f"S{seed}-{i + 1:04d}"
        row["arrives_min"] = int(t)
        if mix:
            row["priority"] = rng.choices(list(mix), weights=list(mix.values()))[0]
        t += rng.expovariate(per_hour / 60.0)
        out.append(row)
    return out


if __name__ == "__main__":
    import time
    import adapter
    import ledger as L
    base = adapter.load("s0_110_two_bays.toml")
    for n in (30, 100, 300):
        raw = dict(base, name=f"gen{n}", casualty=generate(base["casualty"], n, per_hour=0.5, seed=7))
        assert raw["casualty"] == generate(base["casualty"], n, 0.5, 7)
        t0 = time.perf_counter()
        try:
            rec = adapter.run(raw)
        except adapter.Refused as exc:
            print(n, "REFUSED:", exc)
            continue
        t1 = time.perf_counter()
        rows = L.ledger(rec, dict(adapter.resolve(rec["input"]).capacities))
        t2 = time.perf_counter()
        print(f"n={n:4} status={rec['state']['status']:8} until={rec['until']:6} events={len(rec['events']):5} "
              f"spans={len(L.spans(rec)):5} run {1000*(t1-t0):7.1f} ms  ledger {1000*(t2-t1):5.1f} ms")
