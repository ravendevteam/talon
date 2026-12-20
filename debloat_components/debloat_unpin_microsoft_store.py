from configuration_components.localization import t
from utilities.util_error_popup import show_error_popup
from utilities.util_logger import logger
from utilities.util_shell import unpin_from_taskbar


def main():
    try:
        unpin_from_taskbar("shell:AppsFolder", "Microsoft.WindowsStore_8wekyb3d8bbwe!App")
    except Exception as error:
        logger.exception("Unable to unpin Microsoft Store from the taskbar")
        show_error_popup(t("errors.store_unpin_failed", {"error": error}), allow_continue=True)
