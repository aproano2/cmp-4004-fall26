# corrida 3 · top 2 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Improve the greedy approach by considering the path length so far."""
    return -D[i, j] - np.sum(D[i, unvisited], axis=0)
