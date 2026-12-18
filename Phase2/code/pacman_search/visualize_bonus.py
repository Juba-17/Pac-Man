"""
visualize_bonus.py
==================
Bonus phase figures and animations for Minimax and Alpha-Beta Pruning (Matplotlib + Pillow).

    plot_pruning_comparison   nodes evaluated & decision time across depths: Minimax vs Alpha-Beta
    plot_pruning_savings      percentage of game-tree nodes pruned across layouts and depths
    plot_game_tree            Minimax vs Alpha-Beta game tree showing MAX/MIN layers and cutoffs
    plot_game_trajectories    full simulated adversarial games drawn on the maze
    animate_game              animated GIF of Pac-Man (Alpha-Beta) playing against moving ghost(s)

Re-uses the exact palette and typography of `visualize.py` so every figure matches Phases I & II.
"""

import io
import math

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Circle, FancyBboxPatch, Patch, Polygon, Rectangle  # noqa: E402
from matplotlib.ticker import FuncFormatter, MaxNLocator  # noqa: E402
from PIL import Image  # noqa: E402

from .visualize import (  # noqa: E402
    AQUA, BLUE, BORDER_CROP, DANGER, GRID, INK, INK_SOFT, MUTED, ORANGE, SURFACE, VIOLET, WALL,
    YELLOW, apply_style, plain_number, save_figure)

ALGO_COLOR = {
    "Minimax": BLUE,
    "Alpha-Beta": ORANGE,
    "Alpha-Beta (ordered)": AQUA,
}
GHOST_COLORS = [DANGER, VIOLET]
ACTION_SHORT = {"UP": "U", "RIGHT": "R", "DOWN": "D", "LEFT": "L"}


# --------------------------------------------------------------------------------------
# 1. Nodes evaluated & runtime vs search depth
# --------------------------------------------------------------------------------------
def plot_pruning_comparison(rows, layouts, path, title=None):
    """Top row: nodes evaluated (log scale). Bottom row: decision time (ms, log scale).

    One column per layout, comparing Minimax, Alpha-Beta, and Alpha-Beta (ordered)
    across search depths.
    """
    apply_style()
    fig, axes = plt.subplots(2, len(layouts), figsize=(2.65 * len(layouts) + 0.6, 5.2), squeeze=False)
    algos = ["Minimax", "Alpha-Beta", "Alpha-Beta (ordered)"]

    for col, layout in enumerate(layouts):
        sub = [r for r in rows if r["layout"] == layout]
        depths = sorted({r["depth"] for r in sub})
        ax_nodes, ax_time = axes[0][col], axes[1][col]

        for algo in algos:
            pts = sorted((r["depth"], r["nodes_evaluated"], r["time_ms"])
                         for r in sub if r["algorithm"] == algo)
            xs = [p[0] for p in pts]
            ys_n = [p[1] for p in pts]
            ys_t = [max(p[2], 0.005) for p in pts]
            color = ALGO_COLOR[algo]
            ax_nodes.plot(xs, ys_n, marker="o", markersize=5.2, linewidth=1.9, color=color, label=algo)
            ax_time.plot(xs, ys_t, marker="o", markersize=5.2, linewidth=1.9, color=color, label=algo)

        for ax, ylabel in ((ax_nodes, "nodes evaluated (log)"), (ax_time, "decision time in ms (log)")):
            ax.set_yscale("log")
            ax.set_xticks(depths)
            ax.yaxis.set_major_formatter(FuncFormatter(plain_number))
            ax.yaxis.grid(True)
            ax.set_axisbelow(True)
            ax.tick_params(which="both", length=0, labelsize=8)
            if col == 0:
                ax.set_ylabel(ylabel, fontsize=8.5)

        ax_nodes.set_title(f"{layout}", fontsize=9.5, fontweight="bold", loc="left")
        ax_time.set_xlabel("depth (full rounds)", fontsize=8.5)

    handles = [Line2D([], [], color=ALGO_COLOR[a], marker="o", markersize=5.2, linewidth=1.9, label=a)
               for a in algos]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=8.5, bbox_to_anchor=(0.5, -0.02))
    if title:
        fig.suptitle(title, fontsize=10.5, fontweight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.05, 1, 0.94 if title else 1), w_pad=1.0, h_pad=1.0)
    return save_figure(fig, path)


