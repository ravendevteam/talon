import json
import logging
import os
import tempfile

logger = logging.getLogger(__name__)


def load_json_file(path):
    with open(path, "rb") as source:
        return json.load(source)


def save_json_file_atomic(path, data):
    path = os.path.abspath(path)
    temporary_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path),
                                         prefix=".talon-", suffix=".tmp", delete=False) as output:
            temporary_path = output.name
            json.dump(data, output, indent=2)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary_path, path)
        temporary_path = None
    finally:
        if temporary_path is not None:
            try:
                os.remove(temporary_path)
            except FileNotFoundError:
                pass
            except OSError:
                logger.warning("Unable to remove incomplete JSON file: %s", temporary_path, exc_info=True)
