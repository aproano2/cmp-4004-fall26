# corrida 1 · top 2 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Improve greedy approach by considering the shortest path through other cities."""
    shortest_paths = [D[i, k] + D[k, j] for k in unvisited if k != start]
    return -min(shortest_paths) if shortest_paths else float('inf')
