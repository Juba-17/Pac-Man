"""
adversarial.py
==============
Bonus phase - Adversarial search (Minimax and Alpha-Beta Pruning) applied to the Pac-Man
food-collection problem.

EXTENSION OF THE PHASE I / II MODEL
-----------------------------------
In Phases I and II the ghosts stand still, so Pac-Man is a single agent solving a path-finding
problem. To apply Minimax meaningfully, we keep the EXACT same maze layouts, actions
(UP, RIGHT, DOWN, LEFT), pellet bitmask, and step/danger costs from `problem.py`, and allow
the ghosts to move as adversarial opponents:

    MAX player       Pac-Man (agent 0)  - collects all pellets while avoiding ghosts
    MIN player(s)    Ghost(s) (agents 1..m) - try to catch Pac-Man / minimise the score

Turns alternate cyclically: agent 0 -> agent 1 -> ... -> agent m -> agent 0.
One DEPTH unit is one full round (Pac-Man moves once, then every ghost moves once), which is
(1 + m) plies in the game tree.

SCORING AND TERMINAL UTILITY
----------------------------
    Pellet eaten        +20
    Normal Pac-Man step  -1   (problem.normal_cost)
    Danger Pac-Man step  -5   (problem.danger_cost, entering a cell adjacent to any ghost)
    Win  (food == 0)   +500   (terminal state)
    Loss (caught)      -500   (terminal state: Pac-Man shares a cell with any ghost)

DEPTH-LIMITED EVALUATION FUNCTION
---------------------------------
When the search reaches depth 0 at a non-terminal state, it evaluates the position using
Phase II's exact maze distances and MST concept:

    eval(s) = score(s) - 2.5 * h2_maze(s) - 10.0 / nearest_ghost(s)

where h2_maze(s) is the true maze distance to the nearest remaining pellet plus the MST
weight over all remaining pellets (computed with Prim's algorithm on pre-computed all-pairs
maze distances), and 10.0 / nearest_ghost(s) penalises proximity to the closest ghost.

ALGORITHMS (written from scratch, Python standard library only)
---------------------------------------------------------------
    minimax_decision        Depth-limited multi-agent Minimax (MAX vs m MIN agents)
    alphabeta_decision      Depth-limited multi-agent Minimax with Alpha-Beta Pruning
                            (optional move ordering via `order_moves=True`)

Unordered Alpha-Beta (`order_moves=False`) is guaranteed to return the EXACT same minimax
value and action as plain Minimax; ordered Alpha-Beta (`order_moves=True`) returns the exact
same minimax value while pruning significantly more branches.
"""

from collections import deque
from dataclasses import dataclass, field
import math
import time
from typing import NamedTuple

from .problem import ACTIONS

PELLET_REWARD = 20
WIN_BONUS = 500
LOSS_PENALTY = -500


class GameState(NamedTuple):
    """One state of the adversarial Pac-Man game (immutable and hashable)."""

    pacman: tuple      # (row, col) of Pac-Man
    ghosts: tuple      # ((r, c), ...) of every ghost in fixed index order
    food: int          # bitmask of remaining pellets (same bit order as problem.food_cells)
    score: int         # cumulative game score so far


@dataclass
class AdversarialResult:
    """What one Minimax or Alpha-Beta decision returns."""

    algorithm: str
    depth: int
    action: str | None
    value: float
    nodes_evaluated: int          # total game-tree nodes visited (root + descendants)
    leaf_evaluations: int         # terminal or depth-0 heuristic evaluations
    pruned_branches: int          # number of alpha/beta cutoffs (0 for plain Minimax)
    max_recursion_depth: int      # deepest ply reached (O(depth * num_agents) memory)
    runtime_sec: float
    action_values: dict = field(default_factory=dict)
    tree: dict | None = field(default=None, repr=False)

    def summary(self):
        pruned = f" | pruned {self.pruned_branches:,}" if self.pruned_branches else ""
        return (
            f"{self.algorithm:<22} depth={self.depth} | action={str(self.action):<5} | "
            f"value={self.value:7.2f} | nodes={self.nodes_evaluated:>8,} | "
            f"leaves={self.leaf_evaluations:>7,}{pruned} | "
            f"time={self.runtime_sec * 1000:7.3f} ms"
        )


