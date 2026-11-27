"""Analysis for the avatar experiment.

Export the three tabs of your Google Sheet as CSV into one folder
(assignments.csv, messages.csv, participants.csv), or use the local data/ folder.

Step 1 — make blind coding sheets for the behavioral rubric:
    python analysis/analyze.py coding-sheet --data data
  → data/coding_sheet.csv  (transcripts with condition hidden, order shuffled)
    Each coder fills in a copy: coded_coder1.csv, coded_coder2.csv (scores 0–10).

Step 2 — run all analyses and make the figures:
    python analysis/analyze.py results --data data [--equiv 0.5]
  → prints stats, writes figure1_ar.png, figure2_behavior.png, results_summary.csv,
    behavioral_features.csv (automatic counts to support the human coding)
"""

import argparse
import os
import re

import numpy as np
import pandas as pd
from scipy import stats

COND_LABELS = {"no_avatar": "No Avatar", "avatar": "Designed Avatar"}
COLORS = {"no_avatar": "#2a78d6", "avatar": "#eb6834"}
DIMENSIONS = ["social_courtesy", "emotional_expression", "social_connection", "humanlike_comm"]
DIM_LABELS = {
    "social_courtesy": "Social Courtesy",
    "emotional_expression": "Emotional Expression",
    "social_connection": "Social Connection",
    "humanlike_comm": "Human-like Communication",
}

# ------------------------------------------------------------- loading -------

def load(data_dir):
    p = pd.read_csv(os.path.join(data_dir, "participants.csv"))
    m = pd.read_csv(os.path.join(data_dir, "messages.csv"))
    n0 = len(p)
    p = p[~p["participant_id"].astype(str).str.startswith("TEST-")]
    n_test = n0 - len(p)
    failed = p[p["attn_passed"] != 1]
    p = p[p["attn_passed"] == 1].copy()
    print(f"Participants: {n0} rows, {n_test} test rows removed, "
          f"{len(failed)} failed attention check → {len(p)} analyzed")
    print(p["condition"].value_counts().rename(index=COND_LABELS).to_string(), "\n")
    m = m[m["participant_id"].isin(p["participant_id"])]
    return p, m


# --------------------------------------------- automatic behavior features ---
# Heuristic counts to SUPPORT (not replace) blind human coding.
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\U00002600-\U000027BF\U0001F1E6-\U0001F1FF]|[:;]-?[)(DPp]")
LEX = {
    "courtesy": r"\b(please|pls|thanks?|thank you|thx|ty|sorry|appreciate|excuse me|pardon)\b",
    "emotion": r"\b(haha+|lol|lmao|awesome|amazing|love|excited|wow|yay|cool|great|ugh|omg|nice|perfect)\b",
    "social": r"\b(how are you|you're (great|helpful|funny|awesome)|i enjoy|nice (talking|chatting)|"
              r"my (wife|husband|partner|friend|friends|family|kids|mom|dad|boyfriend|girlfriend)|i feel|"
              r"what about you|do you like)\b",
    "casual": r"\b(gonna|wanna|kinda|yeah|yep|nope|btw|tbh|idk|hmm+|ok+ay|cool|lol|dude|omg)\b",
}


def behavior_features(m):
    u = m[m["role"] == "user"].copy()
    u["content"] = u["content"].fillna("").astype(str)
    txt = u["content"].str.lower()
    u["words"] = txt.str.split().str.len()
    for k, pat in LEX.items():
        u[k] = txt.str.count(pat)
    u["emoji"] = u["content"].str.count(EMOJI_RE)
    u["exclaim"] = u["content"].str.count("!")
    u["question"] = u["content"].str.count(r"\?")
    agg = u.groupby("participant_id").agg(
        n_msgs=("content", "size"), n_words=("words", "sum"),
        **{k: (k, "sum") for k in [*LEX, "emoji", "exclaim", "question"]})
    # normalize per message so chattier people don't score higher automatically
    for k in [*LEX, "emoji", "exclaim", "question"]:
        agg[f"{k}_per_msg"] = agg[k] / agg["n_msgs"]
    return agg.reset_index()


