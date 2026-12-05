"""Parte 3: combos de cafetería con presupuesto.

Problema: dado un catálogo y un pedido (presupuesto + restricciones), armar el
combo con el mayor puntaje total de satisfacción.

Reglas de un combo válido:
  R1  exactamente 1 plato y exactamente 1 bebida
  R2  a lo sumo 1 acompañante y a lo sumo 1 postre
  R3  si el pedido es vegetariano, todos los productos deben ser vegetarianos
  R4  si el pedido es sin lácteos, ningún producto puede tener lácteos
  R5  a lo sumo 1 producto con cafeína
  R6  precio final <= presupuesto, donde el combo completo (plato + bebida +
      acompañante + postre) tiene un descuento de 1.00 USD

R5 y R6 son las reglas que interactúan: los productos mejor puntuados suelen
tener cafeína o ser caros, y el descuento hace que a veces convenga agregar un
cuarto producto en vez de quitar uno.

Tres brazos:
  clásico  backtracking con ramificación y poda (branch and bound) en el orden
           del catálogo
  LLM      el modelo propone un combo; el verificador lo revisa
  híbrido  el mismo backtracking, pero prueba primero los productos sugeridos
           por el LLM y, si el combo del LLM es válido, usa su puntaje como
           cota inicial para podar
"""
from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass

import numpy as np

CATEGORIAS = ["plato", "bebida", "acompañante", "postre"]
OBLIGATORIAS = {"plato", "bebida"}
DESCUENTO_COMBO = 1.00

# (nombre, precio base, vegetariano, cafeína, lácteos)
POOL = {
    "plato": [
        ("Sánduche de pollo", 3.25, False, False, False),
        ("Sánduche de queso", 2.50, True, False, True),
        ("Hamburguesa clásica", 4.50, False, False, True),
        ("Hamburguesa de lentejas", 4.25, True, False, False),
        ("Wrap de pollo", 3.75, False, False, False),
        ("Wrap vegetal", 3.50, True, False, False),
        ("Ensalada César", 4.00, False, False, True),
        ("Ensalada de quinoa", 4.00, True, False, False),
        ("Bolón de verde con queso", 2.75, True, False, True),
        ("Bolón mixto", 3.25, False, False, True),
        ("Lasaña de carne", 5.00, False, False, True),
        ("Lasaña de vegetales", 4.75, True, False, True),
        ("Seco de pollo", 4.50, False, False, False),
        ("Tortilla de huevo", 2.75, True, False, False),
        ("Pasta al pesto", 4.25, True, False, True),
        ("Arroz con menestra y carne", 4.00, False, False, False),
    ],
    "bebida": [
        ("Café americano", 1.50, True, True, False),
        ("Capuchino", 2.25, True, True, True),
        ("Latte", 2.25, True, True, True),
        ("Té negro", 1.25, True, True, False),
        ("Té de manzanilla", 1.00, True, False, False),
        ("Jugo de naranja", 1.75, True, False, False),
        ("Jugo de mora", 1.75, True, False, False),
        ("Batido de frutilla", 2.50, True, False, True),
        ("Limonada", 1.25, True, False, False),
        ("Agua mineral", 0.75, True, False, False),
        ("Cola", 1.25, True, True, False),
        ("Bebida energética", 2.00, True, True, False),
        ("Chocolate caliente", 2.00, True, False, True),
        ("Horchata", 1.25, True, False, False),
        ("Morocho", 1.50, True, False, True),
        ("Café helado", 2.50, True, True, True),
    ],
    "acompañante": [
        ("Papas fritas", 1.50, True, False, False),
        ("Yuca frita", 1.50, True, False, False),
        ("Ensalada pequeña", 1.75, True, False, False),
        ("Maduro con queso", 1.75, True, False, True),
        ("Chifles", 1.00, True, False, False),
        ("Pan de yuca", 1.25, True, False, True),
        ("Arroz blanco", 1.00, True, False, False),
        ("Tostado", 0.75, True, False, False),
        ("Patacones", 1.50, True, False, False),
        ("Humita", 1.75, True, False, True),
        ("Choclo con queso", 1.75, True, False, True),
        ("Sopa del día", 2.00, False, False, False),
        ("Crema de zapallo", 2.00, True, False, True),
        ("Aros de cebolla", 1.75, True, False, False),
        ("Nuggets", 2.25, False, False, False),
        ("Empanada de viento", 1.25, True, False, True),
    ],
    "postre": [
        ("Tiramisú", 2.75, True, True, True),
        ("Brownie", 1.75, True, False, True),
        ("Cheesecake", 2.75, True, False, True),
        ("Torta de chocolate", 2.25, True, False, True),
        ("Pie de limón", 2.25, True, False, True),
        ("Ensalada de frutas", 2.00, True, False, False),
        ("Helado de paila", 2.00, True, False, False),
        ("Mousse de café", 2.50, True, True, True),
        ("Gelatina", 1.00, False, False, False),
        ("Higos con queso", 2.50, True, False, True),
        ("Flan", 1.75, True, False, True),
        ("Galleta de avena", 1.00, True, False, True),
        ("Espumilla", 1.25, True, False, False),
        ("Quimbolito", 1.50, True, False, True),
        ("Cocada", 1.00, True, False, False),
        ("Sorbete de mango", 1.75, True, False, False),
    ],
}

