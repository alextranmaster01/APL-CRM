"""Name-based category suggestion for NEXGA quotations only."""
import re
import unicodedata


def infer_category(name):
    name = unicodedata.normalize("NFKD", str(name or "").casefold()).replace("đ", "d")
    name = "".join(c for c in name if not unicodedata.combining(c))
    name = re.sub(r"[^a-z0-9]+", " ", name).strip()
    if not name:
        return ""
    if re.search(r"^(?:service|repair|maintenance|installation|calibration|inspection)\b(?!\s+(?:kit|parts?|manual)\b)|\b(dich vu|sua chua|bao tri|lap dat|hieu chuan|kiem dinh)\b", name):
        return "Service"
    # Parts take precedence over equipment references.
    if re.search(r"\b(spare parts?|replacement|accessor(?:y|ies)|motor|sensor|blade|spindle|bearing|belt|nozzle|filter|valve|pcb board|linh kien|phu tung|phu kien|cam bien|dong co|luoi dao|vong bi|day dai|truc chinh)\b", name):
        return "Spare part"
    if re.search(r"\b(machine|machines|machinery|equipment|lathe|compressor|robot|cobot|may|thiet bi)\b", name):
        return "Machine"
    return ""
