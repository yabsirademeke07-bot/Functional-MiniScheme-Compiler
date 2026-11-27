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


class ExecutionError(Exception):
    pass


@dataclass
class TACInstr:
    op: str
    dest: object = None
    arg1: object = None
    arg2: object = None

    def __str__(self):
        if self.op == "LABEL":
            return f"{self.arg1}:"
        if self.op == "GOTO":
            return f"  GOTO {self.arg1}"
        if self.op == "IF_FALSE":
            return f"  IF_FALSE {self.arg1} GOTO {self.arg2}"
        if self.op == "ASSIGN":
            return f"  {self.dest} = {self.arg1}"
        if self.op == "BINOP":
            return f"  {self.dest} = {self.arg1} {self.op_symbol} {self.arg2}"
        if self.op == "MAKE_FUNC":
            return f"  {self.dest} = MAKE_FUNC {self.arg1}"
        if self.op == "PARAM":
            return f"  PARAM {self.arg1}"
        if self.op == "CALL":
            return f"  {self.dest} = CALL {self.arg1}, {self.arg2}"
        if self.op == "RETURN":
            return f"  RETURN {self.arg1}"
        if self.op == "LIST_CREATE":
            return f"  {self.dest} = LIST_CREATE {self.arg1}"
        if self.op == "LIST_CONS":
            return f"  {self.dest} = LIST_CONS {self.arg1}, {self.arg2}"
        if self.op.startswith("LIST_"):
            return f"  {self.dest} = {self.op} {self.arg1}"
        if self.op == "PRINT":
            return f"  PRINT {self.arg1}"
        return f"  {self.op} {self.dest} {self.arg1} {self.arg2}"


@dataclass
class BinOpTAC(TACInstr):
    op_symbol: str = ""

    def __str__(self):
        return f"  {self.dest} = {self.arg1} {self.op_symbol} {self.arg2}"


# --- 1. TAC Code Generator ---
class TACGenerator:
    def __init__(self):
        self.temp_count = 0
        self.label_count = 0
        self.func_count = 0
        self.main_instructions: list[TACInstr] = []
        self.func_blocks: dict[str, tuple[list[str], list[TACInstr]]] = {}
        self.current_instructions = self.main_instructions

    def new_temp(self) -> str:
        self.temp_count += 1
        return f"t{self.temp_count}"

    def new_label(self) -> str:
        self.label_count += 1
        return f"L{self.label_count}"

    def new_func_name(self) -> str:
        self.func_count += 1
        return f"lambda_{self.func_count}"

    def emit(self, op: str, dest=None, arg1=None, arg2=None):
        self.current_instructions.append(TACInstr(op=op, dest=dest, arg1=arg1, arg2=arg2))

    def emit_binop(self, dest: str, symbol: str, arg1, arg2):
        self.current_instructions.append(
            BinOpTAC(op="BINOP", dest=dest, arg1=arg1, arg2=arg2, op_symbol=symbol)
        )

    def generate(self, program: ProgramNode):
        for expr in program.expressions:
            res = self.gen_expr(expr)
            # Define ካልሆነ በስተቀር ውጤቱ እንዲታይ PRINT እንጨምራለን
            if not isinstance(expr, DefineNode):
                self.emit("PRINT", arg1=res)

    def gen_expr(self, node: ASTNode):
        if isinstance(node, NumberNode):
            return node.value

        if isinstance(node, BoolNode):
            return node.value

        if isinstance(node, VarNode):
            return node.name

        if isinstance(node, DefineNode):
            val = self.gen_expr(node.value)
            self.emit("ASSIGN", dest=node.name, arg1=val)
            return node.name

        if isinstance(node, LambdaNode):
            func_name = self.new_func_name()
            prev_instrs = self.current_instructions
            func_instrs: list[TACInstr] = []
            self.current_instructions = func_instrs

            ret_val = self.gen_expr(node.body)
            self.emit("RETURN", arg1=ret_val)

            self.current_instructions = prev_instrs
            self.func_blocks[func_name] = (node.params, func_instrs)

            dest = self.new_temp()
            self.emit("MAKE_FUNC", dest=dest, arg1=func_name)
            return dest

        if isinstance(node, IfNode):
            cond_val = self.gen_expr(node.condition)
            else_label = self.new_label()
            end_label = self.new_label()
            res = self.new_temp()

            self.emit("IF_FALSE", arg1=cond_val, arg2=else_label)
            then_val = self.gen_expr(node.then_branch)
            self.emit("ASSIGN", dest=res, arg1=then_val)
            self.emit("GOTO", arg1=end_label)

            self.emit("LABEL", arg1=else_label)
            else_val = self.gen_expr(node.else_branch)
            self.emit("ASSIGN", dest=res, arg1=else_val)

            self.emit("LABEL", arg1=end_label)
            return res

        if isinstance(node, OpNode):
            vals = [self.gen_expr(arg) for arg in node.args]
            acc = vals[0]
            for nxt in vals[1:]:
                dest = self.new_temp()
                self.emit_binop(dest, node.op, acc, nxt)
                acc = dest
            return acc

        if isinstance(node, ListLiteralNode):
            el_vals = [self.gen_expr(el) for el in node.elements]
            for v in el_vals:
                self.emit("PARAM", arg1=v)
            dest = self.new_temp()
            self.emit("LIST_CREATE", dest=dest, arg1=len(el_vals))
            return dest

        if isinstance(node, ListOpNode):
            op_map = {
                "car": "LIST_CAR",
                "cdr": "LIST_CDR",
                "null?": "LIST_NULL",
                "sum": "LIST_SUM",
                "len": "LIST_LEN",
            }
            if node.op in op_map:
                arg_val = self.gen_expr(node.args[0])
                dest = self.new_temp()
                self.emit(op_map[node.op], dest=dest, arg1=arg_val)
                return dest

            if node.op == "cons":
                elem_val = self.gen_expr(node.args[0])
                list_val = self.gen_expr(node.args[1])
                dest = self.new_temp()
                self.emit("LIST_CONS", dest=dest, arg1=elem_val, arg2=list_val)
                return dest

        if isinstance(node, CallNode):
            fn_val = self.gen_expr(node.func)
            arg_vals = [self.gen_expr(a) for a in node.args]
            for v in arg_vals:
                self.emit("PARAM", arg1=v)
            dest = self.new_temp()
            self.emit("CALL", dest=dest, arg1=fn_val, arg2=len(arg_vals))
            return dest

        raise ExecutionError(f"CodeGen Error: Unsupported AST node {type(node)}")

    def print_tac(self):
        print("=== THREE-ADDRESS CODE (TAC) ===")
        for func_name, (params, instrs) in self.func_blocks.items():
            print(f"FUNC {func_name}({', '.join(params)}):")
            for instr in instrs:
                print(instr)
            print(f"END_FUNC {func_name}\n")

        print("MAIN:")
        for instr in self.main_instructions:
            print(instr)