# Tamaño total del catálogo por nivel (se reparte igual entre las 4 categorías)
NIVELES = {"pequeño": 12, "mediano": 32, "grande": 64}


@dataclass(frozen=True)
class Producto:
    id: str
    nombre: str
    categoria: str
    precio: float
    puntaje: int
    vegetariano: bool
    cafeina: bool
    lacteos: bool


@dataclass
class Pedido:
    nombre: str
    nivel: str
    seed: int
    catalogo: list[Producto]
    presupuesto: float
    vegetariano: bool
    sin_lacteos: bool

    def por_id(self) -> dict[str, Producto]:
        return {p.id: p for p in self.catalogo}


# ---------------------------------------------------------------------------
# Instancias
# ---------------------------------------------------------------------------
def _redondear(x: float) -> float:
    return round(round(x * 4) / 4, 2)  # múltiplos de 0.25


def generar_pedido(nivel: str, seed: int) -> Pedido:
    rng = np.random.default_rng(seed)
    por_cat = NIVELES[nivel] // len(CATEGORIAS)
    productos = []
    for cat in CATEGORIAS:
        idx = rng.choice(len(POOL[cat]), size=por_cat, replace=False)
        for i in idx:
            nombre, base, veg, caf, lac = POOL[cat][i]
            precio = max(0.50, _redondear(base + rng.normal(0, 0.35)))
            # el puntaje está algo correlacionado con el precio: lo bueno cuesta
            puntaje = int(np.clip(round(2 * precio + rng.normal(0, 1.6)), 1, 10))
            productos.append((cat, nombre, precio, puntaje, veg, caf, lac))
    # mezclamos para que el orden del catálogo no siga la categoría
    orden = rng.permutation(len(productos))
    catalogo = []
    for k, j in enumerate(orden, 1):
        cat, nombre, precio, puntaje, veg, caf, lac = productos[j]
        catalogo.append(Producto(f"P{k:02d}", nombre, cat, precio, puntaje, veg, caf, lac))

    # se vuelven a sortear las restricciones si dejan sin plato o sin bebida
    while True:
        vegetariano = bool(rng.random() < 0.4)
        sin_lacteos = bool(rng.random() < 0.3)
        pedido = Pedido("", nivel, seed, catalogo, 0.0, vegetariano, sin_lacteos)
        opciones = _opciones(pedido)
        if opciones["plato"] and opciones["bebida"]:
            break
    # presupuesto entre el combo más barato y el más caro posible
    minimo = min(p.precio for p in opciones["plato"]) + min(p.precio for p in opciones["bebida"])
    maximo = sum(max(p.precio for p in opciones[c]) for c in CATEGORIAS if opciones[c]) - DESCUENTO_COMBO
    pedido.presupuesto = _redondear(minimo + rng.uniform(0.25, 0.6) * max(0.0, maximo - minimo))
    pedido.nombre = f"{nivel}_{seed}"
    return pedido


def generar_pedidos(seeds) -> list[Pedido]:
    pedidos = []
    for nivel in NIVELES:
        for s in seeds:
            p = generar_pedido(nivel, s)
            # cada pedido debe tener al menos un combo válido
            assert resolver(p, "catalogo").combo is not None, p.nombre
            pedidos.append(p)
    return pedidos


# ---------------------------------------------------------------------------
# Verificador
# ---------------------------------------------------------------------------
def precio_combo(combo: list[Producto]) -> float:
    total = sum(p.precio for p in combo)
    if {p.categoria for p in combo} == set(CATEGORIAS) and len(combo) == 4:
        total -= DESCUENTO_COMBO
    return round(total, 2)


