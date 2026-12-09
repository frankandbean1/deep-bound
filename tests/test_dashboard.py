"""The balance dashboard collects its numbers and draws them (tiny samples, to stay quick)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools"))
import dashboard  # noqa: E402
from deepbound import species as SP  # noqa: E402


def test_dashboard_runs_and_compares(tmp_path):
    out = str(tmp_path)
    args = ["--seeds", "1", "--steps", "400", "--boss", "1", "--pack", "1", "--pack-floors", "4", "--jobs", "2",
            "--out", out]
    assert dashboard.main(args) == 0
    with open(os.path.join(out, "balance.json")) as fh:
        m = json.load(fh)
    assert len(m["guardians"]) == sum(len(s) for s in SP.BOSSES.values()) and m["packs"][0]["floor"] == 4 and m["seeds"][0]["seed"] == 1
    for k in ("wild_loss", "guardian_win", "bind_hold", "deepest", "banked"):
        assert k in m["kpi"]
    page = open(os.path.join(out, "balance.html")).read()
    for title in ("Guardian fights won", "Where runs end", "Battles lost, by floor", "What a wild pair costs",
                  "Binds that hold, by rarity", "Table view"):
        assert title in page
    # redraw from the saved numbers, against themselves as a baseline
    base = os.path.join(out, "base.json")
    os.rename(os.path.join(out, "balance.json"), base)
    assert dashboard.main(["--render", base, "--baseline", base, "--out", out]) == 0
    page = open(os.path.join(out, "balance.html")).read()
    assert "vs baseline" in page and "Compared with the run of" in page


def test_axis_tops_are_round():
    assert dashboard.nice_max(7.3)[0] == 8 and dashboard.nice_max(37)[0] == 40
    assert dashboard.nice_max(0)[0] == 1 and dashboard.nice_max(0.4)[0] >= 0.4


def test_a_guardian_is_only_flagged_when_the_gap_is_not_chance():
    lo, hi = dashboard.wilson(50, 400)
    assert 44 < lo < 50 < hi < 56
    assert dashboard.wilson(39, 120)[1] > 40                    # 39% of 120 fights: could be chance
    assert dashboard.guardian_state(dict(win=39, n=120)) == "watch"
    assert dashboard.guardian_state(dict(win=35, n=2000)) == "too hard"
    assert dashboard.guardian_state(dict(win=75, n=2000)) == "too easy"
    assert dashboard.guardian_state(dict(win=55, n=50)) == "on target"
