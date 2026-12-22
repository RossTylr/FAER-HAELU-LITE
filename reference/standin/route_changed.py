"""flow.py route() with BOTH rule changes made the hard-coded way. Flags on the plan; OFF = today's behaviour."""
from shapes import Action, Route

def route(world, j):
    """Compile the resolved needs once. Extra units at a handoff are increments."""
    n = world.nursing[2 if j.vent else 1 if j.critical else 0]
    doctor, packing = world.medical if j.vent else (0, 0)
    packaging_nurse = n if j.vent else max(n, world.pack_points)
    vent = (("vent", "reserved", 1),) if j.vent else ()
    active = (("vent", "working", 1),) if j.vent else ()
    release = (("vent", "free", 0),) if j.vent else ()
    at_exit, at_return = (release, ()) if world.brings_ventilator else ((), release)
    doctor_off = (("doctor", "free", 0),) if j.vent else ()

    def staff(nurse, doc):
        return (("nurse", "working", nurse),) + ((("doctor", "working", doc),) if doc else ())

    def bill(**amounts):
        return tuple(sorted((k, v) for k, v in amounts.items() if v))

    actions = {
            "entry": Action(ask="operate"),
            "operate": Action((("table", "working", 1), ("team", "working", 1), ("bay", "reserved", 1)) + vent,
                              ((j.surgery, "finished"),)),
            "finished": Action((("table", "blocked", 1), ("team", "blocked", 1)) + active, ask="admit"),
            "admit": Action((("table", "turnaround", 1), ("team", "free", 0), ("bay", "working", 1)) + staff(n, doctor),
                            ((world.table_reset, "table_ready"), (world.settle, "fit"))),
            "table_ready": Action((("table", "free", 0),)),
            "fit": Action((("bay", "blocked", 1),), ask="package"),
            "package": Action((("vehicle", "reserved", 1), ("bay", "working", 1)) + staff(packaging_nurse, packing),
                              ((j.pack, "handover"),)),
            "handover": Action(staff(n, doctor), ((j.handover, "exit"),)),
            "exit": Action((("bay", "turnaround", 1), ("vehicle", "working", 1), ("nurse", "free", 0)) + at_exit
                           + doctor_off,
                           ((world.bay_reset, "bay_ready"), (world.trip, "returned"))),
            "returned": Action((("vehicle", "free", 0),) + at_return),
            "bay_ready": Action((("bay", "free", 0),)),
    }
    bills = {
            "operate": bill(table=1, team=1, bay=1, vent=int(j.vent)),
            "admit": bill(nurse=n, doctor=doctor) if world.admission == "coverage"
                     else bill(nurse=packaging_nurse, doctor=packing),
            "package": bill(vehicle=1, nurse=packaging_nurse - n, doctor=packing - doctor),
    }
    onward = {
            "critical": j.critical - world.settle if j.critical else 0,
            "ward": j.ward if j.critical else j.ward - world.settle,
            "repeat_after_care": j.repeat - world.settle if j.repeat is not None else None,
            "class": "critical_care" if j.critical else "stretcher",
    }
    clocks = ()
    if world.care_runs:
        actions["due"] = Action(unless=("vehicle",), drop=("fit", "package"), ask="reoperate")
        actions["reoperate"] = Action((("table", "working", 1), ("team", "working", 1), ("bay", "reserved", 1))
                                      + vent + (("nurse", "free", 0),) + doctor_off, ((j.surgery, "finished"),))
        bills["reoperate"] = bill(table=1, team=1)
        onward.update(critical=j.critical, ward=j.ward, repeat_after_care=j.repeat)
        clocks = (("care", ("admit",), ("reoperate", "exit"), ("critical", "ward"), ("repeat_after_care",),
                   ((j.repeat, "due"),) if j.repeat is not None else ()),)
    return Route(actions, bills, onward, clocks)
