import aiohttp
from config import GRIZZLY_API_KEY

GRIZZLY_URL = "https://api.grizzlysms.com/stubs/handler_api.php"


async def get_sms_code(provider: str, activation_id: str) -> dict:
    """
    خروجی:
      {"status": "ok", "code": "12345"}
      {"status": "wait"}
      {"status": "cancel"}
      {"status": "error", "error": "..."}
    """
    activation_id = str(activation_id).strip()
    if not activation_id or activation_id == "—":
        return {"status": "error", "error": "no_activation_id"}

    if not GRIZZLY_API_KEY:
        return {"status": "error", "error": "no_api_key"}

    try:
        return await _grizzly_status(activation_id)
    except Exception as e:
        return {"status": "error", "error": str(e)}


async def _grizzly_status(activation_id: str) -> dict:
    params = {
        "api_key": GRIZZLY_API_KEY,
        "action": "getStatus",
        "id": activation_id,
    }
    async with aiohttp.ClientSession() as session:
        async with session.get(
            GRIZZLY_URL,
            params=params,
            timeout=aiohttp.ClientTimeout(total=20),
        ) as resp:
            text = (await resp.text()).strip()
    return _parse_status(text)


def _parse_status(text: str) -> dict:
    t = (text or "").strip().upper()
    if t.startswith("STATUS_OK"):
        parts = text.split(":", 1)
        code = parts[1].strip() if len(parts) > 1 else ""
        if code:
            return {"status": "ok", "code": code}
        return {"status": "wait"}
    if "STATUS_WAIT" in t:
        return {"status": "wait"}
    if "STATUS_CANCEL" in t or t == "CANCEL" or "NO_ACTIVATION" in t:
        return {"status": "cancel"}
    return {"status": "error", "error": text[:200]}