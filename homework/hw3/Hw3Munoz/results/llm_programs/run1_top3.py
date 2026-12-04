# corrida 1 · top 3 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Consider the sum of distances from the start city to the unvisited city and back."""
    return -D[start, i] - D[i, j]