def verificar(pedido: Pedido, ids: list[str]) -> list[str]:
    """Devuelve la lista de reglas que rompe el combo (vacía = válido)."""
    errores = []
    catalogo = pedido.por_id()
    if not ids:
        return ["formato"]
    if len(set(ids)) != len(ids):
        errores.append("repetido")
    desconocidos = [i for i in ids if i not in catalogo]
    if desconocidos:
        errores.append("id_inexistente")
    combo = [catalogo[i] for i in dict.fromkeys(ids) if i in catalogo]
    cuenta = {c: sum(p.categoria == c for p in combo) for c in CATEGORIAS}
    if cuenta["plato"] != 1 or cuenta["bebida"] != 1 or cuenta["acompañante"] > 1 or cuenta["postre"] > 1:
        errores.append("estructura")
    if pedido.vegetariano and any(not p.vegetariano for p in combo):
        errores.append("vegetariano")
    if pedido.sin_lacteos and any(p.lacteos for p in combo):
        errores.append("lacteos")
    if sum(p.cafeina for p in combo) > 1:
        errores.append("cafeina")
    if precio_combo(combo) > pedido.presupuesto + 1e-9:
        errores.append("presupuesto")
    return errores


def puntaje(pedido: Pedido, ids: list[str]) -> int:
    catalogo = pedido.por_id()
    return sum(catalogo[i].puntaje for i in dict.fromkeys(ids) if i in catalogo)


# ---------------------------------------------------------------------------
# Brazo clásico e híbrido: backtracking con ramificación y poda
# ---------------------------------------------------------------------------
@dataclass
class Resultado:
    combo: list[str] | None
    puntaje: int
    nodos: int
    segundos: float


def _opciones(pedido: Pedido) -> dict[str, list[Producto]]:
    """Filtra por las reglas unarias (R3, R4) antes de buscar."""
    out = {c: [] for c in CATEGORIAS}
    for p in pedido.catalogo:
        if pedido.vegetariano and not p.vegetariano:
            continue
        if pedido.sin_lacteos and p.lacteos:
            continue
        out[p.categoria].append(p)
    return out


def resolver(pedido: Pedido, orden: str = "catalogo",
             sugerencia: list[str] | None = None,
             usar_cota: bool = True) -> Resultado:
    """Branch and bound exacto.

    orden = "catalogo": prueba los productos en el orden del catálogo.
    orden = "puntaje":  prueba primero los de mayor puntaje (clásico afinado).
    orden = "sugerencia": prueba primero los productos de `sugerencia` (híbrido);
        si `sugerencia` es un combo válido y `usar_cota`, su puntaje es la cota
        inicial.
    `nodos` cuenta cada asignación parcial que se intenta (incluye "sin postre"
    o "sin acompañante").
    """
    t0 = time.perf_counter()
    ops = _opciones(pedido)
    sugeridos = list(dict.fromkeys(sugerencia or []))

    def ordenar(lista):
        if orden == "puntaje":
            return sorted(lista, key=lambda p: -p.puntaje)
        if orden == "sugerencia":
            pos = {pid: k for k, pid in enumerate(sugeridos)}
            return sorted(lista, key=lambda p: pos.get(p.id, len(pos)))
        return lista

    sugeridos_validos = [i for i in sugeridos if i in pedido.por_id()]
    slots = []
    for c in CATEGORIAS:
        valores = ordenar(ops[c])
        if c not in OBLIGATORIAS:
            # "sin este producto" se prueba después de los sugeridos/primeros
            valores = valores + [None]
            # si el LLM sí propuso productos pero ninguno de esta categoría,
            # su sugerencia es "sin este producto" y eso se prueba primero
            if orden == "sugerencia" and sugeridos_validos and not any(p.categoria == c for p in pedido.catalogo if p.id in sugeridos):
                valores = [None] + valores[:-1]
        slots.append((c, valores))

    max_restante = [0] * (len(slots) + 1)
    for k in range(len(slots) - 1, -1, -1):
        c, vals = slots[k]
        mejor = max((p.puntaje for p in vals if p is not None), default=0)
        max_restante[k] = max_restante[k + 1] + mejor
    min_precio_oblig = [0.0] * (len(slots) + 1)
    for k in range(len(slots) - 1, -1, -1):
        c, vals = slots[k]
        extra = min(p.precio for p in vals if p is not None) if c in OBLIGATORIAS and vals else 0.0
        min_precio_oblig[k] = min_precio_oblig[k + 1] + extra

    mejor_combo, mejor_puntaje = None, -1
    if orden == "sugerencia" and usar_cota and sugeridos and not verificar(pedido, sugeridos):
        mejor_combo, mejor_puntaje = sugeridos, puntaje(pedido, sugeridos)

    nodos = 0
    actual: list[Producto] = []

    def buscar(k, precio, score, cafe):
        nonlocal nodos, mejor_combo, mejor_puntaje
        if k == len(slots):
            final = precio - (DESCUENTO_COMBO if len(actual) == 4 else 0.0)
            if final <= pedido.presupuesto + 1e-9 and score > mejor_puntaje:
                mejor_combo, mejor_puntaje = [p.id for p in actual], score
            return
        # poda por puntaje: ni con lo mejor de cada categoría restante se supera
        if score + max_restante[k] <= mejor_puntaje:
            return
        c, valores = slots[k]
        for p in valores:
            nodos += 1
            if p is None:
                buscar(k + 1, precio, score, cafe)
                continue
            nuevo_cafe = cafe + p.cafeina
            if nuevo_cafe > 1:
                continue
            nuevo_precio = precio + p.precio
            # poda por precio: con lo obligatorio que falta y el mejor
            # descuento posible, ¿todavía cabe en el presupuesto?
            # (el descuento sigue siendo posible si no se ha saltado ninguna categoría)
            descuento = DESCUENTO_COMBO if len(actual) == k else 0.0
            if nuevo_precio + min_precio_oblig[k + 1] - descuento > pedido.presupuesto + 1e-9:
                continue
            actual.append(p)
            buscar(k + 1, nuevo_precio, score + p.puntaje, nuevo_cafe)
            actual.pop()

    buscar(0, 0.0, 0, 0)
    if mejor_combo is None:
        return Resultado(None, 0, nodos, time.perf_counter() - t0)
    return Resultado(mejor_combo, mejor_puntaje, nodos, time.perf_counter() - t0)


