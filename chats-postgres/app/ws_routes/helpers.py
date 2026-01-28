from typing import List

def detect_changed_fields(before: dict, after: dict) -> dict:
    """ Return a dict with fields that changed from before -> after """
    if not before or not after:
        return {}
    return {k: after.get(k) for k in after if before.get(k) != after.get(k)}
