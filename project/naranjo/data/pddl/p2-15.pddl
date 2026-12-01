(define (problem p2-15)
  (:domain logistics-capacity)
  (:objects
    t1 t2 - truck
    p1 p2 - package
    a b c d - location
    n0 n1 n2 - level
  )
  (:init
    (road a b)
    (road b a)
    (road a c)
    (road c a)
    (road b d)
    (road d b)
    (road c d)
    (road d c)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 b)
    (load-level t1 n0)
    (truck-at t2 b)
    (load-level t2 n0)
    (pkg-at p1 b)
    (pkg-at p2 b)
  )
  (:goal (and
    (pkg-at p1 d)
    (pkg-at p2 d)
  ))
)
