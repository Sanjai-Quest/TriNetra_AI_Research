"""Decision rules of existing systems, re-run on our five-checkpoint benchmark.

Each existing system below solves part of the problem. To compare them fairly we keep everything the same
(same journeys, same field capture plan, same weight/seal/photo readers) and swap only the decision rule:

  return-hub check   current practice: inspect at the return hub, blame the customer for any change
  ledger IDs         proof-of-delivery / EPCIS style: scanned seal and box IDs at every handover, no photos or weight
  visual check       TAMPAR style: compare each checkpoint's photos with the dispatch photos
  hub weighing       dimension-weight scanners at the hubs only
  D-S fusion         Dempster-Shafer fusion of all three readings, each discounted by its quality score
  TriNetra-Link      quality gate + interval rule (Algorithm 1)

The single-reading rules and the return-hub check have no quality gate: like the systems they stand for, they
take every reading at face value and never abstain.

Run:  python research/prior_techniques/compare.py --bench /path/to/sim/main --caches caches.pkl --out results/prior
"""
import argparse
import csv
import json
import pickle
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from trinetra_link.eval.pipeline import canonicalize_label, predict_trinetra_link  # noqa: E402
from trinetra_link.sim import study  # noqa: E402
from trinetra_link.topology import CUSTOMER_LABEL, K, LEGIT, STAGE_LABELS  # noqa: E402

DEGRADED = "ATTR_ABSTAIN_DEGRADED"


def first_change(seen):
    """seen[k] in {'ANOM', 'INTACT', 'UNK'} for k = 2..K. Blame the stage before the first ANOM; UNK counts as fine."""
    for k in range(2, K + 1):
        if seen.get(k) == "ANOM":
            return STAGE_LABELS[k - 1]
    return LEGIT


def single_reading_rule(raw, reading):
    return first_change({k: raw[k][reading][0] for k in raw})


def return_hub_check(raw):
    last = raw[K]
    changed = any(last[r][0] == "ANOM" for r in ("weight", "seal", "photo"))
    return CUSTOMER_LABEL if changed else LEGIT


def ds_combine(masses):
    """Dempster's rule on the frame {C (changed), U (unchanged)}. Each mass is (m_C, m_U, m_CU)."""
    c, u, cu = 0.0, 0.0, 1.0
    for mc, mu, mcu in masses:
        conflict = c * mu + u * mc
        if conflict >= 1.0:
            return 0.0, 0.0, 1.0
        c, u, cu = ((c * mc + c * mcu + cu * mc) / (1 - conflict),
                    (u * mu + u * mcu + cu * mu) / (1 - conflict),
                    (cu * mcu) / (1 - conflict))
    return c, u, cu


def ds_fusion(raw):
    """Each reading gives mass r to what it saw and 1 - r to 'don't know', r = its quality score (Shafer discounting).
    No reading is taken as fully certain (r <= 0.99): with r = 1, two readings that disagree leave nothing to combine.
    A checkpoint counts as changed or unchanged when that belief passes 0.5; otherwise it is undecided."""
    state = {}
    for k, readings in raw.items():
        masses = []
        for obs, r in readings.values():
            r = max(0.0, min(0.99, r))
            if obs == "ANOM":
                masses.append((r, 0.0, 1 - r))
            elif obs == "INTACT":
                masses.append((0.0, r, 1 - r))
        c, u, _ = ds_combine(masses)
        state[k] = "ANOM" if c > 0.5 else "INTACT" if u > 0.5 else "UNK"
    for k in range(2, K + 1):
        if state[k] == "ANOM":
            if all(state[j] == "INTACT" for j in range(2, k)):
                return STAGE_LABELS[k - 1]
            return DEGRADED
        if state[k] == "UNK":
            return DEGRADED if any(state[j] == "ANOM" for j in range(k + 1, K + 1)) else LEGIT
    return LEGIT


