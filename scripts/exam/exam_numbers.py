"""
Exam numbers: the course concepts (lectures 4-6) applied to our data, for the Q&A of the defence.

  Q24/Q25  central tendency and spread of Reddit scores and poster likes; how far from normal
  Q22      association rules (support, confidence, lift, conviction) on the LLM labels
  Q32-Q36  networks from our data: subreddit x subreddit (shared authors), author-subreddit
           bipartite, and the reply network of the Fedorov comments, compared with an
           Erdos-Renyi graph of the same size
  Q37      spreading: how fast the Fedorov topic reached authors and subreddits after 15.07 20:02
  Q34      extra heavy tails: posters per city, comments per thread

Inputs (from the dataset folder, see README): data/clean/reddit_comments.csv,
data/clean/reddit_submissions.csv, data/clean/kartonky_clean.csv,
data/labels/llm_v1/all_claude-haiku-5-5/labels.jsonl.
Association rules use the uncorrected LLM labels of on-topic units (the report's PPI correction
is not applied here), so their shares differ slightly from the report.

No usernames are written anywhere: hubs are reported by degree and subreddit only.

Output: data/analysis/exam/
  report.md                 every number in Ukrainian, ready for the cheat sheet
  scores.csv                score / likes statistics per scope
  rules_{pooled,poster,comment}.csv
  subreddit_shared_authors.csv, subreddit_jaccard.csv
  network_stats.csv
  spread_hourly.csv

Usage: python scripts/exam/exam_numbers.py   (~3-6 min, needs networkx and scipy)
"""
import itertools
import math
import sys
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
from common import SUB_GROUP  # noqa: E402
import validate as V  # noqa: E402
from llm_label import all_units  # noqa: E402

DATA = ROOT / "data"
CLEAN = DATA / "clean"
LABELS = DATA / "labels" / "llm_v1" / "all_claude-haiku-5-5" / "labels.jsonl"
OUT = DATA / "analysis" / "exam"
DISMISSAL = pd.Timestamp("2026-07-15 20:02")  # Kyiv time, as in the report
SEED = 7
SUBS = list(SUB_GROUP)

lines = []  # report.md


def say(s=""):
    print(s)
    lines.append(s)


def pct(x, d=0):
    return f"{100 * x:.{d}f}%"


