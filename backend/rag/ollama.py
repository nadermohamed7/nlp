"""Local native API only. Never pulls models, calls cloud, or uses credentials."""
import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler


class ProviderError(RuntimeError):
    pass


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ProviderError("Ollama redirects are disabled")


class Ollama:
    def __init__(self, base_url="http://127.0.0.1:11434", timeout=120):
        url = urlsplit(base_url)
        if (url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"}
                or url.username or url.password or url.path not in {"", "/"} or url.query or url.fragment):
            raise ValueError("Ollama URL must be a local HTTP origin")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
        self.metrics = []

    def record_metrics(self, response, operation, model):
        self.metrics.append({"operation": operation, "model": model,
                             **{key.replace("_duration", "_seconds"): response[key] / 1e9
                                for key in ("total_duration", "load_duration", "prompt_eval_duration", "eval_duration")
                                if isinstance(response.get(key), (int, float))},
                             **{key: response[key] for key in ("prompt_eval_count", "eval_count") if key in response}})

    def request(self, endpoint, payload=None):
        request = Request(self.base_url + endpoint,
                          data=None if payload is None else json.dumps(payload).encode("utf-8"),
                          headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(request, timeout=self.timeout) as response:
                return json.load(response)
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            raise ProviderError(f"Local Ollama request failed ({type(exc).__name__}); check server and installed model") from exc

    def models(self):
        return self.request("/api/tags").get("models", [])

    def model_identity(self, model):
        if ":cloud" in model.lower() or "-cloud" in model.lower():
            raise ProviderError("Cloud models are disabled")
        for entry in self.models():
            if model in {entry.get("name"), entry.get("model"), entry.get("name", "").removesuffix(":latest")}:
                details = self.request("/api/show", {"model": model})
                if details.get("remote_model") or details.get("remote_host"):
                    raise ProviderError("Remote models are disabled")
                return entry["digest"]
        raise ProviderError(f"Model {model!r} is not installed; no automatic download is permitted")

    def embed(self, texts, model):
        self.model_identity(model)
        data = self.request("/api/embed", {"model": model, "input": texts, "truncate": False, "keep_alive": "5m"})
        vectors = data.get("embeddings")
        if (not isinstance(vectors, list) or len(vectors) != len(texts) or not vectors
                or any(not isinstance(v, list) or not v for v in vectors)):
            raise ProviderError("Invalid embedding response")
        dimension = len(vectors[0])
        if any(len(v) != dimension or any(type(x) not in {int, float} or not math.isfinite(x) for x in v)
               or not any(v) for v in vectors):
            raise ProviderError("Invalid embedding dimensions or values")
        self.record_metrics(data, "embed", model)
        return vectors

    def chat(self, messages, model, *, structured=False):
        self.model_identity(model)
        messages = [dict(message) for message in messages]
        if model.startswith("qwen3"):
            # Qwen's documented soft control complements the native think flag.
            # Keep the user's text unchanged; put model controls in the system prompt.
            if messages and messages[0].get("role") == "system":
                messages[0]["content"] += "\n/no_think"
            else:
                messages.insert(0, {"role": "system", "content": "/no_think"})
        payload = {"model": model, "messages": messages, "stream": False,
                   "keep_alive": 0, "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 256}}
        if structured:
            payload["format"] = "json"
        if model.startswith("qwen3"):
            payload["think"] = False
        result = self.request("/api/chat", payload)
        content = result.get("message", {}).get("content")
        if result.get("done_reason") == "length":
            raise ProviderError("Chat output hit token limit (done_reason=length)")
        if not isinstance(content, str) or not content.strip() or result.get("done") is not True:
            raise ProviderError("Invalid or incomplete chat response")
        self.record_metrics(result, "chat", model)
        return content
