# Mejor heurística de cada corrida FunSearch

Modelo: `qwen2.5:3b` · temperatura 0.8 · 50 llamadas al evaluador por corrida


## Corrida 0 — puntaje 0.9522

```python
def priority(i, j, unvisited, D, start):
    """Improve the greedy choice by considering the potential reduction in the overall tour length and the second closest unvisited city."""
    return -D[i, j] + max(D[i, unvisited] + D[j, unvisited], key=lambda x: x if x > 0 else float('inf'))
```


## Corrida 1 — puntaje 1.0000

```python
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
```


## Corrida 2 — puntaje 1.0000

```python
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
```


## Corrida 3 — puntaje 1.0000

```python
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
```


## Corrida 4 — puntaje 1.0000

```python
def priority(i, j, unvisited, D, start):
    """Nearest neighbour: prefer the closest unvisited city."""
    return -D[i, j]
```
