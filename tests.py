from scanner import tokenize, LexicalError
from parser import Parser, ParseError
from semantic import SemanticAnalyzer, SemanticError
from codegen import TACGenerator, TACExecutor, ExecutionError


def run_program(code: str):
    tokens = tokenize(code)
    ast = Parser(tokens).parse()
    SemanticAnalyzer().analyze(ast)
    tac = TACGenerator()
    tac.generate(ast)
    return TACExecutor(tac.func_blocks, tac.main_instructions).run()


def expect_error(code: str, error_type, label: str):
    try:
        run_program(code)
        raise AssertionError(f"[FAIL] {label}: Expected {error_type.__name__}, but succeeded!")
    except error_type as e:
        print(f"[PASS] {label} -> Caught {error_type.__name__}: {e}")


def run_all_tests():
    print("=== RUNNING VALID FEATURE TESTS ===")
    assert run_program("(+ 1 2 3)") == [6]
    assert run_program("((lambda (x) (* x x)) -4)") == [16]
    assert run_program("""
        (define fact (lambda (n) (if (= n 0) 1 (* n (fact (- n 1))))))
        (fact 6)
    """) == [720]
    assert run_program("""
        (define make_adder (lambda (x) (lambda (y) (+ x y))))
        (define add5 (make_adder 5))
        (add5 12)
    """) == [17]
    assert run_program("""
        (define lst (list 1 2 3))
        (null? lst)
        (null? (list))
        (sum (cons 4 lst))
        (len lst)
    """) == [False, True, 10, 3]
    print("[PASS] All valid feature tests passed!\n")

    print("=== RUNNING ERROR HANDLING TESTS ===")
    # 1. Lexical Errors
    expect_error("(+ 1 @)", LexicalError, "Invalid character '@'")

    # 2. Syntax Errors
    expect_error("(+ 1 2", ParseError, "Unclosed parenthesis")
    expect_error("()", ParseError, "Empty expression '()'")
    expect_error("(+ 1 2))", ParseError, "Extra closing parenthesis")

    # 3. Semantic Errors
    expect_error("(+ x 1)", SemanticError, "Undeclared variable")
    expect_error("(+ 1 true)", SemanticError, "Type mismatch in arithmetic")
    expect_error("(if 5 1 2)", SemanticError, "Non-boolean if condition")
    expect_error("(/ 10 0)", SemanticError, "Static division by zero")
    expect_error("(lambda (x x) x)", SemanticError, "Duplicate lambda params")
    expect_error("""
        (define f (lambda (x) x))
        (f 1 2)
    """, SemanticError, "Function arity mismatch")

    # 4. Runtime Errors
    expect_error("(car (list))", ExecutionError, "car on empty list")
    expect_error("(/ 10 (- 3 3))", ExecutionError, "Dynamic division by zero")
    expect_error("((lambda (x) (+ x 1)) true)", ExecutionError, "Runtime bool in arithmetic")

    print("\nALL TESTS PASSED SUCCESSFULLY!")


if __name__ == "__main__":
    run_all_tests()