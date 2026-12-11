# corrida 2 · top 3 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Improved priority selection by considering the maximum distance to any city."""
    max_dist = -math.inf
    for k in unvisited:
        max_dist = max(max_dist, -D[i, k])
    return max_dist - D[i, j]
