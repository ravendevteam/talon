import os
import sys
import json
import ssl
import tempfile
import glob
import re
import urllib.request
import urllib.parse
from configuration_components import step_catalog
from configuration_components.config_validation import (
    normalize_win11debloat_args,
    normalize_winutil_config,
    validate_config_payload,
    validate_winutil_selections,
)
from configuration_components.localization import t
from utilities.util_external_config import external_config_fields
from utilities.util_json import load_json_file
from utilities.util_logger import logger
from utilities.util_powershell_handler import run_powershell_command, run_powershell_file
from utilities.util_shell import refresh_start_menu
from utilities.util_error_popup import record_warning, show_error_popup


def _powershell_literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def _script_command(path, arguments):
    tokens = []
    for argument in arguments:
        if re.fullmatch(r"-[A-Za-z][A-Za-z0-9]*(?::\$(?:true|false))?", argument, re.IGNORECASE):
            tokens.append(argument)
        else:
            tokens.append(_powershell_literal(argument))
    invocation = "& " + _powershell_literal(path) + " " + " ".join(tokens)
    return (
        "$LASTEXITCODE = 0; try { " + invocation
        + "; if (-not $?) { if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }; exit 1 }; exit 0 } "
        "catch { Write-Error -ErrorRecord $_ -ErrorAction Continue; exit 1 }"
    )


def _is_url(value: str) -> bool:
    try:
        p = urllib.parse.urlparse(value)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        logger.debug("Unable to parse config location as a URL: %r", value, exc_info=True)
        return False


def _download_config(url: str) -> str:
    logger.info(f"Downloading config from: {url}")
    ctx = None
    if url.lower().startswith("https"):
        try:
            import certifi
            ctx = ssl.create_default_context(cafile=certifi.where())
        except Exception:
            logger.warning("Unable to load bundled CA certificates; using system certificates", exc_info=True)
            ctx = ssl.create_default_context()
    request = urllib.request.Request(url, headers={"User-Agent": "Talon/1.0"})
    with urllib.request.urlopen(request, timeout=30, context=ctx) as resp:
        data = resp.read()
    try:
        json.loads(data)
    except Exception as e:
        raise RuntimeError(t("errors.downloaded_config_invalid", {"error": e}))
    fd, tmp_path = tempfile.mkstemp(prefix="talon_config_", suffix=".json")
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    logger.info(f"Saved downloaded config to: {tmp_path}")
    return tmp_path


def _load_json_config(path: str, label: str):
    try:
        config = load_json_file(path)
        validate_config_payload(config)
        return config
    except Exception as e:
        logger.error(f"Failed to load {label} config: {e}")
        try:
            show_error_popup(
                t("errors.config_load_failed", {"label": label, "error": e}),
                allow_continue=False,
            )
        except Exception:
            logger.exception("Failed to report installation error")
        sys.exit(1)


def _write_temp_config(data, prefix: str) -> str:
    fd, tmp_path = tempfile.mkstemp(prefix=prefix, suffix=".json")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    logger.info(f"Saved generated config to: {tmp_path}")
    return tmp_path


def _extract_winutil_config(data):
    fields = external_config_fields(data)
    if "winutil_config" not in fields:
        return None
    return normalize_winutil_config(fields["winutil_config"])["WPFTweaks"]


def _extract_win11debloat_args(data):
    fields = external_config_fields(data)
    if "win11debloat_args" not in fields:
        return None
    return normalize_win11debloat_args(fields["win11debloat_args"])


def _base_path():
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _resolve_winutil(base_path, selections):
    path = os.path.join(base_path, "external_scripts", "winutil.ps1")
    if not os.path.isfile(path):
        raise FileNotFoundError(t("errors.bundled_winutil_missing", {"path": path}))
    return path, validate_winutil_selections(path, selections)


