#!/usr/bin/env python3
"""Throwaway bench, state-first round. ENGINE ONLY, standard library. It knows no clinical name:
  * STANDING need = lookup(patient state, place kind) in a lookup from the data file; held every minute;
  * INTERVENTIONS = timed occurrences from a catalogue in the data file, each with its own bill, may set state;
  * PLACE = the resources the lookup row names for that place kind.
A patient is an arrival state plus a route of place kinds, each carrying triggers (on entry / care clock / drawn).
Kernel answer to "amend": a standing holding is never re-weighted. Each standing ITEM (one resource) is its own
all-or-nothing holding; a change ENDS it and STARTS another in one step, carrying the units in common ("replace").
opt: hard = subset of {"iv","move","drawn"}; frozen (clocks stop once the stay is over); ahead; ahead_bill; exchange.
"""
INF = 10 ** 9
NONE = {"place": {}, "bill": {}, "level": None}


class Sim:
    def __init__(self, fac, ivs, lifts):
        self.res, self.opt, self.rows = fac["res"], fac.get("opt", {}), fac["standing"]
        self.kinds, self.IV, self.hard = fac.get("kinds", {}), ivs, set(self.opt.get("hard", ()))
        self.lifts, self.li = sorted(lifts, key=lambda x: x[0]), 0
        self.t, self.last, self.door = -1, 0, 0
        self.inside, self.left, self.rec, self.loose, self.count = [], [], [], [], {}
        self.used = dict.fromkeys(self.res, 0)
        for r, d in self.res.items():                     # a pool not yet available is held by nobody until then
            if d.get("from"):
                self.loose.append([r, self.cap(r), d["from"], "off"])
                self.used[r] = self.cap(r)
        self.acc = {r: {} for r in self.res}
        self.un, self.full = {}, dict.fromkeys(self.res, 0)

    # ---- resource ------------------------------------------------------------
    def cap(self, r):
        d = self.res.get(r)
        return d["n"] * d.get("pts", 1) if d else 0

    def free(self, r):
        return self.cap(r) - self.used.get(r, 0)

    def take(self, h, r, u):
        h[r] = h.get(r, 0) + u
        self.used[r] = self.used.get(r, 0) + u

    def give(self, h, r, u=None, turn=True):
        u = h[r] if u is None else u
        h[r] -= u
        if not h[r]:
            del h[r]
        tn = self.res.get(r, {}).get("turn", 0)
        if turn and tn:
            self.loose.append([r, u, self.t + tn, "turnaround"])   # a holding with no owner and a lapse minute
        else:
            self.used[r] -= u

    def note(self, p, kind, text):
        self.rec.append((self.t, p["id"], kind, text))

    def tally(self, k, n=1):
        self.count[k] = self.count.get(k, 0) + n

    # ---- bill: looked up, never stored ---------------------------------------
    def look(self, s, kind):
        for row in self.rows:
            if row["kind"] == kind and all(s.get(k) == v for k, v in row["when"].items()):
                return row
        return NONE

    def units(self, p, rule, tr):
        if isinstance(rule, int):
            return rule
        if rule[0] == "step":
            return tr["dur"]
        return rule[2][p["s"].get(rule[1], 0)]            # ("by", state field, values)

    def ivneed(self, p, name, tr, kind):
        """An intervention's own bill, and (HARD) the rise in standing need its completion will cause."""
        cat, hold, resv = self.IV[name], {}, {}
        for r, rule in cat.get("bill", {}).items():
            u = self.units(p, rule, tr)
            if u > 0:
                hold[r] = u
        sets = tr.get("sets", cat.get("sets"))
        if sets and "iv" in self.hard:
            now = self.look(p["s"], kind)["bill"]
            for r, u in self.look(dict(p["s"], **sets), kind)["bill"].items():
                x = u - max(p["stand"].get(r, 0) if kind == p["kind"] else 0, now.get(r, 0))
                if x > 0:
                    resv[r] = x
        return hold, resv

    # ---- standing need: re-derived on every change of state or place ---------
    def derive(self, p):
        if p["kind"] is None:
            return False
        row, ch, short = self.look(p["s"], p["kind"]), False, {}
        p["level"] = row["level"]
        for r, u in list(p["stand"].items()):
            w = row["bill"].get(r, 0)
            if w < u:
                self.give(p["stand"], r, u - w)
                self.note(p, "replace", "standing %s %d -> %d" % (r, u, w))
                ch = True
        for r, w in row["bill"].items():
            h = p["stand"].get(r, 0)
            if w > h and self.free(r) >= w - h:
                self.take(p["stand"], r, w - h)
                self.note(p, "replace", "standing %s %d -> %d" % (r, h, w))
                ch = True
            elif w > h:
                short[r] = w - h                          # carries on at the old weight; the gap is unmet need
        if short != p["short"]:
            p["short"] = short
            self.note(p, "unmet", " ".join("%s:%d" % x for x in sorted(short.items())) or "none")
            ch = True
        return ch

    def change(self, p, tr, cause):
        p["s"].update(tr["sets"])
        p["prio"] = tr.get("prio", p["prio"])
        m = p["move"]
        if "then" in tr and not (m and m["state"] == "pre"):
            p["route"][p["i"] + 1:] = [dict(x) for x in tr["then"]]
            p["cut"], p["over"], p["move"] = True, False, None
        self.note(p, "state", "%s [cause: %s]" % (tr["sets"], cause))
        self.derive(p)

    # ---- triggers: on entry (at 0), care received reaching a figure, drawn at the door -------
    def fire(self, p):
        ch = False
        for tr in p["trig"]:
            if tr.get("fired") or p["clk"].get(tr.get("clock", "stay"), 0) < tr["at"]:
                continue
            tr["fired"] = ch = True
            if tr.get("every"):                           # E2: a trigger that recurs on care received
                tr["at"], tr["fired"] = tr["at"] + tr["every"], False  # E2
            c = tr.get("if")
            if c and p["s"].get(c[0]) != c[1]:
                continue
            if "iv" in tr:
                p["ivs"].append({"name": tr["iv"], "tr": tr, "state": "wait", "req": self.t, "hold": {},
                                 "resv": {}, "lack": None, "end": INF})
                self.tally("due " + tr["iv"])
            else:
                self.tally(("drawn " if tr.get("drawn") else "care ") + tr.get("label", "change"))
                self.change(p, tr, ("drawn at the door: " if tr.get("drawn") else "care received: ")
                            + tr.get("label", ""))
        return ch

    # ---- move: a request for the next place ----------------------------------
    def req(self, p, st):
        return {"name": "move to " + st["kind"], "step": st, "state": "wait", "req": self.t, "lack": None,
                "hold": {}, "ahd": {}, "sres": {}, "ph": {}, "pre": [], "end": INF}

    def parts(self, p, credit=()):
        m, s, i = p["move"], p["s"], p["i"]
        st = m["step"]
        lack = ["after:" + o["name"] for o in p["ivs"]
                if o["state"] == "work" or self.IV[o["name"]].get("required")]
        if "drawn" in self.hard and p["short"]:
            lack.append("standing:" + "+".join(sorted(p["short"])))
        g = st.get("gate")
        if g and p["clk"].get(g[0], 0) < g[1]:
            lack.append("gate:" + g[0])
        row, ah, sr, tot, proj = self.look(s, st["kind"]), {}, {}, {}, dict(s)
        pl = {r: u for r, u in row["place"].items() if not p["ahead"].get(r)}
        for tr in st.get("on", ()):                       # an intervention that must be able to start on entry
            if tr.get("with"):
                proj.update(tr.get("sets", {}))
                for d in self.ivneed(p, tr["iv"], tr, st["kind"]):
                    for r, u in d.items():
                        tot[r] = tot.get(r, 0) + u
        for name in list(st.get("pre", ()))[:1]:
            for r, u in self.ivneed(p, name, {}, p["kind"])[0].items():
                tot[r] = tot.get(r, 0) + u
        if "move" in self.hard:                           # the destination must meet the standing need first
            sr = {r: u - p["stand"].get(r, 0) - p["ahead"].get(r, 0) for r, u in row["bill"].items()}
        if st.get("ahead") and self.opt.get("ahead"):     # reserve the place after this one before starting
            nxt = self.look(proj, p["route"][i + 2]["kind"])
            ah = dict(nxt["place"])
            if "move" in self.hard and self.opt.get("ahead_bill"):
                want = self.look(proj, st["kind"])["bill"]
                ah.update({r: u - want.get(r, 0) for r, u in nxt["bill"].items() if u > want.get(r, 0)})
        for d in (pl, ah, sr):
            for r, u in d.items():
                if u > 0:
                    tot[r] = tot.get(r, 0) + u
        lack += [r for r, u in sorted(tot.items()) if u > self.free(r) + dict(credit).get(r, 0)]
        return pl, ah, sr, lack

    def grant(self, p, o, credit=(), turn=True):
        if o is p["move"]:
            pl, ah, sr, lack = self.parts(p, credit)
        else:
            hold, resv = self.ivneed(p, o["name"], o["tr"], p["kind"])
            lack = ["after:leaving"] if p["move"] and p["move"]["state"] == "pre" else []
            if "drawn" in self.hard and p["short"]:
                lack.append("standing:" + "+".join(sorted(p["short"])))
            lack += [r for r in sorted(set(hold) | set(resv)) if hold.get(r, 0) + resv.get(r, 0) > self.free(r)]
        if lack:
            if lack != o["lack"]:
                o["lack"] = lack
                self.note(p, "wait", "%s lacks %s" % (o["name"], "+".join(lack)))
            return False
        o["lack"] = None
        if o is not p["move"]:
            for h, d in ((o["hold"], hold), (o["resv"], resv)):
                for r, u in d.items():
                    self.take(h, r, u)
            o["state"], o["end"] = "work", self.t + self.units(p, self.IV[o["name"]]["dur"], o["tr"])
            self.tally("started " + o["name"])
            self.tally("waited min " + o["name"], self.t - o["req"])
            self.note(p, "start", "%s holding %s reserving %s" % (o["name"], hold, resv))
            return True
        for h, d in ((o["hold"], pl), (o["ahd"], ah), (o["sres"], sr)):
            for r, u in d.items():
                if u > 0:
                    self.take(h, r, u)
        o["state"], o["pre"] = "pre", list(o["step"].get("pre", ()))
        self.nextpre(p, turn)
        return True

    def nextpre(self, p, turn=True):
        m = p["move"]
        for r in list(m["ph"]):
            self.give(m["ph"], r)
        if not m["pre"]:
            return self.relocate(p, turn)
        name = m["pre"].pop(0)
        for r, u in self.ivneed(p, name, {}, p["kind"])[0].items():
            self.take(m["ph"], r, u)
        m["end"] = self.t + self.units(p, self.IV[name]["dur"], {})
        self.note(p, "start", "%s holding %s, destination reserved %s" % (name, m["ph"], m["hold"]))

    def relocate(self, p, turn=True):
        m, old = p["move"], p["route"][p["i"]] if p["i"] >= 0 else {}
        st = m["step"]
        row = self.look(p["s"], st["kind"])
        owed = [tr.get("label", tr.get("iv")) for tr in p["trig"] if not tr.get("fired")]
        rest = max(0, old.get("care", 0) - p["clk"].get("stay", 0))
        part = [dict(old, care=rest, on=[dict(tr, at=tr["at"] - p["clk"].get(tr.get("clock", "stay"), 0))  # E3
                                         for tr in p["trig"] if not tr.get("fired")])] if rest or owed else []  # E3
        for r in list(p["place"]):
            self.give(p["place"], r, None, turn)
        p["place"] = m["hold"]
        for r, u in list(p["ahead"].items()):             # what was reserved ahead becomes the place or the standing
            if r in row["place"]:
                p["place"][r] = p["ahead"].pop(r)
            elif r in row["bill"]:
                p["stand"][r] = p["stand"].get(r, 0) + p["ahead"].pop(r)
        for h, d in ((p["ahead"], m["ahd"]), (p["stand"], m["sres"])):
            for r, u in d.items():
                h[r] = h.get(r, 0) + u
        p.update(kind=st["kind"], i=p["i"] + 1, over=False, move=None, cut=False,
                 end=self.t + st["time"] if "time" in st else INF, trig=[dict(x) for x in st.get("on", ())])
        p["clk"]["stay"] = 0
        self.note(p, "move", "enters %s holding %s, carrying standing %s" % (st["kind"], p["place"], p["stand"]))
        if self.kinds.get(st["kind"], {}).get("away"):
            self.note(p, "loaded", "state %s; leaves with unmet: care here %d min, not yet due: %s"
                      % (p["s"], rest, owed or "nothing"))
            p["owed"] = part + p["owed"]                  # E3: the leaving record carries what is owed, as steps
        self.derive(p)
        self.fire(p)
        for o in [o for o in p["ivs"] if o["state"] == "wait"]:
            self.grant(p, o)

    # ---- one patient's dated business ----------------------------------------
    def finish(self, p):
        ch = False
        for o in [o for o in p["ivs"] if o["state"] == "work" and o["end"] <= self.t]:
            p["ivs"].remove(o)
            cat, ch = self.IV[o["name"]], True
            for r in list(o["hold"]):
                self.give(o["hold"], r)
            for r, u in o["resv"].items():                # the reserved rise is carried into the new standing holding
                p["stand"][r] = p["stand"].get(r, 0) + u
            for c in cat.get("reset", ()):
                p["clk"][c] = 0
            self.note(p, "end", o["name"])
            sets = o["tr"].get("sets", cat.get("sets"))
            if sets:
                self.change(p, {"sets": sets}, "intervention completed: " + o["name"])
        m = p["move"]
        if m and m["state"] == "pre" and m["end"] <= self.t:
            self.nextpre(p)
            ch = True
        return ch

    def stayover(self, p):
        if p["kind"] is None or p["over"] or p["move"] or p["ivs"]:
            return False
        st, k = p["route"][p["i"]], p["clk"]
        u = st.get("until")
        if "time" in st:
            done = self.t >= p["end"]
        else:
            done = p["cut"] or k.get("stay", 0) >= st.get("care", 0) or bool(u and k.get(u[0], 0) >= u[1])
        if not done:
            return False
        if p["i"] == len(p["route"]) - 1:
            for h in self.hs(p):
                for r in list(h):
                    self.give(h, r)
            self.inside.remove(p)
            self.left.append(p)
            p["out"] = self.t
            self.note(p, "leave", "state %s" % p["s"])
        else:
            p["over"], p["move"] = True, self.req(p, p["route"][p["i"] + 1])
        return True

    def hs(self, p):
        m = p["move"] or {}
        return ([p["place"], p["stand"], p["ahead"]] + [o[k] for o in p["ivs"] for k in ("hold", "resv")]
                + [m[k] for k in ("hold", "ahd", "sres", "ph") if m])

    def exchange(self):
        """Two blocked patients whose moves are feasible together are granted in one step (a swap)."""
        ws = [p for p in self.inside if p["move"] and p["move"]["state"] == "wait" and p["kind"]
              and not p["move"]["step"].get("pre")]
        for i, a in enumerate(ws):
            for b in ws[i + 1:]:
                ca, cb = dict(b["place"]), dict(a["place"])
                if not self.parts(a, ca)[3] and not self.parts(b, cb)[3]:
                    self.note(a, "exchange", "with patient %s" % b["id"])
                    self.grant(a, a["move"], ca, False)
                    self.grant(b, b["move"], cb, False)
                    self.tally("exchange")
                    return True
        return False

    # ---- door in, one step, the clock ----------------------------------------
    def arrive(self):
        ch = False
        while self.li < len(self.lifts) and self.lifts[self.li][0] <= self.t:
            for p in self.lifts[self.li][1]:
                p.update(i=-1, kind=None, place={}, stand={}, short={}, ahead={}, ivs=[], trig=[], clk={},
                         over=False, cut=False, end=INF, level=None)
                self.inside.append(p)
                self.note(p, "arrive", "at the in door, state %s" % p["s"])
                self.trim(p)                              # E1
                p["move"] = self.req(p, p["route"][0])
            self.li += 1
            ch = True
        return ch

    def trim(self, p):                                    # E1: a step whose place kind is not offered here is owed
        p["owed"] = [st for st in p["route"] if not any(    # E1
            w["kind"] == st["kind"] and all(self.cap(r) for r in w["place"]) for w in self.rows)]  # E1
        p["route"] = [st for st in p["route"] if st not in p["owed"]]  # E1
        for st in p["owed"]:                              # E1
            self.note(p, "owed", "no %s here: step carried forward" % st["kind"])  # E1

    def step(self, t):
        self.t, ch = t, True
        while ch:               # lapses, finishes, triggers, arrivals, standing, stays over, then ONE grant
            ch = False
            for x in [x for x in self.loose if x[2] <= t]:
                self.loose.remove(x)
                self.used[x[0]] -= x[1]
                ch = True
            for p in list(self.inside):
                ch |= self.finish(p)
            for p in list(self.inside):
                ch |= self.fire(p)
            ch |= self.arrive()
            for p in sorted(self.inside, key=lambda p: (p["prio"], p["id"])):
                ch |= self.derive(p)
            for p in list(self.inside):
                ch |= self.stayover(p)
            if ch:
                continue
            w = [(p["prio"], o["req"], p["id"], n, p, o) for p in self.inside
                 for n, o in enumerate(p["ivs"] + ([p["move"]] if p["move"] else [])) if o["state"] == "wait"]
            for _, _, _, _, p, o in sorted(w, key=lambda x: x[:4]):
                if self.grant(p, o):
                    ch = True
                    break                                 # selection restarts after every grant
            if not ch and self.opt.get("exchange"):
                ch = self.exchange()

    def ticking(self, p):
        """A care clock runs whenever the standing need is fully held: not at the door, not short, not in a
        place kind marked noclock, not during an 'away' intervention, and (frozen) not once the stay is over."""
        if p["kind"] is None or self.kinds.get(p["kind"], {}).get("noclock"):
            return False
        if p["short"] and not self.opt.get("short_clock"):
            return False
        if any(o["state"] == "work" and self.IV[o["name"]].get("away") for o in p["ivs"]):
            return False
        if self.opt.get("frozen") and p["over"]:          # frozen once the stay is over: only a gate still to reach keeps it running
            g = p["move"] and p["move"]["step"].get("gate")
            return bool(g and p["clk"].get(g[0], 0) < g[1])
        return True

    def next_due(self):
        c = [x[2] for x in self.loose]
        if self.li < len(self.lifts):
            c.append(self.lifts[self.li][0])
        for p in self.inside:
            c += [o["end"] for o in p["ivs"]] + [p["end"]]
            m, k = p["move"], p["clk"]
            if m:
                c.append(m["end"])
            if self.ticking(p):
                st = p["route"][p["i"]]
                tg = [(tr.get("clock", "stay"), tr["at"]) for tr in p["trig"] if not tr.get("fired")]
                tg += [("stay", st.get("care", 0))] + [x for x in (st.get("until"),) if x]
                if m and m["step"].get("gate"):
                    tg.append(m["step"]["gate"])
                c += [self.t + x - k.get(n, 0) for n, x in tg]
        c = [x for x in c if self.t < x < INF]
        return min(c) if c else None

    def run(self, until):
        while True:
            nt = self.next_due()
            if nt is None or nt >= until:
                break
            self.account(nt)
            self.step(nt)
        self.account(until)
        return self

    # ---- measures: read off the holdings between steps -----------------------
    def pclass(self, p):
        m = p["move"]
        if self.kinds.get(p["kind"], {}).get("away"):
            return "work"
        if any(o["state"] == "work" and self.IV[o["name"]].get("away") for o in p["ivs"]):
            return "reserved"
        w = [o for o in p["ivs"] if o["state"] == "wait" and o["lack"]]
        if w and not any(o["state"] == "work" for o in p["ivs"]):
            return "blocked:" + w[0]["lack"][0]
        if p["over"] and m and m["state"] == "wait":
            return "blocked:" + (m["lack"][0] if m["lack"] else "?")
        return "work"

    def account(self, t1):
        dt = t1 - self.last
        if dt <= 0:
            return
        R, full = {r: {} for r in self.res}, set()

        def add(h, c):
            for r, u in h.items():
                R[r][c] = R[r].get(c, 0) + u
        for p in self.inside:
            add(p["place"], self.pclass(p))
            add(p["stand"], "away" if self.kinds.get(p["kind"], {}).get("away") else "work")
            add(p["ahead"], "reserved")
            m = p["move"]
            for o in p["ivs"] + ([m] if m else []):
                add(o["hold"], "reserved" if o is m else "work")
                add(o.get("resv", {}), "reserved")
                full.update(x for x in (o["lack"] or ()) if x in self.res)
            if m:
                add(m["ahd"], "reserved"), add(m["sres"], "reserved"), add(m["ph"], "work")
            for r, u in p["short"].items():               # unmet need: outside the capacity sum
                self.un[r] = self.un.get(r, 0) + u * dt
                full.add(r)
            if p["kind"] is None:
                self.door += dt
            if self.ticking(p):
                for c in ["stay", p["level"]] + list(self.opt.get("clocks", ())):
                    p["clk"][c] = p["clk"].get(c, 0) + dt
        for r, u, _, lab in self.loose:
            R[r][lab] = R[r].get(lab, 0) + u
        for r in self.res:
            for k, u in R[r].items():
                self.acc[r][k] = self.acc[r].get(k, 0) + u * dt
            self.full[r] += dt if r in full else 0
        self.last = t1

    def shares(self):
        out = {}
        for r, a in self.acc.items():
            c = float(self.cap(r) * self.last) or 1.0
            s = {k: v / c for k, v in a.items() if not k.startswith("blocked:")}
            s["by"] = {k[8:]: v / c for k, v in a.items() if k.startswith("blocked:")}
            s["blocked"] = sum(s["by"].values())
            s["free"] = 1 - sum(v for k, v in a.items()) / c
            s["full"] = self.full[r] / float(self.last or 1)
            out[r] = s
        return out

    def ring(self):
        """A ring of patients each keeping what another wants: waiting requests, and standing need that is short."""
        wants, hold = {}, {}
        for p in self.inside:
            for o in p["ivs"] + ([p["move"]] if p["move"] else []):
                if o["state"] == "wait" and o["lack"]:
                    wants.setdefault(p["id"], []).extend((o["name"], r) for r in o["lack"] if r in self.res)
            wants.setdefault(p["id"], []).extend(("standing (short)", r) for r in p["short"] if r in self.res)
            for h in self.hs(p):
                for r in h:
                    hold.setdefault(r, set()).add(p["id"])

        def walk(pid, start, path, seen):
            for name, r in wants.get(pid, ()):
                for h in sorted(hold.get(r, ())):
                    e = path + [(pid, name, r, h)]
                    if h == start and (len(e) > 1 or h != pid):
                        return e
                    if h not in seen:
                        seen.add(h)
                        got = walk(h, start, e, seen)
                        if got:
                            return got
            return None
        for pid in sorted(wants):
            got = walk(pid, pid, [], {pid})
            if got:
                return got
        return None
