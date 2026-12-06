# corrida 2 · top 2 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Improve greedy selection by preferring cities with higher distance to both start and unvisited cities."""
    return -D[i, j] - min(D[j, unvisited])
