"""
main.py - command-line entry point for Phase II (all nine algorithms) + Bonus (Minimax).

Examples
--------
    python main.py                                   run the nine Phase II algorithms on large
    python main.py -a astar --heuristic h2           A* with the MST heuristic
    python main.py -a greedy astar --heuristic h1 h2 Greedy and A* with both heuristics
    python main.py -a hc sa ga --seed 7              the three local-search algorithms, seed 7
    python main.py -a minimax alphabeta alphabeta-ordered --depth 3
                                                     Bonus: Minimax vs Alpha-Beta comparison
    python main.py -a alphabeta-ordered --depth 3 --play --ghost-policy adversarial
                                                     Bonus: play a full Pac-Man vs Ghost game
    python main.py -l medium -a ucs astar --show-path
    python main.py --list                            list the available layouts
    python main.py --layout-file example_maze.txt    use a maze from a text file

Algorithms:  bfs dfs ucs ids              (Phase I, uninformed)
             greedy astar                 (Phase II, informed - choose heuristic with --heuristic)
             hc sa ga                     (Phase II, local search - choose seed with --seed)
             minimax alphabeta alphabeta-ordered
                                          (Bonus, adversarial - choose depth with --depth)

The times printed here are those of ONE run of the search itself; the heuristic and the
distance table of the local-search / adversarial methods are prepared before the clock
starts. The times in the report come from run_phase2.py and run_bonus.py.

Only the Python standard library is needed for this script (no Matplotlib).
"""

import argparse

from pacman_search.adversarial import (
    ADVERSARIAL_ALGORITHMS, AdversarialPacmanGame, play_game)
from pacman_search.experiments import actions_to_string, positive_int, text_table
from pacman_search.heuristics import HEURISTICS
from pacman_search.informed import a_star_search, greedy_best_first_search
from pacman_search.layouts import DEFAULT_LAYOUT, LAYOUTS, load_problem, load_problem_from_file
from pacman_search.local_search import LOCAL_SEARCH_ALGORITHMS, TourProblem
from pacman_search.uninformed import UNINFORMED_ALGORITHMS

INFORMED_ALGORITHMS = {"greedy": greedy_best_first_search, "astar": a_star_search}
PHASE2_NAMES = list(UNINFORMED_ALGORITHMS) + list(INFORMED_ALGORITHMS) + list(LOCAL_SEARCH_ALGORITHMS)
BONUS_NAMES = list(ADVERSARIAL_ALGORITHMS)
ALL_NAMES = PHASE2_NAMES + BONUS_NAMES


def seed_value(text):
    """argparse type for --seed: a whole number that is not negative.

    random.Random() ignores the sign of an integer seed, so -7 would silently repeat the
    run of seed 7; refusing negative values avoids that surprise.
    """
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be 0 or larger")
    return value


def build_parser():
    """The command-line options of this script."""
    parser = argparse.ArgumentParser(
        description="Uninformed, informed, local, and adversarial (Minimax) search on Pac-Man.")
    parser.add_argument("-l", "--layout", default=DEFAULT_LAYOUT, choices=list(LAYOUTS),
                        help=f"built-in maze layout (default: {DEFAULT_LAYOUT})")
    parser.add_argument("--layout-file", help="text file with a custom ASCII maze (overrides --layout)")
    parser.add_argument("-a", "--algorithm", nargs="+", default=["all"],
                        choices=ALL_NAMES + ["all", "bonus"],
                        help="algorithm(s) to run ('all' = 9 Phase II algorithms; 'bonus' = Minimax & Alpha-Beta)")
    parser.add_argument("--heuristic", nargs="+", default=list(HEURISTICS), choices=list(HEURISTICS),
                        help="heuristic(s) for greedy and astar (default: both)")
    parser.add_argument("--seed", type=seed_value, default=0,
                        help="random seed for hc, sa and ga: 0 or larger (default 0)")
    parser.add_argument("--depth", type=positive_int, default=3,
                        help="search depth (full rounds) for minimax / alphabeta (default 3)")
    parser.add_argument("--play", action="store_true",
                        help="simulate a full adversarial Pac-Man vs Ghost game for bonus algorithms")
    parser.add_argument("--ghost-policy", default="adversarial", choices=["greedy", "adversarial"],
                        help="ghost opponent policy when --play is set (default: adversarial)")
    parser.add_argument("--show-path", action="store_true",
                        help="also print each solution as a sequence of moves and draw it in the maze")
    parser.add_argument("--list", action="store_true", help="list the built-in layouts and exit")
    return parser


def search_row(result):
    """One line of the table of search algorithms."""
    return {
        "algorithm": result.algorithm, "path cost": result.path_cost, "steps": result.depth,
        "generated": result.nodes_generated, "expanded": result.nodes_expanded,
        "max frontier": result.max_frontier_size, "max in memory": result.max_nodes_in_memory,
        "time (ms)": result.runtime_sec * 1000.0,
    }


