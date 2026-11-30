from dataclasses import dataclass
from scanner import Token


class ParseError(Exception):
    pass


# --- AST Node Classes (የSyntax Tree አካላት) ---
@dataclass
class ASTNode:
    line: int


@dataclass
class NumberNode(ASTNode):
    value: float | int


@dataclass
class BoolNode(ASTNode):
    value: bool


@dataclass
class VarNode(ASTNode):
    name: str


@dataclass
class DefineNode(ASTNode):
    name: str
    value: ASTNode


@dataclass
class LambdaNode(ASTNode):
    params: list[str]
    body: ASTNode


@dataclass
class IfNode(ASTNode):
    condition: ASTNode
    then_branch: ASTNode
    else_branch: ASTNode


@dataclass
class OpNode(ASTNode):
    op: str
    args: list[ASTNode]


@dataclass
class ListLiteralNode(ASTNode):
    elements: list[ASTNode]


@dataclass
class ListOpNode(ASTNode):
    op: str
    args: list[ASTNode]


@dataclass
class CallNode(ASTNode):
    func: ASTNode
    args: list[ASTNode]


@dataclass
class ProgramNode(ASTNode):
    expressions: list[ASTNode]


# --- Recursive-Descent Parser ---
class Parser:
    def __init__(self, tokens: list[Token]):
        self.tokens = tokens
        self.pos = 0

    def current(self) -> Token | None:
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def last_line(self) -> int:
        if self.tokens:
            return self.tokens[-1].line
        return 1

    def advance(self) -> Token:
        tok = self.current()
        self.pos += 1
        return tok

    def expect(self, token_type: str, value: str | None = None) -> Token:
        tok = self.current()
        if tok is None:
            raise ParseError(
                f"Syntax Error at line {self.last_line()}: Unexpected end of input, expected {token_type}"
            )
        if tok.type != token_type or (value is not None and tok.value != value):
            raise ParseError(
                f"Syntax Error at line {tok.line}: Expected {token_type}, got {tok.type} ({repr(tok.value)})"
            )
        return self.advance()

    def parse(self) -> ProgramNode:
        expressions = []
        while self.current() is not None:
            expressions.append(self.parse_expr())
        return ProgramNode(line=1, expressions=expressions)

    def parse_expr(self) -> ASTNode:
        tok = self.current()
        if tok is None:
            raise ParseError(
                f"Syntax Error at line {self.last_line()}: Unexpected end of input"
            )

        if tok.type == "NUMBER":
            self.advance()
            return NumberNode(line=tok.line, value=tok.value)

        if tok.type == "KEYWORD" and tok.value in ("true", "false"):
            self.advance()
            return BoolNode(line=tok.line, value=(tok.value == "true"))

        if tok.type == "IDENT":
            self.advance()
            return VarNode(line=tok.line, name=tok.value)

        if tok.type == "LPAREN":
            return self.parse_list_form()

        if tok.type == "RPAREN":
            raise ParseError(
                f"Syntax Error at line {tok.line}: Unexpected closing ')'"
            )

        raise ParseError(
            f"Syntax Error at line {tok.line}: Unexpected token {tok.type} ({repr(tok.value)})"
        )

    def parse_list_form(self) -> ASTNode:
        lparen = self.expect("LPAREN")
        tok = self.current()

        if tok is None:
            raise ParseError(
                f"Syntax Error at line {lparen.line}: Unclosed '('"
            )

        if tok.type == "RPAREN":
            raise ParseError(
                f"Syntax Error at line {tok.line}: Empty expression '()' is not allowed"
            )

        # 1. Special Forms (Keywords)
        if tok.type == "KEYWORD":
            kw = tok.value

            if kw == "define":
                self.advance()
                name_tok = self.expect("IDENT")
                value_expr = self.parse_expr()
                self.expect("RPAREN")
                return DefineNode(line=lparen.line, name=name_tok.value, value=value_expr)

            if kw == "lambda":
                self.advance()
                self.expect("LPAREN")
                params = []
                while self.current() is not None and self.current().type != "RPAREN":
                    param_tok = self.expect("IDENT")
                    params.append(param_tok.value)
                self.expect("RPAREN")
                body = self.parse_expr()
                self.expect("RPAREN")
                return LambdaNode(line=lparen.line, params=params, body=body)

            if kw == "if":
                self.advance()
                cond = self.parse_expr()
                then_branch = self.parse_expr()
                else_branch = self.parse_expr()
                self.expect("RPAREN")
                return IfNode(
                    line=lparen.line,
                    condition=cond,
                    then_branch=then_branch,
                    else_branch=else_branch,
                )

            if kw == "list":
                self.advance()
                elements = self.parse_args_until_rparen(lparen.line)
                return ListLiteralNode(line=lparen.line, elements=elements)

            if kw in ("car", "cdr", "cons", "null?", "sum", "len"):
                self.advance()
                args = self.parse_args_until_rparen(lparen.line)
                return ListOpNode(line=lparen.line, op=kw, args=args)

            raise ParseError(
                f"Syntax Error at line {tok.line}: Keyword '{kw}' cannot be called as a function"
            )

        # 2. Operators (+, -, *, /, =, <, > ...)
        if tok.type == "OPERATOR":
            op_tok = self.advance()
            args = self.parse_args_until_rparen(lparen.line)
            if len(args) == 0:
                raise ParseError(
                    f"Syntax Error at line {op_tok.line}: Operator '{op_tok.value}' requires arguments"
                )
            return OpNode(line=lparen.line, op=op_tok.value, args=args)

        # 3. Function Calls (e.g. (fact 5) or ((lambda (x) (* x x)) 5))
        func_expr = self.parse_expr()
        args = self.parse_args_until_rparen(lparen.line)
        return CallNode(line=lparen.line, func=func_expr, args=args)

    def parse_args_until_rparen(self, open_line: int) -> list[ASTNode]:
        args = []
        while self.current() is not None and self.current().type != "RPAREN":
            args.append(self.parse_expr())
        if self.current() is None:
            raise ParseError(
                f"Syntax Error at line {open_line}: Missing closing ')'"
            )
        self.expect("RPAREN")
        return args