# ------------------------------------------------------------- stats ---------

def cohens_d_ci(a, b, conf=0.95):
    na, nb = len(a), len(b)
    sp = np.sqrt(((na - 1) * a.var(ddof=1) + (nb - 1) * b.var(ddof=1)) / (na + nb - 2))
    d = (a.mean() - b.mean()) / sp if sp > 0 else 0.0
    se = np.sqrt((na + nb) / (na * nb) + d ** 2 / (2 * (na + nb)))
    z = stats.norm.ppf(1 - (1 - conf) / 2)
    return d, d - z * se, d + z * se


def compare(a, b, label, equiv=None):
    """a = avatar, b = no_avatar."""
    t = stats.ttest_ind(a, b, equal_var=False)
    u = stats.mannwhitneyu(a, b, alternative="two-sided")
    d, lo, hi = cohens_d_ci(a, b)
    row = dict(measure=label, n_avatar=len(a), n_no_avatar=len(b),
               mean_avatar=a.mean(), sd_avatar=a.std(ddof=1),
               mean_no_avatar=b.mean(), sd_no_avatar=b.std(ddof=1),
               welch_t=t.statistic, welch_p=t.pvalue, mwu_U=u.statistic, mwu_p=u.pvalue,
               cohens_d=d, d_ci_low=lo, d_ci_high=hi)
    if equiv:
        # TOST on Cohen's d bounds converted to raw units with pooled SD
        sp = np.sqrt((a.var(ddof=1) + b.var(ddof=1)) / 2)
        bound = equiv * sp
        p_lower = stats.ttest_ind(a + bound, b, equal_var=False, alternative="greater").pvalue
        p_upper = stats.ttest_ind(a - bound, b, equal_var=False, alternative="less").pvalue
        row.update(tost_bound_d=equiv, tost_p=max(p_lower, p_upper))
    return row


def holm(pvals):
    order = np.argsort(pvals)
    adj = np.empty(len(pvals))
    running = 0
    for rank, i in enumerate(order):
        running = max(running, min(1, (len(pvals) - rank) * pvals[i]))
        adj[i] = running
    return adj


def icc_2_1(x, y):
    """ICC(2,1): two-way random, absolute agreement, single rater."""
    data = np.column_stack([x, y]).astype(float)
    n, k = data.shape
    gm = data.mean()
    msr = k * ((data.mean(1) - gm) ** 2).sum() / (n - 1)
    msc = n * ((data.mean(0) - gm) ** 2).sum() / (k - 1)
    sse = ((data - data.mean(1, keepdims=True) - data.mean(0, keepdims=True) + gm) ** 2).sum()
    mse = sse / ((n - 1) * (k - 1))
    return (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)


# ------------------------------------------------------------- figures -------

def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_color("#b5b4ad")
    ax.spines["bottom"].set_color("#b5b4ad")
    ax.tick_params(colors="#55554f")
    ax.yaxis.grid(True, color="#e8e7e2", linewidth=0.8)
    ax.set_axisbelow(True)


def mean_ci(x):
    x = np.asarray(x, float)
    se = x.std(ddof=1) / np.sqrt(len(x))
    return x.mean(), se * stats.t.ppf(0.975, len(x) - 1)


def figure1(p, row, out):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(5, 4.5), dpi=200)
    for i, c in enumerate(["no_avatar", "avatar"]):
        vals = p.loc[p["condition"] == c, "ar_mean"]
        mu, ci = mean_ci(vals)
        ax.bar(i, mu, width=0.55, color=COLORS[c], zorder=2)
        ax.errorbar(i, mu, yerr=ci, color="#2b2b28", capsize=6, lw=1.5, zorder=3)
        jitter = np.random.default_rng(i).uniform(-0.12, 0.12, len(vals))
        ax.scatter(i + jitter, vals, s=14, color="white", edgecolor="#2b2b28", lw=0.7, zorder=4)
        ax.text(i + 0.31, mu, f"M = {mu:.2f}", ha="left", va="center", color="#2b2b28", fontsize=9)
    ax.set_xticks([0, 1], [f"{COND_LABELS[c]}\n(n={(p['condition'] == c).sum()})"
                           for c in ["no_avatar", "avatar"]])
    ax.set_ylim(1, 7.6)
    ax.set_ylabel("Anthropomorphic response (1–7)")
    p_txt = f"Welch t = {row['welch_t']:.2f}, p = {row['welch_p']:.3f}, d = {row['cohens_d']:.2f}"
    ax.set_title("Self-reported anthropomorphic response\n" + p_txt, fontsize=10, color="#2b2b28")
    _style(ax)
    fig.tight_layout()
    fig.savefig(out)
    print("wrote", out)


