(define (problem p4-10)
  (:domain logistics-capacity)
  (:objects
    t1 t2 - truck
    p1 p2 p3 p4 - package
    a b c d - location
    n0 n1 n2 - level
  )
  (:init
    (road a b)
    (road b a)
    (road a c)
    (road c a)
    (road a d)
    (road d a)
    (road b c)
    (road c b)
    (road b d)
    (road d b)
    (road c d)
    (road d c)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 a)
    (load-level t1 n0)
    (truck-at t2 d)
    (load-level t2 n0)
    (pkg-at p1 c)
    (pkg-at p2 c)
    (pkg-at p3 b)
    (pkg-at p4 d)
  )
  (:goal (and
    (pkg-at p1 b)
    (pkg-at p2 a)
    (pkg-at p3 d)
    (pkg-at p4 c)
  ))
)
