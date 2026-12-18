# Bonus Phase Results: Minimax and Alpha-Beta Pruning

## Root-decision comparison (Minimax vs Alpha-Beta)

Every Alpha-Beta run matched Plain Minimax's exact backed-up value, and unordered Alpha-Beta matched Plain Minimax's exact chosen action on every layout and depth.

| layout | depth | plies | algorithm | value | action | nodes_evaluated | leaf_evaluations | pruned_branches | nodes_pruned_pct | time_ms | peak_memory_kib |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tiny | 1 | 2 | Minimax | -21.83 | DOWN | 5 | 2 | 0 | 0.00 | 0.05 | 2.50 |
| tiny | 1 | 2 | Alpha-Beta | -21.83 | DOWN | 5 | 2 | 0 | 0.00 | 0.05 | 2.80 |
| tiny | 1 | 2 | Alpha-Beta (ordered) | -21.83 | DOWN | 5 | 2 | 0 | 0.00 | 0.07 | 2.90 |
| tiny | 2 | 4 | Minimax | -0.33 | DOWN | 18 | 10 | 0 | 0.00 | 0.10 | 3.60 |
| tiny | 2 | 4 | Alpha-Beta | -0.33 | DOWN | 18 | 10 | 0 | 0.00 | 0.11 | 4.20 |
| tiny | 2 | 4 | Alpha-Beta (ordered) | -0.33 | DOWN | 14 | 6 | 4 | 22.20 | 0.15 | 4.30 |
| tiny | 3 | 6 | Minimax | -3.83 | DOWN | 62 | 29 | 0 | 0.00 | 0.25 | 4.60 |
| tiny | 3 | 6 | Alpha-Beta | -3.83 | DOWN | 59 | 27 | 2 | 4.80 | 0.26 | 5.40 |
| tiny | 3 | 6 | Alpha-Beta (ordered) | -3.83 | DOWN | 31 | 12 | 8 | 50.00 | 0.28 | 5.50 |
| tiny | 4 | 8 | Minimax | -2.33 | DOWN | 232 | 128 | 0 | 0.00 | 0.83 | 5.70 |
| tiny | 4 | 8 | Alpha-Beta | -2.33 | DOWN | 213 | 111 | 14 | 8.20 | 0.83 | 6.80 |
| tiny | 4 | 8 | Alpha-Beta (ordered) | -2.33 | DOWN | 73 | 33 | 14 | 68.50 | 0.59 | 6.90 |
| small | 1 | 3 | Minimax | -505.00 | RIGHT | 29 | 20 | 0 | 0.00 | 0.16 | 3.90 |
| small | 1 | 3 | Alpha-Beta | -505.00 | RIGHT | 29 | 20 | 0 | 0.00 | 0.17 | 4.30 |
| small | 1 | 3 | Alpha-Beta (ordered) | -505.00 | RIGHT | 17 | 11 | 3 | 41.40 | 0.19 | 4.40 |
| small | 2 | 6 | Minimax | -505.00 | RIGHT | 763 | 532 | 0 | 0.00 | 3.20 | 6.60 |
| small | 2 | 6 | Alpha-Beta | -505.00 | RIGHT | 233 | 153 | 29 | 69.50 | 1.10 | 7.20 |
| small | 2 | 6 | Alpha-Beta (ordered) | -505.00 | RIGHT | 156 | 102 | 21 | 79.60 | 1.50 | 7.30 |
| small | 3 | 9 | Minimax | -510.00 | RIGHT | 16,247 | 10,584 | 0 | 0.00 | 63.25 | 9.10 |
| small | 3 | 9 | Alpha-Beta | -510.00 | RIGHT | 1,452 | 880 | 252 | 91.10 | 6.48 | 10.10 |
| small | 3 | 9 | Alpha-Beta (ordered) | -510.00 | RIGHT | 1,771 | 1,079 | 248 | 89.10 | 15.92 | 10.20 |
| medium | 1 | 3 | Minimax | -85.17 | DOWN | 27 | 18 | 0 | 0.00 | 0.16 | 3.70 |
| medium | 1 | 3 | Alpha-Beta | -85.17 | DOWN | 27 | 18 | 0 | 0.00 | 0.17 | 4.10 |
| medium | 1 | 3 | Alpha-Beta (ordered) | -85.17 | DOWN | 17 | 10 | 4 | 37.00 | 0.21 | 4.20 |
| medium | 2 | 6 | Minimax | -84.50 | DOWN | 543 | 360 | 0 | 0.00 | 2.43 | 5.90 |
| medium | 2 | 6 | Alpha-Beta | -84.50 | DOWN | 513 | 336 | 12 | 5.50 | 2.41 | 6.70 |
| medium | 2 | 6 | Alpha-Beta (ordered) | -84.50 | DOWN | 155 | 93 | 25 | 71.50 | 1.55 | 6.60 |
| medium | 3 | 9 | Minimax | -83.00 | DOWN | 9,832 | 6,301 | 0 | 0.00 | 42.51 | 7.90 |
| medium | 3 | 9 | Alpha-Beta | -83.00 | DOWN | 6,886 | 4,153 | 703 | 30.00 | 30.99 | 9.10 |
| medium | 3 | 9 | Alpha-Beta (ordered) | -83.00 | DOWN | 1,213 | 710 | 222 | 87.70 | 12.01 | 9.10 |
| large | 1 | 2 | Minimax | -60.50 | RIGHT | 9 | 6 | 0 | 0.00 | 0.08 | 2.90 |
| large | 1 | 2 | Alpha-Beta | -60.50 | RIGHT | 7 | 4 | 2 | 22.20 | 0.07 | 3.20 |
| large | 1 | 2 | Alpha-Beta (ordered) | -60.50 | RIGHT | 7 | 4 | 2 | 22.20 | 0.11 | 3.30 |
| large | 2 | 4 | Minimax | -42.83 | RIGHT | 65 | 44 | 0 | 0.00 | 0.34 | 4.20 |
| large | 2 | 4 | Alpha-Beta | -42.83 | RIGHT | 27 | 14 | 13 | 58.50 | 0.18 | 4.80 |
| large | 2 | 4 | Alpha-Beta (ordered) | -42.83 | RIGHT | 27 | 14 | 13 | 58.50 | 0.36 | 4.90 |
| large | 3 | 6 | Minimax | -43.83 | RIGHT | 425 | 261 | 0 | 0.00 | 1.97 | 5.40 |
| large | 3 | 6 | Alpha-Beta | -43.83 | RIGHT | 97 | 47 | 37 | 77.20 | 0.53 | 6.20 |
| large | 3 | 6 | Alpha-Beta (ordered) | -43.83 | RIGHT | 87 | 39 | 41 | 79.50 | 1.06 | 6.40 |
| large | 4 | 8 | Minimax | -44.83 | RIGHT | 2,810 | 1,837 | 0 | 0.00 | 12.82 | 6.90 |
| large | 4 | 8 | Alpha-Beta | -44.83 | RIGHT | 289 | 151 | 92 | 89.70 | 1.42 | 7.80 |
| large | 4 | 8 | Alpha-Beta (ordered) | -44.83 | RIGHT | 278 | 143 | 94 | 90.10 | 3.04 | 7.90 |