def plot(table, out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "serif", "font.size": 8, "pdf.fonttype": 42})
    names = [t["method"] for t in table][::-1]
    acc = [100 * t["stage_accuracy"] for t in table][::-1]
    mis = [100 * t["customer_misblame"] for t in table][::-1]
    colors = ["#1f4e79" if n == "TriNetra-Link" else "#9aa5b1" for n in names]
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(3.5, 1.9), sharey=True, gridspec_kw={"wspace": 0.08})
    a1.barh(names, acc, color=colors, height=0.62)
    a2.barh(names, mis, color=colors, height=0.62)
    for ax, vals, title, lim, ticks in ((a1, acc, "Stage accuracy (%)", 115, [0, 50, 100]),
                                        (a2, mis, "Customer mis-blame (%)", 70, [0, 25, 50])):
        ax.set_xlim(0, lim)
        ax.set_xticks(ticks)
        ax.set_title(title, fontsize=8)
        for y, v in enumerate(vals):
            ax.text(v + lim * 0.02, y, f"{v:.1f}", va="center", fontsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(axis="y", length=0)
    fig.savefig(out / "fig_prior_techniques.pdf", bbox_inches="tight")
    fig.savefig(out / "fig_prior_techniques.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


METHODS = ["Return-hub check", "Ledger IDs", "Visual check", "Hub weighing", "D-S fusion", "TriNetra-Link"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", required=True)
    ap.add_argument("--caches", help="pickle of (image features, visual scores) to skip recomputing them")
    ap.add_argument("--params", help="fit_params.json of the study (theta, visual threshold)")
    ap.add_argument("--out", default="results/prior_techniques")
    a = ap.parse_args()

    if a.caches:
        from trinetra_link.quality.gate import _IMAGE_FEATS_CACHE
        from trinetra_link.reconcile.visual import _VISUAL_SCORE_CACHE
        feats, vis = pickle.load(open(a.caches, "rb"))
        _IMAGE_FEATS_CACHE.update(feats)
        _VISUAL_SCORE_CACHE.update(vis)
    p = json.loads(Path(a.params).read_text())["local"] if a.params else {"theta": 0.70, "visual_threshold": 0.08}

    test = study.load_benchmark(a.bench, "test")
    gts, omegas = study._truth(test["rows"], "field")
    preds = {m: [] for m in METHODS}
    for j in test["journeys"]:
        attr = predict_trinetra_link(study.field_mask(j), theta=p["theta"], visual_threshold=p["visual_threshold"],
                                     visual_method="local", scales_config=test["scales"], scales_path=test["scales_path"])
        raw = {int(k): v for k, v in attr.per_modality_evidence["raw_evidence"].items()}
        preds["Return-hub check"].append(return_hub_check(raw))
        preds["Ledger IDs"].append(single_reading_rule(raw, "seal"))
        preds["Visual check"].append(single_reading_rule(raw, "photo"))
        preds["Hub weighing"].append(single_reading_rule(raw, "weight"))
        preds["D-S fusion"].append(ds_fusion(raw))
        preds["TriNetra-Link"].append(canonicalize_label(attr.label))

    cells = [r["assigned_cell"] for r in test["rows"]]
    last_mile = [i for i, c in enumerate(cells) if c == "last_mile_tamper"]
    table = []
    for m in METHODS:
        met = study._metrics(preds[m], gts, omegas)
        agent_on_customer = sum(preds[m][i] == CUSTOMER_LABEL for i in last_mile) / len(last_mile)
        table.append({"method": m, "stage_accuracy": met["stage_acc_det"], "customer_misblame": met["customer_misblame"],
                      "abstained_when_unclear": met["aar"], "agent_theft_blamed_on_customer": round(agent_on_customer, 4)})

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "prior_techniques.json").write_text(json.dumps({"n_test": len(gts), "mask": "field", "params": p,
                                                           "table": table}, indent=1))
    with open(out / "prior_techniques_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["journey_code", "cell", "omega", "truth", *METHODS])
        for i, r in enumerate(test["rows"]):
            w.writerow([r["journey_code"], cells[i], omegas[i], gts[i], *[preds[m][i] for m in METHODS]])

    plot(table, out)
    print(f"{len(gts)} test journeys, field capture plan\n")
    print(f"{'method':18s} {'stage acc':>9s} {'cust. misblame':>14s} {'abstain':>8s} {'agent theft -> cust.':>21s}")
    for t in table:
        print(f"{t['method']:18s} {100 * t['stage_accuracy']:8.1f}% {100 * t['customer_misblame']:13.1f}% "
              f"{100 * t['abstained_when_unclear']:7.1f}% {100 * t['agent_theft_blamed_on_customer']:20.1f}%")


if __name__ == "__main__":
    main()
