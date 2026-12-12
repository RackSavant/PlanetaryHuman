"""Space Race REST client — auth, retries, idempotent action batches.

Reads SPACERACE_API_URL + SPACERACE_API_TOKEN from env/.env.
"""

import json
import os
import time
import urllib.parse

import requests

RETRYABLE = {429, 502, 503, 504}
BACKOFF = (0.35, 0.8, 1.6, 3.2)


def ws_base(http_base: str) -> str:
    return http_base.replace("https://", "wss://").replace("http://", "ws://")


class Client:
    def __init__(self, base_url: str | None = None, token: str | None = None):
        self.base = (base_url or os.environ["SPACERACE_API_URL"]).rstrip("/")
        self.token = token or os.environ["SPACERACE_API_TOKEN"]
        self.http = requests.Session()
        self.http.headers.update(
            {
                "Authorization": f"Bearer {self.token}",
                "Accept-Encoding": "gzip",
                "X-Spacerace-Source": "custom",
            }
        )

    def _request(self, method: str, path: str, **kw):
        url = self.base + path
        for i, wait in enumerate(BACKOFF + (None,)):
            try:
                r = self.http.request(method, url, timeout=30, **kw)
            except requests.RequestException:
                if wait is None:
                    raise
                time.sleep(wait)
                continue
            if r.status_code not in RETRYABLE or wait is None:
                r.raise_for_status()
                return r
            time.sleep(float(r.headers.get("Retry-After", wait)))
        raise RuntimeError("unreachable")

    def get(self, path: str, **params):
        if params:
            path += "?" + urllib.parse.urlencode(params)
        return self._request("GET", path).json()

    def post(self, path: str, payload: dict, retry: bool = True):
        if retry:
            return self._request("POST", path, json=payload).json()
        r = self.http.post(self.base + path, json=payload, timeout=30)
        r.raise_for_status()
        return r.json()

    def whoami(self):
        return self.get("/v1/company/whoami")

    def catalog(self):
        return self.get("/v1/catalog")

    def state(self):
        return self.get("/v1/company/state")

    def actions(self, idempotency_key: str, actions: list[dict]):
        if len(actions) > 64:
            raise ValueError("batch cap is 64 actions")
        return self.post(
            "/v1/company/actions",
            {"idempotency_key": idempotency_key, "actions": actions},
        )

    def ws_ticket(self) -> str:
        return self.post("/v1/company/ws-ticket", {})["ticket"]

    def stream_backfill(self, after_seq: int, limit: int = 1000):
        """One page of the 16-tick ring buffer. Caller loops while has_more."""
        return self.get(
            "/v1/company/stream", after_seq=after_seq, limit=limit
        )


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))
    print(json.dumps(Client().whoami(), indent=2)[:2000])
