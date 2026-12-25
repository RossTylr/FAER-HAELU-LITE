"""Finite pools; only a measured one may be overdrawn. Validate the entire replacement before changing any holding."""

from __future__ import annotations
from .contract import require
from .flow import Edit


class Bank:
    def __init__(self, capacity: dict[str, int], measured: tuple[str, ...], held: dict | None = None) -> None:
        self.measured = measured
        self.held = {k: {} for k in capacity}
        self.free = dict(capacity)
        if held is not None:
            require(held.keys() == capacity.keys(), "Unknown or missing pool")
            for name, owners in sorted(held.items()):
                for who, (mode, n) in sorted(owners.items()):
                    self.change(who, ((name, mode, n),))

    def change(self, who: str, edits: tuple[Edit, ...]) -> None:
        proposal = {}
        for name, mode, units in edits:
            require(name in self.held and name not in proposal, "Invalid pool edit")
            old = self.held[name].get(who, ("", 0))[1]
            require(
                type(units) is int
                and (
                    (mode == "free" and units == 0 and old > 0)
                    or (
                        mode in ("working", "blocked", "turnaround", "reserved", "off")
                        and units > 0
                    )
                ),
                f"Unowned release or invalid holding {who} {name}",
            )
            proposal[name] = self.free[name] + old - units
            require(proposal[name] >= 0 or name in self.measured, f"Over-allocation {name}")
        for name, mode, units in edits:
            self.free[name] = proposal[name]
            if units:
                self.held[name][who] = (mode, units)
            else:
                del self.held[name][who]

    def reasons(self, bill: tuple[tuple[str, int], ...]) -> list:
        missing = []
        for pool, amount in bill:
            if self.free[pool] < amount:
                holders = [[owner, mode, n] for owner, (mode, n) in sorted(self.held[pool].items())]
                missing.append([pool, amount, self.free[pool], holders])
        return missing
