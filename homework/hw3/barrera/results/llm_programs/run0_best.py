# corrida 0 · puntaje de entrenamiento 0.9522
def priority(i, j, unvisited, D, start):
    """Improve the greedy choice by considering the potential reduction in the overall tour length and the second closest unvisited city."""
    return -D[i, j] + max(D[i, unvisited] + D[j, unvisited], key=lambda x: x if x > 0 else float('inf'))