def num(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ")


# ---------- data ----------

def load_comments():
    cols = ["id", "parent_id", "link_id", "subreddit", "author", "score", "datetime_local",
            "text_removed", "author_deleted", "is_automod"]
    d = pd.read_csv(CLEAN / "reddit_comments.csv", usecols=cols, dtype=str, keep_default_na=False)
    d["score"] = pd.to_numeric(d.score, errors="coerce")
    d["dt"] = pd.to_datetime(d.datetime_local, errors="coerce")
    d["is_bot"] = d.is_automod == "True"
    d["real_author"] = (d.author_deleted != "True") & (d.author != "[deleted]") & ~d.is_bot
    d["group"] = d.subreddit.map(SUB_GROUP)
    return d


def load_submissions():
    cols = ["id", "subreddit", "author", "score", "num_comments", "author_deleted", "is_automod"]
    s = pd.read_csv(CLEAN / "reddit_submissions.csv", usecols=cols, dtype=str, keep_default_na=False)
    for c in ("score", "num_comments"):
        s[c] = pd.to_numeric(s[c], errors="coerce")
    s["real_author"] = (s.author_deleted != "True") & (s.author != "[deleted]") & (s.is_automod != "True")
    return s


# ---------- Q24 / Q25: central tendency, spread, normality ----------

def describe(x, name):
    x = pd.Series(x).dropna().astype(float)
    m, sd_s, sd_p = x.mean(), x.std(ddof=1), x.std(ddof=0)
    within = [((x - m).abs() <= k * sd_s).mean() for k in (1, 2, 3)]
    top1 = x.quantile(0.99)
    return {
        "scope": name, "n": len(x), "mean": m, "median": x.median(), "mode": x.mode().iloc[0],
        "sd_sample": sd_s, "sd_population": sd_p, "var_sample": x.var(ddof=1),
        "min": x.min(), "p25": x.quantile(.25), "p75": x.quantile(.75), "p90": x.quantile(.9),
        "p99": top1, "max": x.max(), "iqr": x.quantile(.75) - x.quantile(.25),
        "skew": stats.skew(x), "excess_kurtosis": stats.kurtosis(x),
        "within_1sd": within[0], "within_2sd": within[1], "within_3sd": within[2],
        "share_le_1": (x <= 1).mean(), "share_negative": (x < 0).mean(),
        "mean_without_top1pct": x[x <= top1].mean(),
        "top1pct_share_of_total": x[x > top1].sum() / x.sum() if x.sum() > 0 else np.nan,
    }


def q24(c, s, k, fed_ids):
    say("## Q24, Q25. Середнє, медіана, мода, розкид; чи нормальний розподіл")
    say()
    nb = c[~c.is_bot]
    rows = [describe(nb.score, "comments_all"),
            *[describe(nb.score[nb.group == g], f"comments_{g}") for g in ["ua", "ua_en", "intl"]],
            describe(nb.score[nb.id.isin(fed_ids)], "comments_fedorov"),
            describe(s.score[s.is_automod != "True"], "submissions_all"),
            describe(s.num_comments[s.is_automod != "True"], "submissions_num_comments"),
            describe(k.likes, "posters_likes")]
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "scores.csv", index=False)
    names = {"comments_all": "коментарі, усі 8 сабредітів", "comments_ua": "коментарі, ua",
             "comments_ua_en": "коментарі, ua_en", "comments_intl": "коментарі, intl",
             "comments_fedorov": "коментарі зі згадкою Федорова",
             "submissions_all": "дописи (score)", "submissions_num_comments": "дописи (кількість коментарів)",
             "posters_likes": "плакати (лайки на сайті архіву)"}
    say("Липень–серпень 2026, без AutoModerator. sd: вибіркове (n−1).")
    say()
    say("| що | n | середнє | медіана | мода | sd | асиметрія | у межах ±1 sd | ≤ 1 |")
    say("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        say(f"| {names[r['scope']]} | {num(r['n'])} | {r['mean']:.1f} | {r['median']:.0f} | {r['mode']:.0f} | "
            f"{r['sd_sample']:.1f} | {r['skew']:.1f} | {pct(r['within_1sd'])} | {pct(r['share_le_1'])} |")
    say()
    a = rows[0]
    say(f"- Коментарі: середнє {a['mean']:.1f}, медіана {a['median']:.0f}, мода {a['mode']:.0f}. "
        f"Середнє в {a['mean'] / max(a['median'], 1):.0f} раз більше за медіану, бо його тягне хвіст: "
        f"max {num(a['max'])}, 99-й перцентиль {a['p99']:.0f}; без верхнього 1% середнє {a['mean_without_top1pct']:.1f}; "
        f"верхній 1% коментарів має {pct(a['top1pct_share_of_total'])} усіх балів.")
    say(f"- Розкид: sd {a['sd_sample']:.1f}, IQR {a['iqr']:.0f} (від {a['p25']:.0f} до {a['p75']:.0f}). "
        f"sd більша за саме середнє, тому для score кращий опис: медіана + IQR.")
    say(f"- Вибірка vs генеральна сукупність: при n = {num(a['n'])} sd з n−1 і з n різняться на "
        f"{abs(a['sd_sample'] - a['sd_population']):.4f}. На 300 коментарях анотації різниця вже помітна: множник √(300/299) ≈ 1.0017.")
    say(f"- Нормальність: асиметрія {a['skew']:.0f}, ексцес {a['excess_kurtosis']:.0f} (у нормального обидва 0). "
        f"Правило 68–95–99.7 не працює: у межах ±1 sd лежить {pct(a['within_1sd'])}, ±2 sd {pct(a['within_2sd'], 1)}, "
        f"±3 sd {pct(a['within_3sd'], 1)} (більше, ніж 68%, бо sd роздута кількома вірусними коментарями, а майже всі решта "
        f"скупчені біля 1–6); негативних {pct(a['share_negative'], 1)}.")
    p = rows[-1]
    say(f"- Плакати: лайки на сайті архіву, середнє {p['mean']:.1f}, медіана {p['median']:.0f}, мода {p['mode']:.0f}, "
        f"асиметрія {p['skew']:.1f}. Лайки ставлять відвідувачі архіву, це не реакція вулиці.")
    say("- Висновок для тестів: score, лайки, активність авторів не нормальні, тому в проєкті частки й непараметричні методи: "
        "χ², бутстреп-ДІ, Спірмен у ДЗ 3, а не t-тест на сирих score.")
    say()


