; Logistics with per-truck capacity, for pyperplan (STRIPS + typing).
; STRIPS has no numbers, so each truck's load is a "level" object:
; (load-level ?t n0) means empty, and (next n0 n1) ... (next n{c-1} n{c})
; are only listed up to the instance capacity c, so a full truck cannot load.
(define (domain logistics-capacity)
  (:requirements :strips :typing)
  (:types location truck package level)
  (:predicates
    (road ?from - location ?to - location)
    (truck-at ?t - truck ?l - location)
    (pkg-at ?p - package ?l - location)
    (in ?p - package ?t - truck)
    (load-level ?t - truck ?n - level)
    (next ?n1 - level ?n2 - level))

  (:action drive
    :parameters (?t - truck ?from - location ?to - location)
    :precondition (and (truck-at ?t ?from) (road ?from ?to))
    :effect (and (not (truck-at ?t ?from)) (truck-at ?t ?to)))

  (:action load
    :parameters (?t - truck ?p - package ?l - location ?n1 - level ?n2 - level)
    :precondition (and (truck-at ?t ?l) (pkg-at ?p ?l) (load-level ?t ?n1) (next ?n1 ?n2))
    :effect (and (not (pkg-at ?p ?l)) (in ?p ?t)
                 (not (load-level ?t ?n1)) (load-level ?t ?n2)))

  (:action unload
    :parameters (?t - truck ?p - package ?l - location ?n1 - level ?n2 - level)
    :precondition (and (truck-at ?t ?l) (in ?p ?t) (load-level ?t ?n2) (next ?n1 ?n2))
    :effect (and (not (in ?p ?t)) (pkg-at ?p ?l)
                 (not (load-level ?t ?n2)) (load-level ?t ?n1))))