@dataclass
class GameSimulationResult:
    """Result of playing a complete adversarial game from the initial state."""

    layout: str
    pacman_policy: str
    ghost_policy: str
    depth: int
    outcome: str                  # "WIN", "LOSS", or "TIMEOUT"
    final_score: int
    pacman_steps: int
    pellets_eaten: int
    total_pellets: int
    total_nodes: int
    total_pruned: int
    mean_decision_ms: float
    runtime_sec: float
    states: list = field(default_factory=list, repr=False)
    pacman_actions: list = field(default_factory=list, repr=False)


class AdversarialPacmanGame:
    """Turn-based zero-sum Pac-Man game built directly on top of a Phase I/II PacmanProblem.

    All non-wall cells are walkable (once a ghost leaves its starting cell, that cell is an
    ordinary corridor). Pre-computes all-pairs unweighted maze distances once so both the
    heuristic evaluation function (nearest pellet + MST + ghost distance) and move ordering
    run in microseconds.
    """

    def __init__(self, problem, pellet_reward=PELLET_REWARD, win_bonus=WIN_BONUS,
                 loss_penalty=LOSS_PENALTY):
        self.problem = problem
        self.name = problem.name
        self.normal_cost = problem.normal_cost
        self.danger_cost = problem.danger_cost
        self.pellet_reward = pellet_reward
        self.win_bonus = win_bonus
        self.loss_penalty = loss_penalty

        self.food_cells = problem.food_cells
        self.num_food = problem.num_food
        self.food_bit = problem.food_bit
        self.all_food = problem.all_food
        self.num_ghosts = len(problem.ghosts)
        self.num_agents = 1 + self.num_ghosts

        # All non-wall cells are walkable in the moving-ghost game.
        self.walkable = [
            (r, c)
            for r in range(problem.height)
            for c in range(problem.width)
            if (r, c) not in problem.walls
        ]
        walkable_set = set(self.walkable)

        # Pre-compute legal moves per cell in the fixed Phase I/II action order.
        self.neighbors = {}
        for r, c in self.walkable:
            moves = []
            for action, (dr, dc) in ACTIONS.items():
                nxt = (r + dr, c + dc)
                if nxt in walkable_set:
                    moves.append((action, nxt))
            self.neighbors[(r, c)] = moves

        # All-pairs unweighted maze distances (BFS from each walkable cell).
        self.maze_dist = {cell: self._bfs_distances(cell) for cell in self.walkable}
        self._food_dist = [self.maze_dist[cell] for cell in self.food_cells]
        self._pellet_between = [
            [self._food_dist[i][cell] for cell in self.food_cells]
            for i in range(self.num_food)
        ]
        self._mst_cache = {0: 0}

    def _bfs_distances(self, source):
        dist = {source: 0}
        queue = deque([source])
        while queue:
            cell = queue.popleft()
            d = dist[cell] + 1
            for _, nxt in self.neighbors[cell]:
                if nxt not in dist:
                    dist[nxt] = d
                    queue.append(nxt)
        return dist

    # ----------------------------------------------------------------------------------
    # Formal game interface
    # ----------------------------------------------------------------------------------
    @property
    def initial_state(self):
        return GameState(
            pacman=self.problem.start,
            ghosts=tuple(self.problem.ghosts),
            food=self.all_food,
            score=0,
        )

    def is_win(self, state):
        return state.food == 0 and state.pacman not in state.ghosts

    def is_loss(self, state):
        return state.pacman in state.ghosts

    def is_terminal(self, state):
        return self.is_loss(state) or state.food == 0

    def legal_actions(self, state, agent_index):
        """Legal actions for `agent_index` (0 = Pac-Man, 1..m = ghosts)."""
        pos = state.pacman if agent_index == 0 else state.ghosts[agent_index - 1]
        return [action for action, _ in self.neighbors[pos]]

    def successors(self, state, agent_index):
        """All (action, next_state) pairs for `agent_index`."""
        if agent_index == 0:
            return self._pacman_successors(state)
        return self._ghost_successors(state, agent_index - 1)

    def result(self, state, agent_index, action):
        """Apply `action` for `agent_index` and return the resulting GameState."""
        for act, nxt_state in self.successors(state, agent_index):
            if act == action:
                return nxt_state
        raise ValueError(f"Illegal action {action!r} for agent {agent_index} in state {state}.")

    def _pacman_successors(self, state):
        out = []
        ghosts = state.ghosts
        food = state.food
        score = state.score
        for action, nxt in self.neighbors[state.pacman]:
            if nxt in ghosts:
                out.append((action, GameState(nxt, ghosts, food, score + self.loss_penalty)))
                continue
            bit = self.food_bit.get(nxt, 0)
            ate = bool(food & bit)
            new_food = food & ~bit
            # Entering a cell orthogonally adjacent to any ghost incurs danger_cost.
            nr, nc = nxt
            near_ghost = any(abs(nr - gr) + abs(nc - gc) == 1 for gr, gc in ghosts)
            step_cost = self.danger_cost if near_ghost else self.normal_cost
            new_score = score - step_cost + (self.pellet_reward if ate else 0)
            if new_food == 0:
                new_score += self.win_bonus
            out.append((action, GameState(nxt, ghosts, new_food, new_score)))
        return out

    def _ghost_successors(self, state, ghost_idx):
        out = []
        ghosts = state.ghosts
        gpos = ghosts[ghost_idx]
        pacman = state.pacman
        food = state.food
        score = state.score
        for action, nxt in self.neighbors[gpos]:
            new_ghosts = ghosts[:ghost_idx] + (nxt,) + ghosts[ghost_idx + 1:]
            new_score = score + self.loss_penalty if nxt == pacman else score
            out.append((action, GameState(pacman, new_ghosts, food, new_score)))
        return out

    # ----------------------------------------------------------------------------------
    # Heuristic evaluation function (reusing Phase II's MazeMST idea)
    # ----------------------------------------------------------------------------------
    def mst_weight(self, food):
        """Minimum spanning tree weight over remaining pellets in true maze steps (Prim's)."""
        cached = self._mst_cache.get(food)
        if cached is not None:
            return cached
        pellets = [i for i in range(self.num_food) if (food >> i) & 1]
        if len(pellets) <= 1:
            self._mst_cache[food] = 0
            return 0
        first = pellets[0]
        cheapest = {j: self._pellet_between[first][j] for j in pellets[1:]}
        total = 0
        while cheapest:
            nearest = min(cheapest, key=cheapest.get)
            total += cheapest.pop(nearest)
            row = self._pellet_between[nearest]
            for j in cheapest:
                if row[j] < cheapest[j]:
                    cheapest[j] = row[j]
        self._mst_cache[food] = total
        return total

    def evaluate(self, state):
        """Heuristic utility estimate for MAX (Pac-Man).

        Terminal states return their exact score. Non-terminal states combine:
          1. Current accumulated score (rewards eaten pellets and penalises steps/danger)
          2. -2.5 * h2_maze(s): Phase II's nearest-pellet + MST lower bound in true maze steps
          3. -10.0 / nearest_ghost(s): inverse true maze distance penalty to the closest ghost
        """
        if self.is_terminal(state):
            return float(state.score)

        pac = state.pacman
        # Food progress term (reuses Phase II's h2 structure).
        nearest_food = min(
            self._food_dist[i][pac]
            for i in range(self.num_food)
            if (state.food >> i) & 1
        )
        h2_steps = nearest_food + self.mst_weight(state.food)

        # Ghost risk term in true maze distance.
        ghost_penalty = 0.0
        if state.ghosts:
            dist_from_pac = self.maze_dist[pac]
            nearest_ghost = min(dist_from_pac[g] for g in state.ghosts)
            ghost_penalty = 10.0 / max(nearest_ghost, 0.5)

        return float(state.score) - 2.5 * h2_steps - ghost_penalty

    def ordered_successors(self, state, agent_index):
        """Heuristic move ordering to maximise Alpha-Beta pruning.

        MAX (Pac-Man) tries children with higher heuristic value first.
        MIN (Ghost) tries children with lower heuristic value first (chasing Pac-Man).
        """
        children = self.successors(state, agent_index)
        if agent_index == 0:
            children.sort(key=lambda item: self.evaluate(item[1]), reverse=True)
        else:
            children.sort(key=lambda item: self.evaluate(item[1]))
        return children