def local_row(result, problem, tour):
    """One line of the table of local-search algorithms (the plan is checked first)."""
    states, cost = problem.execute(result.actions)        # replay the plan in the search model
    assert problem.is_goal(states[-1]) and cost == result.cost
    return {
        "algorithm": result.algorithm, "seed": result.seed, "cost": result.cost,
        "steps": len(result.actions),
        "pellets eaten in order": " ".join(str(p) for p in tour.eating_order(result.order)),
        "evaluations": result.evaluations, "iterations": result.iterations,
        "time (ms)": result.runtime_sec * 1000.0,
    }


def adversarial_row(result):
    """One line of the table of adversarial (Minimax / Alpha-Beta) algorithms."""
    return {
        "algorithm": result.algorithm, "depth": result.depth, "action": result.action,
        "value": round(result.value, 2), "nodes": result.nodes_evaluated,
        "leaves": result.leaf_evaluations, "pruned": result.pruned_branches,
        "time (ms)": result.runtime_sec * 1000.0,
    }


def main():
    """Load the chosen maze, run the chosen algorithms once and print the result tables."""
    parser = build_parser()
    args = parser.parse_args()
    if args.list:
        for name in LAYOUTS:
            problem = load_problem(name)
            print(problem.describe())
            print(problem.render())
            print()
        return

    if args.layout_file:
        try:
            problem = load_problem_from_file(args.layout_file)
        except (OSError, UnicodeError, ValueError) as error:      # missing file, bad encoding, bad maze
            parser.error(f"cannot use layout file '{args.layout_file}': {error}")
    else:
        problem = load_problem(args.layout)
    print(problem.describe())
    print(problem.render())
    print(f"Initial state: {problem.initial_state}   (food mask {problem.all_food:0{problem.num_food}b})")
    print("Goal test: food mask == 0   |   step cost: 1, or "
          f"{problem.danger_cost} when entering a cell next to a ghost\n")

    names = []
    for item in args.algorithm:
        if item == "all":
            names.extend(PHASE2_NAMES)
        elif item == "bonus":
            names.extend(BONUS_NAMES)
        else:
            names.append(item)
    # Preserve order while removing duplicates
    names = list(dict.fromkeys(names))

    search_rows, local_rows, adv_rows, solutions = [], [], [], []
    tour = None
    game = None

    for name in names:
        if name in UNINFORMED_ALGORITHMS:
            result = UNINFORMED_ALGORITHMS[name](problem)
            search_rows.append(search_row(result))
            solutions.append((result.algorithm, result.actions))
        elif name in INFORMED_ALGORITHMS:
            for label in args.heuristic:
                heuristic = HEURISTICS[label](problem)
                result = INFORMED_ALGORITHMS[name](problem, heuristic)
                search_rows.append(search_row(result))
                solutions.append((result.algorithm, result.actions))
        elif name in LOCAL_SEARCH_ALGORITHMS:
            tour = tour or TourProblem(problem)
            result = LOCAL_SEARCH_ALGORITHMS[name](tour, seed=args.seed)
            local_rows.append(local_row(result, problem, tour))
            solutions.append((result.algorithm, result.actions))
        else:
            game = game or AdversarialPacmanGame(problem)
            result = ADVERSARIAL_ALGORITHMS[name](game, depth=args.depth)
            adv_rows.append(adversarial_row(result))

    if search_rows:
        print("Search algorithms")
        print(text_table(search_rows, list(search_rows[0].keys())))
    if local_rows:
        print("\nLocal search (a solution is a priority order of the pellets; seed "
              f"{args.seed})")
        print(text_table(local_rows, list(local_rows[0].keys())))
    if adv_rows:
        print(f"\nAdversarial search — Bonus (moving ghosts, depth {args.depth} full rounds)")
        print(text_table(adv_rows, list(adv_rows[0].keys())))
        if args.play:
            sim_algo = next((n for n in names if n in ADVERSARIAL_ALGORITHMS), "alphabeta-ordered")
            sim = play_game(game, depth=args.depth, pacman_algo=sim_algo,
                            ghost_policy=args.ghost_policy, ghost_depth=2)
            print(f"\nSimulated game ({sim.pacman_policy} vs {sim.ghost_policy}): "
                  f"{sim.outcome} | score {sim.final_score} | {sim.pacman_steps} moves | "
                  f"pellets {sim.pellets_eaten}/{sim.total_pellets} | "
                  f"mean decision {sim.mean_decision_ms:.2f} ms")
            print("  Pac-Man moves: " + actions_to_string(sim.pacman_actions))

    if args.show_path:
        for label, actions in solutions:
            states, cost = problem.execute(actions)
            print(f"\n{label} solution ({len(actions)} moves, cost {cost}):")
            print("  " + actions_to_string(actions) + "    (U = up, R = right, D = down, L = left)")
            print(problem.render(states))


if __name__ == "__main__":
    main()
