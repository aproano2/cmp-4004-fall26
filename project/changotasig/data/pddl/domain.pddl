; Dominio de logística con capacidad por camión, en STRIPS con tipos.
; pyperplan no admite números, así que la carga de cada camión se representa con
; objetos de tipo level (n0, n1, n2, ...) encadenados por (next ?n ?n+1).
; Rutas: el problema declara (road x y) y (road y x) para cada ruta bidireccional.
; Meta: cada paquete fuera de todo camión y en su destino, (pkg-at ?p ?destino).
(define (domain logistics-capacity)
  (:requirements :strips :typing)
  (:types truck package location level)
  (:predicates
    (truck-at ?t - truck ?l - location)
    (pkg-at ?p - package ?l - location)
    (in ?p - package ?t - truck)
    (road ?from - location ?to - location)
    (load-level ?t - truck ?n - level)
    (next ?n1 - level ?n2 - level))

  (:action drive
    :parameters (?t - truck ?from - location ?to - location)
    :precondition (and (truck-at ?t ?from) (road ?from ?to))
    :effect (and (not (truck-at ?t ?from)) (truck-at ?t ?to)))

  ; Cargar sube la carga de ?n1 a ?n2; no existe next desde el nivel máximo,
  ; así que un camión lleno no puede cargar.
  (:action load
    :parameters (?t - truck ?p - package ?l - location ?n1 - level ?n2 - level)
    :precondition (and (truck-at ?t ?l) (pkg-at ?p ?l)
                       (load-level ?t ?n1) (next ?n1 ?n2))
    :effect (and (not (pkg-at ?p ?l)) (in ?p ?t)
                 (not (load-level ?t ?n1)) (load-level ?t ?n2)))

  ; Descargar baja la carga de ?n2 a ?n1.
  (:action unload
    :parameters (?t - truck ?p - package ?l - location ?n1 - level ?n2 - level)
    :precondition (and (truck-at ?t ?l) (in ?p ?t)
                       (load-level ?t ?n2) (next ?n1 ?n2))
    :effect (and (not (in ?p ?t)) (pkg-at ?p ?l)
                 (not (load-level ?t ?n2)) (load-level ?t ?n1)))
)
