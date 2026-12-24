"""In-game Tetris chat using DeepSeek or ECNU Chat Completions HTTP APIs."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request

PROVIDER_DEEPSEEK = "deepseek"
PROVIDER_ECNU = "ecnu"
DEFAULT_PROVIDER = PROVIDER_DEEPSEEK

API_KEY_ENV = "DEEPSEEK_API_KEY"
MODEL_ENV = "DEEPSEEK_MODEL"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_BASE_URL = "https://api.deepseek.com"

ECNU_API_KEY_ENV = "ECNU_OPENAI_API_KEY"
ECNU_MODEL_ENV = "ECNU_MODEL"
ECNU_DEFAULT_MODEL = "ecnu-plus"
ECNU_BASE_URL = "https://chat.ecnu.edu.cn/open/api/v1"

REQUEST_TIMEOUT_S = 30
MAX_TOKENS = 400

SYSTEM_PROMPT = (
    "You are a helpful assistant in a Tetris game window. "
    "Keep answers short so the player can keep playing. "
    "Reply in the same language the player uses."
)

GAME_STILL_PLAYABLE = "The game can still be played."

PROVIDERS = {
    PROVIDER_DEEPSEEK: {
        "label": "DeepSeek",
        "api_key_env": API_KEY_ENV,
        "model_env": MODEL_ENV,
        "default_model": DEFAULT_MODEL,
        "base_url": DEFAULT_BASE_URL,
    },
    PROVIDER_ECNU: {
        "label": "ECNU",
        "api_key_env": ECNU_API_KEY_ENV,
        "model_env": ECNU_MODEL_ENV,
        "default_model": ECNU_DEFAULT_MODEL,
        "base_url": ECNU_BASE_URL,
    },
}


def normalize_provider(provider):
    """Return a known provider id, defaulting to DeepSeek."""
    value = (provider or "").strip().lower()
    if value in PROVIDERS:
        return value
    return DEFAULT_PROVIDER


def provider_spec(provider):
    return PROVIDERS[normalize_provider(provider)]


def missing_key_message(provider=DEFAULT_PROVIDER):
    spec = provider_spec(provider)
    return (
        f"Chat is unavailable: {spec['api_key_env']} is not set. "
        "The game can still be played. "
        "See games/tetris/README.md for how to add a key."
    )


MISSING_KEY_MESSAGE = missing_key_message(PROVIDER_DEEPSEEK)
ECNU_MISSING_KEY_MESSAGE = missing_key_message(PROVIDER_ECNU)


def read_api_key(environ=None, provider=DEFAULT_PROVIDER):
    """Return the selected provider's API key from the environment, or an empty string."""
    source = os.environ if environ is None else environ
    env_name = provider_spec(provider)["api_key_env"]
    return (source.get(env_name) or "").strip()


def read_model(environ=None, provider=DEFAULT_PROVIDER):
    """Return the model name for the selected provider."""
    source = os.environ if environ is None else environ
    spec = provider_spec(provider)
    return (source.get(spec["model_env"]) or "").strip() or spec["default_model"]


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
    """One game's chat history and requests to the selected provider.

    The API key is read from the selected provider's environment variable
    unless a caller passes one in, which tests use with a fake HTTP poster.
    """

    def __init__(
        self,
        api_key=None,
        model=None,
        poster=None,
        base_url=None,
        timeout=REQUEST_TIMEOUT_S,
        environ=None,
        provider=DEFAULT_PROVIDER,
    ):
        self.environ = environ
        self.provider = normalize_provider(provider)
        self._explicit_api_key = api_key is not None
        self._explicit_model = model is not None
        self._explicit_base_url = base_url is not None
        spec = provider_spec(self.provider)
        self.api_key = (
            read_api_key(environ, self.provider)
            if api_key is None
            else (api_key or "").strip()
        )
        self.model = (
            read_model(environ, self.provider) if model is None else (model or spec["default_model"])
        )
        self.poster = poster if poster is not None else default_poster
        chosen_base = spec["base_url"] if base_url is None else base_url
        self.base_url = chosen_base.rstrip("/")
        self.timeout = timeout
        self.history = []

    @property
    def api_key_env(self):
        return provider_spec(self.provider)["api_key_env"]

    @property
    def provider_label(self):
        return provider_spec(self.provider)["label"]

    def missing_key_message(self):
        return missing_key_message(self.provider)

    def has_api_key(self):
        return bool(self.api_key)

    def set_provider(self, provider):
        """Switch providers, re-read that provider's key, and drop this conversation."""
        self.provider = normalize_provider(provider)
        spec = provider_spec(self.provider)
        if not self._explicit_api_key:
            self.api_key = read_api_key(self.environ, self.provider)
        if not self._explicit_model:
            self.model = read_model(self.environ, self.provider)
        if not self._explicit_base_url:
            self.base_url = spec["base_url"].rstrip("/")
        self.reset()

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
            return False, self.missing_key_message()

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
                f"Check {self.api_key_env}. {GAME_STILL_PLAYABLE}"
            )
        if status == 402:
            extra = f" {detail}" if detail else ""
            return (
                f"Chat failed: the {self.provider_label} account has insufficient balance."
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
