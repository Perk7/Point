from typing import Any, Dict

def transform_mongo_doc(doc: Any) -> Dict[str, Any]:
    """
    Convert a Motor/PyMongo document to a JSON-serializable dict
    """
    doc = dict(doc)
    if "_id" in doc:
        doc["_id"] = str(doc["_id"])
    if 'lastUpdated' in doc and doc["lastUpdated"]:
        doc["lastUpdated"] = str(doc['lastUpdated'])
    return doc