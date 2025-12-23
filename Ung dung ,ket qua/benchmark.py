import os
import csv
import math
import time
import random
import argparse
import statistics
import tracemalloc
from typing import List, Tuple, Dict

import pandas as pd
from docx import Document
from docx.shared import Pt, Cm

try:
    import matplotlib.pyplot as plt
except Exception:
    plt = None

Edge = Tuple[int, int, int]  # (u, v, w)


# -----------------------------
# Graph generation
# -----------------------------
def gen_sparse_edges(n: int, c: int, rng: random.Random) -> List[Tuple[int, int]]:
    m = max(1, c * n)
    edges = set()
    while len(edges) < m:
        u = rng.randrange(n)
        v = rng.randrange(n)
        if u != v:
            edges.add((u, v))
    return list(edges)


def gen_dense_edges(n: int, p: float, rng: random.Random) -> List[Tuple[int, int]]:
    edges = []
    for u in range(n):
        for v in range(n):
            if u != v and rng.random() < p:
                edges.append((u, v))
    if not edges and n >= 2:
        edges.append((0, 1))
    return edges


def weights_nonneg(base: List[Tuple[int, int]], rng: random.Random) -> List[Edge]:
    return [(u, v, rng.randint(1, 20)) for u, v in base]


def weights_neg_no_cycle(n: int, base: List[Tuple[int, int]], rng: random.Random) -> List[Edge]:
    # ensure DAG (u < v) => no cycle => no negative cycle
    dag = [(u, v) for (u, v) in base if u < v]
    if len(dag) < max(1, n - 1):
        dag = [(i, i + 1) for i in range(n - 1)]
    return [(u, v, rng.randint(-10, 20)) for (u, v) in dag]


def weights_neg_cycle(n: int, base: List[Tuple[int, int]], rng: random.Random) -> List[Edge]:
    edges = weights_nonneg(base, rng)
    if n >= 3:
        edges.append((0, 1, 1))
        edges.append((1, 2, 1))
        edges.append((2, 0, -5))  # total -3
    return edges


# -----------------------------
# Algorithms + instrumentation
# -----------------------------
def dijkstra(n: int, edges: List[Edge], src: int = 0) -> int:
    import heapq
    g = [[] for _ in range(n)]
    for u, v, w in edges:
        g[u].append((v, w))

    dist = [math.inf] * n
    dist[src] = 0.0
    pq = [(0.0, src)]
    relax = 0

    while pq:
        d, u = heapq.heappop(pq)
        if d != dist[u]:
            continue
        for v, w in g[u]:
            nd = d + w
            if nd < dist[v]:
                dist[v] = nd
                relax += 1
                heapq.heappush(pq, (nd, v))
    return relax


def bellman_ford(n: int, edges: List[Edge], src: int = 0, early_termination: bool = True) -> Tuple[int, bool]:
    dist = [math.inf] * n
    dist[src] = 0.0
    relax = 0

    for _ in range(n - 1):
        updated = False
        for u, v, w in edges:
            if dist[u] != math.inf and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                relax += 1
                updated = True
        if early_termination and not updated:
            break

    # detect negative cycle
    has_neg_cycle = False
    for u, v, w in edges:
        if dist[u] != math.inf and dist[u] + w < dist[v]:
            has_neg_cycle = True
            break

    return relax, has_neg_cycle


def run_with_memory(func, *args, **kwargs):
    tracemalloc.start()
    t0 = time.perf_counter()
    out = func(*args, **kwargs)
    t1 = time.perf_counter()
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    runtime_ms = (t1 - t0) * 1000.0
    peak_mb = peak / (1024.0 * 1024.0)
    return runtime_ms, peak_mb, out


# -----------------------------
# Stats
# -----------------------------
def ci95(mean: float, std: float, n: int) -> Tuple[float, float]:
    if n < 2 or math.isnan(std):
        return float("nan"), float("nan")
    half = 1.96 * std / math.sqrt(n)
    return mean - half, mean + half


