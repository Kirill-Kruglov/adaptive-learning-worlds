"""Render a trace as Markdown with the three layers kept visually separate."""
from __future__ import annotations


def _evidence_line(e: dict) -> str:
    b = e.get("basis", {})
    basis = ""
    if "scored_trials" in b:
        tail = (f"P(≤{b['rule_consistent']}) by chance {b['chance_tail_lower']}" if e["direction"] == "contradicts"
                else f"P(≥{b['rule_consistent']}) by chance {b['chance_tail_upper']}")
        basis = f" — {b['rule_consistent']}/{b['scored_trials']} rule-consistent, {tail}"
    elif "observed_behavior" in b:
        basis = f" — mentor saw '{b['observed_behavior']}'"
    elif "from_contexts" in b:
        basis = f" — from {', '.join(b['from_contexts'])} to {b['to_context']}"
    elif "days_since_last_independent_support" in b:
        basis = f" — {b['days_since_last_independent_support']} days after last support"
    elif "alternating_run" in b:
        basis = f" — alternating run of {b['alternating_run']}"
    alt = f"<br>competing: {'; '.join(e['competing_explanations'])}" if e["competing_explanations"] else ""
    return (f"| `{e['evidence_id']}` | {e['concept_id']} | {e['dimension']} | **{e['direction']}** ({e['strength']}) | "
            f"{e['context']} | {e['source']}, assistance {e['assistance']} | {e['rule_id']}{basis}{alt} |")


def markdown(trace: dict) -> str:
    out = [f"# Trace: {trace['scenario_id']}", "",
           f"> {trace['disclaimer']}", "",
           f"Planner {trace['planner_version']} · interpreter {trace['interpreter_version']} · "
           f"catalog `{trace['catalog_digest']}` · scenario `{trace['scenario_digest']}`", ""]
    for s in trace["steps"]:
        head = f"## Step {s['step']}: {s['type']}" + (f" — {s['label']}" if s.get("label") else "")
        out += [head, ""]
        if s["type"] == "session":
            m = s["session"]
            out.append(f"Session `{m['session_id']}`, day {m['day']}, mode {m['mode']}."
                       + ("" if s["followed_last_recommendation"] is None else
                          f" Followed the last recommendation: **{'yes' if s['followed_last_recommendation'] else 'no'}** (fixtures are scripted)."))
            o = s["observed"]
            out += ["", "**1 · Observed** (raw input, no interpretation)", "",
                    f"- accepted events: {len(o['accepted_events'])}; mentor observations: {len(o['accepted_mentor_observations'])}"]
            for r in o["rejected"]:
                rid = r.get("event_id") or r.get("observation_id")
                out.append(f"- rejected `{rid}`: {r['reason']}" + (f" ({r['detail']})" if r.get("detail") else ""))
            for r in o["ignored"]:
                out.append(f"- ignored `{r.get('event_id') or r.get('observation_id')}`: {r['reason']}")
            for w in o["warnings"]:
                out.append(f"- warning: {w['warning']}" + (f" (after {w['after']}, next {w['next']})" if "after" in w else ""))
            i = s["interpreted"]
            out += ["", "**2 · Interpreted** (evidence with competing explanations)", ""]
            unscored = [t for t in i["trial_outcomes"] if t["status"] != "scored"]
            for t in unscored:
                out.append(f"- {t['experience_id']}/{t['trial_id']}: {t['status']}" + (f" — {t.get('reason') or t.get('note')}"))
            for n in i["notes"]:
                out.append(f"- note: {n.get('note', '')}" + (f" (mentor's own reading stored, not used: \"{n['mentor_interpretation_stored_not_used']}\")"
                                                         if n.get("mentor_interpretation_stored_not_used") else ""))
            if i["routed_to_holdout_ledger"]:
                out.append(f"- routed to held-out evaluation ledger (invisible to planner): {', '.join(i['routed_to_holdout_ledger'])}")
            if i["evidence"]:
                out += ["", "| Evidence | Concept | Dimension | Direction | Context | Source | Rule / basis |", "|---|---|---|---|---|---|---|"]
                out += [_evidence_line(e) for e in i["evidence"]]
            out += ["", "State after this step:", ""]
            for cid, c in s["state_after"].items():
                dims = ", ".join(f"{d}: {v}" for d, v in c["dimensions"].items())
                alt = c["alternative_explanations"]
                out.append(f"- **{cid}** — {dims}" + (f"; strategy fit {alt}" if alt else ""))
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
                       (f" (objective {sel['objective']}; targets {', '.join(sel['target_dimensions']) or '—'})" if sel["kind"] == "experience" else ""))
            for r in sel["reasons"]:
                out.append(f"  - {r}")
            if "mentor_override" in d:
                mo = d["mentor_override"]
                out.append(f"- Mentor override `{mo['directive_id']}`: {'applied' if mo['applied'] else 'NOT applied'} — {mo['reason']}")
                if mo["applied"]:
                    out.append(f"  - planner's own choice kept for review: {comp.get('experience_id', comp['kind'])}")
            if "tie_break" in d:
                out.append(f"- Tie between {', '.join(d['tie_break']['tied'])}: {d['tie_break']['rule']}")
            out += ["", "| Candidate | Score | Components |", "|---|---:|---|"]
            for c in d["candidates"][:6]:
                comps = "; ".join(f"{x['rule']} {x['points']:+d}" for x in c["components"])
                out.append(f"| {c['experience_id']} | {c['score']} | {comps} |")
            if len(d["candidates"]) > 6:
                out.append(f"| … {len(d['candidates']) - 6} more in JSON | | |")
            out += ["", "Excluded:"]
            for x in d["excluded"]:
                out.append(f"- {x['experience_id']}: {'; '.join(x['reasons'])}")
            out.append("")
    ev = trace["evaluation"]
    out += ["## Held-out evaluation ledger", "", ev["note"], ""]
    if ev["summary"]:
        for e in ev["summary"]:
            b = e["basis"]
            out.append(f"- {e['experience_id']} (context {e['context']}, day {e['day']}): {e['direction']} ({e['strength']}), "
                       f"assistance {e['assistance']}" + (f", {b.get('rule_consistent')}/{b.get('scored_trials')} rule-consistent, chance tail {b.get('chance_tail_upper')}" if b else ""))
    else:
        out.append("- (no held-out sessions in this scenario)")
    out.append("")
    return "\n".join(out)