# --------------------------------------------------------------------------------------
# Minimax (depth-limited, multi-agent)
# --------------------------------------------------------------------------------------
def minimax_decision(game, state=None, depth=2, agent_index=0, record_tree=False):
    """Depth-limited multi-agent Minimax from `state` for `agent_index`.

    `depth` is measured in full rounds (each round lets every agent move once).
    Returns an AdversarialResult with the chosen action, backed-up minimax value,
    node/leaf counts, recursion depth, and running time.
    """
    if depth < 1:
        raise ValueError("depth must be at least 1.")
    if state is None:
        state = game.initial_state

    started = time.perf_counter()
    nodes = 0
    leaves = 0
    max_ply = 0
    num_agents = game.num_agents

    def recurse(curr_state, agent, remaining_depth, ply):
        nonlocal nodes, leaves, max_ply
        nodes += 1
        if ply > max_ply:
            max_ply = ply

        if remaining_depth == 0 or game.is_terminal(curr_state):
            leaves += 1
            val = game.evaluate(curr_state)
            node_info = (
                {"agent": agent, "role": "LEAF", "value": val, "pruned": False, "children": []}
                if record_tree else None
            )
            return val, None, node_info

        next_agent = (agent + 1) % num_agents
        next_depth = remaining_depth - 1 if next_agent == 0 else remaining_depth
        is_max = (agent == 0)

        best_val = -math.inf if is_max else math.inf
        best_act = None
        children_info = [] if record_tree else None

        for action, nxt_state in game.successors(curr_state, agent):
            val, _, child_info = recurse(nxt_state, next_agent, next_depth, ply + 1)
            if record_tree:
                child_info["action"] = action
                children_info.append(child_info)
            if is_max:
                if val > best_val:
                    best_val, best_act = val, action
            else:
                if val < best_val:
                    best_val, best_act = val, action

        node_info = (
            {
                "agent": agent,
                "role": "MAX" if is_max else f"MIN(G{agent})",
                "value": best_val,
                "chosen_action": best_act,
                "pruned": False,
                "children": children_info,
            }
            if record_tree else None
        )
        return best_val, best_act, node_info

    # Evaluate root children explicitly so action_values is populated cleanly.
    nodes = 1  # root node
    if game.is_terminal(state):
        leaves = 1
        val = game.evaluate(state)
        return AdversarialResult(
            algorithm="Minimax", depth=depth, action=None, value=val,
            nodes_evaluated=1, leaf_evaluations=1, pruned_branches=0,
            max_recursion_depth=0, runtime_sec=time.perf_counter() - started,
            action_values={}, tree=None,
        )

    is_max = (agent_index == 0)
    next_agent = (agent_index + 1) % num_agents
    next_depth = depth - 1 if next_agent == 0 else depth
    best_val = -math.inf if is_max else math.inf
    best_act = None
    action_values = {}
    root_children = [] if record_tree else None

    for action, nxt_state in game.successors(state, agent_index):
        val, _, child_info = recurse(nxt_state, next_agent, next_depth, 1)
        action_values[action] = val
        if record_tree:
            child_info["action"] = action
            root_children.append(child_info)
        if is_max:
            if val > best_val:
                best_val, best_act = val, action
        else:
            if val < best_val:
                best_val, best_act = val, action

    tree = (
        {
            "agent": agent_index,
            "role": "MAX" if is_max else f"MIN(G{agent_index})",
            "value": best_val,
            "chosen_action": best_act,
            "pruned": False,
            "children": root_children,
        }
        if record_tree else None
    )
    return AdversarialResult(
        algorithm="Minimax",
        depth=depth,
        action=best_act,
        value=best_val,
        nodes_evaluated=nodes,
        leaf_evaluations=leaves,
        pruned_branches=0,
        max_recursion_depth=max_ply,
        runtime_sec=time.perf_counter() - started,
        action_values=action_values,
        tree=tree,
    )


