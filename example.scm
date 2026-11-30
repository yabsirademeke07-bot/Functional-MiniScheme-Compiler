; Sample MiniScheme File: Recursion, Closure & List Math
(define make_adder
  (lambda (x)
    (lambda (y) (+ x y))))

(define add10 (make_adder 10))
(add10 25)

(define rec_sum
  (lambda (lst)
    (if (null? lst)
        0
        (+ (car lst) (rec_sum (cdr lst))))))

(rec_sum (list 2 4 6 8))