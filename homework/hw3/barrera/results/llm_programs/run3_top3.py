# corrida 3 · top 3 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Use the farthest unvisited city to avoid very long detours."""
    return -D[i, j] - np.max(D[i, unvisited])
