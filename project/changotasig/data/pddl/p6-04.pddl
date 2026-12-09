(define (problem p6-04)
  (:domain logistics-capacity)
  (:objects
    t1 t2 - truck
    p1 p2 p3 p4 p5 p6 - package
    a b c d - location
    n0 n1 n2 - level
  )
  (:init
    (road a b)
    (road b a)
    (road b c)
    (road c b)
    (road b d)
    (road d b)
    (road c d)
    (road d c)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 d)
    (load-level t1 n0)
    (truck-at t2 d)
    (load-level t2 n0)
    (pkg-at p1 a)
    (pkg-at p2 a)
    (pkg-at p3 c)
    (pkg-at p4 c)
    (pkg-at p5 a)
    (pkg-at p6 d)
  )
  (:goal (and
    (pkg-at p1 d)
    (pkg-at p2 b)
    (pkg-at p3 a)
    (pkg-at p4 d)
    (pkg-at p5 d)
    (pkg-at p6 a)
  ))
)
