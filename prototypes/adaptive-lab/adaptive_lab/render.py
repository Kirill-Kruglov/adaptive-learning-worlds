"""Render a trace (evaluator or training view) as Markdown with the three layers kept visually separate."""
from __future__ import annotations


def _evidence_line(e: dict) -> str:
    b = e.get("basis", {})
    basis = ""
    if "scored_trials" in b:
        tail = (f"P(≤{b['rule_consistent']}) by chance {b['chance_tail_lower']}" if e["direction"] == "contradicts"
                else f"P(≥{b['rule_consistent']}) by chance {b['chance_tail_upper']}")
        basis = f" — {b['rule_consistent']}/{b['scored_trials']} rule-consistent, {tail}"
    elif "observed_behavior" in b:
        basis = f" — adult saw '{b['observed_behavior']}'" + (" (corroborated)" if b.get("corroborated") else "")
    elif "anchor_evidence" in b and "target_context" in b:
        basis = f" — anchor `{b['anchor_evidence']}` ({b['anchor_context']}, day {b['anchor_day']}) → {b['target_context']} day {b['target_day']}"
    elif "days_since_last_exposure" in b:
        basis = f" — {b['days_since_last_exposure']} days without exposure; anchor `{b['anchor_evidence']}` (day {b['anchor_day']})"
    elif "alternating_run" in b:
        basis = f" — alternating run of {b['alternating_run']}"
    alt = f"<br>competing: {'; '.join(e['competing_explanations'])}" if e["competing_explanations"] else ""
    return (f"| `{e['evidence_id']}` | {e['concept_id']} | {e['dimension']} | **{e['direction']}** ({e['strength']}) | "
            f"{e['context']} | {e['source']}, assistance {e['assistance']}, {e['support_unit']} | {e['rule_id']}{basis}{alt} |")


