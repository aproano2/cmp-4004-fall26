(define (problem p2-13)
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
    (road b c)
    (road c b)
    (road c d)
    (road d c)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 d)
    (load-level t1 n0)
    (truck-at t2 c)
    (load-level t2 n0)
    (pkg-at p1 c)
    (pkg-at p2 b)
  )
  (:goal (and
    (pkg-at p1 a)
    (pkg-at p2 d)
  ))
)
