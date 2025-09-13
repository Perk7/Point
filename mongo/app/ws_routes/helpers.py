from typing import List

from utils import escape_email

def detect_changed_fields(before: dict, after: dict) -> dict:
    """ Return a dict with fields that changed from before -> after """
    if not before or not after:
        return {}
    return {k: after.get(k) for k in after if before.get(k) != after.get(k)}

def generate_safe_decrement_pipeline(members: List[str], delta: int) -> List[dict]:
    """ Build an aggregation pipeline stage that decrements unreadCounts safely """
    set_stage = {}
    for member in members:
        escaped = escape_email(member)
        set_stage[f"unreadCounts.{escaped}"] = {"$max": [{"$subtract": [f"$unreadCounts.{escaped}", delta]}, 0]}
    return [{"$set": set_stage}]