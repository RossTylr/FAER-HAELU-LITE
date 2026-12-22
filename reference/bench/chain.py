"""Driver, outside the engine: the leaving records of one node become the arrivals of the next."""
import copy


def chain(sim, transit, onward):
    loaded = {i: t for t, i, k, _ in sim.rec if k == "loaded"}
    return [(loaded[p["id"]] + transit,
             [{"id": p["id"], "prio": p["prio"], "s": dict(p["s"]),
               "route": copy.deepcopy(p["owed"]) + copy.deepcopy(onward)}])
            for p in sim.left if p["id"] in loaded]
