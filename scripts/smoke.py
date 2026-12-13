import json
from urllib.request import Request, urlopen
from urllib.error import HTTPError


def call(path, body=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request("http://127.0.0.1:18000" + path, headers=headers,
                         data=json.dumps(body).encode() if body is not None else None), timeout=10) as response:
        return json.load(response)


token = call("/auth/login", {"email": "admin@example.com", "password": "ci-password"})["access_token"]
assert call("/users/me", token=token)["email"] == "admin@example.com"
call("/auth/logout", {}, token)
try:
    call("/users/me", token=token)
except HTTPError as error:
    assert error.code == 401
else:
    raise AssertionError("Revoked token was accepted")
print("Auth container smoke test passed")
