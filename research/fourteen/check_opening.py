"""Exercise the opening ceiling and replay fresh paired studies without a provider."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from provider import InvalidModelReply
from research.fourteen.replay import replay
from research.fourteen.run import study


def fake(prompt, *, attempts):
    assert attempts == 1
    if "Keep the answer brief" not in prompt[0]["content"]:
        raise InvalidModelReply("truncated", {"completion_tokens": 4000})
    obs = json.loads(prompt[1]["content"])
    return {"move": "preview", "text": obs["inherited"]}, {"completion_tokens": 15,
            "completion_tokens_details": {"reasoning_tokens": 0}}


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        root = Path(temp)
        data = study(root, 24, ask=fake)
        assert len(data["attempts"]) == len(list(root.glob("*.call"))) == 24
        assert all(v["events"][0]["consult"] for v in data["visits"])
        assert sum(a.get("reasoning_tokens") == 0 for a in data["attempts"].values()) == 12
        replay(root, opening=True)

    with TemporaryDirectory() as temp:
        root = Path(temp) / "fourteen-improved"
        root.mkdir()
        study(root, 192, ask=lambda *args, **kwargs: ({"move": "leave"}, {}))
        replay(root, improved=True)
