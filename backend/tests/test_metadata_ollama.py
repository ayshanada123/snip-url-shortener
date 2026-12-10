import io
import json

from app import metadata


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


def test_ask_ai_uses_local_ollama(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["timeout"] = timeout
        captured["body"] = json.loads(request.data.decode("utf-8"))
        response = {"message": {"content": json.dumps({
            "title": "Python Basics",
            "summary": "A beginner-friendly Python tutorial."
        })}}
        return FakeResponse(json.dumps(response).encode("utf-8"))

    monkeypatch.setenv("OLLAMA_URL", "http://localhost:11434")
    monkeypatch.setenv("OLLAMA_MODEL", "gemma3:4b")
    monkeypatch.setattr(metadata.urllib.request, "urlopen", fake_urlopen)

    page = metadata._PageParser()
    page.title = "Python Tutorial"
    page.description = "Learn Python."
    page.text = ["A tutorial for beginners."]

    assert metadata.ask_ai(page) == (
        "Python Basics",
        "A beginner-friendly Python tutorial."
    )
    assert captured["url"] == "http://localhost:11434/api/chat"
    assert captured["body"]["model"] == "gemma3:4b"
    assert captured["body"]["stream"] is False
    assert captured["timeout"] == 12
