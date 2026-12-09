"""Floors, auto-explore, field skills, sigils, saving."""
from collections import deque
from deepbound import items as IT, species as SP, travel as TR
from deepbound.core import RNG
from deepbound.game import Game
from deepbound.monster import generate


def test_auto_explore_reveals_every_reachable_tile(game):
    for seed in range(16):
        RNG.seed(seed)
        game.start_run(1)
        game.go_to_floor(2 + seed % 8 * 3)
        reason = None
        for _ in range(3000):
            game.floor.entities = [e for e in game.floor.entities if e.kind != "monster"]
            reason = game.auto_step("explore")
            if reason in ("done", "left"):
                break
        if reason == "left":
            continue            # fell through a pit trap
        f = game.floor
        seen, q, missing = {tuple(game.pos)}, deque([tuple(game.pos)]), 0
        while q:
            x, y = q.popleft()
            if not f.explored[y][x]:
                missing += 1
                continue
            for dx, dy in TR.DIRS:
                n = (x + dx, y + dy)
                if n not in seen and f.walkable(*n):
                    seen.add(n)
                    q.append(n)
        assert missing == 0


def test_every_guardian_appears(game):
    RNG.seed(4)
    seen = set()
    game.start_run(1)
    for _ in range(30):                     # (three candidates a floor: one missed in 30 is about 1 in 190,000)
        for depth in SP.BOSSES:
            game.go_to_floor(depth)
            seen |= {e.mon.sid for e in game.floor.entities if e.kind == "boss"}
    assert seen == {sid for sids in SP.BOSSES.values() for sid in sids}


def test_sigil_calls_legendary_and_survives_save(game):
    sigil, lo = IT.SIGIL_STOCK[0]
    sid = IT.get(sigil)["summons"]
    game.player.add_item(sigil)
    game.start_run(5)
    game.go_to_floor(lo - 1)
    assert not game.use_field_item(sigil)                # too shallow
    game.go_to_floor(lo + 1)
    assert game.use_field_item(sigil)
    game.save()
    g2 = Game(game.ui)
    g2.load()
    called = [e for e in g2.floor.entities if e.kind == "monster" and e.data.get("called")]
    assert [e.mon.sid for e in called] == [sid]


def test_loadouts_swap_and_persist(game):
    p = game.player
    p.party = [generate(s, 5) for s in ("wolf", "gray_ooze", "gargoyle")]
    p.vault = [generate(s, 5) for s in ("myconid_sprout", "giant_bat")]
    p.save_loadout(1)
    p.party, p.vault = p.vault, p.party
    assert p.apply_loadout(1) == 0
    assert [m.sid for m in p.party] == ["wolf", "gray_ooze", "gargoyle"]
    game.save()
    g2 = Game(game.ui)
    g2.load()
    assert g2.player.loadouts == {"1": [m.uid for m in p.party]}


def test_quests_still_come_after_going_far_past_the_last_guardian(game):
    from deepbound import quests as QS
    from deepbound.core import RNG
    game.player.deepest = 82
    for seed in range(200):
        RNG.seed(seed)
        q = QS.make_quest(game)
        assert q.get("floor", 1) <= 25


def test_a_badly_hurt_team_is_warned_before_a_fight_and_the_stairs(game):
    from deepbound import dungeon as DG
    p = game.player
    game.start_run(1)
    f = game.floor
    assert game.team_danger() is None
    for m in p.party:
        m.hp = max(1, m.max_hp // 5)
    assert "health" in game.team_danger()
    asked = []
    game.ui.confirm = lambda text: asked.append(text) or False          # the player backs away
    mon = DG.generate("wolf", 1)
    e = DG.monster_entity(mon, game.pos[0] + 1, game.pos[1])
    f.entities.append(e)
    fights = getattr(game, "fights", 0)
    assert game.bump(e) is False and getattr(game, "fights", 0) == fights
    assert "Fight the Wolf anyway?" in asked[-1]
    game.pos = f.stairs
    game.descend()
    assert game.floor_no == 1 and "Go deeper anyway?" in asked[-1]


def test_the_first_floors_have_no_surprise_levels():
    from deepbound import dungeon as DG
    for _ in range(300):
        assert DG.wild_level(1, "Common") == 1 and DG.wild_level(1, "Legendary") == 2
        assert DG.wild_level(2, "Uncommon") == 2 and DG.wild_level(2, "Very Rare") == 3


def test_a_monster_that_slinks_off_leaves_the_map(game):
    """A wild fight that ends with the foe slinking away takes it off the map; a pair whose leader is down
    sends the one still standing; with nobody standing the spot is simply empty (these once looped forever:
    bumping a fainted leader started a fight that ended at once, again and again)."""
    from deepbound.dungeon import monster_entity
    game.start_run(3)
    x, y = game.pos[0] + 1, game.pos[1]
    lead, mate = generate("wolf", 3), generate("giant_rat", 3)
    lead.hp = 0
    e = monster_entity(lead, x, y)
    e.data["pack"] = mate
    game.floor.entities.append(e)
    fights = []
    game.fight = lambda b, ent=None: fights.append([m.sid for m in b.foe_list]) or "foe_fled"
    game.encounter(e)
    assert fights == [["giant_rat"]] and e.mon is mate and "pack" not in e.data
    mate.hp = 0
    game.encounter(e)
    assert len(fights) == 1 and e not in game.floor.entities


def test_a_foe_that_flees_is_gone_from_the_map(game, monkeypatch):
    from deepbound.battle import Battle
    from deepbound.dungeon import monster_entity
    game.start_run(3)
    e = monster_entity(generate("wolf", 3), game.pos[0] + 1, game.pos[1])
    game.floor.entities.append(e)
    monkeypatch.setattr(Battle, "run", lambda b: setattr(b, "result", "foe_fled") or "foe_fled")
    game.encounter(e)
    assert e not in game.floor.entities