# --------------------------------------------------------------------------------------
# 2. Percentage of nodes pruned across layouts & depths
# --------------------------------------------------------------------------------------
def plot_pruning_savings(rows, layouts, path, title=None):
    """Grouped horizontal bars showing % of Minimax nodes pruned at the deepest common depth."""
    apply_style()
    fig, axes = plt.subplots(1, len(layouts), figsize=(2.6 * len(layouts) + 0.6, 3.0),
                             sharey=True, squeeze=False)
    for col, layout in enumerate(layouts):
        ax = axes[0][col]
        sub = [r for r in rows if r["layout"] == layout]
        depths = sorted({r["depth"] for r in sub})
        ab_pct = [next(r["nodes_pruned_pct"] for r in sub
                       if r["depth"] == d and r["algorithm"] == "Alpha-Beta") for d in depths]
        abo_pct = [next(r["nodes_pruned_pct"] for r in sub
                        if r["depth"] == d and r["algorithm"] == "Alpha-Beta (ordered)") for d in depths]
        xs = list(range(len(depths)))
        w = 0.36
        ax.bar([x - w / 2 for x in xs], ab_pct, width=w, color=ORANGE, label="Alpha-Beta", zorder=3)
        ax.bar([x + w / 2 for x in xs], abo_pct, width=w, color=AQUA, label="Alpha-Beta (ordered)", zorder=3)
        for x, v in zip([x - w / 2 for x in xs], ab_pct):
            ax.text(x, v + 1.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=7, color=INK_SOFT)
        for x, v in zip([x + w / 2 for x in xs], abo_pct):
            ax.text(x, v + 1.5, f"{v:.0f}%", ha="center", va="bottom", fontsize=7, color=INK_SOFT)
        ax.set_xticks(xs)
        ax.set_xticklabels([f"d={d}" for d in depths])
        ax.set_ylim(0, 108)
        ax.yaxis.grid(True, zorder=0)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, labelsize=8)
        ax.set_title(layout, fontsize=9.5, fontweight="bold", loc="left")
        if col == 0:
            ax.set_ylabel("nodes saved vs Minimax (%)", fontsize=8.5)
    handles = [Patch(facecolor=ORANGE, label="Alpha-Beta"),
               Patch(facecolor=AQUA, label="Alpha-Beta (ordered)")]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=8.5, bbox_to_anchor=(0.5, -0.04))
    if title:
        fig.suptitle(title, fontsize=10.5, fontweight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.06, 1, 0.92 if title else 1), w_pad=0.9)
    return save_figure(fig, path)


# --------------------------------------------------------------------------------------
# 3. Annotated Minimax vs Alpha-Beta game tree
# --------------------------------------------------------------------------------------
def _layout_tree(node, depth=0, next_x=None):
    """Assign (x, y) coordinates to every node in a recorded game tree."""
    if next_x is None:
        next_x = [0]
    children = node.get("children") or []
    if not children:
        x = float(next_x[0])
        next_x[0] += 1
        node["_pos"] = (x, -depth)
        return x
    xs = [_layout_tree(child, depth + 1, next_x) for child in children]
    x = sum(xs) / len(xs)
    node["_pos"] = (x, -depth)
    return x


