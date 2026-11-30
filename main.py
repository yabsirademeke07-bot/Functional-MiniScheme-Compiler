import sys
from scanner import tokenize, LexicalError
from parser import Parser, ParseError, print_ast
from semantic import SemanticAnalyzer, SemanticError
from codegen import TACGenerator, TACExecutor, ExecutionError

sample_code = """
; 1. Factorial using recursion and lambda
(define fact
  (lambda (n)
    (if (= n 0)
        1
        (* n (fact (- n 1))))))

(fact 5)

; 2. Immediately invoked lambda
((lambda (x y) (+ x y)) 3 7)

; 3. List math tests (including recursive list sum using null?, car, cdr)
(define nums (list 10 20 30))
(sum nums)
(car nums)
(cdr nums)
(cons 5 nums)
(len nums)
(null? nums)
(null? (list))

; 4. Recursive list length using null? and cdr
(define my_len
  (lambda (lst)
    (if (null? lst)
        0
        (+ 1 (my_len (cdr lst))))))

(my_len nums)
"""


def compile_and_run(source_code: str, show_tokens: bool = False):
    # Step 1: Lexical Analysis
    tokens = tokenize(source_code)
    print(f"[1/4] Scanner: {len(tokens)} tokens recognized.")
    if show_tokens:
        print("=== TOKENS ===")
        for tok in tokens:
            print(f"  {tok}")
        print()

    # Step 2: Syntax Analysis (AST)
    ast = Parser(tokens).parse()
    print("[2/4] Parser: AST built successfully.")
    print_ast(ast)
    print()

    # Step 3: Semantic Analysis
    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    print("[3/4] Semantic Analysis: Passed!")
    analyzer.print_symbol_table()
    print()

    # Step 4: Code Generation (TAC) & Execution
    tac_gen = TACGenerator()
    tac_gen.generate(ast)
    print("[4/4] Code Generation:")
    tac_gen.print_tac()

    print("\n=== PROGRAM EXECUTION OUTPUT ===")
    executor = TACExecutor(tac_gen.func_blocks, tac_gen.main_instructions)
    executor.run()


if __name__ == "__main__":
    args = sys.argv[1:]
    show_tokens = "--tokens" in args
    file_args = [a for a in args if a != "--tokens"]

    try:
        if file_args:
            file_path = file_args[0]
            with open(file_path, "r", encoding="utf-8") as f:
                code = f.read()
            print(f"Compiling file: {file_path}\n")
        else:
            code = sample_code

        compile_and_run(code, show_tokens=show_tokens)
    except FileNotFoundError:
        print(f"\n[FILE ERROR] File not found: {file_args[0]}")
    except (LexicalError, ParseError, SemanticError, ExecutionError) as e:
        print(f"\n[COMPILER ERROR] {e}")