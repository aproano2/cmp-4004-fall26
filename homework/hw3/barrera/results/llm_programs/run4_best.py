# corrida 4 · puntaje de entrenamiento 1.0000
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
