import os


EDGE_PACKAGE_ID = "microsoft-edge"


def edge_installation_locations():
    locations = []
    seen = set()
    for variable, machine in (("ProgramFiles(x86)", True), ("ProgramW6432", True),
                              ("ProgramFiles", True), ("LOCALAPPDATA", False)):
        base = os.environ.get(variable)
        if not base:
            continue
        if not os.path.isabs(base):
            raise ValueError(f"Windows environment path {variable} is not absolute: {base}")
        parent = os.path.join(os.path.abspath(base), "Microsoft")
        application = os.path.join(parent, "Edge", "Application")
        normalized = os.path.normcase(application)
        if normalized not in seen:
            locations.append((application, parent, machine))
            seen.add(normalized)
    return locations


def edge_installed() -> bool:
    return any(os.path.isfile(os.path.join(application, "msedge.exe"))
               for application, _, _ in edge_installation_locations())
