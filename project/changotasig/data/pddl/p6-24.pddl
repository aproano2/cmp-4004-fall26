(define (problem p6-24)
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
    (road a d)
    (road d a)
    (road b c)
    (road c b)
    (road c d)
    (road d c)
    (next n0 n1)
    (next n1 n2)
    (truck-at t1 c)
    (load-level t1 n0)
    (truck-at t2 d)
    (load-level t2 n0)
    (pkg-at p1 b)
    (pkg-at p2 c)
    (pkg-at p3 d)
    (pkg-at p4 d)
    (pkg-at p5 c)
    (pkg-at p6 d)
  )
  (:goal (and
    (pkg-at p1 a)
    (pkg-at p2 a)
    (pkg-at p3 b)
    (pkg-at p4 a)
    (pkg-at p5 a)
    (pkg-at p6 b)
  ))
)
