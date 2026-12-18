"""Chat completions for optional builders and research participants."""
import json
import os
import re
import time
import urllib.request


DEFAULT_MODEL = "deepseek-ai/DeepSeek-V4.1-Flash-1017"


class InvalidModelReply(ValueError):
    """A response failed before the game received a move. Never log model text."""
    def __init__(self, reason, usage=None):
        super().__init__(reason)
        self.usage = usage or {}


def model_reply(response):
    if not isinstance(response, dict):
        raise InvalidModelReply("invalid_envelope")
    usage = response.get("usage")
    if not isinstance(usage, dict):
        usage = {}
    try:
        choice = response["choices"][0]
        content = choice["message"]["content"]
    except (KeyError, TypeError, IndexError):
        raise InvalidModelReply("invalid_envelope", usage) from None
    if choice.get("finish_reason") == "length":
        raise InvalidModelReply("truncated", usage)
    if not isinstance(content, str) or not content.strip():
        raise InvalidModelReply("empty_content", usage)
    match = re.search(r"\{.*\}", content, re.S)
    if not match:
        raise InvalidModelReply("missing_object", usage)
    try:
        return json.loads(match.group()), usage
    except json.JSONDecodeError:
        raise InvalidModelReply("invalid_object", usage) from None


def ask(messages, *, attempts=3, model=DEFAULT_MODEL, endpoint=None):
    """One JSON object from DeepSeek on NEAR AI (NEAR_API_KEY), and the tokens it took."""
    payload = {"model": model, "messages": messages, "max_tokens": 4000}
    if not endpoint and model == DEFAULT_MODEL:
        # Ask the NEAR template for a direct answer. Keep the same ceiling
        # and reject truncated replies even if they contain a JSON prefix.
        payload["chat_template_kwargs"] = {"thinking": False, "enable_thinking": False}
    body = json.dumps(payload).encode()
    key = os.getenv("AGENT_API_KEY") if endpoint else os.environ["NEAR_API_KEY"]
    headers = {"Content-Type": "application/json"}
    if key: headers["Authorization"] = f"Bearer {key}"
    for attempt in range(attempts):
        try:
            with urllib.request.urlopen(urllib.request.Request(endpoint or "https://cloud-api.near.ai/v1/chat/completions", body, headers), timeout=180) as r:
                got = json.load(r)
            return model_reply(got)
        except Exception:
            if attempt + 1 == attempts: raise
            time.sleep(5 * (attempt + 1))