def markdown(trace: dict) -> str:
    view = trace.get("view", "evaluator")
    out = [f"# Trace: {trace['scenario_id']} ({view} view)", "",
           f"> {trace['disclaimer']}", "",
           f"Planner {trace['planner_version']} · interpreter {trace['interpreter_version']} · "
           f"catalog `{trace['catalog_digest']}` · scenario `{trace['scenario_digest']}`", ""]
    if view == "evaluator":
        out += ["> Evaluator view: contains held-out results and reserved activity names. Share only the training view.", ""]
    for s in trace["steps"]:
        out += [f"## Step {s['step']}: {s['type']}" + (f" — {s['label']}" if s.get("label") else ""), ""]
        if s["type"] == "session":
            m = s["session"]
            out.append(f"Session `{m['session_id']}`, day {m['day']}, mode {m['mode']}, independence "
                       f"{'verified protocol' if m.get('assistance_verification') == 'verified_protocol' else 'unverified'}."
                       + ("" if s["followed_last_recommendation"] is None else
                          f" Followed the last recommendation: **{'yes' if s['followed_last_recommendation'] else 'no'}** (fixtures are scripted)."))
            o = s["observed"]
            out += ["", "**1 · Observed** (raw input, no interpretation)", "",
                    f"- accepted training events: {len(o['accepted_events'])}; mentor observations: {len(o['accepted_mentor_observations'])}"]
            ei = s.get("evaluation_intake")
            if ei and (ei["accepted_events"] or ei["accepted_mentor_observations"]):
                out.append(f"- evaluation intake (separate namespace, invisible to training): {len(ei['accepted_events'])} events")
            for r in o["rejected"]:
                rid = r.get("event_id") or r.get("observation_id")
                out.append(f"- rejected `{rid}`: {r['reason']}" + (f" ({r['detail']})" if r.get("detail") else "")
                           + (f" [{r['role']}]" if r.get("role") else ""))
            for r in o["ignored"]:
                out.append(f"- ignored `{r.get('event_id') or r.get('observation_id')}`: {r['reason']}")
            for w in o["warnings"]:
                out.append(f"- warning: {w['warning']}" + (f" (after {w['after']}, next {w['next']})" if "after" in w else ""))
            i = s["interpreted"]
            out += ["", "**2 · Interpreted** (evidence with competing explanations)", ""]
            for t in i["trial_outcomes"]:
                if t["status"] != "scored" or t["support_unit"] != "first_exposure" or t.get("assistance") != "none":
                    detail = t.get("reason") or t.get("note") or f"{t['support_unit']}, assistance {t.get('assistance')}"
                    out.append(f"- `{t['attempt_id'].split(':', 1)[1]}`: {t['status']} — {detail}"
                               + (f" [{', '.join(t['flags'])}]" if t.get("flags") else ""))
            for n in i["notes"]:
                out.append(f"- note: {n.get('note', '')}" + (f" (adult's own reading stored, not used: \"{n['mentor_interpretation_stored_not_used']}\")"
                                                         if n.get("mentor_interpretation_stored_not_used") else ""))
            if i["evidence"]:
                out += ["", "| Evidence | Concept | Dimension | Direction | Context | Source / assistance / unit | Rule / basis |",
                        "|---|---|---|---|---|---|---|"]
                out += [_evidence_line(e) for e in i["evidence"]]
            out += ["", "State after this step:", ""]
            for cid, c in s["state_after"].items():
                dims = ", ".join(f"{d}: {v}" for d, v in c["dimensions"].items())
                out.append(f"- **{cid}** — {dims}")
                for fam, f in c["families"].items():
                    out.append(f"  - {fam}: rule fit {f['rule_fit']}; unresolved rivals: {', '.join(f['unresolved_rivals']) or 'none'}")
            out.append("")
        elif s["type"] == "mentor_directive":
            d = s["directive"]
            out += [f"Mentor ({d['mentor_role']}) directive `{d['directive_id']}`: **{d['action']}** {d.get('target', '')} — {d['reason']}",
                    f"Active directives: {s['active_directives']}", ""]
        else:
            d = s["decision"]
            out += ["**3 · Decided**", "",
                    f"Request: day {d['request']['day']}, mode {d['request']['mode']}, adult available: {d['request']['mentor_available']}. "
                    f"Decision `{d['decision_id']}`, inputs `{d['inputs_digest']}`.", ""]
            sel, comp = d["selected"], d["computed_choice"]
            out.append(f"- **Selected: {sel.get('experience_id', sel['kind'])}**" +
                       (f" (objective {sel['objective']}; targets {', '.join(sel['target_dimensions']) or '—'})" if sel["kind"] == "experience" else "")
                       + (f"; proposed mode {sel['proposed_mode']}" if sel.get("proposed_mode") else ""))
            for r in sel["reasons"]:
                out.append(f"  - {r}")
            if "decision_basis" in d:
                out.append(f"- Basis: **{d['decision_basis']['kind']}** — {d['decision_basis']['note']}")
            if "tie_break" in d:
                out.append(f"- Tie between {', '.join(d['tie_break']['tied'])}: {d['tie_break']['rule']}")
            for g in d.get("diagnostic_gaps", []):
                out.append(f"- Open rivals no catalog task can separate in {g['family']}: {', '.join(g['rivals_no_catalog_task_can_separate'])}")
            if "mentor_override" in d:
                mo = d["mentor_override"]
                out.append(f"- Mentor override `{mo['directive_id']}`: {'applied' if mo['applied'] else 'NOT applied'} — {mo['reason']}")
                if mo["applied"]:
                    out.append(f"  - planner's own choice kept for review: {comp.get('experience_id', comp['kind'])}")
            out.append(f"- Evidence considered: {len(d['evidence_considered'])} item(s)")
            out += ["", "| Candidate | Score (evidence) | Components |", "|---|---:|---|"]
            for c in d["candidates"][:6]:
                comps = "; ".join(f"{x['rule']} {x['points']:+d}" for x in c["components"])
                out.append(f"| {c['experience_id']} | {c['score']} ({c['evidence_score']}) | {comps} |")
            if len(d["candidates"]) > 6:
                out.append(f"| … {len(d['candidates']) - 6} more in JSON | | |")
            out += ["", "Excluded:"]
            for x in d["excluded"]:
                out.append(f"- {x['experience_id']}: {'; '.join(x['reasons'])}")
            for cc in d["constraint_checks"]:
                if cc["check"] in ("screen_budget", "evaluation_reserved"):
                    out.append(f"- check {cc['check']}: {cc['result']}")
            out.append("")
    if "evaluation" in trace:
        ev = trace["evaluation"]
        out += ["## Evaluation ledger (evaluator only)", "", ev["note"], ""]
        for e in ev["ledger"]:
            out.append(f"- **{e['label']}** — {e['experience_id']} ({e['context']}, day {e['day']}, {e['dimension']}): "
                       f"{e['direction']} ({e['strength']}), assistance {e['assistance']}, rule fit {e['rule_fit']}; "
                       f"anchor {e['training_anchor'] or 'none'}; structures practiced in training: {e['structures_already_practiced_in_training']}; "
                       f"rivals explaining all answers: {', '.join(e['rivals_explaining_all_answers']) or 'none'}")
        if not ev["ledger"]:
            out.append("- (no held-out results in this scenario)")
        out.append("")
    return "\n".join(out)