# ---------- Q22: association rules ----------

def baskets(lab):
    """One set of items per on-topic unit."""
    out = []
    for _, r in lab.iterrows():
        items = {f"тип={r.speech_act}", f"тон={r.sentiment}"}
        for t in [c for c in lab.columns if c.startswith("target_")]:
            if r[t] == "1":
                items.add("адресат=" + t.replace("target_", ""))
        for f in ("demand_main", "demand_second"):
            if r[f] not in ("none", None) and isinstance(r[f], str):
                items.add("вимога=" + r[f])
        if r.demand_main not in ("none", None) and isinstance(r.demand_main, str):
            items.add("є_вимога")
        if r.fedorov_stance in ("support", "against", "neutral"):
            items.add("Федоров=" + r.fedorov_stance)
        if r.irony == "1":
            items.add("іронія")
        items.add("джерело=" + r.source)
        out.append(frozenset(items))
    return out


def apriori(B, min_support, max_len=3):
    """Classic Apriori: frequent k-itemsets are built only from frequent (k-1)-itemsets."""
    n = len(B)
    counts = pd.Series([i for b in B for i in b]).value_counts() / n
    freq = {frozenset([i]): v for i, v in counts.items() if v >= min_support}
    level = list(freq)
    candidates_checked = len(counts)
    for k in range(2, max_len + 1):
        items = sorted({i for s in level for i in s})
        cand = set()
        for a, b in itertools.combinations(level, 2):
            u = a | b
            if len(u) == k and all(frozenset(x) in freq for x in itertools.combinations(u, k - 1)):
                cand.add(u)
        candidates_checked += len(cand)
        sup = {c: sum(1 for b in B if c <= b) / n for c in cand}
        level = [c for c, v in sup.items() if v >= min_support]
        freq.update({c: sup[c] for c in level})
        if not level:
            break
    return freq, candidates_checked, len(counts)


def rules_from(freq, min_conf):
    rows = []
    for s, sup in freq.items():
        if len(s) < 2:
            continue
        for r in range(1, len(s)):
            for lhs in map(frozenset, itertools.combinations(s, r)):
                rhs = s - lhs
                if len(rhs) != 1:
                    continue
                conf = sup / freq[lhs]
                if conf < min_conf:
                    continue
                sup_r = freq[rhs]
                lift = conf / sup_r
                conv = (1 - sup_r) / (1 - conf) if conf < 1 else math.inf
                rows.append({"lhs": " + ".join(sorted(lhs)), "rhs": next(iter(rhs)), "support": sup,
                             "confidence": conf, "lift": lift, "conviction": conv, "n_items": len(s)})
    return pd.DataFrame(rows).sort_values("lift", ascending=False)


def rule(B, lhs, rhs):
    n = len(B)
    lhs, rhs = set(lhs), set(rhs)
    a = sum(1 for b in B if lhs <= b)
    ab = sum(1 for b in B if (lhs | rhs) <= b)
    r = sum(1 for b in B if rhs <= b)
    conf = ab / a if a else float("nan")
    lift = conf / (r / n) if a and r else float("nan")
    conv = (1 - r / n) / (1 - conf) if a and conf < 1 else math.inf
    return ab / n, conf, lift, conv, a, ab


