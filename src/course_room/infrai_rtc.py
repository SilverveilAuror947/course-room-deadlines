from __future__ import annotations

import os
import time
import uuid
from collections.abc import Callable
from typing import Any

import httpx


class InfraiError(Exception):
    def __init__(self, code: str, detail: dict[str, Any], status_code: int) -> None:
        super().__init__(detail.get("message", code))
        self.code = code
        self.detail = detail
        self.status_code = status_code


class InfraiTransportError(Exception):
    pass


class InfraiRtcClient:
    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.infrai.cc",
        transport: httpx.BaseTransport | None = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._http = httpx.Client(
            base_url=base_url,
            headers={"Authorization": f"Bearer {api_key}"},
            timeout=10.0,
            transport=transport,
        )
        self._sleep = sleep

    @classmethod
    def from_env(cls) -> InfraiRtcClient:
        api_key = os.environ.get("INFRAI_API_KEY")
        if not api_key:
            raise RuntimeError("Set INFRAI_API_KEY before starting the service")
        return cls(api_key)

    def create_room(
        self,
        *,
        channel: str,
        vendor: str,
    ) -> dict[str, Any]:
        return self._post(
            "/v1/realtime/channel/create",
            {
                "channel": channel,
                "vendor": vendor,
            },
        )

    def issue_token(
        self,
        *,
        client_id: str,
        channels: list[str],
        capabilities: list[str],
        ttl_seconds: int,
    ) -> dict[str, Any]:
        return self._post(
            "/v1/realtime/token/issue",
            {
                "client_id": client_id,
                "channels": channels,
                "capabilities": capabilities,
                "ttl_seconds": ttl_seconds,
            },
        )

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        idempotency_key = str(uuid.uuid4())
        for attempt in range(4):
            try:
                response = self._http.request(
                    method="POST",
                    url=path,
                    json=payload,
                    headers={"Idempotency-Key": idempotency_key},
                )
            except httpx.RequestError as exc:
                raise InfraiTransportError(str(exc)) from exc

            try:
                envelope = response.json()
            except ValueError as exc:
                raise InfraiTransportError("Infrai returned a non-JSON response") from exc

            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 0.25 * (2**attempt)
                self._sleep(delay)
                continue

            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(
                    str(error.get("code", "INFRAI_REQUEST_REJECTED")),
                    error,
                    response.status_code,
                )
            if response.status_code >= 500:
                raise InfraiTransportError("Infrai transport request failed")
            return envelope.get("data") or {}

        raise InfraiTransportError("Retry budget exhausted")

    def close(self) -> None:
        self._http.close()