def figure2(coded, rows, out):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=200)
    x = np.arange(len(DIMENSIONS))
    w = 0.36
    for j, c in enumerate(["no_avatar", "avatar"]):
        mus, cis = zip(*[mean_ci(coded.loc[coded["condition"] == c, d]) for d in DIMENSIONS])
        ax.bar(x + (j - 0.5) * (w + 0.02), mus, width=w, color=COLORS[c],
               label=COND_LABELS[c], zorder=2)
        ax.errorbar(x + (j - 0.5) * (w + 0.02), mus, yerr=cis, fmt="none",
                    color="#2b2b28", capsize=4, lw=1.2, zorder=3)
    for i, d in enumerate(DIMENSIONS):
        p_adj = rows[d]["p_holm"]
        lab = "ns" if p_adj >= 0.05 else ("*" if p_adj >= 0.01 else "**")
        top = coded[DIMENSIONS].max().max()
        ax.text(i, min(10.3, top + 0.8), lab, ha="center", color="#2b2b28")
    ax.set_xticks(x, [DIM_LABELS[d] for d in DIMENSIONS])
    ax.set_ylim(0, 11)
    ax.set_ylabel("Behavioral score (0–10)")
    ax.set_title("Behavioral anthropomorphism by condition (Holm-adjusted)", fontsize=10,
                 color="#2b2b28")
    ax.legend(frameon=False, loc="upper right")
    _style(ax)
    fig.tight_layout()
    fig.savefig(out)
    print("wrote", out)


# ------------------------------------------------------------- commands ------

def cmd_coding_sheet(args):
    p, m = load(args.data)
    rng = np.random.default_rng(42)
    ids = p["participant_id"].tolist()
    rng.shuffle(ids)
    rows = []
    for i, pid in enumerate(ids, 1):
        conv = m[m["participant_id"] == pid].sort_values("turn")
        transcript = "\n".join(
            f"{'USER' if r.role == 'user' else 'AI'}: {r.content}" for r in conv.itertuples())
        rows.append({"code": f"P{i:03d}", "transcript": transcript, **{d: "" for d in DIMENSIONS}})
    sheet = pd.DataFrame(rows)
    key = pd.DataFrame({"code": sheet["code"], "participant_id": ids})
    sheet.to_csv(os.path.join(args.data, "coding_sheet.csv"), index=False)
    key.to_csv(os.path.join(args.data, "coding_key_DO_NOT_SHARE_WITH_CODERS.csv"), index=False)
    print(f"Wrote coding_sheet.csv ({len(sheet)} transcripts). Coders score only USER lines, 0–10.")


