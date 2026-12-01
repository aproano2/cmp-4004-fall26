(define (problem p7-05)
  (:domain logistics-capacity)
  (:objects
    t1 t2 - truck
    p1 p2 p3 p4 p5 p6 p7 - package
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
    (truck-at t1 c)
    (load-level t1 n0)
    (truck-at t2 d)
    (load-level t2 n0)
    (pkg-at p1 d)
    (pkg-at p2 c)
    (pkg-at p3 a)
    (pkg-at p4 c)
    (pkg-at p5 b)
    (pkg-at p6 b)
    (pkg-at p7 a)
  )
  (:goal (and
    (pkg-at p1 c)
    (pkg-at p2 b)
    (pkg-at p3 c)
    (pkg-at p4 a)
    (pkg-at p5 d)
    (pkg-at p6 d)
    (pkg-at p7 d)
  ))
)