# --- 2. TAC Virtual Machine / Executor ---
class Env:
    def __init__(self, parent: "Env | None" = None):
        self.parent = parent
        self.vars: dict[str, object] = {}

    def get(self, name: str):
        if name in self.vars:
            return self.vars[name]
        if self.parent is not None:
            return self.parent.get(name)
        raise ExecutionError(f"Runtime Error: Undefined variable '{name}'")

    def set(self, name: str, value):
        self.vars[name] = value


@dataclass
class Closure:
    func_name: str
    params: list[str]
    instructions: list[TACInstr]
    env: Env


class TACExecutor:
    def __init__(self, func_blocks: dict, main_instructions: list[TACInstr]):
        self.func_blocks = func_blocks
        self.main_instructions = main_instructions
        self.global_env = Env()
        self.outputs: list[object] = []

    def resolve(self, operand, env: Env):
        if isinstance(operand, (int, float, bool)):
            return operand
        if isinstance(operand, str):
            return env.get(operand)
        return operand

    def run(self) -> list[object]:
        self.execute_block(self.main_instructions, self.global_env, depth=0)
        return self.outputs

    def execute_block(self, instructions: list[TACInstr], env: Env, depth: int):
        if depth > 500:
            raise ExecutionError("Runtime Error: Maximum recursion depth exceeded")

        labels = {
            instr.arg1: idx
            for idx, instr in enumerate(instructions)
            if instr.op == "LABEL"
        }

        param_stack: list[object] = []
        pc = 0

        while pc < len(instructions):
            instr = instructions[pc]
            op = instr.op

            if op == "LABEL":
                pc += 1
                continue

            if op == "GOTO":
                pc = labels[instr.arg1]
                continue

            if op == "IF_FALSE":
                cond = self.resolve(instr.arg1, env)
                if not cond:
                    pc = labels[instr.arg2]
                    continue
                pc += 1
                continue

            if op == "ASSIGN":
                val = self.resolve(instr.arg1, env)
                env.set(instr.dest, val)

            elif op == "BINOP":
                left = self.resolve(instr.arg1, env)
                right = self.resolve(instr.arg2, env)
                sym = instr.op_symbol

                if (
                    not isinstance(left, (int, float))
                    or isinstance(left, bool)
                    or not isinstance(right, (int, float))
                    or isinstance(right, bool)
                ):
                    raise ExecutionError(
                        f"Runtime Error: Operator '{sym}' expects numbers, got {type(left).__name__} and {type(right).__name__}"
                    )

                if sym == "+":
                    res = left + right
                elif sym == "-":
                    res = left - right
                elif sym == "*":
                    res = left * right
                elif sym == "/":
                    if right == 0:
                        raise ExecutionError("Runtime Error: Division by zero")
                    res = left / right
                elif sym == "=":
                    res = left == right
                elif sym == "<":
                    res = left < right
                elif sym == ">":
                    res = left > right
                elif sym == "<=":
                    res = left <= right
                elif sym == ">=":
                    res = left >= right
                elif sym == "!=":
                    res = left != right
                else:
                    raise ExecutionError(f"Runtime Error: Unknown operator '{sym}'")
                env.set(instr.dest, res)

            elif op == "MAKE_FUNC":
                func_name = instr.arg1
                params, func_instrs = self.func_blocks[func_name]
                closure = Closure(
                    func_name=func_name,
                    params=params,
                    instructions=func_instrs,
                    env=env,
                )
                env.set(instr.dest, closure)

            elif op == "PARAM":
                val = self.resolve(instr.arg1, env)
                param_stack.append(val)

            elif op == "CALL":
                fn = self.resolve(instr.arg1, env)
                if not isinstance(fn, Closure):
                    raise ExecutionError(
                        f"Runtime Error: '{instr.arg1}' is not a callable function"
                    )
                arg_count = instr.arg2
                if arg_count > 0:
                    args = param_stack[-arg_count:]
                    del param_stack[-arg_count:]
                else:
                    args = []

                if len(args) != len(fn.params):
                    raise ExecutionError(
                        f"Runtime Error: Function '{fn.func_name}' expects {len(fn.params)} arg(s), got {len(args)}"
                    )

                call_env = Env(parent=fn.env)
                for p_name, p_val in zip(fn.params, args):
                    call_env.set(p_name, p_val)

                ret_val = self.execute_block(fn.instructions, call_env, depth + 1)
                env.set(instr.dest, ret_val)

            elif op == "RETURN":
                return self.resolve(instr.arg1, env)

            elif op == "LIST_CREATE":
                count = instr.arg1
                if count > 0:
                    elements = param_stack[-count:]
                    del param_stack[-count:]
                else:
                    elements = []
                env.set(instr.dest, list(elements))

            elif op == "LIST_CONS":
                elem = self.resolve(instr.arg1, env)
                lst = self.resolve(instr.arg2, env)
                if not isinstance(lst, list):
                    raise ExecutionError("Runtime Error: Second argument to 'cons' must be a list")
                env.set(instr.dest, [elem] + lst)

            elif op == "LIST_CAR":
                lst = self.resolve(instr.arg1, env)
                if not isinstance(lst, list) or len(lst) == 0:
                    raise ExecutionError("Runtime Error: 'car' requires a non-empty list")
                env.set(instr.dest, lst[0])

            elif op == "LIST_CDR":
                lst = self.resolve(instr.arg1, env)
                if not isinstance(lst, list) or len(lst) == 0:
                    raise ExecutionError("Runtime Error: 'cdr' requires a non-empty list")
                env.set(instr.dest, lst[1:])

            elif op == "LIST_NULL":
                lst = self.resolve(instr.arg1, env)
                if not isinstance(lst, list):
                    raise ExecutionError("Runtime Error: 'null?' expects a list")
                env.set(instr.dest, len(lst) == 0)

            elif op == "LIST_SUM":
                lst = self.resolve(instr.arg1, env)
                if not isinstance(lst, list):
                    raise ExecutionError("Runtime Error: 'sum' expects a list")
                for item in lst:
                    if not isinstance(item, (int, float)) or isinstance(item, bool):
                        raise ExecutionError("Runtime Error: 'sum' requires a list of numbers")
                env.set(instr.dest, sum(lst))

            elif op == "LIST_LEN":
                lst = self.resolve(instr.arg1, env)
                if not isinstance(lst, list):
                    raise ExecutionError("Runtime Error: 'len' expects a list")
                env.set(instr.dest, len(lst))

            elif op == "PRINT":
                val = self.resolve(instr.arg1, env)
                self.outputs.append(val)
                print(val)

            else:
                raise ExecutionError(f"Runtime Error: Unknown TAC instruction '{op}'")

            pc += 1

        return None