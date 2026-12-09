(define (problem p4-08)
  (:domain logistics-capacity)
  (:objects
    t1 t2 - truck
    p1 p2 p3 p4 - package
    a b c d - location
    n0 n1 n2 - level
  )
  (:init
    (road a c)
    (road c a)
    (road a d)
    (road d a)
    (road b c)
    (road c b)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 b)
    (load-level t1 n0)
    (truck-at t2 c)
    (load-level t2 n0)
    (pkg-at p1 c)
    (pkg-at p2 c)
    (pkg-at p3 b)
    (pkg-at p4 c)
  )
  (:goal (and
    (pkg-at p1 d)
    (pkg-at p2 d)
    (pkg-at p3 a)
    (pkg-at p4 b)
  ))
)
