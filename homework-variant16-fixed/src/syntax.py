"""Define lexical and LALR grammar rules for PLY."""

from ply import lex, yacc


class ConfigError(ValueError):
    """Report a source-language error with its location."""


tokens = ("number_literal", "identifier", "def_keyword")
literals = "(),{}:;^[]"
t_ignore = "\r"

# PLY counts the result slot before the right-hand symbols.
SINGLE_SYMBOL_RULE = 2
NONEMPTY_ARRAY_RULE = 4


def t_block(token):
    r"(?m:^[ \t]*=begin[ \t]*\r?$[\s\S]*?^[ \t]*=end[ \t]*\r?$)"
    token.lexer.lineno += token.value.count("\n")


def t_unclosed(token):
    r"(?m:^[ \t]*=begin[ \t]*\r?$)"
    raise ConfigError(f"строка {token.lineno}: комментарий без =end")


def t_line(token):
    r"//[^\r\n]*"


def t_space(token):
    r"[ \t]+"


def t_newline(token):
    r"\n+"
    token.lexer.lineno += len(token.value)


def t_number_literal(token):
    r"[+-]?(?:[1-9][0-9]*|0)(?![a-zA-Z_0-9])"
    try:
        token.value = int(token.value)
    except ValueError as exc:
        message = f"строка {token.lineno}: число слишком длинное"
        raise ConfigError(message) from exc
    return token


def t_identifier(token):
    r"[a-zA-Z][_a-zA-Z0-9]*"
    if token.value == "def":
        token.type = "def_keyword"
    return token


def t_error(token):
    line = token.lineno
    character = token.value[0]
    raise ConfigError(f"строка {line}: недопустимый символ {character!r}")


def p_document(rule):
    """document : declarations value"""
    rule[0] = (rule[1], rule[2])


def p_declarations(rule):
    """declarations : declarations '(' def_keyword name value ')' ';'
                    | empty"""
    if len(rule) == SINGLE_SYMBOL_RULE:
        rule[0] = []
    else:
        rule[1].append((rule[4], rule[5], rule.lineno(3)))
        rule[0] = rule[1]


def p_empty(rule):
    """empty :"""


def p_name(rule):
    """name : identifier
            | def_keyword"""
    rule[0] = rule[1]


def p_number(rule):
    """value : number_literal"""
    rule[0] = ("number", rule[1])


def p_reference(rule):
    """value : '^' '[' name ']'"""
    rule[0] = ("reference", rule[3], rule.lineno(1))


def p_array(rule):
    """value : '(' elements ')'
             | '(' ')'"""
    elements = rule[2] if len(rule) == NONEMPTY_ARRAY_RULE else []
    rule[0] = ("array", elements)


def p_elements(rule):
    """elements : elements ',' value
                | value"""
    if len(rule) == SINGLE_SYMBOL_RULE:
        rule[0] = [rule[1]]
    else:
        rule[1].append(rule[3])
        rule[0] = rule[1]


def p_dict(rule):
    """value : '{' entries '}'"""
    rule[0] = ("dictionary", rule[2])


def p_entries(rule):
    """entries : entries name ':' value ';'
               | empty"""
    if len(rule) == SINGLE_SYMBOL_RULE:
        rule[0] = []
    else:
        rule[1].append((rule[2], rule[4], rule.lineno(3)))
        rule[0] = rule[1]


def p_error(token):
    if token is None:
        raise ConfigError("неожиданный конец ввода")
    raise ConfigError(f"строка {token.lineno}: неожиданное {token.value!r}")


def parse(text):
    """Parse one configuration with optional preceding declarations."""
    lexer = lex.lex()
    parser = yacc.yacc(write_tables=False, debug=False)
    return parser.parse(text.removeprefix('\ufeff'), lexer=lexer)
