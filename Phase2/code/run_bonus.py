"""
run_bonus.py - reproduces every Bonus (Minimax & Alpha-Beta Pruning) result: tables,
figures and animated game GIFs.

    python run_bonus.py              full run (about 20 seconds)
    python run_bonus.py --quick      fewer timing repeats, no GIF animations; writes to
                                     results/bonus_quick so a full run is never overwritten
    python run_bonus.py --out DIR    write the results somewhere else

This script leaves `results/phase2/` completely untouched and writes all bonus outputs
under `results/bonus/`.

What it measures
----------------
1. Root-decision comparison (Minimax vs Alpha-Beta vs Alpha-Beta with move ordering) across
   all four layouts (`tiny`, `small`, `medium`, `large`) and multiple depths:
   * verifies exact minimax value equivalence across all three variants (and exact action
     equivalence between Minimax and unordered Alpha-Beta);
   * records nodes evaluated, leaf evaluations, pruned branches, % nodes saved, fastest
     decision time (using the same GC-disabled `measure_time` rule as Phases I & II), and
     peak memory (`tracemalloc`).
2. Full adversarial game simulations (`play_game`) on every layout against both:
   * greedy-chasing ghosts (shortest maze path toward Pac-Man), and
   * adversarial Minimax ghosts (playing MIN with Alpha-Beta at depth 2).
3. Figures and animations:
   * `pruning_comparison.png`           nodes & runtime vs depth across layouts
   * `pruning_savings.png`              % of nodes pruned across layouts & depths
   * `game_tree_tiny.png`               Minimax vs Alpha-Beta game tree on `tiny` (depth 2)
   * `game_tree_large.png`              Minimax vs Alpha-Beta game tree on `large` (depth 1)
   * `trajectories_official.png`        simulated games on `small`, `medium`, `large`
   * `trajectories_depth_effect_large.png`  horizon effect on `large` (depth 2 vs depth 3)
   * `animations/game_large_adversarial_d3.gif` & `animations/game_medium_greedy_d3.gif`
"""

import argparse
import os

from pacman_search import visualize_bonus as vizb
from pacman_search.adversarial import (
    AdversarialPacmanGame, alphabeta_decision, minimax_decision, play_game)
from pacman_search.experiments import (
    actions_to_string, environment_info, markdown_table, measure_peak_memory, measure_time,
    positive_int, save_json, write_csv)
from pacman_search.layouts import OFFICIAL_LAYOUTS, load_problem

ALL_LAYOUTS = ("tiny",) + OFFICIAL_LAYOUTS
# Depths (full rounds) per layout: 1-ghost layouts go up to depth 4; 2-ghost layouts up to 3.
DEPTHS_BY_LAYOUT = {
    "tiny": (1, 2, 3, 4),
    "small": (1, 2, 3),
    "medium": (1, 2, 3),
    "large": (1, 2, 3, 4),
}
GAME_DEPTHS_BY_LAYOUT = {
    "tiny": (2, 3),
    "small": (2, 3),
    "medium": (2, 3),
    "large": (2, 3, 4),
}


def benchmark_root_decisions(games, repeats):
    """Compare Plain Minimax, Alpha-Beta, and Alpha-Beta (ordered) from each initial state."""
    rows = []
    for name in ALL_LAYOUTS:
        game = games[name]
        print(f"\n=== Root decisions: {name} ({game.num_agents} agents, {game.num_food} pellets)")
        for depth in DEPTHS_BY_LAYOUT[name]:
            variants = [
                ("Minimax", lambda g=game, d=depth: minimax_decision(g, depth=d)),
                ("Alpha-Beta", lambda g=game, d=depth: alphabeta_decision(g, depth=d, order_moves=False)),
                ("Alpha-Beta (ordered)", lambda g=game, d=depth: alphabeta_decision(g, depth=d, order_moves=True)),
            ]
            baseline_mm = None
            for label, fn in variants:
                timing = measure_time(fn, repeats=repeats, max_seconds=1.5)
                peak_kib = measure_peak_memory(fn)
                res = fn()
                if label == "Minimax":
                    baseline_mm = res
                else:
                    assert abs(res.value - baseline_mm.value) < 1e-9, (
                        f"{name} d={depth} {label}: value {res.value} != Minimax {baseline_mm.value}"
                    )
                    if label == "Alpha-Beta":
                        assert res.action == baseline_mm.action, (
                            f"{name} d={depth}: unordered Alpha-Beta action {res.action} != {baseline_mm.action}"
                        )
                saved_pct = round(100.0 * (1.0 - res.nodes_evaluated / baseline_mm.nodes_evaluated), 1)
                row = {
                    "layout": name,
                    "agents": game.num_agents,
                    "depth": depth,
                    "plies": depth * game.num_agents,
                    "algorithm": label,
                    "value": round(res.value, 2),
                    "action": res.action,
                    "nodes_evaluated": res.nodes_evaluated,
                    "leaf_evaluations": res.leaf_evaluations,
                    "pruned_branches": res.pruned_branches,
                    "nodes_pruned_pct": saved_pct,
                    "max_ply": res.max_recursion_depth,
                    "time_ms": round(timing.best, 3),
                    "time_median_ms": round(timing.median, 3),
                    "peak_memory_kib": round(peak_kib, 1),
                    "matches_minimax": True,
                }
                rows.append(row)
                print("   ", res.summary(), f"| saved={saved_pct:4.1f}% | best={timing.best:.3f} ms")
    return rows


