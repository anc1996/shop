import requests

url = "http://127.0.0.1:9081/shop_admin/authorizations/"
payload = {"username": "admin", "password": "12345678"}
resp = requests.post(url, json=payload)
print("HTTP status:", resp.status_code)
print("Response JSON:", resp.json())

# Now test calling an admin-only endpoint with the token
if resp.status_code == 200:
    token = resp.json().get("token")
    headers_jwt = {"Authorization": f"JWT {token}"}
    stat_url = "http://127.0.0.1:9081/shop_admin/statistical/total_count/"
    stat_resp = requests.get(stat_url, headers=headers_jwt)
    print("Admin API /statistical/total_count/ with JWT header:", stat_resp.status_code, stat_resp.json())
    
    headers_bearer = {"Authorization": f"Bearer {token}"}
    stat_resp_bearer = requests.get(stat_url, headers=headers_bearer)
    print("Admin API /statistical/total_count/ with Bearer header:", stat_resp_bearer.status_code, stat_resp_bearer.json())