def _resolve_win11debloat(base_path, arguments):
    if all(arg.strip().casefold() in ("", "-silent") for arg in arguments):
        return None
    pattern = os.path.join(glob.escape(base_path), "external_scripts", "Raphire-Win11Debloat-*", "Win11Debloat.ps1")
    candidates = [path for path in glob.glob(pattern) if os.path.isfile(path)]
    if not candidates:
        raise FileNotFoundError(t("errors.bundled_win11debloat_missing", {"path": pattern}))
    if len(candidates) > 1:
        raise ValueError("Expected exactly one Win11Debloat bundle in external_scripts.")
    return candidates[0]


def _exclude_default_apps(script_path, arguments, excluded):
    flags = [arg.casefold() for arg in arguments]
    if "-removeapps" not in flags and "-removeapps:$true" not in flags:
        return arguments
    if "-apps" not in flags:
        arguments = [*arguments, "-Apps", "Default"]
        index = len(arguments) - 1
    else:
        index = flags.index("-apps") + 1
        if index == len(flags) or flags[index] != "default":
            return arguments

    path = os.path.join(os.path.dirname(script_path), "Config", "Apps.json")
    catalog = load_json_file(path)
    selected = []
    for app in catalog["Apps"]:
        if app.get("SelectedByDefault") is not True:
            continue
        ids = app["AppId"]
        for value in (ids if isinstance(ids, list) else [ids]):
            name = value.strip()
            if name and name.casefold() not in excluded:
                selected.append(name)
    if not selected:
        raise ValueError("Win11Debloat has no default apps remaining for removal.")
    arguments[index] = ",".join(selected)
    logger.info("Excluded disabled app removals from Win11Debloat's default list: %s", sorted(excluded))
    return arguments


def prepare_bundled_scripts(plan):
    enabled = {item["key"]: item for item in plan["items"] if item["enabled"]}
    base_path = _base_path()
    if "debloat-windows-phase-one" in enabled:
        _, tweaks = _resolve_winutil(base_path, plan["winutil_config"])
        if "uninstall-onedrive" not in enabled and "WPFTweaksRemoveOneDrive" in tweaks:
            logger.info("Excluding OneDrive removal from WinUtil because the OneDrive step is disabled.")
            tweaks.remove("WPFTweaksRemoveOneDrive")
            plan["winutil_config"] = {"WPFTweaks": tweaks}
            if not tweaks:
                enabled["debloat-windows-phase-one"]["enabled"] = False
                logger.info("Skipping WinUtil because no selections remain.")
    if "debloat-windows-phase-two" in enabled:
        arguments = normalize_win11debloat_args(plan["win11debloat_args"])
        path = _resolve_win11debloat(base_path, arguments)
        if path and "remove-linkedin" not in enabled:
            plan["win11debloat_args"] = _exclude_default_apps(
                path, arguments, {"linkedinforwindows", "7ee7776c.linkedinforwindows"}
            )


def _prepare_context(config_path=None):
    if config_path and isinstance(config_path, str) and _is_url(config_path):
        try:
            config_path = _download_config(config_path)
        except Exception as e:
            logger.error(f"Failed to download config: {e}")
            try:
                show_error_popup(
                    t("errors.config_download_failed", {"error": e}),
                    allow_continue=False,
                )
            except Exception:
                logger.exception("Failed to report installation error")
            sys.exit(1)

    user_config = None
    if config_path is not None:
        if not os.path.exists(config_path):
            logger.error(f"Config not found: {config_path}")
            try:
                show_error_popup(
                    t("errors.config_missing", {"path": config_path}),
                    allow_continue=False,
                )
            except Exception:
                logger.exception("Failed to report installation error")
            sys.exit(1)
        user_config = _load_json_config(config_path, "custom")
        logger.info(f"Using custom config: {config_path}")
    else:
        logger.info("Using embedded defaults from install_plan/runtime.")

    return _base_path(), user_config