# --------------------------------------------------------------------------------------
# Alpha-Beta Pruning (depth-limited, multi-agent)
# --------------------------------------------------------------------------------------
def alphabeta_decision(game, state=None, depth=2, agent_index=0, order_moves=False,
                       record_tree=False):
    """Depth-limited multi-agent Minimax with Alpha-Beta Pruning.

    Maintains bounds [alpha, beta]:
      * alpha = highest value MAX is already guaranteed on the path to the root
      * beta  = lowest  value MIN is already guaranteed on the path to the root

    When `order_moves=False`, explores actions in the exact same order as `minimax_decision`
    and returns the EXACT same minimax value and action.
    When `order_moves=True`, sorts successors by the heuristic evaluation before recursing,
    preserving the exact minimax value while pruning substantially more branches.
    """
    if depth < 1:
        raise ValueError("depth must be at least 1.")
    if state is None:
        state = game.initial_state

    label = "Alpha-Beta (ordered)" if order_moves else "Alpha-Beta"
    started = time.perf_counter()
    nodes = 0
    leaves = 0
    pruned = 0
    max_ply = 0
    num_agents = game.num_agents
    get_succs = game.ordered_successors if order_moves else game.successors

    def recurse(curr_state, agent, remaining_depth, alpha, beta, ply):
        nonlocal nodes, leaves, pruned, max_ply
        nodes += 1
        if ply > max_ply:
            max_ply = ply

        if remaining_depth == 0 or game.is_terminal(curr_state):
            leaves += 1
            val = game.evaluate(curr_state)
            node_info = (
                {"agent": agent, "role": "LEAF", "value": val, "pruned": False, "children": []}
                if record_tree else None
            )
            return val, None, node_info

        next_agent = (agent + 1) % num_agents
        next_depth = remaining_depth - 1 if next_agent == 0 else remaining_depth
        is_max = (agent == 0)

        best_val = -math.inf if is_max else math.inf
        best_act = None
        children_info = [] if record_tree else None
        succs = get_succs(curr_state, agent)

        for idx, (action, nxt_state) in enumerate(succs):
            val, _, child_info = recurse(nxt_state, next_agent, next_depth, alpha, beta, ply + 1)
            if record_tree:
                child_info["action"] = action
                children_info.append(child_info)

            if is_max:
                if val > best_val:
                    best_val, best_act = val, action
                if best_val >= beta:
                    pruned += len(succs) - idx - 1
                    if record_tree:
                        for skipped_act, _ in succs[idx + 1:]:
                            children_info.append({
                                "agent": next_agent,
                                "action": skipped_act,
                                "role": "PRUNED",
                                "value": None,
                                "pruned": True,
                                "children": [],
                            })
                    break
                if best_val > alpha:
                    alpha = best_val
            else:
                if val < best_val:
                    best_val, best_act = val, action
                if best_val <= alpha:
                    pruned += len(succs) - idx - 1
                    if record_tree:
                        for skipped_act, _ in succs[idx + 1:]:
                            children_info.append({
                                "agent": next_agent,
                                "action": skipped_act,
                                "role": "PRUNED",
                                "value": None,
                                "pruned": True,
                                "children": [],
                            })
                    break
                if best_val < beta:
                    beta = best_val

        node_info = (
            {
                "agent": agent,
                "role": "MAX" if is_max else f"MIN(G{agent})",
                "value": best_val,
                "chosen_action": best_act,
                "pruned": False,
                "children": children_info,
            }
            if record_tree else None
        )
        return best_val, best_act, node_info

    nodes = 1  # root node
    if game.is_terminal(state):
        leaves = 1
        val = game.evaluate(state)
        return AdversarialResult(
            algorithm=label, depth=depth, action=None, value=val,
            nodes_evaluated=1, leaf_evaluations=1, pruned_branches=0,
            max_recursion_depth=0, runtime_sec=time.perf_counter() - started,
            action_values={}, tree=None,
        )

    is_max = (agent_index == 0)
    next_agent = (agent_index + 1) % num_agents
    next_depth = depth - 1 if next_agent == 0 else depth
    alpha, beta = -math.inf, math.inf
    best_val = -math.inf if is_max else math.inf
    best_act = None
    action_values = {}
    root_children = [] if record_tree else None

    for action, nxt_state in get_succs(state, agent_index):
        val, _, child_info = recurse(nxt_state, next_agent, next_depth, alpha, beta, 1)
        action_values[action] = val
        if record_tree:
            child_info["action"] = action
            root_children.append(child_info)
        if is_max:
            if val > best_val:
                best_val, best_act = val, action
            if best_val > alpha:
                alpha = best_val
        else:
            if val < best_val:
                best_val, best_act = val, action
            if best_val < beta:
                beta = best_val

    tree = (
        {
            "agent": agent_index,
            "role": "MAX" if is_max else f"MIN(G{agent_index})",
            "value": best_val,
            "chosen_action": best_act,
            "pruned": False,
            "children": root_children,
        }
        if record_tree else None
    )
    return AdversarialResult(
        algorithm=label,
        depth=depth,
        action=best_act,
        value=best_val,
        nodes_evaluated=nodes,
        leaf_evaluations=leaves,
        pruned_branches=pruned,
        max_recursion_depth=max_ply,
        runtime_sec=time.perf_counter() - started,
        action_values=action_values,
        tree=tree,
    )