def run_game_simulations(games):
    """Simulate full Pac-Man vs Ghost(s) games across all layouts, depths, and ghost policies."""
    sim_rows = []
    sims = {}
    for name in ALL_LAYOUTS:
        game = games[name]
        print(f"\n=== Full game simulations: {name}")
        for ghost_policy in ("greedy", "adversarial"):
            for depth in GAME_DEPTHS_BY_LAYOUT[name]:
                sim = play_game(
                    game, depth=depth, pacman_algo="alphabeta-ordered",
                    ghost_policy=ghost_policy, ghost_depth=2, max_turns=100,
                )
                sims[(name, ghost_policy, depth)] = sim
                sim_rows.append({
                    "layout": name,
                    "pacman_depth": depth,
                    "ghost_policy": sim.ghost_policy,
                    "outcome": sim.outcome,
                    "final_score": sim.final_score,
                    "pacman_steps": sim.pacman_steps,
                    "pellets_eaten": f"{sim.pellets_eaten}/{sim.total_pellets}",
                    "total_nodes": sim.total_nodes,
                    "total_pruned": sim.total_pruned,
                    "mean_decision_ms": sim.mean_decision_ms,
                })
                print(
                    f"    d={depth} vs {sim.ghost_policy:<18} -> {sim.outcome:<7} | "
                    f"score={sim.final_score:4d} | steps={sim.pacman_steps:3d} | "
                    f"pellets={sim.pellets_eaten}/{sim.total_pellets} | mean={sim.mean_decision_ms:.2f} ms"
                )
    return sim_rows, sims