def _draw_tree_panel(ax, tree, subtitle):
    _layout_tree(tree)
    all_nodes = []

    def collect(node):
        all_nodes.append(node)
        for ch in node.get("children") or []:
            collect(ch)

    collect(tree)
    max_x = max(n["_pos"][0] for n in all_nodes)
    min_y = min(n["_pos"][1] for n in all_nodes)

    # Edges first
    def draw_edges(node):
        x0, y0 = node["_pos"]
        chosen = node.get("chosen_action")
        for ch in node.get("children") or []:
            x1, y1 = ch["_pos"]
            act = ACTION_SHORT.get(ch.get("action", ""), ch.get("action", ""))
            is_pruned = ch.get("pruned", False)
            is_chosen = (not is_pruned) and (chosen is not None and ch.get("action") == chosen)
            if is_pruned:
                ax.plot([x0, x1], [y0, y1], color=MUTED, linewidth=1.0, linestyle=(0, (3, 2.5)), zorder=1)
            else:
                ax.plot([x0, x1], [y0, y1], color=ORANGE if is_chosen else INK_SOFT,
                        linewidth=2.0 if is_chosen else 1.0, zorder=2 if is_chosen else 1)
            mx, my = (x0 + x1) / 2, (y0 + y1) / 2
            ax.text(mx, my + 0.08, act, fontsize=6.5, fontweight="bold" if is_chosen else "normal",
                    color=ORANGE if is_chosen else (MUTED if is_pruned else INK_SOFT),
                    ha="center", va="center",
                    bbox=dict(facecolor=SURFACE, edgecolor="none", pad=0.6), zorder=4)
            draw_edges(ch)

    draw_edges(tree)

    # Nodes
    for node in all_nodes:
        x, y = node["_pos"]
        role = node["role"]
        val = node["value"]
        if role == "PRUNED":
            ax.scatter([x], [y], marker="x", s=45, color=DANGER, linewidths=1.8, zorder=5)
            ax.text(x, y - 0.19, "pruned", fontsize=6, color=DANGER, ha="center", va="top", zorder=5)
        elif role == "MAX":
            tri = Polygon([(x, y + 0.24), (x - 0.30, y - 0.16), (x + 0.30, y - 0.16)],
                          closed=True, facecolor=BLUE, edgecolor=SURFACE, linewidth=1.0, zorder=5)
            ax.add_patch(tri)
            ax.text(x, y - 0.04, f"{val:.1f}", fontsize=5.8, fontweight="bold", color="white",
                    ha="center", va="center", zorder=6)
        elif role.startswith("MIN"):
            tri = Polygon([(x, y - 0.24), (x - 0.30, y + 0.16), (x + 0.30, y + 0.16)],
                          closed=True, facecolor=DANGER, edgecolor=SURFACE, linewidth=1.0, zorder=5)
            ax.add_patch(tri)
            ax.text(x, y + 0.04, f"{val:.1f}", fontsize=5.8, fontweight="bold", color="white",
                    ha="center", va="center", zorder=6)
        else:  # LEAF
            ax.add_patch(FancyBboxPatch((x - 0.28, y - 0.15), 0.56, 0.30,
                                        boxstyle="round,pad=0,rounding_size=0.08",
                                        facecolor=SURFACE, edgecolor=INK_SOFT, linewidth=0.9, zorder=5))
            ax.text(x, y, f"{val:.1f}", fontsize=6, color=INK, ha="center", va="center", zorder=6)

    ax.set_xlim(-0.7, max_x + 0.7)
    ax.set_ylim(min_y - 0.45, 0.45)
    ax.axis("off")
    ax.set_title(subtitle, fontsize=9, fontweight="bold", loc="left")


def plot_game_tree(mm_result, ab_result, path, title=None):
    """Side-by-side game trees for Plain Minimax and Alpha-Beta Pruning (ordered)."""
    apply_style()
    fig, axes = plt.subplots(2, 1, figsize=(9.0, 5.8))
    _draw_tree_panel(
        axes[0], mm_result.tree,
        f"Plain Minimax  (depth {mm_result.depth} | {mm_result.nodes_evaluated} nodes | "
        f"value {mm_result.value:.1f}, action {mm_result.action})",
    )
    _draw_tree_panel(
        axes[1], ab_result.tree,
        f"{ab_result.algorithm}  (depth {ab_result.depth} | {ab_result.nodes_evaluated} nodes, "
        f"{ab_result.pruned_branches} pruned | value {ab_result.value:.1f}, action {ab_result.action})",
    )
    handles = [
        Line2D([], [], marker="^", markersize=8, linestyle="none", color=BLUE, label="MAX (Pac-Man)"),
        Line2D([], [], marker="v", markersize=8, linestyle="none", color=DANGER, label="MIN (Ghost)"),
        Line2D([], [], marker="s", markersize=7, linestyle="none", markerfacecolor=SURFACE,
               markeredgecolor=INK_SOFT, label="Leaf eval(s)"),
        Line2D([], [], marker="x", markersize=7, linestyle="none", color=DANGER, label="Pruned branch"),
        Line2D([], [], color=ORANGE, linewidth=2.0, label="Chosen optimal move"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8, bbox_to_anchor=(0.5, -0.02))
    if title:
        fig.suptitle(title, fontsize=10.5, fontweight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.05, 1, 0.94 if title else 1), h_pad=0.9)
    return save_figure(fig, path)


