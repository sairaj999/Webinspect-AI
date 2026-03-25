import sys
import traceback
from aiohttp import web
from botbuilder.core import BotFrameworkAdapterSettings, BotFrameworkAdapter, TurnContext
from config import DefaultConfig
import requests

CONFIG = DefaultConfig()
SETTINGS = BotFrameworkAdapterSettings(CONFIG.APP_ID, CONFIG.APP_PASSWORD)
ADAPTER = BotFrameworkAdapter(SETTINGS)

async def messages(req: web.Request) -> web.Response:
    if "application/json" in req.headers["Content-Type"]:
        body = await req.json()
    else:
        return web.Response(status=415)

    activity = await ADAPTER.deserialize_activity(body)
    auth_header = req.headers["Authorization"] if "Authorization" in req.headers else ""

    async def aux_func(turn_context):
        user_input = turn_context.activity.text
        await turn_context.send_activity(f"Checking 30 servers for: {user_input}...")
        
        # --- WEB INSPECT LOGIC ---
        target_server = None
        for server in CONFIG.WI_SERVERS:
            try:
                # Check if busy
                check = requests.get(f"{server}/webinspect/api/v1/scans", 
                                     auth=(CONFIG.WI_USER, CONFIG.WI_PASS), timeout=3)
                if check.status_code == 200:
                    scans = check.json()
                    is_busy = any(s.get('status') == 'Running' for s in scans)
                    if not is_busy:
                        target_server = server
                        break
            except:
                continue

        if target_server:
            await turn_context.send_activity(f"Found free server: {target_server}. Assigning scan...")
            # Insert POST logic here to start the scan
        else:
            await turn_context.send_activity("All 30 servers are busy. Verifying via Azure AI Foundry...")
            # Here you would call your Azure AI Foundry endpoint

    try:
        await ADAPTER.process_activity(activity, auth_header, aux_func)
        return web.Response(status=201)
    except Exception as e:
        return web.Response(status=500)

APP = web.Application()
APP.router.add_post("/api/messages", messages)

if __name__ == "__main__":
    web.run_app(APP, host="0.0.0.0", port=CONFIG.PORT)
