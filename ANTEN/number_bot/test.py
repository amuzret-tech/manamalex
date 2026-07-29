import asyncio
import aiohttp
from config import GRIZZLY_API_KEY

async def test_grizzly():
    print("=== تست Grizzly ===")
    params = {
        "api_key": GRIZZLY_API_KEY,
        "action": "getBalance"
    }
    print("Request URL:", "https://api.grizzlysms.com/stubs/handler_api.php?" + "&".join([f"{k}={v}" for k,v in params.items()]))
    async with aiohttp.ClientSession() as session:
        async with session.get("https://api.grizzlysms.com/stubs/handler_api.php", params=params) as resp:
            text = await resp.text()
            print("Status:", resp.status)
            print("Response:", text)

async def main():
    await test_grizzly()
    

asyncio.run(main())