# --------------------------------------------------------------------------------------
# 4. Drawing an adversarial game state & trajectory
# --------------------------------------------------------------------------------------
def draw_game_frame(ax, game, state, pac_trail=None, ghost_trails=None, title=None, subtitle=None):
    """Draw one snapshot of the adversarial Pac-Man game."""
    problem = game.problem
    ax.set_xlim(BORDER_CROP, problem.width - BORDER_CROP)
    ax.set_ylim(problem.height - BORDER_CROP, BORDER_CROP)
    ax.set_aspect("equal")
    ax.axis("off")

    for r in range(problem.height):
        for c in range(problem.width):
            cell = (r, c)
            if cell in problem.walls:
                ax.add_patch(Rectangle((c, r), 1, 1, facecolor=WALL, edgecolor=WALL, linewidth=0.6))
            else:
                ax.add_patch(Rectangle((c, r), 1, 1, facecolor=SURFACE, edgecolor=GRID, linewidth=0.6))

    # Danger halo around current ghost positions
    walkable = set(game.walkable)
    for gr, gc in state.ghosts:
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            cell = (gr + dr, gc + dc)
            if cell in walkable:
                ax.add_patch(Rectangle((cell[1] + 0.08, cell[0] + 0.08), 0.84, 0.84,
                                       fill=False, edgecolor=DANGER, linewidth=0.9,
                                       linestyle=(0, (2, 2)), alpha=0.65, zorder=2))

    # Remaining pellets
    for idx, (r, c) in enumerate(problem.food_cells):
        if state.food & (1 << idx):
            ax.add_patch(Circle((c + 0.5, r + 0.5), 0.15, facecolor=YELLOW, edgecolor=SURFACE,
                                linewidth=0.9, zorder=3))

    # Ghost trails
    if ghost_trails:
        for gi, trail in enumerate(ghost_trails):
            if len(trail) >= 2:
                color = GHOST_COLORS[gi % len(GHOST_COLORS)]
                xs = [c + 0.5 + (gi - 0.5) * 0.12 for _, c in trail]
                ys = [r + 0.5 + (gi - 0.5) * 0.12 for r, _ in trail]
                ax.plot(xs, ys, color=color, linewidth=1.2, linestyle="--", alpha=0.65, zorder=4)

    # Pac-Man trail
    if pac_trail and len(pac_trail) >= 2:
        xs = [c + 0.5 for _, c in pac_trail]
        ys = [r + 0.5 for r, _ in pac_trail]
        ax.plot(xs, ys, color=SURFACE, linewidth=3.4, solid_capstyle="round", zorder=4)
        ax.plot(xs, ys, color=BLUE, linewidth=1.7, solid_capstyle="round", zorder=5)

    # Start marker
    sr, sc = problem.start
    ax.add_patch(Circle((sc + 0.5, sr + 0.5), 0.30, facecolor="none", edgecolor=INK_SOFT,
                        linewidth=1.0, linestyle=":", zorder=4))

    # Ghosts
    for gi, (gr, gc) in enumerate(state.ghosts):
        color = GHOST_COLORS[gi % len(GHOST_COLORS)]
        ax.add_patch(FancyBboxPatch((gc + 0.15, gr + 0.15), 0.70, 0.70,
                                    boxstyle="round,pad=0,rounding_size=0.2",
                                    facecolor=color, edgecolor=SURFACE, linewidth=1.0, zorder=7))
        label = "G" if len(state.ghosts) == 1 else f"G{gi + 1}"
        ax.text(gc + 0.5, gr + 0.5, label, fontsize=7.5, fontweight="bold", color="white",
                ha="center", va="center", zorder=8)

    # Pac-Man
    pr, pc = state.pacman
    ax.add_patch(Circle((pc + 0.5, pr + 0.5), 0.28, facecolor=YELLOW, edgecolor=INK,
                        linewidth=1.3, zorder=9))
    ax.text(pc + 0.5, pr + 0.5, "P", fontsize=7.5, fontweight="bold", color=INK,
            ha="center", va="center", zorder=10)

    if title:
        ax.set_title(title, fontsize=9, fontweight="bold", loc="left", pad=12 if subtitle else 4)
    if subtitle:
        ax.text(0, 1.01, subtitle, transform=ax.transAxes, fontsize=7.5, color=INK_SOFT,
                ha="left", va="bottom")


