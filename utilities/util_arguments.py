import shlex


def is_deprecated_option(key) -> bool:
    return isinstance(key, str) and key.strip().casefold() == "developer-mode"


def filter_deprecated_plan_items(items: list) -> list:
    return [item for item in items if not isinstance(item, dict) or not is_deprecated_option(item.get("key"))]


def split_arguments(text: str) -> list[str]:
    lexer = shlex.shlex(text, posix=True)
    lexer.whitespace_split = True
    lexer.commenters = ""
    lexer.escape = ""
    return list(lexer)


def _quote_argument(argument: str) -> str:
    if '"' in argument:
        return shlex.quote(argument)
    if not argument or "'" in argument or any(c.isspace() for c in argument):
        return f'"{argument}"'
    return argument


def format_arguments(arguments: list[str], separator: str = " ") -> str:
    return separator.join(_quote_argument(argument) for argument in arguments)
