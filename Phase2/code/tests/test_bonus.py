"""
Unit tests for Bonus Phase: Adversarial Pac-Man, Minimax, and Alpha-Beta Pruning.

Run from the Phase2/code folder:

    python -m unittest discover -s tests -v
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pacman_search.adversarial import (  # noqa: E402
    LOSS_PENALTY, PELLET_REWARD, WIN_BONUS, AdversarialPacmanGame, GameState,
    alphabeta_decision, greedy_chase_ghost_action, minimax_decision, play_game)
from pacman_search.layouts import LAYOUTS, load_problem  # noqa: E402
from pacman_search.problem import PacmanProblem  # noqa: E402


class TestAdversarialGameModel(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.problems = {name: load_problem(name) for name in LAYOUTS}
        cls.games = {name: AdversarialPacmanGame(p) for name, p in cls.problems.items()}

    def test_walkable_cells_include_ghost_starts_and_exclude_walls(self):
        for name, prob in self.problems.items():
            game = self.games[name]
            walkable = set(game.walkable)
            self.assertEqual(walkable & prob.walls, set())
            self.assertTrue(set(prob.ghosts).issubset(walkable))
            self.assertEqual(len(walkable), len(prob.free_cells) + len(prob.ghosts))

    def test_maze_distances_are_symmetric_and_consistent(self):
        game = self.games["large"]
        for a in game.walkable:
            self.assertEqual(game.maze_dist[a][a], 0)
            for _, b in game.neighbors[a]:
                self.assertEqual(game.maze_dist[a][b], 1)
                self.assertEqual(game.maze_dist[b][a], 1)

    def test_pellet_eating_and_win_bonus(self):
        prob = PacmanProblem("#####\n#P.G#\n#####", "corridor")
        game = AdversarialPacmanGame(prob)
        s0 = game.initial_state
        # Pac-Man steps RIGHT onto the only pellet (which is also adjacent to ghost G)
        s1 = game.result(s0, 0, "RIGHT")
        self.assertTrue(game.is_win(s1))
        self.assertTrue(game.is_terminal(s1))
        self.assertEqual(s1.food, 0)
        self.assertEqual(s1.score, -prob.danger_cost + PELLET_REWARD + WIN_BONUS)

    def test_ghost_collision_triggers_loss(self):
        prob = PacmanProblem("#####\n#.PG#\n#####", "touch")
        game = AdversarialPacmanGame(prob)
        s0 = game.initial_state
        # Pac-Man steps into ghost
        s_loss_pac = game.result(s0, 0, "RIGHT")
        self.assertTrue(game.is_loss(s_loss_pac))
        self.assertTrue(game.is_terminal(s_loss_pac))
        self.assertEqual(s_loss_pac.score, LOSS_PENALTY)
        # Ghost steps onto Pac-Man
        s_loss_ghost = game.result(s0, 1, "LEFT")
        self.assertTrue(game.is_loss(s_loss_ghost))
        self.assertEqual(s_loss_ghost.score, LOSS_PENALTY)

    def test_ghosts_do_not_eat_pellets(self):
        prob = PacmanProblem("######\n#P .G#\n######", "ghost_food")
        game = AdversarialPacmanGame(prob)
        s0 = game.initial_state
        s1 = game.result(s0, 1, "LEFT")  # Ghost steps onto '.'
        self.assertEqual(s1.food, s0.food)
        self.assertEqual(s1.score, s0.score)

    def test_illegal_action_raises(self):
        game = self.games["tiny"]
        with self.assertRaises(ValueError):
            game.result(game.initial_state, 0, "UP")  # wall above start in tiny


class TestMinimaxAndAlphaBeta(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.games = {name: AdversarialPacmanGame(load_problem(name)) for name in LAYOUTS}

    def test_exact_equivalence_minimax_and_alphabeta(self):
        # Unordered Alpha-Beta must match Minimax in BOTH value and action;
        # Ordered Alpha-Beta must match Minimax in exact backed-up value.
        depths = {"tiny": (1, 2, 3), "small": (1, 2, 3), "medium": (1, 2), "large": (1, 2, 3)}
        for name, ds in depths.items():
            game = self.games[name]
            for d in ds:
                with self.subTest(layout=name, depth=d):
                    mm = minimax_decision(game, depth=d)
                    ab = alphabeta_decision(game, depth=d, order_moves=False)
                    abo = alphabeta_decision(game, depth=d, order_moves=True)
                    self.assertAlmostEqual(ab.value, mm.value, places=9)
                    self.assertEqual(ab.action, mm.action)
                    self.assertAlmostEqual(abo.value, mm.value, places=9)
                    self.assertLessEqual(ab.nodes_evaluated, mm.nodes_evaluated)
                    self.assertLessEqual(abo.nodes_evaluated, mm.nodes_evaluated)

    def test_exact_equivalence_for_ghost_turn_and_midgame_state(self):
        game = self.games["large"]
        # Advance one Pac-Man move so it is Ghost 1's turn (agent_index=1)
        mid = game.result(game.initial_state, 0, "RIGHT")
        mm = minimax_decision(game, state=mid, depth=2, agent_index=1)
        ab = alphabeta_decision(game, state=mid, depth=2, agent_index=1, order_moves=False)
        abo = alphabeta_decision(game, state=mid, depth=2, agent_index=1, order_moves=True)
        self.assertAlmostEqual(ab.value, mm.value, places=9)
        self.assertEqual(ab.action, mm.action)
        self.assertAlmostEqual(abo.value, mm.value, places=9)

    def test_alphabeta_strictly_prunes_nontrivial_trees(self):
        for name in ("small", "medium", "large"):
            game = self.games[name]
            mm = minimax_decision(game, depth=2)
            abo = alphabeta_decision(game, depth=2, order_moves=True)
            with self.subTest(layout=name):
                self.assertLess(abo.nodes_evaluated, mm.nodes_evaluated)
                self.assertGreater(abo.pruned_branches, 0)

    def test_small_layout_is_provable_forced_loss_in_one_round(self):
        # On 'small', Ghost 0 at (2,2) covers both exits (1,2) and (2,1) from P=(1,1).
        game = self.games["small"]
        for d in (1, 2):
            res = alphabeta_decision(game, depth=d, order_moves=True)
            self.assertEqual(res.value, -505.0)  # -5 danger step + -500 capture

    def test_hand_checked_immediate_win_beats_retreat(self):
        # Pac-Man at (1,2), pellet at (1,3), ghost at (1,5). Stepping RIGHT wins immediately!
        prob = PacmanProblem("#######\n# P. G#\n#######", "win_now")
        game = AdversarialPacmanGame(prob)
        mm = minimax_decision(game, depth=2)
        ab = alphabeta_decision(game, depth=2, order_moves=True)
        expected = -prob.normal_cost + PELLET_REWARD + WIN_BONUS
        self.assertEqual(mm.action, "RIGHT")
        self.assertEqual(ab.action, "RIGHT")
        self.assertEqual(mm.value, expected)
        self.assertEqual(ab.value, expected)

    def test_terminal_state_returns_no_action(self):
        game = self.games["tiny"]
        terminal = GameState(game.problem.start, game.initial_state.ghosts, 0, 520)
        mm = minimax_decision(game, state=terminal, depth=2)
        ab = alphabeta_decision(game, state=terminal, depth=2)
        self.assertIsNone(mm.action)
        self.assertIsNone(ab.action)
        self.assertEqual(mm.value, 520.0)
        self.assertEqual(ab.value, 520.0)

    def test_record_tree_structure(self):
        game = self.games["tiny"]
        mm = minimax_decision(game, depth=2, record_tree=True)
        ab = alphabeta_decision(game, depth=2, order_moves=True, record_tree=True)
        self.assertEqual(mm.tree["role"], "MAX")
        self.assertEqual(ab.tree["role"], "MAX")
        self.assertEqual(mm.tree["chosen_action"], mm.action)

        def has_pruned(node):
            return node.get("pruned", False) or any(has_pruned(c) for c in node.get("children", []))

        self.assertFalse(has_pruned(mm.tree))
        self.assertTrue(has_pruned(ab.tree))

    def test_invalid_depth_raises(self):
        game = self.games["tiny"]
        with self.assertRaises(ValueError):
            minimax_decision(game, depth=0)
        with self.assertRaises(ValueError):
            alphabeta_decision(game, depth=0)


class TestGameSimulation(unittest.TestCase):

    def test_play_game_wins_on_tiny_and_large_depth3(self):
        for name in ("tiny", "large"):
            game = AdversarialPacmanGame(load_problem(name))
            sim = play_game(game, depth=3, pacman_algo="alphabeta-ordered",
                            ghost_policy="adversarial", ghost_depth=2, max_turns=60)
            with self.subTest(layout=name):
                self.assertEqual(sim.outcome, "WIN")
                self.assertEqual(sim.pellets_eaten, sim.total_pellets)
                self.assertGreater(sim.final_score, 500)
                self.assertTrue(game.is_win(sim.states[-1]))
                self.assertFalse(any(game.is_terminal(s) for s in sim.states[:-1]))

    def test_greedy_ghost_moves_closer_to_pacman(self):
        game = AdversarialPacmanGame(load_problem("large"))
        s0 = game.initial_state
        d0 = game.maze_dist[s0.ghosts[0]][s0.pacman]
        act = greedy_chase_ghost_action(game, s0, 1)
        s1 = game.result(s0, 1, act)
        d1 = game.maze_dist[s1.ghosts[0]][s1.pacman]
        self.assertEqual(d1, d0 - 1)

    def test_invalid_simulation_policies_raise(self):
        game = AdversarialPacmanGame(load_problem("tiny"))
        with self.assertRaises(ValueError):
            play_game(game, pacman_algo="unknown")
        with self.assertRaises(ValueError):
            play_game(game, ghost_policy="unknown")


if __name__ == "__main__":
    unittest.main()
