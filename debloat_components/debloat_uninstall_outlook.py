import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from utilities.util_appx import remove_outlook_packages
from utilities.util_shell import remove_shortcuts, stop_processes
from utilities.util_uninstall import run_uninstall


def _remove_outlook(roots, perform):
    perform("Stopping Outlook processes", stop_processes, ["*outlook*"])
    perform("Removing Outlook app packages and provisioning", remove_outlook_packages)
    perform("Removing Outlook shortcuts", remove_shortcuts, roots,
            ["*OUTLOOK.EXE*", "*Microsoft.Office.Outlook*", "*Microsoft.OutlookForWindows*", "*Outlook*"])


def main():
    run_uninstall("Outlook", "errors.outlook_removal_failed", _remove_outlook)


if __name__ == "__main__":
    main()
