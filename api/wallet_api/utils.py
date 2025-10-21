



from datetime import datetime, timedelta


API_KEYS = {}

def mock_generate_api_key():
    created_time = datetime.now()
    expires_time = created_time + timedelta(minutes=30)
    key = "MOCK-API-KEY-123456"
    # Store in API_KEYS
    API_KEYS[key] = {"created": created_time, "expires": expires_time}
    return {
        "key": key,
        "created": created_time.strftime("%Y-%m-%d %H:%M:%S"),
        "expires": expires_time.strftime("%Y-%m-%d %H:%M:%S")
    }