## Full adversarial game simulations

| layout | pacman_depth | ghost_policy | outcome | final_score | pacman_steps | pellets_eaten | total_nodes | mean_decision_ms |
|---|---|---|---|---|---|---|---|---|
| tiny | 2 | greedy | WIN | 530 | 10 | 2/2 | 164 | 0.12 |
| tiny | 3 | greedy | WIN | 530 | 10 | 2/2 | 355 | 0.26 |
| tiny | 2 | adversarial (d=2) | WIN | 530 | 10 | 2/2 | 164 | 0.12 |
| tiny | 3 | adversarial (d=2) | WIN | 530 | 10 | 2/2 | 355 | 0.26 |
| small | 2 | greedy | LOSS | -505 | 1 | 0/5 | 156 | 1.41 |
| small | 3 | greedy | LOSS | -505 | 1 | 0/5 | 1,771 | 15.68 |
| small | 2 | adversarial (d=2) | LOSS | -505 | 1 | 0/5 | 156 | 1.43 |
| small | 3 | adversarial (d=2) | LOSS | -505 | 1 | 0/5 | 1,771 | 15.94 |
| medium | 2 | greedy | WIN | 584 | 36 | 6/6 | 3,217 | 0.83 |
| medium | 3 | greedy | WIN | 584 | 36 | 6/6 | 19,813 | 5.17 |
| medium | 2 | adversarial (d=2) | LOSS | -469 | 25 | 3/6 | 2,181 | 0.89 |
| medium | 3 | adversarial (d=2) | TIMEOUT | -20 | 100 | 4/6 | 34,990 | 3.11 |
| large | 2 | greedy | WIN | 634 | 26 | 8/8 | 512 | 0.19 |
| large | 3 | greedy | WIN | 634 | 26 | 8/8 | 1,330 | 0.50 |
| large | 4 | greedy | WIN | 631 | 29 | 8/8 | 4,798 | 1.72 |
| large | 2 | adversarial (d=2) | TIMEOUT | -80 | 100 | 1/8 | 3,932 | 0.42 |
| large | 3 | adversarial (d=2) | WIN | 634 | 26 | 8/8 | 1,290 | 0.50 |
| large | 4 | adversarial (d=2) | WIN | 634 | 26 | 8/8 | 3,251 | 1.31 |
