from __future__ import annotations
import httpx

class ApiError(RuntimeError):
    pass

class ApiClient:
    """HTTP client; only HTTPS endpoints are accepted."""
    def __init__(self, token: str = "", timeout: float = 12.0):
        self.token = token
        self.timeout = timeout

    @staticmethod
    def validate_url(url: str) -> None:
        if not url or not url.lower().startswith("https://"):
            raise ApiError("آدرس سرویس باید با https:// شروع شود.")

    async def post_json(self, url: str, payload: dict) -> dict:
        self.validate_url(url)
        headers = {"Accept": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        try:
            async with httpx.AsyncClient(timeout=self.timeout, verify=True) as client:
                response = await client.post(url, json=payload, headers=headers)
                response.raise_for_status()
                data = response.json()
                if not isinstance(data, dict):
                    raise ApiError("ساختار پاسخ سرور معتبر نیست.")
                return data
        except httpx.HTTPError as exc:
            raise ApiError(f"ارتباط با سرور ناموفق بود: {exc}") from exc
