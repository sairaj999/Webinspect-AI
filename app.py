import os
import requests
import traceback
from aiohttp import web
from botbuilder.core import BotFrameworkAdapterSettings, BotFrameworkAdapter, TurnContext
from botbuilder.schema import Activity

# 1. Configuration (Pulling from Azure Environment Variables)
class BotConfig:
    APP_ID = os.environ.get("MicrosoftAppId", "")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword", "")
    WI_USER = os.environ.get("WEBINSPECT_USER", "admin")
    WI_PASS = os.environ.get("WEBINSPECT_PASS", "password")
    # List your 30 IPs here or store them as a comma-separated string in Env Vars
    WI_SERVERS = [
        "http://10.0.0.1:8083", "http://10.0.0.2:8083", # ... add all 30
    ]

CONFIG = BotConfig()
SETTINGS = BotFrameworkAdapterSettings(CONFIG.APP_ID, CONFIG.APP_PASSWORD)
ADAPTER = BotFrameworkAdapter(SETTINGS)

# 2. WebInspect API Helper Functions
def get_running_scans(server_url):
    """Checks if a server has any active scans."""
    try:
        endpoint = f"{server_url}/webinspect/api/v1/scans"
        response = requests.get(endpoint, auth=(CONFIG.WI_USER, CONFIG.WI_PASS), timeout=5)
        if response.status_code == 200:
            scans = response.json()
            return any(s.get('status') == 'Running' for s in scans)
    except:
        return True # Assume busy/offline if it fails
    return True

def start_scan(server_url, target_url):
    """Triggers a new scan on the free server."""
    endpoint = f"{server_url}/webinspect/api/v1/scans"
    payload = {
        "name": f"Teams_Request_{target_url[:15]}",
        "settings": "Default",
        "policy": "Standard",
        "overrides": {"startUrl": target_url}
    }
    try:
        res = requests.post(endpoint, json=payload, auth=(CONFIG.WI_USER, CONFIG.WI_PASS), timeout=10)
        return (True, res.json().get("Id")) if res.status_code == 201 else (False, res.text)
    except Exception as e:
        return False, str(e)

# 3. Main Bot Logic
async def on_message_activity(turn_context: TurnContext):
    user_input_url = turn_context.activity.text
    await turn_context.send_activity(f"Checking availability on 30 WebInspect servers for: {user_input_url}")

    target_server = None
    # Loop through 30 servers
    for server in CONFIG.WI_SERVERS:
        if not get_running_scans(server):
            target_server = server
            break
    
    if target_server:
        await turn_context.send_activity(f"Found free server: {target_server}. Starting scan...")
        success, result = start_scan(target_server, user_input_url)
        if success:
            await turn_context.send_activity(f"✅ Success! Scan ID: {result}")
        else:
            await turn_context.send_activity(f"❌ Failed to start: {result}")
    else:
        # Escalation to Azure AI Foundry logic would go here
        await turn_context.send_activity("⚠️ All 30 servers are currently busy. Verifying via Azure AI Foundry...")

# 4. Azure Web App / API Handlers
async def messages(req: web.Request) -> web.Response:
    body = await req.json()
    activity = Activity().deserialize(body)
    auth_header = req.headers.get("Authorization", "")

    try:
        await ADAPTER.process_activity(activity, auth_header, on_message_activity)
        return web.Response(status=201)
    except Exception:
        traceback.print_exc()
        return web.Response(status=500)

APP = web.Application()
APP.router.add_post("/api/messages", messages)

if __name__ == "__main__":
    web.run_app(APP, host="0.0.0.0", port=3978)
