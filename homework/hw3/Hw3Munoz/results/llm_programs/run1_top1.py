# corrida 1 · top 1 · puntaje 1.0000
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
