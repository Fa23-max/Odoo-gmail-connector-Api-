import json
from abc import ABC, abstractmethod
from typing import Any

from redis import Redis

from app.core.config import Settings, get_settings


class BaseTokenStore(ABC):
    @abstractmethod
    def save_state(self, state: str, payload: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def pop_state(self, state: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def save_token(self, email_address: str, payload: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def get_token(self, email_address: str) -> dict[str, Any] | None:
        raise NotImplementedError

    @abstractmethod
    def update_history_id(self, email_address: str, history_id: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def update_token(self, email_address: str, values: dict[str, Any]) -> None:
        raise NotImplementedError


class InMemoryTokenStore(BaseTokenStore):
    def __init__(self) -> None:
        self._states: dict[str, dict[str, Any]] = {}
        self._tokens: dict[str, dict[str, Any]] = {}

    def save_state(self, state: str, payload: dict[str, Any]) -> None:
        self._states[state] = payload

    def pop_state(self, state: str) -> dict[str, Any] | None:
        return self._states.pop(state, None)

    def save_token(self, email_address: str, payload: dict[str, Any]) -> None:
        self._tokens[email_address] = payload

    def get_token(self, email_address: str) -> dict[str, Any] | None:
        return self._tokens.get(email_address)

    def update_history_id(self, email_address: str, history_id: str) -> None:
        if email_address in self._tokens:
            self._tokens[email_address]["history_id"] = history_id

    def update_token(self, email_address: str, values: dict[str, Any]) -> None:
        if email_address not in self._tokens:
            return
        self._tokens[email_address].update(values)


class RedisTokenStore(BaseTokenStore):
    def __init__(self, redis_url: str) -> None:
        self.redis = Redis.from_url(redis_url, decode_responses=True)

    def save_state(self, state: str, payload: dict[str, Any]) -> None:
        self.redis.setex(f"gmail:state:{state}", 600, json.dumps(payload))

    def pop_state(self, state: str) -> dict[str, Any] | None:
        key = f"gmail:state:{state}"
        value = self.redis.get(key)
        if value is None:
            return None
        self.redis.delete(key)
        return json.loads(value)

    def save_token(self, email_address: str, payload: dict[str, Any]) -> None:
        self.redis.set(f"gmail:token:{email_address}", json.dumps(payload))

    def get_token(self, email_address: str) -> dict[str, Any] | None:
        value = self.redis.get(f"gmail:token:{email_address}")
        return json.loads(value) if value else None

    def update_history_id(self, email_address: str, history_id: str) -> None:
        token = self.get_token(email_address)
        if token is None:
            return
        token["history_id"] = history_id
        self.save_token(email_address, token)

    def update_token(self, email_address: str, values: dict[str, Any]) -> None:
        token = self.get_token(email_address)
        if token is None:
            return
        token.update(values)
        self.save_token(email_address, token)


_memory_store = InMemoryTokenStore()


def get_token_store(settings: Settings | None = None) -> BaseTokenStore:
    settings = settings or get_settings()
    if settings.token_store_backend.lower() == "redis":
        if not settings.redis_url:
            raise ValueError("REDIS_URL is required when TOKEN_STORE_BACKEND=redis")
        return RedisTokenStore(settings.redis_url)
    return _memory_store
