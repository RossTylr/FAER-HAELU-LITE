"""Record shapes. The two optional fields and Route.clocks are used only by the rule changes."""
from dataclasses import dataclass

@dataclass(frozen=True)
class Action:
    edits: tuple = ()
    later: tuple = ()
    ask: str = ""
    unless: tuple = ()     # skip this action if the patient holds any of these pools
    drop: tuple = ()       # pending timers and waiting requests of these names are withdrawn

@dataclass(frozen=True)
class Route:
    actions: dict
    bills: dict
    onward: dict
    clocks: tuple = ()
