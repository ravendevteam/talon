from configuration_components.localization import t
from utilities.util_admin_check import ensure_admin
from utilities.util_appx import remove_package_family
from utilities.util_error_popup import show_error_popup
from utilities.util_logger import logger


def _remove_app(app, family_name):
    ensure_admin()
    failures = remove_package_family(app, family_name)
    if failures:
        show_error_popup(t("errors.app_removal_failed", {"app": app, "error": "\n".join(failures)}),
                         allow_continue=True)
        return
    logger.info("%s removal completed successfully.", app)


def remove_whatsapp():
    _remove_app("WhatsApp", "5319275A.WhatsAppDesktop_cv1g1gvanyjgm")


def remove_linkedin():
    _remove_app("LinkedIn", "7EE7776C.LinkedInforWindows_w1wdnht996qgy")
