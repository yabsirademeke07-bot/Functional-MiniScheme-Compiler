import re
from dataclasses import dataclass


@dataclass
class Token:
    type: str
    value: object
    line: int
    column: int

    def __repr__(self):
        return f"Token({self.type}, {repr(self.value)}, line={self.line})"


class LexicalError(Exception):
    pass


# በMiniScheme ቋንቋችን የምንጠቀምባቸው ቁልፍ ቃላት (Keywords)
KEYWORDS = {
    "define",
    "lambda",
    "if",
    "list",
    "car",
    "cdr",
    "cons",
    "null?",
    "sum",
    "len",
    "true",
    "false",
}

# የToken ሕጎች (Regular Expressions)
TOKEN_SPECIFICATION = [
    ("COMMENT", r";[^\n]*"),              # ; በሚል የሚጀምር ኮሜንት
    ("NEWLINE", r"\n"),                   # አዲስ መስመር
    ("SKIP", r"[ \t\r]+"),                # ክፍተት እና Tab
    ("LPAREN", r"\("),                    # መክፈቻ ቅንፍ (
    ("RPAREN", r"\)"),                    # መዝጊያ ቅንፍ )
    ("NUMBER", r"-?\d+(\.\d+)?"),         # ሙሉ እና ነጥብ ያላቸው ቁጥሮች (አሉታዊም ጨምሮ)
    ("OPERATOR", r"<=|>=|!=|[+\-*/=<>]"), # የሒሳብ እና የንጽጽር ምልክቶች
    ("IDENT", r"[a-zA-Z_][a-zA-Z0-9_?]*"),# የተለዋዋጭ እና የፋንክሽን ስሞች
    ("MISMATCH", r"."),                   # የማይታወቅ ፊደል/ምልክት ካለ ስህተት ለመያዝ
]

MASTER_REGEX = "|".join(
    f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECIFICATION
)


def tokenize(source_code: str) -> list[Token]:
    tokens = []
    line_num = 1
    line_start = 0

    for match in re.finditer(MASTER_REGEX, source_code):
        kind = match.lastgroup
        value = match.group()
        column = match.start() - line_start + 1

        if kind == "NEWLINE":
            line_num += 1
            line_start = match.end()
        elif kind in ("SKIP", "COMMENT"):
            continue
        elif kind == "NUMBER":
            num_value = float(value) if "." in value else int(value)
            tokens.append(Token("NUMBER", num_value, line_num, column))
        elif kind == "IDENT":
            token_type = "KEYWORD" if value in KEYWORDS else "IDENT"
            tokens.append(Token(token_type, value, line_num, column))
        elif kind == "MISMATCH":
            raise LexicalError(
                f"Lexical Error at line {line_num}, column {column}: Unexpected character '{value}'"
            )
        else:
            tokens.append(Token(kind, value, line_num, column))

    return tokens