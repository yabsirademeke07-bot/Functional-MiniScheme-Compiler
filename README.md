# Functional MiniScheme Compiler (Group 6 — Track F)

**University:** Mekdela Amba University  
**College:** College of Computing & Informatics  
**Department:** Computer Science  
**Course:** Compiler Design — Semester Project  

---

## 1. Project Overview
This project implements a complete mini-compiler from scratch in Python for **MiniScheme**, a minimalist functional Lisp/Scheme-inspired language supporting:
- First-class `lambda` expressions and lexical closures
- Recursive function definitions (`define`, `if`)
- Arithmetic and relational operators (`+`, `-`, `*`, `/`, `=`, `<`, `>`, `<=`, `>=`, `!=`)
- List construction and list math (`list`, `car`, `cdr`, `cons`, `null?`, `sum`, `len`)

---

## 2. Context-Free Grammar (CFG)

```bnf
<program>    ::= <expr>+
<expr>       ::= NUMBER
               | "true" | "false"
               | IDENT
               | "(" <list_form> ")"

<list_form>  ::= "define" IDENT <expr>
               | "lambda" "(" IDENT* ")" <expr>
               | "if" <expr> <expr> <expr>
               | "list" <expr>*
               | <list_op> <expr>+
               | <operator> <expr>+
               | <expr> <expr>*

<list_op>    ::= "car" | "cdr" | "cons" | "null?" | "sum" | "len"
<operator>   ::= "+" | "-" | "*" | "/" | "=" | "<" | ">" | "<=" | ">=" | "!="
```

---

## 3. Compiler Architecture (4 Phases)

### Phase 1: Scanner / Lexical Analyzer (`scanner.py`)
- Uses Python `re` (regular expressions) to tokenize source text into `LPAREN`, `RPAREN`, `NUMBER` (int/float/negative), `OPERATOR`, `KEYWORD`, and `IDENT`.
- Skips whitespace and `;` single-line comments while tracking line and column numbers.
- Raises `LexicalError` on unrecognized characters.

### Phase 2: Parser & AST (`parser.py`)
- Implements a **Recursive-Descent Parser** converting the token stream into an Abstract Syntax Tree (`ProgramNode`, `DefineNode`, `LambdaNode`, `IfNode`, `OpNode`, `ListLiteralNode`, `ListOpNode`, `CallNode`, `NumberNode`, `BoolNode`, `VarNode`).
- Detects and reports syntax errors (`ParseError`) such as unclosed parentheses, empty `()`, or unexpected tokens.

### Phase 3: Semantic Analyzer & Symbol Table (`semantic.py`)
- Maintains nested lexical scopes (`Scope`, `SymbolInfo`) for global definitions and each `lambda` body.
- Pre-registers recursive `define` functions before visiting their `lambda` body.
- Validates:
  - Undeclared identifiers
  - Duplicate parameter names in `lambda`
  - Type rules (`if` condition must be `bool`/`any`, arithmetic/comparisons require numbers, list ops require lists)
  - Arity checking on function calls and built-in operators
  - Static division by zero

### Phase 4: Code Generation & TAC VM (`codegen.py`)
- **TACGenerator** translates the AST into Three-Address Code (TAC) instructions:
  `ASSIGN`, `BINOP`, `LABEL`, `GOTO`, `IF_FALSE`, `MAKE_FUNC`, `PARAM`, `CALL`, `RETURN`, `LIST_CREATE`, `LIST_CONS`, `LIST_CAR`, `LIST_CDR`, `LIST_NULL`, `LIST_SUM`, `LIST_LEN`, `PRINT`.
- **TACExecutor** executes TAC using lexical `Env` frames and `Closure` objects, supporting recursion (with depth limit) and runtime error checks (`ExecutionError`).

---

## 4. User Guide

### Requirements
- Python 3.10+ (standard library only; no external dependencies required).

### Running the Compiler
1. Run the built-in demo:
   ```bash
   py main.py
   ```
2. Compile and execute a `.scm` source file:
   ```bash
   py main.py example.scm
   ```
3. Display Scanner tokens along with AST, Symbol Table, TAC, and Output:
   ```bash
   py main.py example.scm --tokens
   ```
4. Run the automated test suite:
   ```bash
   py tests.py
   ```

### Syntax Note
- Always place a space after `-` when subtracting: write `(- 5 3)` rather than `(-5 3)` because `-5` is scanned as a negative number literal.

---

## 5. Sample Input & Output

**Input (`example.scm`):**
```scheme
(define fact
  (lambda (n)
    (if (= n 0)
        1
        (* n (fact (- n 1))))))
(fact 5)
```

**Execution Output:**
```text
120
```

---

## 6. Group 6 Members & Role Division
- **Member 1 ( Yabsira Demeke  ,  ID=MAU1601288):** `scanner.py` — Lexical Analysis (Regex & Tokenization)
- **Member 2 ( Getaneh Markie  ,  ID=MAU1600605):** `parser.py` — Syntax Analysis (CFG & AST)
- **Member 3 ( Asresach Adugna ,  ID=MAU1600170):** `semantic.py` — Semantic Analysis (Symbol Table & Type Checking)
- **Member 4 ( Yilkal Demeke   ,  ID=MAU1601342):** `codegen.py` — Intermediate Code (TAC Generator & VM)
- **Member 5 ( Akililu Ayka     ,  ID=MAU160090):** `main.py`, `tests.py`, `README.md` — Testing & Documentation