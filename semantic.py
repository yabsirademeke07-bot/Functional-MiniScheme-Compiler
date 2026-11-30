from dataclasses import dataclass
from parser import (
    ASTNode,
    ProgramNode,
    NumberNode,
    BoolNode,
    VarNode,
    DefineNode,
    LambdaNode,
    IfNode,
    OpNode,
    ListLiteralNode,
    ListOpNode,
    CallNode,
)


class SemanticError(Exception):
    pass


@dataclass
class SymbolInfo:
    name: str
    kind: str        # 'variable', 'function', 'param'
    data_type: str   # 'number', 'bool', 'list', 'function', 'any'
    arity: int | None = None
    line: int = 0


class Scope:
    def __init__(self, name: str, parent: "Scope | None" = None):
        self.name = name
        self.parent = parent
        self.symbols: dict[str, SymbolInfo] = {}

    def define(self, info: SymbolInfo):
        self.symbols[info.name] = info

    def lookup(self, name: str) -> SymbolInfo | None:
        if name in self.symbols:
            return self.symbols[name]
        if self.parent is not None:
            return self.parent.lookup(name)
        return None


class SemanticAnalyzer:
    def __init__(self):
        self.global_scope = Scope("global")
        self.current_scope = self.global_scope
        self.all_scopes: list[Scope] = [self.global_scope]

    def analyze(self, node: ProgramNode):
        for expr in node.expressions:
            self.visit(expr)

    def visit(self, node: ASTNode) -> str:
        if isinstance(node, NumberNode):
            return "number"

        if isinstance(node, BoolNode):
            return "bool"

        if isinstance(node, VarNode):
            sym = self.current_scope.lookup(node.name)
            if sym is None:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Undeclared identifier '{node.name}'"
                )
            return sym.data_type

        if isinstance(node, DefineNode):
            # Recursion እንዲሠራ lambda ከሆነ አስቀድመን Symbol Table ላይ እንመዘግበዋለን
            if isinstance(node.value, LambdaNode):
                info = SymbolInfo(
                    name=node.name,
                    kind="function",
                    data_type="function",
                    arity=len(node.value.params),
                    line=node.line,
                )
                self.current_scope.define(info)
                self.visit(node.value)
            else:
                val_type = self.visit(node.value)
                info = SymbolInfo(
                    name=node.name,
                    kind="variable",
                    data_type=val_type,
                    arity=None,
                    line=node.line,
                )
                self.current_scope.define(info)
            return "any"

        if isinstance(node, LambdaNode):
            # በParameter ውስጥ ተመሳሳይ ስም እንዳይኖር ማረጋገጥ
            if len(set(node.params)) != len(node.params):
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Duplicate parameter names in lambda {node.params}"
                )

            # ለLambda አዲስ ውስጣዊ Scope መፍጠር
            lambda_scope = Scope(f"lambda_line_{node.line}", parent=self.current_scope)
            self.all_scopes.append(lambda_scope)
            prev_scope = self.current_scope
            self.current_scope = lambda_scope

            for p in node.params:
                self.current_scope.define(
                    SymbolInfo(name=p, kind="param", data_type="any", line=node.line)
                )

            self.visit(node.body)
            self.current_scope = prev_scope
            return "function"

        if isinstance(node, IfNode):
            cond_type = self.visit(node.condition)
            if cond_type not in ("bool", "any"):
                raise SemanticError(
                    f"Semantic Error at line {node.line}: 'if' condition must be boolean, got '{cond_type}'"
                )
            then_type = self.visit(node.then_branch)
            else_type = self.visit(node.else_branch)
            return then_type if then_type == else_type else "any"

        if isinstance(node, OpNode):
            return self.check_op(node)

        if isinstance(node, ListLiteralNode):
            for el in node.elements:
                self.visit(el)
            return "list"

        if isinstance(node, ListOpNode):
            return self.check_list_op(node)

        if isinstance(node, CallNode):
            return self.check_call(node)

        raise SemanticError(f"Semantic Error: Unknown AST node {type(node)}")

    def check_op(self, node: OpNode) -> str:
        op = node.op
        arg_types = [self.visit(arg) for arg in node.args]

        if op in ("+", "-", "*", "/"):
            if len(node.args) < 2:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Operator '{op}' requires at least 2 arguments"
                )
            for t in arg_types:
                if t not in ("number", "any"):
                    raise SemanticError(
                        f"Semantic Error at line {node.line}: Operator '{op}' expects numbers, got '{t}'"
                    )
            if op == "/":
                for divisor in node.args[1:]:
                    if isinstance(divisor, NumberNode) and divisor.value == 0:
                        raise SemanticError(
                            f"Semantic Error at line {node.line}: Division by zero"
                        )
            return "number"

        if op in ("=", "<", ">", "<=", ">=", "!="):
            if len(node.args) != 2:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Comparison '{op}' requires exactly 2 arguments"
                )
            for t in arg_types:
                if t not in ("number", "any"):
                    raise SemanticError(
                        f"Semantic Error at line {node.line}: Comparison '{op}' expects numbers, got '{t}'"
                    )
            return "bool"

        raise SemanticError(f"Semantic Error at line {node.line}: Unknown operator '{op}'")

    def check_list_op(self, node: ListOpNode) -> str:
        op = node.op
        if op in ("car", "cdr", "null?", "sum", "len"):
            if len(node.args) != 1:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: '{op}' requires exactly 1 argument, got {len(node.args)}"
                )
            arg_type = self.visit(node.args[0])
            if arg_type not in ("list", "any"):
                raise SemanticError(
                    f"Semantic Error at line {node.line}: '{op}' expects a list, got '{arg_type}'"
                )
            if op == "cdr":
                return "list"
            if op == "null?":
                return "bool"
            if op in ("sum", "len"):
                return "number"
            return "any"  # car

        if op == "cons":
            if len(node.args) != 2:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: 'cons' requires exactly 2 arguments, got {len(node.args)}"
                )
            self.visit(node.args[0])
            list_type = self.visit(node.args[1])
            if list_type not in ("list", "any"):
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Second argument to 'cons' must be a list, got '{list_type}'"
                )
            return "list"

        raise SemanticError(f"Semantic Error at line {node.line}: Unknown list operation '{op}'")

    def check_call(self, node: CallNode) -> str:
        func_type = self.visit(node.func)

        if func_type not in ("function", "any"):
            raise SemanticError(
                f"Semantic Error at line {node.line}: Target of call is '{func_type}', not a function"
            )

        # Arity checking (የParameter ብዛት ማረጋገጫ)
        if isinstance(node.func, VarNode):
            sym = self.current_scope.lookup(node.func.name)
            if sym and sym.arity is not None and len(node.args) != sym.arity:
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Function '{node.func.name}' expects {sym.arity} argument(s), got {len(node.args)}"
                )
        elif isinstance(node.func, LambdaNode):
            if len(node.args) != len(node.func.params):
                raise SemanticError(
                    f"Semantic Error at line {node.line}: Lambda expects {len(node.func.params)} argument(s), got {len(node.args)}"
                )

        for arg in node.args:
            self.visit(arg)
        return "any"

    def print_symbol_table(self):
        print("=== SYMBOL TABLE ===")
        for scope in self.all_scopes:
            parent_name = scope.parent.name if scope.parent else "None"
            print(f"Scope '{scope.name}' (parent: {parent_name}):")
            if not scope.symbols:
                print("  (empty)")
            for sym in scope.symbols.values():
                arity_str = f", arity={sym.arity}" if sym.arity is not None else ""
                print(
                    f"  - {sym.name}: kind={sym.kind}, type={sym.data_type}{arity_str} (line {sym.line})"
                )