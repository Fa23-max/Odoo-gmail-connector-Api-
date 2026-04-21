import base64


def _decode_segment(data: str) -> str:
    padded = data + "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(padded).decode("utf-8", errors="ignore")


def extract_subject(headers: list[dict]) -> str:
    for header in headers:
        if header["name"].lower() == "subject":
            return header["value"]
    return "(No subject)"


def extract_body(payload: dict) -> str:
    body = payload.get("body", {}).get("data")
    if body:
        return _decode_segment(body)

    for part in payload.get("parts", []):
        mime_type = part.get("mimeType", "")
        data = part.get("body", {}).get("data")
        if data and mime_type in {"text/html", "text/plain"}:
            return _decode_segment(data)
        nested = extract_body(part)
        if nested:
            return nested
    return ""
