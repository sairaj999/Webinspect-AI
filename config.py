import os

class DefaultConfig:
    PORT = 3978
    APP_ID = os.environ.get("MicrosoftAppId", "")
    APP_PASSWORD = os.environ.get("MicrosoftAppPassword", "")
    
    # WebInspect Credentials (Set these in Azure Web App Settings)
    WI_USER = os.environ.get("WEBINSPECT_USER", "admin")
    WI_PASS = os.environ.get("WEBINSPECT_PASS", "password")
    
    # List of your 30 Server IPs
    WI_SERVERS = [
        "http://10.0.0.1:8083", "http://10.0.0.2:8083", # ... add all 30
    ]
