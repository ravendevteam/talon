WINUTIL_GROUPS = ("WPFTweaks", "WPFInstall", "WPFFeature", "WPFAppx")
WINUTIL_WRAPPERS = ("winutil_config", "WinUtil", "payload")


def external_config_fields(data) -> dict:
    if isinstance(data, list):
        return {"winutil_config": data}
    if not isinstance(data, dict):
        raise ValueError("External configuration must be an object or a WinUtil selection list.")

    fields = {}
    wrappers = {key: data[key] for key in WINUTIL_WRAPPERS if key in data}
    if wrappers:
        fields["winutil_config"] = next(iter(wrappers.values())) if len(wrappers) == 1 else wrappers
    elif any(key in data for key in (*WINUTIL_GROUPS, "WPFToggle", "Install")):
        if "items" in data:
            selections = {key: value for key, value in data.items() if key.startswith("WPF") or key == "Install"}
        else:
            selections = {key: value for key, value in data.items() if key not in ("win11debloat_args", "Win11Debloat")}
        fields["winutil_config"] = selections

    if "win11debloat_args" in data:
        fields["win11debloat_args"] = data["win11debloat_args"]
    elif "Win11Debloat" in data:
        args = data["Win11Debloat"]
        if isinstance(args, dict) and len(args) == 1 and ("Args" in args or "args" in args):
            args = next(iter(args.values()))
        fields["win11debloat_args"] = args
    return fields