def cmd_results(args):
    p, m = load(args.data)
    av, na = (p.loc[p["condition"] == c, "ar_mean"] for c in ["avatar", "no_avatar"])
    results = []

    # Internal consistency of the AR scale
    items = [c for c in p.columns if c.startswith("ar_") and c != "ar_mean"]
    X = p[items].astype(float)
    k = len(items)
    alpha = k / (k - 1) * (1 - X.var(ddof=1).sum() / X.sum(axis=1).var(ddof=1))
    print(f"AR scale Cronbach's alpha = {alpha:.2f} ({k} items)")

    ar = compare(av, na, "AR (self-report)", args.equiv)
    results.append(ar)
    print("\n== H1: Self-reported anthropomorphic response ==")
    for k_, v in ar.items():
        print(f"  {k_:>15}: {v:.3f}" if isinstance(v, float) else f"  {k_:>15}: {v}")

    # Manipulation check
    if "mc_visual_human" in p:
        mc = compare(p.loc[p.condition == "avatar", "mc_visual_human"].astype(float),
                     p.loc[p.condition == "no_avatar", "mc_visual_human"].astype(float),
                     "Manipulation check: LOOKED human-like")
        results.append(mc)
        print(f"\nManipulation check (looked human-like): avatar {mc['mean_avatar']:.2f} vs "
              f"no avatar {mc['mean_no_avatar']:.2f}, p = {mc['welch_p']:.4f}")

    # Automatic behavioral features
    feats = behavior_features(m).merge(p[["participant_id", "condition"]], on="participant_id")
    feats.to_csv(os.path.join(args.data, "behavioral_features.csv"), index=False)
    print("\nAutomatic feature means (per message):")
    cols = [c for c in feats.columns if c.endswith("_per_msg")] + ["n_msgs", "n_words"]
    print(feats.groupby("condition")[cols].mean().rename(index=COND_LABELS).round(2).T.to_string())

    figure1(p, ar, os.path.join(args.data, "figure1_ar.png"))

    # Human-coded behavioral rubric
    c1 = os.path.join(args.data, "coded_coder1.csv")
    c2 = os.path.join(args.data, "coded_coder2.csv")
    key_path = os.path.join(args.data, "coding_key_DO_NOT_SHARE_WITH_CODERS.csv")
    if os.path.exists(c1) and os.path.exists(key_path):
        key = pd.read_csv(key_path)
        a = pd.read_csv(c1)
        if os.path.exists(c2):
            b = pd.read_csv(c2)
            merged = a.merge(b, on="code", suffixes=("_1", "_2"))
            print("\nInter-rater reliability, ICC(2,1):")
            for d in DIMENSIONS:
                print(f"  {DIM_LABELS[d]:<26} {icc_2_1(merged[d + '_1'], merged[d + '_2']):.2f}")
            for d in DIMENSIONS:
                merged[d] = merged[[d + "_1", d + "_2"]].mean(axis=1)
            coded = merged[["code", *DIMENSIONS]]
        else:
            print("\n(Only one coder file found — no reliability estimate.)")
            coded = a[["code", *DIMENSIONS]]
        coded = coded.merge(key, on="code").merge(p[["participant_id", "condition"]],
                                                  on="participant_id")
        dim_rows = [compare(coded.loc[coded.condition == "avatar", d].astype(float),
                            coded.loc[coded.condition == "no_avatar", d].astype(float),
                            DIM_LABELS[d], args.equiv) for d in DIMENSIONS]
        adj = holm(np.array([r["welch_p"] for r in dim_rows]))
        for r, pa in zip(dim_rows, adj):
            r["p_holm"] = pa
        print("\n== Behavioral rubric (Holm-adjusted across 4 dimensions) ==")
        print(pd.DataFrame(dim_rows)[["measure", "mean_avatar", "mean_no_avatar", "welch_p",
                                      "p_holm", "cohens_d"]].round(3).to_string(index=False))
        results.extend(dim_rows)
        figure2(coded, dict(zip(DIMENSIONS, dim_rows)), os.path.join(args.data, "figure2_behavior.png"))
    else:
        print("\n(No coded_coder1.csv yet — run `coding-sheet`, have coders score, then rerun.)")

    pd.DataFrame(results).to_csv(os.path.join(args.data, "results_summary.csv"), index=False)
    print("\nwrote results_summary.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    s1 = sub.add_parser("coding-sheet")
    s1.add_argument("--data", default="data")
    s2 = sub.add_parser("results")
    s2.add_argument("--data", default="data")
    s2.add_argument("--equiv", type=float, default=None,
                    help="Equivalence bound in Cohen's d for TOST, e.g. 0.5")
    args = ap.parse_args()
    {"coding-sheet": cmd_coding_sheet, "results": cmd_results}[args.cmd](args)
