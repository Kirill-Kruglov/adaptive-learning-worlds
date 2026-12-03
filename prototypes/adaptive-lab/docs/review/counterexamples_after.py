# Run from prototypes/adaptive-lab/ of this branch: python3 docs/review/counterexamples_after.py
"""AFTER the corrections: reviewer counterexamples (PR #8 review, Issue #10) against the REVIEWED commit 64f5f29. Old API."""
import sys, json
sys.path.insert(0, "tests")
from helpers import Session, plan, run, final_dims, decisions, all_evidence, CAT, replay
from adaptive_lab.replay import replay as rp
N, C, H, STONE, LEAF, K = ("nature.frog_lily_extend", "construction.bead_string_fix", "holdout.laundry_line_extend",
                           "nature.stepping_stone_break", "nature.leaf_path_predict", "offline.kitchen_table_pattern")
AB = "pattern.ab_alternation"
def dims(t): return t["final_state"]["concepts"][AB]["dimensions"]
out = {}
# F1
tr = Session("syn-training", 0, verified=True); tg = tr.ev(C, "trial_presented", {"trial_id": "t1"})
ho = Session("syn-holdout", 0, verified=True); ho.ev(H, "object_tapped")["event_id"] = tg["event_id"]
out["F1 decision without/with colliding holdout tap"] = [decisions(run(e + [plan("n", 0)]))[0]["selected"]["experience_id"] for e in ([tr.step("t")], [ho.step("h"), tr.step("t")])]
# F2
s = Session("syn-l1", 0, verified=True); s.ev(STONE, "experience_started"); s.ev(STONE, "trial_presented", {"trial_id": "t1"})
s.ev(STONE, "experience_ended", {"reason": "timeout"}); s.ev(STONE, "item_selected", {"trial_id": "t1", "index": 3})
s.ev(STONE, "trial_presented", {"trial_id": "t2"}); s.ev(STONE, "outcome_revealed", {"trial_id": "t2"}); s.ev(STONE, "item_selected", {"trial_id": "t2", "index": 4})
out["F2 recognition after answers given post-end"] = dims(run([s.step("x")]))["recognition"]["status"]
# F3
out["F3 one cached guess x5"] = dims(run([Session(f"syn-r{i}", i, verified=True).play(N, {"t1": "frog"}).step("x") for i in range(5)]))["execution"]["status"]
# F4
t = run([Session("syn-rc1", 0, verified=True).play(STONE, {"t1": 3, "t2": 4}).step("n"), Session("syn-rc2", 1, verified=True).play(C, {"t1": 4, "t2": 2}).step("c")])
out["F4 run-center recognition / transfer / rival"] = [t["final_state"]["concepts"][AB]["families"][AB + ":find_break"]["unresolved_rivals"], f"{dims(t)['recognition']['status']}/{dims(t)['recognition']['confidence']}", dims(t)["transfer"]["status"]]
t = run([Session("syn-m1", 0, verified=True).correct(N).step("a"), Session("syn-m2", 1, verified=True).correct("construction.abb_tower_extend").step("b"), Session("syn-m3", 2, verified=True).correct("music.abb_rhythm_predict").step("c")], age=5)
out["F4 AB alternate_last fit after ABB"] = t["final_state"]["concepts"][AB]["families"][AB + ":extend"]["rivals"]["alternate_last"]
# F5
s = Session("syn-as", 0, verified=True)
s.ev(STONE, "experience_started")
for tid, idx in (("t1", 3), ("t2", 4)):
    s.ev(STONE, "trial_presented", {"trial_id": tid}, assistance="assisted"); s.ev(STONE, "item_selected", {"trial_id": tid, "index": idx})
