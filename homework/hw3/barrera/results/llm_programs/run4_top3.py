# corrida 4 · top 3 · puntaje 1.8744
def priority(i, j, unvisited, D, start):
    """Improved greedy selection by preferring cities that are farthest from both the current city j and the start city."""
    total_max_distance = 0
    for k in unvisited:
        if k != j and k != start:
            total_max_distance = max(total_max_distance, D[j, k] + D[k, start])
    return total_max_distance
