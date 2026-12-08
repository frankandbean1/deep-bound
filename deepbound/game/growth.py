"""Growth: bonds, levels, talents."""
from .. import techniques as TQ


class GrowthMixin:
    # ================================================================ growth
    def growth_all(self):
        for m in list(self.player.party):
            self.growth(m)

    def growth(self, m):
        ui = self.controller
        while m.pending_asi > 0:
            a, b = ui.choose_asi(m)
            m.apply_asi(a, b)
        while m.pending_learn:
            t = m.pending_learn.pop(0)
            if t in m.techs:
                continue
            if len(m.techs) < 4:
                m.learn(t)
                self.ui.log("%s learned {cyan}%s{/}!" % (m.label(), TQ.get(t).name))
                continue
            old = ui.choose_forget(m, t)
            if old:
                m.learn(t, replace=old)
                self.ui.log("%s forgot %s and learned {cyan}%s{/}!" % (m.label(), TQ.get(old).name, TQ.get(t).name))
            else:
                self.ui.log("%s did not learn %s." % (m.label(), TQ.get(t).name))
        to = m.evo_ready()
        if to and not m.__dict__.get("_evo_declined_at") == m.level:
            if ui.confirm_evolve(m, to):
                self.do_evolve(m, to)
            else:
                m.__dict__["_evo_declined_at"] = m.level

    def do_evolve(self, m, to):
        old = m.name
        oldsp = m.sp["name"]
        new_techs = m.evolve(to)
        self.player.dex(to).update(seen=True, bound=True)
        self.ui.dialog("Ascension!", "{yellow}%s is ascending!{/}\n\n%s's form shifts and grows...\n"
                       "It became a {cyan}%s{/}!" % (old, oldsp, m.sp["name"]))
        for t in new_techs:
            m.pending_learn.append(t)
        self.growth(m)