s.ev(STONE, "experience_ended", {"reason": "completed"})
out["F5 assisted presentation + 'none' response"] = dims(run([s.step("x")]))["recognition"]["status"]
# F6
d0 = Session("syn-c0", 0, verified=True).play(N, {"t1": "frog", "t2": "lily"}); d6 = Session("syn-c6", 6, verified=True)
d6.ev(C, "experience_started")
for tid in ("t1", "t2"): d6.ev(C, "trial_presented", {"trial_id": tid}); d6.ev(C, "outcome_revealed", {"trial_id": tid})
d6.ev(C, "experience_ended", {"reason": "completed"}); d7 = Session("syn-c7", 7, verified=True).play(C, {"t1": 4, "t2": 2})
t = run([d0.step("a"), d6.step("b"), d7.step("c")])
out["F6 coached: transfer / retention"] = [dims(t)["transfer"]["status"], dims(t)["retention"]["status"]]
t = run([Session("syn-f9", 9, verified=True).correct(N).step("a"), Session("syn-f1", 1, verified=True).correct("music.drum_high_low_continue").step("b")])
out["F6 file order (anchor day 9, target day 1): transfer"] = dims(t)["transfer"]["status"]
# F7
dir = lambda did, a, tgt, r: {"type": "mentor_directive", "directive": {"directive_id": did, "action": a, "target": tgt, "mentor_role": "parent", "reason": r}}
d = decisions(run([dir("x1", "exclude_experience", N, "r"), dir("x2", "select_next", N, "r"), plan("p", 0)]))[0]
out["F7 excluded and selected"] = [N in [x["experience_id"] for x in d["excluded"]], d["selected"].get("experience_id")]
out["F7 classroom selects"] = decisions(run([plan("p", 0, mode="classroom", adult=True)]))[0]["selected"].get("experience_id", "break")
# F8
s = Session("syn-fp", 0, verified=True); s.ev(N, "free_sequence_built", {"items": ["frog", "lily"] * 3})
out["F8 free play on scored activity: application"] = dims(run([s.step("x")]))["application"]["status"]
out["F8 recorded_artifact on digital activity: explanation"] = dims(run([Session("syn-me", 0, verified=True).observe(N, "described_rule", reliability="recorded_artifact").step("x")]))["explanation"]["status"]
# F9
t = run([Session("syn-a0", 0, verified=True).play(N, {"t1": "frog"}).step("a"), Session("syn-a1", 1, "guided_offline").observe(N, "extended_pattern_correctly").step("b"),
         Session("syn-a2", 2, "guided_offline").observe(K, "extended_pattern_incorrectly").step("c"), plan("p", 3, mode="co_play", adult=True)])
out["F9 'resolve' claim with mentor-only directional evidence"] = any(x["rule"] == "resolve" for c in decisions(t)[0]["candidates"] for x in c["components"])
# F10
from build_scenarios import scenario
from adaptive_lab.replay import ScenarioError
for bad in ({"type": "plan"}, {"type": "session"}):
    try: rp(scenario("x", "x", "syn-learner-90", 4, [], [bad]), CAT); out[f"F10 {bad}"] = "no error"
    except Exception as e: out[f"F10 {bad}"] = type(e).__name__
# F11
tower = "construction.block_tower_extend"
for order in ((N, tower), (tower, N)):
    s = Session("syn-o", 0, verified=True)
    for e in order: s.correct(e)
    d = decisions(run([s.step("x"), plan("p", 1)]))[0]
    out[f"F11 last={order[-1].split('.')[1]}: repeat penalty on"] = [c["experience_id"].split(".")[1] for c in d["candidates"] if any(x["rule"] == "repeat" for x in c["components"])]
# F12
t = run([Session("syn-h0", 0, verified=True).play(H, {"t1": "sock", "t2": "sock"}).step("x")])
out["F12 ledger note / rule_answer in trace"] = [t["evaluation"]["ledger"][0]["label"], "rule_answer" in json.dumps(__import__("adaptive_lab.views", fromlist=["x"]).training_view(t, CAT))]
for k, v in out.items(): print(f"{k}: {v}")