def summarize(metric_rows: List[Dict]) -> pd.DataFrame:
    df = pd.DataFrame(metric_rows)
    group_cols = ["case", "density", "V", "E", "algorithm", "metric"]
    out = []
    for key, g in df.groupby(group_cols, dropna=False):
        vals = g["value"].astype(float).tolist()
        n = len(vals)
        mean = statistics.mean(vals) if n else float("nan")
        std = statistics.stdev(vals) if n > 1 else float("nan")
        lo, hi = ci95(mean, std, n)
        out.append({
            "case": key[0],
            "density": key[1],
            "V": int(key[2]),
            "E": int(key[3]),
            "algorithm": key[4],
            "metric": key[5],
            "n": n,
            "mean": mean,
            "std": std,
            "ci95_low": lo,
            "ci95_high": hi,
        })
    return pd.DataFrame(out)


# -----------------------------
# Word tables
# -----------------------------
def set_doc_style(doc: Document):
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    sec = doc.sections[0]
    sec.top_margin = Cm(2.5)
    sec.bottom_margin = Cm(2.5)
    sec.left_margin = Cm(3.0)
    sec.right_margin = Cm(2.0)


def add_df_table(doc: Document, title: str, df: pd.DataFrame):
    p = doc.add_paragraph(title)
    p.runs[0].bold = True

    table = doc.add_table(rows=1, cols=len(df.columns))
    table.style = "Table Grid"
    hdr = table.rows[0].cells
    for j, col in enumerate(df.columns):
        hdr[j].text = str(col)

    for _, row in df.iterrows():
        cells = table.add_row().cells
        for j, col in enumerate(df.columns):
            cells[j].text = str(row[col])

    doc.add_paragraph("")