def run_winutil(config_path=None):
    base_path, user_config = _prepare_context(config_path)

    winutil_config = None
    if user_config is not None:
        winutil_config = _extract_winutil_config(user_config)
        if winutil_config is None:
            logger.info("Custom config has no WinUtil config; using embedded default WinUtil config.")
    if winutil_config is None:
        winutil_config = step_catalog.default_winutil_tweaks()

    try:
        winutil_path, winutil_config = _resolve_winutil(base_path, winutil_config)
    except (OSError, ValueError) as error:
        show_error_popup(str(error), allow_continue=False)
        sys.exit(1)

    logger.info("Executing ChrisTitusTech WinUtil")
    winutil_config_path = _write_temp_config(winutil_config, "talon_winutil_")
    logger.info(f"Using WinUtil config: {winutil_config_path}")
    try:
        run_powershell_file(winutil_path, "-Config", winutil_config_path)
    except Exception as e:
        logger.exception("Failed to execute ChrisTitusTech WinUtil")
        show_error_popup(t("errors.winutil_failed", {"error": e}), allow_continue=True)
        logger.warning("Continuing after incomplete ChrisTitusTech WinUtil execution")
        return False
    finally:
        try:
            os.remove(winutil_config_path)
        except FileNotFoundError:
            logger.debug("WinUtil temporary configuration was already removed: %s", winutil_config_path)
        except Exception:
            logger.warning("Unable to remove WinUtil temporary configuration %s", winutil_config_path, exc_info=True)
            record_warning()
    logger.info("Successfully executed ChrisTitusTech WinUtil")
    return True


def _refresh_cleared_start(script_path, arguments):
    flags = {arg.casefold().removesuffix(":$true") for arg in arguments}
    if flags.isdisjoint({"-clearstart", "-clearstartallusers"}):
        return
    if flags.intersection({"-whatif", "-sysprep", "-user", "-skipexplorerrestart", "-norestartexplorer",
                           "-replacestart", "-replacestartallusers"}):
        return
    template = os.path.join(os.path.dirname(script_path), "Assets", "Start", "start2.bin")
    try:
        refresh_start_menu(template)
    except Exception as error:
        logger.warning("Unable to verify or refresh the current user's Start layout: %s", error, exc_info=True)
        record_warning()


def run_win11debloat(config_path=None):
    base_path, user_config = _prepare_context(config_path)

    win11debloat_args = None
    if user_config is not None:
        win11debloat_args = _extract_win11debloat_args(user_config)
        if win11debloat_args is None:
            logger.info("Custom config has no Win11Debloat args; using embedded default Win11Debloat args.")
    if win11debloat_args is None:
        win11debloat_args = step_catalog.default_win11debloat_args()
    try:
        win11debloat_path = _resolve_win11debloat(base_path, win11debloat_args)
    except (OSError, ValueError) as error:
        show_error_popup(str(error), allow_continue=False)
        sys.exit(1)
    if win11debloat_path is None:
        logger.info("Skipping Win11Debloat because no actions were selected.")
        return True

    logger.info("Executing Raphi Win11Debloat")
    try:
        run_powershell_command(_script_command(win11debloat_path, win11debloat_args))
    except Exception as e:
        logger.exception("Failed to execute Raphi Win11Debloat")
        show_error_popup(t("errors.win11debloat_failed", {"error": e}), allow_continue=True)
        logger.warning("Continuing after incomplete Raphi Win11Debloat execution")
        return False
    _refresh_cleared_start(win11debloat_path, win11debloat_args)
    logger.info("Successfully executed Raphi Win11Debloat")
    return True


def main(config_path=None):
    winutil_complete = run_winutil(config_path)
    win11debloat_complete = run_win11debloat(config_path)
    if winutil_complete and win11debloat_complete:
        logger.info("All external debloat scripts executed successfully.")
    else:
        logger.warning("External debloat scripts finished with warnings.")


if __name__ == "__main__":
    main()