# --- AST ማሳያ (Print Helper) ---
def print_ast(node: ASTNode, indent: int = 0):
    pad = "  " * indent
    if isinstance(node, ProgramNode):
        print(f"{pad}Program:")
        for expr in node.expressions:
            print_ast(expr, indent + 1)
    elif isinstance(node, NumberNode):
        print(f"{pad}Number({node.value})")
    elif isinstance(node, BoolNode):
        print(f"{pad}Bool({node.value})")
    elif isinstance(node, VarNode):
        print(f"{pad}Var({node.name})")
    elif isinstance(node, DefineNode):
        print(f"{pad}Define({node.name}):")
        print_ast(node.value, indent + 1)
    elif isinstance(node, LambdaNode):
        print(f"{pad}Lambda(params={node.params}):")
        print_ast(node.body, indent + 1)
    elif isinstance(node, IfNode):
        print(f"{pad}If:")
        print(f"{pad}  Cond:")
        print_ast(node.condition, indent + 2)
        print(f"{pad}  Then:")
        print_ast(node.then_branch, indent + 2)
        print(f"{pad}  Else:")
        print_ast(node.else_branch, indent + 2)
    elif isinstance(node, OpNode):
        print(f"{pad}Op({node.op}):")
        for arg in node.args:
            print_ast(arg, indent + 1)
    elif isinstance(node, ListLiteralNode):
        print(f"{pad}List:")
        for el in node.elements:
            print_ast(el, indent + 1)
    elif isinstance(node, ListOpNode):
        print(f"{pad}ListOp({node.op}):")
        for arg in node.args:
            print_ast(arg, indent + 1)
    elif isinstance(node, CallNode):
        print(f"{pad}Call:")
        print(f"{pad}  Func:")
        print_ast(node.func, indent + 2)
        print(f"{pad}  Args:")
        for arg in node.args:
            print_ast(arg, indent + 2)