def plot_game_trajectories(game_pairs, path, title=None):
    """Show final state & trails for a list of (game, GameSimulationResult, panel_title)."""
    apply_style()
    n = len(game_pairs)
    fig, axes = plt.subplots(1, n, figsize=(3.4 * n + 0.4, 3.8), squeeze=False)
    for ax, (game, sim, label) in zip(axes[0], game_pairs):
        pac_trail = [sim.states[0].pacman]
        for st in sim.states[1:]:
            if st.pacman != pac_trail[-1]:
                pac_trail.append(st.pacman)
        ghost_trails = [[] for _ in range(game.num_ghosts)]
        for st in sim.states:
            for gi in range(game.num_ghosts):
                if not ghost_trails[gi] or st.ghosts[gi] != ghost_trails[gi][-1]:
                    ghost_trails[gi].append(st.ghosts[gi])
        move_word = "move" if sim.pacman_steps == 1 else "moves"
        sub = (f"{sim.outcome}  |  score {sim.final_score}  |  "
               f"{sim.pacman_steps} {move_word}  |  {sim.pellets_eaten}/{sim.total_pellets} pellets")
        draw_game_frame(ax, game, sim.states[-1], pac_trail=pac_trail, ghost_trails=ghost_trails,
                        title=label, subtitle=sub)

    handles = [
        Line2D([], [], color=BLUE, linewidth=1.8, label="Pac-Man path"),
        Line2D([], [], color=DANGER, linewidth=1.3, linestyle="--", label="Ghost path"),
        Line2D([], [], marker="o", markersize=7, linestyle="none", markerfacecolor=YELLOW,
               markeredgecolor=INK, label="Pac-Man (final)"),
        Patch(facecolor=DANGER, label="Ghost (final)"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.02))
    if title:
        fig.suptitle(title, fontsize=10.5, fontweight="bold", x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.06, 1, 0.93 if title else 1), w_pad=0.8)
    return save_figure(fig, path)


# --------------------------------------------------------------------------------------
# 5. Animated GIF of a live adversarial game
# --------------------------------------------------------------------------------------
def animate_game(game, sim, path, fps=4):
    """Render an animated GIF showing every turn of a simulated Pac-Man vs Ghost(s) game."""
    apply_style()
    frames = []
    # Deduplicate consecutive identical frames if any and cap long timeouts gracefully.
    states = sim.states
    if len(states) > 120:
        step = math.ceil(len(states) / 120)
        states = states[::step]
        if states[-1] != sim.states[-1]:
            states.append(sim.states[-1])

    pac_trail = [states[0].pacman]
    ghost_trails = [[states[0].ghosts[gi]] for gi in range(game.num_ghosts)]
    num_agents = game.num_agents

    fig, ax = plt.subplots(figsize=(4.4, 4.4))
    for idx, st in enumerate(states):
        if st.pacman != pac_trail[-1]:
            pac_trail.append(st.pacman)
        for gi in range(game.num_ghosts):
            if st.ghosts[gi] != ghost_trails[gi][-1]:
                ghost_trails[gi].append(st.ghosts[gi])
        ax.clear()
        pellets_eaten = game.num_food - bin(st.food).count("1")
        round_no = idx // num_agents
        status = f"  [{sim.outcome}]" if idx == len(states) - 1 else ""
        draw_game_frame(
            ax, game, st,
            pac_trail=pac_trail,
            ghost_trails=ghost_trails,
            title=f"{game.name}: {sim.pacman_policy} vs {sim.ghost_policy}{status}",
            subtitle=f"turn {round_no}  |  score {st.score}  |  pellets {pellets_eaten}/{game.num_food}",
        )
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=130, bbox_inches="tight", facecolor=SURFACE)
        buf.seek(0)
        frames.append(Image.open(buf).convert("RGB"))
    plt.close(fig)

    # Pause on the final frame so the viewer can read the outcome.
    durations = [int(1000 / fps)] * len(frames)
    durations[-1] = 1600
    frames[0].save(path, save_all=True, append_images=frames[1:], duration=durations, loop=0)
    return path
