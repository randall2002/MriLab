"""In-game Tetris chat using the DeepSeek Chat Completions HTTP API."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

API_KEY_ENV = "DEEPSEEK_API_KEY"
MODEL_ENV = "DEEPSEEK_MODEL"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_BASE_URL = "https://api.deepseek.com"
REQUEST_TIMEOUT_S = 30
MAX_TOKENS = 400

SYSTEM_PROMPT = (
    "You are a helpful assistant in a Tetris game window. "
    "Keep answers short so the player can keep playing. "
    "Reply in the same language the player uses."
)

MISSING_KEY_MESSAGE = (
    "Chat is unavailable: DEEPSEEK_API_KEY is not set. "
    "The game can still be played. "
    "See games/tetris/README.md for how to add a key."
)

GAME_STILL_PLAYABLE = "The game can still be played."


def read_api_key(environ=None):
    """Return the API key from the environment, or an empty string."""
    source = os.environ if environ is None else environ
    return (source.get(API_KEY_ENV) or "").strip()


def read_model(environ=None):
    """Return the model name, defaulting to DeepSeek Flash."""
    source = os.environ if environ is None else environ
    return (source.get(MODEL_ENV) or "").strip() or DEFAULT_MODEL


def default_poster(url, headers, payload, timeout):
    """POST JSON with the standard library. Returns (status, body text)."""
    data = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.status, response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        return exc.code, body


class ChatSession:
    """One game's chat history and DeepSeek requests.

    The API key is read from DEEPSEEK_API_KEY unless a caller passes one in,
    which tests use with a fake HTTP poster.
    """

    def __init__(
        self,
        api_key=None,
        model=None,
        poster=None,
        base_url=DEFAULT_BASE_URL,
        timeout=REQUEST_TIMEOUT_S,
        environ=None,
    ):
        self.api_key = read_api_key(environ) if api_key is None else (api_key or "").strip()
        self.model = read_model(environ) if model is None else (model or DEFAULT_MODEL)
        self.poster = poster if poster is not None else default_poster
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.history = []

    def has_api_key(self):
        return bool(self.api_key)

    def reset(self):
        """Drop this game's conversation."""
        self.history = []

    def request_messages(self):
        return [{"role": "system", "content": SYSTEM_PROMPT}, *self.history]

    def ask(self, user_text):
        """Send one user message. Returns (ok, reply_or_error).

        This call blocks, so the game UI must run it off the tkinter thread.
        """
        text = (user_text or "").strip()
        if not text:
            return False, "Type a message first."
        if not self.api_key:
            return False, MISSING_KEY_MESSAGE

        self.history.append({"role": "user", "content": text})
        payload = {
            "model": self.model,
            "messages": self.request_messages(),
            "max_tokens": MAX_TOKENS,
            "thinking": {"type": "disabled"},
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        url = f"{self.base_url}/chat/completions"

        try:
            status, body = self.poster(url, headers, payload, self.timeout)
        except Exception as exc:
            return False, self._network_error(exc)

        if status != 200:
            return False, self._http_error(status, body)

        reply = self._parse_reply(body)
        if reply is None:
            return False, (
                "Chat failed: the service returned an unexpected reply. "
                + GAME_STILL_PLAYABLE
            )
        if not reply:
            return False, (
                "Chat failed: the service returned an empty reply. "
                + GAME_STILL_PLAYABLE
            )

        self.history.append({"role": "assistant", "content": reply})
        return True, reply

    def _parse_reply(self, body):
        try:
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError):
            return None
        if content is None:
            return ""
        return str(content).strip()

    def _network_error(self, exc):
        reason = str(exc).strip() or exc.__class__.__name__
        reason = self._redact(reason)
        if isinstance(exc, TimeoutError) or "timed out" in reason.lower():
            return f"Chat failed: the request timed out. {GAME_STILL_PLAYABLE}"
        return f"Chat failed: network error ({reason}). {GAME_STILL_PLAYABLE}"

    def _http_error(self, status, body):
        detail = self._api_error_message(body)
        if status == 401:
            return (
                "Chat failed: the API key was rejected. "
                f"Check {API_KEY_ENV}. {GAME_STILL_PLAYABLE}"
            )
        if status == 402:
            extra = f" {detail}" if detail else ""
            return (
                "Chat failed: the DeepSeek account has insufficient balance."
                f"{extra} {GAME_STILL_PLAYABLE}"
            )
        if status == 429:
            extra = f" {detail}" if detail else ""
            return (
                "Chat failed: the service refused the request because of a "
                f"rate limit.{extra} {GAME_STILL_PLAYABLE}"
            )
        extra = f" {detail}" if detail else ""
        return (
            f"Chat failed: the service returned HTTP {status}.{extra} "
            f"{GAME_STILL_PLAYABLE}"
        )

    def _api_error_message(self, body):
        try:
            data = json.loads(body)
            message = data.get("error", {}).get("message")
        except (AttributeError, json.JSONDecodeError, TypeError):
            message = None
        if not message:
            return ""
        return self._redact(str(message).strip())

    def _redact(self, text):
        if self.api_key and self.api_key in text:
            return text.replace(self.api_key, "[redacted]")
        return text