def main():
    parser = argparse.ArgumentParser(description="Run all Bonus (Minimax & Alpha-Beta) experiments.")
    parser.add_argument("--out", help="output folder (default: results/bonus, or results/bonus_quick with --quick)")
    parser.add_argument("--quick", action="store_true",
                        help="fast run: 3 timing repeats, no GIF animations; writes to results/bonus_quick")
    parser.add_argument("--repeats", type=positive_int, default=15,
                        help="timing repeats per decision benchmark (default 15; --quick uses 3)")
    args = parser.parse_args()

    repeats = 3 if args.quick else args.repeats
    out = args.out or os.path.join("results", "bonus_quick" if args.quick else "bonus")
    figures = os.path.join(out, "figures")
    animations = os.path.join(out, "animations")
    os.makedirs(figures, exist_ok=True)

    games = {name: AdversarialPacmanGame(load_problem(name)) for name in ALL_LAYOUTS}
    decision_rows = benchmark_root_decisions(games, repeats=repeats)
    sim_rows, sims = run_game_simulations(games)

    # ------------------------------------------------------------------ tables & JSON
    write_csv(os.path.join(out, "minimax_comparison.csv"), decision_rows)
    write_csv(os.path.join(out, "game_simulations.csv"), sim_rows)

    with open(os.path.join(out, "games.txt"), "w", encoding="utf-8") as handle:
        handle.write("Adversarial Pac-Man game logs (U = up, R = right, D = down, L = left)\n\n")
        for (name, gp, depth), sim in sims.items():
            handle.write(
                f"[{name}] Alpha-Beta (ordered, d={depth}) vs {sim.ghost_policy}: "
                f"{sim.outcome}, score {sim.final_score}, {sim.pacman_steps} moves, "
                f"{sim.pellets_eaten}/{sim.total_pellets} pellets\n"
                f"  Pac-Man moves: {actions_to_string(sim.pacman_actions)}\n\n"
            )

    dec_cols = ["layout", "depth", "plies", "algorithm", "value", "action", "nodes_evaluated",
                "leaf_evaluations", "pruned_branches", "nodes_pruned_pct", "time_ms", "peak_memory_kib"]
    sim_cols = ["layout", "pacman_depth", "ghost_policy", "outcome", "final_score",
                "pacman_steps", "pellets_eaten", "total_nodes", "mean_decision_ms"]
    with open(os.path.join(out, "summary.md"), "w", encoding="utf-8") as handle:
        handle.write("# Bonus Phase Results: Minimax and Alpha-Beta Pruning\n\n")
        handle.write("## Root-decision comparison (Minimax vs Alpha-Beta)\n\n")
        handle.write("Every Alpha-Beta run matched Plain Minimax's exact backed-up value, and unordered "
                     "Alpha-Beta matched Plain Minimax's exact chosen action on every layout and depth.\n\n")
        handle.write(markdown_table(decision_rows, dec_cols) + "\n\n")
        handle.write("## Full adversarial game simulations\n\n")
        handle.write(markdown_table(sim_rows, sim_cols) + "\n")

    save_json(os.path.join(out, "results.json"), {
        "environment": environment_info(),
        "timing_repeats": repeats,
        "minimax_comparison": decision_rows,
        "game_simulations": sim_rows,
    })

    # ------------------------------------------------------------------ figures
    print("\nDrawing bonus figures ...")
    vizb.plot_pruning_comparison(
        decision_rows, list(OFFICIAL_LAYOUTS),
        os.path.join(figures, "pruning_comparison.png"),
        title="Minimax vs Alpha-Beta Pruning across search depths",
    )
    vizb.plot_pruning_savings(
        decision_rows, list(OFFICIAL_LAYOUTS),
        os.path.join(figures, "pruning_savings.png"),
        title="Game-tree nodes saved by Alpha-Beta Pruning (%)",
    )

    # Annotated game trees (tiny at depth 2, large at depth 1)
    mm_tiny = minimax_decision(games["tiny"], depth=2, record_tree=True)
    ab_tiny = alphabeta_decision(games["tiny"], depth=2, order_moves=True, record_tree=True)
    vizb.plot_game_tree(
        mm_tiny, ab_tiny,
        os.path.join(figures, "game_tree_tiny.png"),
        title="Game tree on 'tiny' (depth 2): Plain Minimax vs Alpha-Beta (ordered)",
    )

    mm_large = minimax_decision(games["large"], depth=1, record_tree=True)
    ab_large = alphabeta_decision(games["large"], depth=1, order_moves=False, record_tree=True)
    vizb.plot_game_tree(
        mm_large, ab_large,
        os.path.join(figures, "game_tree_large.png"),
        title="Game tree on 'large' (depth 1): Plain Minimax vs Alpha-Beta Pruning",
    )

    # Trajectories on the three official layouts
    vizb.plot_game_trajectories(
        [
            (games["small"], sims[("small", "adversarial", 3)], "small (mate-in-1 forced loss)"),
            (games["medium"], sims[("medium", "greedy", 3)], "medium vs greedy ghosts (d=3)"),
            (games["large"], sims[("large", "adversarial", 3)], "large vs Minimax ghost (d=3)"),
        ],
        os.path.join(figures, "trajectories_official.png"),
        title="Simulated adversarial games on the three official layouts",
    )

    # Depth / horizon effect on large vs adversarial ghost
    vizb.plot_game_trajectories(
        [
            (games["large"], sims[("large", "adversarial", 2)], "Depth 2 (horizon stalemate)"),
            (games["large"], sims[("large", "adversarial", 3)], "Depth 3 (breaks stalemate & wins)"),
        ],
        os.path.join(figures, "trajectories_depth_effect_large.png"),
        title="Effect of search depth on 'large' against an adversarial Minimax ghost",
    )

    if not args.quick:
        print("Rendering bonus GIF animations ...")
        os.makedirs(animations, exist_ok=True)
        vizb.animate_game(
            games["large"], sims[("large", "adversarial", 3)],
            os.path.join(animations, "game_large_adversarial_d3.gif"), fps=4,
        )
        vizb.animate_game(
            games["medium"], sims[("medium", "greedy", 3)],
            os.path.join(animations, "game_medium_greedy_d3.gif"), fps=4,
        )

    print(f"\nDone. Bonus tables are in {out}, figures in {figures}.")


if __name__ == "__main__":
    main()
