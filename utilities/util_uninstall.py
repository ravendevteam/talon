from configuration_components.localization import t
from utilities.util_admin_check import ensure_admin
from utilities.util_error_popup import show_error_popup
from utilities.util_logger import logger
from utilities.util_shell import shortcut_roots


def run_uninstall(app, error_key, remove):
    ensure_admin()

    def perform(label, action, *args, **kwargs):
        logger.info("%s", label)
        try:
            result = action(*args, **kwargs)
            if isinstance(result, list):
                failures.extend(result)
                return not result
            return True
        except Exception as error:
            logger.exception("%s failed", label)
            failures.append(f"{label}: {error}")
            return False

    try:
        roots, failures = shortcut_roots()
        remove(roots, perform)
        if failures:
            raise RuntimeError(f"Some {app} removal operations failed:\n" + "\n".join(failures))
    except Exception as error:
        logger.exception("%s removal failed", app)
        show_error_popup(t(error_key, {"error": error}), allow_continue=True)
        logger.warning("Continuing after incomplete %s removal", app)
        return
    logger.info("%s removal completed successfully.", app)