def q22(lab):
    say("## Q22. Асоціативні правила на мітках LLM")
    say()
    lab = lab[lab.on_topic == "yes"].copy()
    B_all = baskets(lab)
    # inside one source the source item is in every basket and only makes trivial rules
    B_p = [b - {"джерело=poster"} for b in B_all if "джерело=poster" in b]
    B_c = [b - {"джерело=comment"} for b in B_all if "джерело=comment" in b]
    say(f"Кошик = один текст на тему (плакат або коментар), товари = мітки LLM (тип висловлювання, адресати, "
        f"вимоги, позиція щодо Федорова, тон, іронія, джерело). Плакатів {num(len(B_p))}, коментарів {num(len(B_c))}. "
        "Мітки LLM без поправки PPI, тому частки трохи відрізняються від звіту.")
    say()
    say("Аналог «пиво і підгузки», правила, які ми перевіряли:")
    say()
    say("| правило | де | n(ліва) | support | confidence | lift | conviction |")
    say("|---|---|---|---|---|---|---|")
    checks = [
        (B_all, "усі", ["джерело=poster"], ["є_вимога"]),
        (B_all, "усі", ["джерело=comment"], ["тип=discussion"]),
        (B_all, "усі", ["є_вимога"], ["джерело=poster"]),
        (B_p, "плакати", ["адресат=syrskyi"], ["вимога=dismiss_syrskyi"]),
        (B_p, "плакати", ["Федоров=support"], ["вимога=return_fedorov"]),
        (B_c, "коментарі", ["Федоров=support"], ["вимога=return_fedorov"]),
        (B_p, "плакати", ["іронія"], ["тон=negative"]),
        (B_c, "коментарі", ["іронія"], ["тон=negative"]),
        (B_c, "коментарі", ["адресат=zelensky"], ["тон=negative"]),
        (B_p, "плакати", ["адресат=russia"], ["іронія"]),
    ]
    for B, where, l, r in checks:
        sup, conf, lift, conv, a, _ = rule(B, l, r)
        say(f"| {' + '.join(l)} → {' + '.join(r)} | {where} | {num(a)} | {sup:.3f} | {conf:.2f} | {lift:.2f} | "
            f"{'∞' if conv == math.inf else f'{conv:.2f}'} |")
    say()
    for B, tag, name in [(B_all, "pooled", "усі тексти"), (B_p, "poster", "плакати"), (B_c, "comment", "коментарі")]:
        freq, checked, n_items = apriori(B, min_support=0.02)
        R = rules_from(freq, min_conf=0.3)
        # "a specific demand -> there is a demand" holds by definition
        R = R[~((R.rhs == "є_вимога") & R.lhs.str.contains("вимога="))]
        R.to_csv(OUT / f"rules_{tag}.csv", index=False)
        brute = 2 ** n_items
        say(f"**{name}**: {n_items} різних товарів, отже повний перебір = 2^{n_items} ≈ {brute:.1e} наборів; "
            f"Apriori перевірив {num(checked)} кандидатів (min support 0.02), частих наборів {num(len(freq))}, "
            f"правил з confidence ≥ 0.3: {num(len(R))}. Топ-5 за lift (support ≥ 0.03):")
        say()
        top = R[R.support >= 0.03].head(5)
        for _, r in top.iterrows():
            say(f"- {r.lhs} → {r.rhs}: support {r.support:.3f}, confidence {r.confidence:.2f}, lift {r.lift:.2f}")
        say()
    say("Як читати lift: lift = 1.25 означає, що права частина трапляється на 25% частіше серед текстів з лівою частиною, "
        "ніж у середньому; lift = 1 означає незалежність. Conviction показує, наскільки рідше правило помилялося б, "
        "якби частини були незалежні.")
    say()


# ---------- Q32-Q36: networks ----------

def subreddit_network(c):
    a = c[c.real_author][["author", "subreddit"]].drop_duplicates()
    sets = {s: set(a.author[a.subreddit == s]) for s in SUBS}
    W = pd.DataFrame(0, index=SUBS, columns=SUBS)
    J = pd.DataFrame(0.0, index=SUBS, columns=SUBS)
    for x, y in itertools.product(SUBS, SUBS):
        inter = len(sets[x] & sets[y])
        W.loc[x, y] = inter
        J.loc[x, y] = inter / len(sets[x] | sets[y]) if sets[x] | sets[y] else 0
    W.to_csv(OUT / "subreddit_shared_authors.csv")
    J.round(4).to_csv(OUT / "subreddit_jaccard.csv")
    per_author = a.groupby("author").subreddit.nunique()
    return W, J, a, per_author


