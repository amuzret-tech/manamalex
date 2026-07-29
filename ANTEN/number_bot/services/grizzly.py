import aiohttp
from config import GRIZZLY_API_KEY, PROFIT_MARGIN, DOLLAR_TO_TOMAN

BASE_URL = "https://api.grizzlysms.com/stubs/handler_api.php"

async def get_numbers(service: str = "tg"):
    params = {
        "api_key": GRIZZLY_API_KEY,
        "action": "getNumber",
        "service": service,
        "country": "any"
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.get(BASE_URL, params=params) as resp:
            text = await resp.text().strip()
            print("Grizzly Response:", text)
            
            if "ACCESS_NUMBER" in text:
                parts = text.replace("ACCESS_NUMBER:", "").split(":")
                return [{
                    "id": parts[0],
                    "phone": parts[1],
                    "final_price": 35000,
                    "display": f"📱 {parts[1]} - 35,000 تومان"
                }]
            elif "NO_BALANCE" in text:
                return [{"error": "NO_BALANCE"}]
            elif "NO_NUMBERS" in text:
                return [{"error": "NO_NUMBERS"}]
            else:
                return [{"error": text}]