# ---------------------------------------------------------------------------
# Brazo LLM
# ---------------------------------------------------------------------------
def prompt_llm(pedido: Pedido, version: str = "v1") -> str:
    """v1: prompt original (su ejemplo de JSON trae 2 ids y precios en 0).
    v2: igual, pero el formato no sugiere cuántos productos elegir."""
    lineas = []
    for p in pedido.catalogo:
        etiquetas = []
        if p.vegetariano:
            etiquetas.append("vegetariano")
        if p.cafeina:
            etiquetas.append("cafeína")
        if p.lacteos:
            etiquetas.append("lácteos")
        lineas.append(f"{p.id} | {p.nombre} | {p.categoria} | ${p.precio:.2f} | puntaje {p.puntaje} | "
                      f"{', '.join(etiquetas) or '-'}")
    reglas = [
        "Exactamente 1 plato y exactamente 1 bebida.",
        "Como máximo 1 acompañante y como máximo 1 postre (son opcionales).",
        "Como máximo 1 producto con cafeína en todo el combo.",
        f"Si el combo tiene plato, bebida, acompañante y postre, se descuentan ${DESCUENTO_COMBO:.2f} del total.",
        f"El precio final debe ser menor o igual a ${pedido.presupuesto:.2f}.",
    ]
    if pedido.vegetariano:
        reglas.append("El cliente es vegetariano: todos los productos deben tener la etiqueta vegetariano.")
    if pedido.sin_lacteos:
        reglas.append("El cliente no come lácteos: ningún producto puede tener la etiqueta lácteos.")
    return (
        "Eres el cajero de una cafetería. Arma el combo con el MAYOR puntaje total posible "
        "que cumpla todas las reglas.\n\n"
        "Catálogo (id | nombre | categoría | precio | puntaje | etiquetas):\n"
        + "\n".join(lineas)
        + "\n\nReglas:\n"
        + "\n".join(f"{k}. {r}" for k, r in enumerate(reglas, 1))
        + (
            '\n\nResponde SOLO con JSON, sin texto adicional, con este formato: '
            '{"combo": ["P01", "P02"], "precio_final": 0.00, "puntaje_total": 0}'
            if version == "v1" else
            "\n\nEl combo puede tener 2, 3 o 4 productos; agregar acompañante y postre "
            "sube el puntaje y activa el descuento.\n"
            "Responde SOLO con JSON, sin texto adicional: "
            '{"combo": [<ids elegidos>], "precio_final": <precio con descuento>, '
            '"puntaje_total": <suma de puntajes>}'
        )
    )


def parsear_respuesta(texto: str) -> tuple[list[str], str]:
    """Devuelve (ids, como_se_leyo). Intenta JSON y luego un regex de ids."""
    m = re.search(r"\{.*\}", texto, flags=re.S)
    if m:
        try:
            data = json.loads(m.group(0))
            combo = data.get("combo", [])
            if isinstance(combo, list) and all(isinstance(x, str) for x in combo):
                return [x.strip().upper() for x in combo], "json"
        except (json.JSONDecodeError, AttributeError):
            pass
    ids = re.findall(r"\bP\d{2}\b", texto.upper())
    return ids, ("regex" if ids else "ilegible")