def graph_metrics(G, rng, n_sources=400):
    """Undirected simple graph -> metrics; shortest paths and betweenness approximated by sampling."""
    comps = sorted(nx.connected_components(G), key=len, reverse=True)
    lcc = G.subgraph(comps[0]).copy()
    deg = np.array([d for _, d in G.degree()])
    srcs = rng.choice(list(lcc.nodes), size=min(n_sources, lcc.number_of_nodes()), replace=False)
    dists = []
    for s in srcs:
        dists.extend(v for v in nx.single_source_shortest_path_length(lcc, s).values() if v > 0)
    return {
        "N": G.number_of_nodes(), "L": G.number_of_edges(), "avg_degree": deg.mean(),
        "median_degree": float(np.median(deg)), "max_degree": int(deg.max()),
        "share_degree_1": float((deg == 1).mean()), "density": nx.density(G),
        "components": len(comps), "lcc_share": len(comps[0]) / G.number_of_nodes(),
        "clustering_avg": nx.average_clustering(G), "transitivity": nx.transitivity(G),
        "mean_shortest_path_lcc": float(np.mean(dists)), "diameter_lcc_approx": int(max(dists)),
        "top1pct_nodes_share_of_edge_ends": float(np.sort(deg)[::-1][:max(1, len(deg) // 100)].sum() / deg.sum()),
    }, lcc


def reply_network(c, s, fed_ids, rng):
    """Directed: author of a Fedorov comment -> author of the comment or post it replies to."""
    who = dict(zip("t1_" + c.id, c.author.where(c.real_author)))
    who.update(dict(zip("t3_" + s.id, s.author.where(s.real_author))))
    f = c[c.id.isin(fed_ids) & c.real_author].copy()
    f["target"] = f.parent_id.map(who)
    resolved = f.target.notna().mean()
    e = f.dropna(subset=["target"])
    e = e[e.author != e.target]
    D = nx.DiGraph()
    for (u, v), w in e.groupby(["author", "target"]).size().items():
        D.add_edge(u, v, weight=w)
    G = D.to_undirected()
    m, lcc = graph_metrics(G, rng)
    m["reciprocity"] = nx.reciprocity(D)
    m["resolved_parents"] = resolved
    m["edges_raw"] = len(e)
    # Erdos-Renyi with the same N and L
    ER = nx.gnm_random_graph(m["N"], m["L"], seed=SEED)
    er, _ = graph_metrics(ER, rng)
    # betweenness on the largest component, approximated with k sampled sources
    k = min(500, lcc.number_of_nodes())
    bc = nx.betweenness_centrality(lcc, k=k, seed=SEED)
    top_bc = sorted(bc.items(), key=lambda x: -x[1])[:5]
    by_degree = sorted(G.degree(), key=lambda x: -x[1])[:5]
    hub_nodes = {n for n, _ in top_bc} | {n for n, _ in by_degree}
    hc = c[c.author.isin(hub_nodes) & c.real_author]
    home = hc.groupby("author").subreddit.agg(lambda x: x.value_counts().index[0])  # main subreddit, no names kept
    hubs = []
    for rank, (node, b) in enumerate(top_bc, 1):
        hubs.append({"rank": rank, "degree": G.degree(node), "in_degree": D.in_degree(node),
                     "out_degree": D.out_degree(node), "betweenness": b, "main_subreddit": home.get(node, "")})
    deg_hubs = [{"degree": d, "in_degree": D.in_degree(n), "main_subreddit": home.get(n, "")} for n, d in by_degree]
    # degree distribution: power-law slope on the tail (rough, log-log least squares, degree >= 2)
    deg = pd.Series([d for _, d in G.degree()]).value_counts().sort_index()
    tail = deg[deg.index >= 2]
    slope = np.polyfit(np.log(tail.index), np.log(tail.values), 1)[0] if len(tail) > 3 else float("nan")
    return m, er, hubs, deg_hubs, slope


def q32(c, s, fed_ids):
    rng = np.random.default_rng(SEED)
    say("## Q32–Q36. Мережі з наших даних")
    say()
    W, J, a, per_author = subreddit_network(c)
    say("### 1. Сабредіт × сабредіт (зважена неорієнтована мережа)")
    say()
    say("Вузли: 8 сабредітів (N = 8). Ребро: є хоча б один автор, що коментував в обох. "
        "Вага: кількість спільних авторів (липень–серпень, без видалених акаунтів і ботів). "
        "Діагональ: усього авторів у сабредіті.")
    say()
    say("| | " + " | ".join(SUBS) + " |")
    say("|---|" + "---|" * len(SUBS))
    for x in SUBS:
        say(f"| **{x}** | " + " | ".join(num(W.loc[x, y]) for y in SUBS) + " |")
    say()
    off = [(x, y) for x, y in itertools.combinations(SUBS, 2)]
    L = sum(W.loc[x, y] > 0 for x, y in off)
    strongest = sorted(off, key=lambda p: -J.loc[p])[:3]
    weakest = sorted(off, key=lambda p: J.loc[p])[:3]
    say(f"- Незважена: L = {L} з {len(off)} можливих, тобто майже повний граф: будь-які два сабредіти мають спільних авторів. "
        "Тому незважена матриця нічого не каже, інформація у вагах.")
    say("- Найсильніші зв'язки за Жаккаром (спільні / усі автори пари): " +
        "; ".join(f"{x}–{y} {J.loc[x, y]:.3f}" for x, y in strongest) + ".")
    say("- Найслабші: " + "; ".join(f"{x}–{y} {J.loc[x, y]:.4f}" for x, y in weakest) + ".")
    say()
    say("### 2. Автор–сабредіт (дводольна мережа)")
    say()
    n_auth = per_author.size
    say(f"Два типи вузлів: {num(n_auth)} авторів і 8 сабредітів; ребро автор–сабредіт, якщо автор там коментував: "
        f"L = {num(len(a))}. {pct((per_author == 1).mean(), 1)} авторів пишуть лише в одному сабредіті, "
        f"{pct((per_author >= 2).mean(), 1)} у двох і більше, {num((per_author >= 4).sum())} авторів у 4+. "
        "Проєкція на сабредіти дає мережу з пункту 1.")
    say()
    say("### 3. Мережа відповідей у розмові про Федорова (орієнтована)")
    say()
    m, er, hubs, deg_hubs, slope = reply_network(c, s, fed_ids, rng)
    pd.DataFrame([{"network": "reply_fedorov", **m}, {"network": "erdos_renyi_same_N_L", **er}]).to_csv(
        OUT / "network_stats.csv", index=False)
    say(f"Вузли: автори коментарів зі згадкою Федорова і ті, кому вони відповідали. Ребро A → B: A відповів на коментар "
        f"або допис B. Автора батьківського повідомлення знайшли для {pct(m['resolved_parents'])} коментарів "
        "(решта: видалений автор або батьківський коментар поза липнем–серпнем).")
    say()
    say("| метрика | наша мережа | випадкова Ердеша–Реньї з тими самими N і L |")
    say("|---|---|---|")
    rows = [("N (вузли)", "N", 0), ("L (ребра, неорієнтовані)", "L", 0), ("середній степінь ⟨k⟩ = 2L/N", "avg_degree", 2),
            ("медіанний степінь", "median_degree", 0), ("максимальний степінь", "max_degree", 0),
            ("частка вузлів зі степенем 1", "share_degree_1", None), ("щільність", "density", 6),
            ("компонент зв'язності", "components", 0), ("найбільша компонента, частка вузлів", "lcc_share", None),
            ("коефіцієнт кластеризації (середній)", "clustering_avg", 4), ("транзитивність", "transitivity", 4),
            ("середня найкоротша відстань (найбільша компонента)", "mean_shortest_path_lcc", 2),
            ("діаметр (оцінка)", "diameter_lcc_approx", 0),
            ("частка кінців ребер у топ-1% вузлів", "top1pct_nodes_share_of_edge_ends", None)]
    for label, key, d in rows:
        f = (lambda v: pct(v, 1)) if d is None else (lambda v, d=d: num(v, d))
        say(f"| {label} | {f(m[key])} | {f(er[key])} |")
    say()
    say(f"- Взаємність (A відповів B і B відповів A): {pct(m['reciprocity'], 1)} орієнтованих ребер.")
    say(f"- Хаби за степенем: " + "; ".join(f"степінь {h['degree']} (вхідних {h['in_degree']}, r/{h['main_subreddit']})"
                                            for h in deg_hubs) + ".")
    say(f"- Найвища посередницька центральність (betweenness, оцінка за 500 джерелами): " +
        "; ".join(f"#{h['rank']} {h['betweenness']:.3f}, степінь {h['degree']}, r/{h['main_subreddit']}" for h in hubs) + ".")
    say(f"- Нахил хвоста розподілу степенів у log-log (степінь ≥ 2, грубий МНК): {slope:.2f}. "
        "Це ілюстрація важкого хвоста, а не доведення степеневого закону (для цього потрібна перевірка Clauset et al.).")
    say(f"- Порівняння з ER: у випадковому графі ⟨k⟩ той самий, але максимальний степінь {er['max_degree']} проти "
        f"{m['max_degree']} у нас (хабів у ER немає: розподіл степенів пуассонівський). "
        "Хаби пояснює модель Барабаші–Альберт (переважне приєднання: на популярний коментар відповідають ще більше), а ER ні.")
    say()


# ---------- Q37: spreading ----------

def q37(c, fed_ids):
    say("## Q37. Поширення теми після звільнення (як SI-модель)")
    say()
    f = c[c.id.isin(fed_ids) & c.real_author & (c.dt >= DISMISSAL)].sort_values("dt")
    window = f[f.dt < DISMISSAL + pd.Timedelta(days=7)]
    first = window.drop_duplicates("author")
    total = len(first)
    if total == 0:
        say("Немає коментарів після 15.07 20:02 у даних.")
        return
    first = first.assign(h=(first.dt - DISMISSAL).dt.total_seconds() / 3600)
    hourly = first.groupby(np.floor(first.h).astype(int)).size().reindex(range(168), fill_value=0)
    cum = hourly.cumsum()
    pd.DataFrame({"hour_after": cum.index, "new_authors": hourly.values, "cumulative": cum.values,
                  "cumulative_share": cum.values / total}).to_csv(OUT / "spread_hourly.csv", index=False)
    say(f"«Заражений» = автор, який уперше за 7 днів після 15.07 20:02 написав коментар зі згадкою Федорова. "
        f"Усього за 7 днів: {num(total)} авторів.")
    say()
    marks = [1, 3, 6, 12, 24, 48, 72, 120]
    say("| годин після новини | " + " | ".join(str(h) for h in marks) + " |")
    say("|---|" + "---|" * len(marks))
    say("| частка «заражених» | " + " | ".join(pct(cum.iloc[h - 1] / total) for h in marks) + " |")
    say()
    half = int((cum >= total / 2).idxmax()) + 1
    say(f"- Половина авторів «заразилась» за перші {half} год. Крива насичується, як в SI: нових «вразливих» меншає.")
    fs = f.groupby("subreddit").dt.min()
    say("- Перша згадка після новини по сабредітах: " +
        "; ".join(f"r/{s} +{(t - DISMISSAL).total_seconds() / 60:.0f} хв" for s, t in fs.sort_values().items()) + ".")
    say("- Обережно: це «перша згадка», а не зараження від сусіда. Більшість людей дізнається з новин (зовнішнє джерело, "
        "як імпорт інфекції), а не з Reddit, тому β тут не оцінити без мережі контактів.")
    say()


# ---------- Q34 extra: more heavy tails ----------

def q34_extra(c, k):
    say("## Q34, додатково. Інші важкі хвости")
    say()
    city = k.city_norm.dropna().value_counts()
    say(f"- Плакати за містами: {num(len(city))} міст; перше місто ({city.index[0]}) має {pct(city.iloc[0] / city.sum())} плакатів, "
        f"топ-5 мають {pct(city.iloc[:5].sum() / city.sum())}; {num((city == 1).sum())} міст мають рівно один плакат.")
    th = c[~c.is_bot].groupby("link_id").size()
    top1 = th.sort_values(ascending=False).iloc[:max(1, len(th) // 100)].sum() / th.sum()
    say(f"- Коментарі за тредами: {num(len(th))} тредів, медіана {th.median():.0f} коментарів, максимум {num(th.max())}; "
        f"топ-1% тредів збирають {pct(top1)} коментарів.")
    say()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    say("# Числа до екзамену: поняття курсу на наших даних")
    say()
    say("Згенеровано `scripts/exam/exam_numbers.py`. Reddit: 8 сабредітів, липень–серпень 2026.")
    say()
    print("loading comments ...")
    c = load_comments()
    s = load_submissions()
    k = pd.read_csv(CLEAN / "kartonky_clean.csv")
    k["likes"] = pd.to_numeric(k.likes, errors="coerce")
    print("loading LLM labels ...")
    texts = all_units().set_index("unit_id").text
    lab = V.read_llm(LABELS, texts).reset_index()
    lab["source"] = np.where(lab.unit_id.str.startswith("C_"), "comment", "poster")
    fed_ids = set(lab.unit_id[lab.source == "comment"].str[2:])
    say(f"Коментарів {num(len(c))}, дописів {num(len(s))}, плакатів {num(len(k))}; "
        f"коментарів зі згадкою Федорова (пул LLM) {num(len(fed_ids))}.")
    say()
    q24(c, s, k, fed_ids)
    q22(lab)
    q32(c, s, fed_ids)
    q37(c, fed_ids)
    q34_extra(c, k)
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nwritten: {OUT / 'report.md'}")


if __name__ == "__main__":
    main()
