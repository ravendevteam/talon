import re
import winreg

from utilities.util_windows_check import supports_group_policy


def resolve_update_settings() -> tuple[bool, dict[str, int | str]]:
    if supports_group_policy(strict=True):
        return True, {
            "DeferFeatureUpdates": 1,
            "DeferFeatureUpdatesPeriodInDays": 365,
            "DeferQualityUpdates": 1,
            "DeferQualityUpdatesPeriodInDays": 4,
            "ExcludeWUDriversInQualityUpdate": 1,
        }

    access = winreg.KEY_READ | winreg.KEY_WOW64_64KEY
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                        r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", 0, access) as key:
        release, kind = winreg.QueryValueEx(key, "DisplayVersion")
    if kind != winreg.REG_SZ or not isinstance(release, str) or not re.fullmatch(r"\d{2}H[12]", release):
        raise ValueError(f"Unable to determine the installed Windows release: {release!r}")
    return False, {
        "DeferQualityUpdates": 1,
        "DeferQualityUpdatesPeriodInDays": 4,
        "ProductVersion": "Windows 11",
        "TargetReleaseVersion": 1,
        "TargetReleaseVersionInfo": release,
    }
