"""Growth: bonds, levels, talents."""
from .. import techniques as TQ
from ..monster import stars
from ..traits import FEATS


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
        while m.pending_feat > 0:
            m.pending_feat -= 1
            opts = m.feat_options()
            if opts:
                f = opts[ui.choose_feat(m, opts)]
                m.feats.append(f)
                m.hp = min(m.hp, m.max_hp)
                self.ui.log("%s gained a feat: {cyan}%s{/}!" % (m.label(), FEATS[f]["name"]))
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
        if m.breakthrough_ready():
            m.break_through()
            self.ui.dialog("Breakthrough!", "{yellow}%s breaks through its limits!{/}\n\nIt reached its peak and "
                           "trusts you completely, and that trust carries it further. Its Potential rises to "
                           "{cyan}%s %s{/}: it grows at full speed again until level %d." % (
                               m.name, stars(m.potential), m.potential_name, m.peak))
            self.growth(m)
            return
        to = m.evo_ready()
        if to and not m.__dict__.get("_evo_declined_at") == m.level:
            opts = m.evo_options()
            if len(opts) > 1:
                k = ui.choose_evolve(m, opts)
                to = opts[k] if k is not None else None
            elif not ui.confirm_evolve(m, to):
                to = None
            if to:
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
