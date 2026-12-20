import shlex


LEGACY_UNINSTALL_STEP = "uninstall-outlook-onedrive"
UNINSTALL_STEPS = ("uninstall-outlook", "uninstall-onedrive")


def is_deprecated_option(key) -> bool:
    return isinstance(key, str) and key.strip().casefold() == "developer-mode"


def filter_deprecated_plan_items(items: list) -> list:
    result = []
    legacy = None
    explicit = set()
    for item in items:
        key = item.get("key") if isinstance(item, dict) else None
        if is_deprecated_option(key):
            continue
        if isinstance(key, str):
            key = key.strip()
            if key == LEGACY_UNINSTALL_STEP:
                if legacy is not None:
                    raise ValueError(f"Duplicate step '{key}'.")
                if type(item.get("enabled", False)) is not bool:
                    raise ValueError(f"Step '{key}' requires a boolean enabled value.")
                legacy = len(result), item.get("enabled", False)
                continue
            explicit.add(key)
        result.append(item)
    if legacy is not None:
        index, enabled = legacy
        result[index:index] = [{"key": key, "enabled": enabled} for key in UNINSTALL_STEPS if key not in explicit]
    return result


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