def build_report_tables(summary_df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    # helper to format mean±std and CI
    def one_table(case, density, metric, algo_list):
        sub = summary_df[(summary_df["case"] == case) & (summary_df["density"] == density) & (summary_df["metric"] == metric)]
        rows = []
        for V in sorted(sub["V"].unique()):
            sV = sub[sub["V"] == V]
            E = int(sV["E"].iloc[0])
            for alg in algo_list:
                r = sV[sV["algorithm"] == alg]
                if r.empty:
                    continue
                r = r.iloc[0]
                mean = float(r["mean"])
                std = float(r["std"]) if pd.notna(r["std"]) else float("nan")
                n = int(r["n"])
                lo = r["ci95_low"]
                hi = r["ci95_high"]
                rows.append({
                    "case": case,
                    "density": density,
                    "|V|": int(V),
                    "|E|": E,
                    "algorithm": alg,
                    "metric": metric,
                    "n": n,
                    "mean±std": f"{mean:.3f} ± {std:.3f}" if pd.notna(std) else f"{mean:.3f}",
                    "CI95": f"[{lo:.3f}, {hi:.3f}]" if pd.notna(lo) and pd.notna(hi) else "NA",
                })
        return pd.DataFrame(rows)

    tables = {}

    # Setup table (Bảng 1)
    tables["Bảng 1. Thiết lập thực nghiệm"] = pd.DataFrame([
        {"Thông số": "Thuật toán", "Giá trị": "Dijkstra, Bellman–Ford"},
        {"Thông số": "Loại đồ thị", "Giá trị": "Sparse (E≈cV), Dense (E≈pV^2)"},
        {"Thông số": "Kịch bản trọng số", "Giá trị": "nonneg; neg_no_cycle; neg_cycle"},
        {"Thông số": "Số lần chạy (n)", "Giá trị": "n lần / cấu hình (xem cột n trong summary.csv)"},
        {"Thông số": "Chỉ số đo", "Giá trị": "runtime_ms, peak_mb, relaxations, neg_cycle_detect_rate"},
        {"Thông số": "Thống kê", "Giá trị": "Mean ± Std, CI95"},
    ])

    # Runtime tables
    tables["Bảng 2. Runtime (ms) – Nonneg, Sparse"] = one_table("nonneg", "sparse", "runtime_ms", ["Dijkstra", "Bellman-Ford"])
    tables["Bảng 3. Runtime (ms) – Nonneg, Dense"] = one_table("nonneg", "dense", "runtime_ms", ["Dijkstra", "Bellman-Ford"])

    # Memory tables
    tables["Bảng 4. Peak memory (MB) – Nonneg, Sparse"] = one_table("nonneg", "sparse", "peak_mb", ["Dijkstra", "Bellman-Ford"])
    tables["Bảng 5. Peak memory (MB) – Nonneg, Dense"] = one_table("nonneg", "dense", "peak_mb", ["Dijkstra", "Bellman-Ford"])

    # Relaxations tables
    tables["Bảng 6. Relaxations – Nonneg, Sparse"] = one_table("nonneg", "sparse", "relaxations", ["Dijkstra", "Bellman-Ford"])
    tables["Bảng 7. Relaxations – Nonneg, Dense"] = one_table("nonneg", "dense", "relaxations", ["Dijkstra", "Bellman-Ford"])

    # Negative weights note table
    tables["Bảng 8. Trọng số âm và chu trình âm"] = pd.DataFrame([
        {"Trường hợp": "neg_no_cycle", "Dijkstra": "Không đảm bảo đúng", "Bellman–Ford": "Đúng"},
        {"Trường hợp": "neg_cycle", "Dijkstra": "Không áp dụng", "Bellman–Ford": "Phát hiện chu trình âm"},
    ])

    # Neg cycle detection (rate)
    sub = summary_df[(summary_df["case"] == "neg_cycle") & (summary_df["metric"] == "neg_cycle_detect_rate") & (summary_df["algorithm"] == "Bellman-Ford")]
    if sub.empty:
        tables["Bảng 9. Tỷ lệ phát hiện chu trình âm"] = pd.DataFrame([{"|V|": "NA", "density": "NA", "detect_rate_mean": "NA"}])
    else:
        rows = []
        for density in sorted(sub["density"].unique()):
            s2 = sub[sub["density"] == density]
            for V in sorted(s2["V"].unique()):
                r = s2[s2["V"] == V].iloc[0]
                rows.append({"density": density, "|V|": int(V), "n": int(r["n"]), "detect_rate_mean": f"{float(r['mean']):.3f}"})
        tables["Bảng 9. Tỷ lệ phát hiện chu trình âm"] = pd.DataFrame(rows)

    return tables


# -----------------------------
# Charts
# -----------------------------
def plot_charts(summary_df: pd.DataFrame, out_dir: str):
    if plt is None:
        print("[WARN] matplotlib not available -> skip charts")
        return
    charts_dir = os.path.join(out_dir, "charts")
    os.makedirs(charts_dir, exist_ok=True)

    def plot_metric(case, density, metric, ylabel, fname):
        sub = summary_df[(summary_df["case"] == case) & (summary_df["density"] == density) & (summary_df["metric"] == metric)]
        if sub.empty:
            return
        plt.figure()
        for alg in sorted(sub["algorithm"].unique()):
            s2 = sub[sub["algorithm"] == alg].sort_values("V")
            plt.plot(s2["V"], s2["mean"], marker="o", label=alg)
        plt.xlabel("|V|")
        plt.ylabel(ylabel)
        plt.title(f"{metric} vs |V| ({case}, {density})")
        plt.legend()
        plt.tight_layout()
        plt.savefig(os.path.join(charts_dir, fname), dpi=200)
        plt.close()

    for density in ["sparse", "dense"]:
        plot_metric("nonneg", density, "runtime_ms", "Runtime (ms)", f"runtime_nonneg_{density}.png")
        plot_metric("nonneg", density, "peak_mb", "Peak Memory (MB)", f"memory_nonneg_{density}.png")
        plot_metric("nonneg", density, "relaxations", "Relaxations (count)", f"relax_nonneg_{density}.png")


# -----------------------------
# Main pipeline
# -----------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="results", help="output folder")
    ap.add_argument("--n", type=int, default=30, help="runs per configuration")
    ap.add_argument("--sizes", type=int, nargs="+", default=[200, 500, 1000, 2000], help="list of V sizes")
    ap.add_argument("--sparse_c", type=int, default=6, help="E ≈ cV for sparse")
    ap.add_argument("--dense_p", type=float, default=0.01, help="probability p for dense edges")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--plots", action="store_true", help="save charts")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    rng = random.Random(args.seed)

    runs_rows = []
    metric_rows = []

    cases = ["nonneg", "neg_no_cycle", "neg_cycle"]
    densities = ["sparse", "dense"]

    for case in cases:
        for density in densities:
            for V in args.sizes:
                base = gen_sparse_edges(V, args.sparse_c, rng) if density == "sparse" else gen_dense_edges(V, args.dense_p, rng)

                for r in range(args.n):
                    if case == "nonneg":
                        edges = weights_nonneg(base, rng)
                    elif case == "neg_no_cycle":
                        edges = weights_neg_no_cycle(V, base, rng)
                    else:
                        edges = weights_neg_cycle(V, base, rng)

                    E = len(edges)

                    # Dijkstra only for nonneg
                    if case == "nonneg":
                        t, mem_mb, relax = run_with_memory(dijkstra, V, edges, 0)
                        runs_rows.append({
                            "case": case, "density": density, "V": V, "E": E, "algorithm": "Dijkstra", "run": r,
                            "runtime_ms": t, "peak_mb": mem_mb, "relaxations": relax, "status": "ok"
                        })
                        metric_rows += [
                            {"case": case, "density": density, "V": V, "E": E, "algorithm": "Dijkstra", "metric": "runtime_ms", "value": t},
                            {"case": case, "density": density, "V": V, "E": E, "algorithm": "Dijkstra", "metric": "peak_mb", "value": mem_mb},
                            {"case": case, "density": density, "V": V, "E": E, "algorithm": "Dijkstra", "metric": "relaxations", "value": relax},
                        ]
                    else:
                        # still record that it's invalid (evidence)
                        runs_rows.append({
                            "case": case, "density": density, "V": V, "E": E, "algorithm": "Dijkstra", "run": r,
                            "runtime_ms": float("nan"), "peak_mb": float("nan"), "relaxations": float("nan"), "status": "invalid"
                        })

                    # Bellman-Ford for all cases
                    t, mem_mb, (relax, neg) = run_with_memory(bellman_ford, V, edges, 0, True)
                    status = "neg_cycle" if neg else "ok"
                    runs_rows.append({
                        "case": case, "density": density, "V": V, "E": E, "algorithm": "Bellman-Ford", "run": r,
                        "runtime_ms": t, "peak_mb": mem_mb, "relaxations": relax, "status": status
                    })
                    metric_rows += [
                        {"case": case, "density": density, "V": V, "E": E, "algorithm": "Bellman-Ford", "metric": "runtime_ms", "value": t},
                        {"case": case, "density": density, "V": V, "E": E, "algorithm": "Bellman-Ford", "metric": "peak_mb", "value": mem_mb},
                        {"case": case, "density": density, "V": V, "E": E, "algorithm": "Bellman-Ford", "metric": "relaxations", "value": relax},
                    ]
                    if case == "neg_cycle":
                        metric_rows.append({
                            "case": case, "density": density, "V": V, "E": E, "algorithm": "Bellman-Ford",
                            "metric": "neg_cycle_detect_rate", "value": 1.0 if neg else 0.0
                        })

                print(f"[DONE] case={case} density={density} V={V} E≈{E} n_runs={args.n}")

    # Save runs.csv
    runs_path = os.path.join(args.out, "runs.csv")
    pd.DataFrame(runs_rows).to_csv(runs_path, index=False, encoding="utf-8-sig")

    # Save summary.csv
    summary_df = summarize(metric_rows)
    summary_path = os.path.join(args.out, "summary.csv")
    summary_df.to_csv(summary_path, index=False, encoding="utf-8-sig")

    # Charts
    if args.plots:
        plot_charts(summary_df, args.out)

    # Tables.docx
    tables = build_report_tables(summary_df)
    doc = Document()
    set_doc_style(doc)
    title = doc.add_paragraph("CÁC BẢNG KẾT QUẢ THỰC NGHIỆM (TỰ ĐỘNG SINH)")
    title.runs[0].bold = True
    doc.add_paragraph("Nguồn dữ liệu: results/summary.csv và results/runs.csv\n")

    for name, df in tables.items():
        add_df_table(doc, name, df)

    out_docx = os.path.join(args.out, "tables.docx")
    doc.save(out_docx)

    print("\nDONE.")
    print("runs.csv   :", runs_path)
    print("summary.csv:", summary_path)
    if args.plots:
        print("charts dir :", os.path.join(args.out, "charts"))
    print("tables.docx:", out_docx)


if __name__ == "__main__":
    main()
