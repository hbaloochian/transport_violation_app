from __future__ import annotations
from app.services.api_client import ApiClient, ApiError

class SyncService:
    def __init__(self, db, api: ApiClient):
        self.db, self.api = db, api

    async def sync_pending(self, upload_url: str) -> tuple[int, int]:
        sent = failed = 0
        for item in self.db.pending_violations():
            try:
                import json
                payload = json.loads(item["payload"])
                await self.api.post_json(upload_url, payload)
                self.db.mark_synced(item["id"])
                sent += 1
            except Exception:
                failed += 1
                # Stop at first failure to preserve FIFO and avoid hammering the server.
                break
        return sent, failed
