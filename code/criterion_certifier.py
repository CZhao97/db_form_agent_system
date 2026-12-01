"""Opt-in fixed-evidence certification. Never infers polarity from solved/score.

This module does not alter live routing or certify scientific entailment. Explicit
directional assessments must be supplied against a frozen, complete contract.
"""
import hashlib
import json

VERSION = "criterion-certification-v2.1"
STATES = {"supported", "contradicted", "unresolved", "conflicting"}


def normalized(text):
    return " ".join(text.split())


def any_state(states):
    if not states:
        raise ValueError("Empty ANY group")
    if "supported" in states:
        return "supported"
    if "conflicting" in states:
        return "conflicting"
    if all(s == "contradicted" for s in states):
        return "contradicted"
    return "unresolved"


def certify(contract, assessments, sources, original_label=None, original_accepted=None):
    """Assess only explicit propositions defined in contract, not model-selected ones.

    Exclusion propositions must be positive: e.g. is_excluded_formulation.
    Citation spans establish source occurrence, not entailment. That judgment is
    supplied by the assessor. Missing original source text blocks certification.
    """
    specs = contract["criteria"]
    ids = [s["id"] for s in specs]
    if not ids or len(ids) != len(set(ids)):
        raise ValueError("Contract must contain distinct criteria")
    if not any(s["role"] == "mandatory" for s in specs):
        raise ValueError("Contract requires a mandatory inclusion condition")
    for s in specs:
        if s["role"] not in {"mandatory", "exclusion", "optional"} or not s.get("proposition"):
            raise ValueError("Invalid criterion role/proposition")
        if s["role"] == "exclusion" and s.get("polarity") != "exclusion_trigger":
            raise ValueError("Exclusion must specify positive trigger polarity")
    groups = contract.get("any_groups", [])
    members = [m for g in groups for m in g["members"]]
    if len(members) != len(set(members)) or set(members) - set(ids):
        raise ValueError("Overlapping or unknown ANY members")
    group_ids = [g["id"] for g in groups]
    if len(group_ids) != len(set(group_ids)) or set(group_ids) & set(ids):
        raise ValueError("Duplicate ANY group ID")
    for g in groups:
        if not g["members"] or any(s["role"] != "mandatory" for s in specs if s["id"] in g["members"]):
            raise ValueError("ANY applies only to mandatory inclusion alternatives")
    amap = {a["id"]: a for a in assessments}
    if len(amap) != len(assessments) or set(amap) - set(ids):
        raise ValueError("Duplicate or unknown assessment IDs")
    states, reasons = {}, []
    for spec in specs:
        cid = spec["id"]
        a = amap.get(cid, {})
        state = a.get("evidence_state", "unresolved")
        if state not in STATES:
            raise ValueError("Invalid evidence state")
        linked_directions = set()
        for link in a.get("evidence", []):
            if link.get("direction") not in {"supported", "contradicted"}:
                reasons.append(cid + ": unrecognized evidence direction")
                continue
            if link.get("candidate_binding") != "target":
                reasons.append(cid + ": evidence not explicitly bound to target identity")
                continue
            source = sources.get(link.get("source_id"))
            quote = link.get("quote")
            if isinstance(source, str) and isinstance(quote, str) and normalized(quote):
                if normalized(quote) in normalized(source):
                    linked_directions.add(link.get("direction"))
        if {"supported", "contradicted"} <= linked_directions:
            state = "conflicting"
            reasons.append(cid + ": source-linked support and contradiction coexist")
        required = {"supported", "contradicted"} if state == "conflicting" else {state}
        if state != "unresolved" and not required <= linked_directions:
            state = "unresolved"
            reasons.append(cid + ": missing source-locatable directional evidence")
        if not a.get("evidence_state"):
            reasons.append(cid + ": no explicit evidence direction; solved/score ignored")
        states[cid] = state
    gates = {
        s["id"]: states[s["id"]]
        for s in specs
        if s["role"] == "mandatory" and s["id"] not in members
    }
    for g in groups:
        gates[g["id"]] = any_state([states[m] for m in g["members"]])
    excluded = [s["id"] for s in specs if s["role"] == "exclusion" and states[s["id"]] == "supported"]
    failed = [cid for cid, state in gates.items() if state == "contradicted"]
    conflicts = [cid for cid, state in gates.items() if state == "conflicting"]
    unknown = [cid for cid, state in gates.items() if state == "unresolved"]
    for s in specs:
        if s["role"] == "exclusion":
            if states[s["id"]] == "conflicting":
                conflicts.append(s["id"])
            if states[s["id"]] == "unresolved":
                unknown.append(s["id"])
    identity = contract.get("candidate_conflict", "unresolved")
    if identity not in {"clear", "conflicting", "unresolved"}:
        raise ValueError("Explicit candidate-conflict status required")
    if identity != "clear":
        (conflicts if identity == "conflicting" else unknown).append("candidate_conflict")
    if identity != "clear":
        label = "Insufficient Direct Evidence"
        reason = "target identity unresolved or conflicting; no target-level positive/negative certification"
    elif conflicts:
        label = "Insufficient Direct Evidence"
        reason = "conflicting required evidence needs explicit adjudication"
    elif excluded or failed:
        label = "Explicit Negative Evidence"
        reason = "supported exclusion or contradicted mandatory condition"
    elif unknown:
        label = "Insufficient Direct Evidence"
        reason = "unresolved or conflicting required evidence"
    else:
        label = "Confirmed"
        reason = "all inclusion gates supported; exclusions contradicted"
    return dict(
        rule_version=VERSION,
        original_agent_label=original_label,
        original_native_acceptance=original_accepted,
        contract_sha256=hashlib.sha256(json.dumps(contract, sort_keys=True).encode()).hexdigest(),
        reassessed_criterion_states=states,
        mandatory_gate_states=gates,
        resolution_status={
            k: "resolved" if v in {"supported", "contradicted"} else "open"
            for k, v in states.items()
        },
        rule_based_label_v2=(label if label != "Insufficient Direct Evidence" else None),
        accepted_v2=label == "Confirmed",
        certification_status=(
            "certified_support"
            if label == "Confirmed"
            else "certified_negative"
            if label == "Explicit Negative Evidence"
            else "not_certified"
        ),
        label_semantics="additive fixed-evidence certification, not a replacement four-class labeler",
        excluded=excluded,
        contradicted=failed,
        conflicting=conflicts,
        unresolved=unknown,
        reason_for_change=reason,
        diagnostics=reasons,
        interpretation="fixed-evidence rule output, not independent expert truth",
    )


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="JSON: contract, assessments, sources, original labels")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.input.resolve() == args.output.resolve() or args.output.exists():
        parser.error("Use a new output file; do not overwrite inputs or previous results")
    data = json.loads(args.input.read_text())
    result = certify(
        data["contract"],
        data["assessments"],
        data["sources"],
        data.get("original_agent_label"),
        data.get("original_native_acceptance"),
    )
    result["input_sha256"] = hashlib.sha256(args.input.read_bytes()).hexdigest()
    args.output.write_text(json.dumps(result, indent=2) + "\n")