# --------------------------------------------------------------------------------------
# Ghost opponent policies and full game simulation
# --------------------------------------------------------------------------------------
def greedy_chase_ghost_action(game, state, agent_index):
    """Simple deterministic ghost policy: step to minimise true maze distance to Pac-Man."""
    pac = state.pacman
    best_act = None
    best_dist = math.inf
    for action, nxt_state in game.successors(state, agent_index):
        gpos = nxt_state.ghosts[agent_index - 1]
        d = game.maze_dist[gpos][pac]
        if d < best_dist:
            best_dist = d
            best_act = action
    return best_act


def play_game(game, depth=3, pacman_algo="alphabeta-ordered", ghost_policy="greedy",
              ghost_depth=2, max_turns=120):
    """Simulate a full adversarial game from `game.initial_state` until WIN, LOSS, or TIMEOUT.

    pacman_algo   "minimax", "alphabeta", or "alphabeta-ordered"
    ghost_policy  "greedy" (chases Pac-Man along shortest maze path) or
                  "adversarial" (ghosts themselves play Alpha-Beta MIN at `ghost_depth`)
    """
    started = time.perf_counter()
    state = game.initial_state
    states = [state]
    pacman_actions = []
    total_nodes = 0
    total_pruned = 0
    decision_times_ms = []
    turns = 0

    while not game.is_terminal(state) and turns < max_turns:
        # ---- Pac-Man's turn (MAX) ----
        if pacman_algo == "minimax":
            dec = minimax_decision(game, state, depth=depth, agent_index=0)
        elif pacman_algo == "alphabeta":
            dec = alphabeta_decision(game, state, depth=depth, agent_index=0, order_moves=False)
        elif pacman_algo == "alphabeta-ordered":
            dec = alphabeta_decision(game, state, depth=depth, agent_index=0, order_moves=True)
        else:
            raise ValueError(f"Unknown pacman_algo {pacman_algo!r}.")

        total_nodes += dec.nodes_evaluated
        total_pruned += dec.pruned_branches
        decision_times_ms.append(dec.runtime_sec * 1000.0)
        pacman_actions.append(dec.action)
        state = game.result(state, 0, dec.action)
        states.append(state)
        turns += 1

        if game.is_terminal(state):
            break

        # ---- Ghosts' turns (MIN) ----
        for g_agent in range(1, game.num_agents):
            if ghost_policy == "greedy":
                g_act = greedy_chase_ghost_action(game, state, g_agent)
            elif ghost_policy == "adversarial":
                g_dec = alphabeta_decision(game, state, depth=ghost_depth, agent_index=g_agent,
                                           order_moves=True)
                g_act = g_dec.action
            else:
                raise ValueError(f"Unknown ghost_policy {ghost_policy!r}.")
            state = game.result(state, g_agent, g_act)
            states.append(state)
            if game.is_terminal(state):
                break

    if game.is_win(state):
        outcome = "WIN"
    elif game.is_loss(state):
        outcome = "LOSS"
    else:
        outcome = "TIMEOUT"

    pellets_remaining = bin(state.food).count("1")
    mean_ms = sum(decision_times_ms) / len(decision_times_ms) if decision_times_ms else 0.0
    return GameSimulationResult(
        layout=game.name,
        pacman_policy=f"{pacman_algo} (d={depth})",
        ghost_policy=ghost_policy if ghost_policy == "greedy" else f"adversarial (d={ghost_depth})",
        depth=depth,
        outcome=outcome,
        final_score=state.score,
        pacman_steps=turns,
        pellets_eaten=game.num_food - pellets_remaining,
        total_pellets=game.num_food,
        total_nodes=total_nodes,
        total_pruned=total_pruned,
        mean_decision_ms=round(mean_ms, 3),
        runtime_sec=time.perf_counter() - started,
        states=states,
        pacman_actions=pacman_actions,
    )


ADVERSARIAL_ALGORITHMS = {
    "minimax": lambda game, depth=2: minimax_decision(game, depth=depth),
    "alphabeta": lambda game, depth=2: alphabeta_decision(game, depth=depth, order_moves=False),
    "alphabeta-ordered": lambda game, depth=2: alphabeta_decision(game, depth=depth, order_moves=True),
}
