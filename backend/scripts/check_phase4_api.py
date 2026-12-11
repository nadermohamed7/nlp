"""Actual loopback HTTP checks with installed models; never pulls/stops Ollama or models."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, build_opener, ProxyHandler

ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def call(base, path, *, payload=None, raw=None, method=None, headers=None):
    data = raw if raw is not None else (None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8"))
    req = Request(base + path, data=data, method=method,
                  headers={"Content-Type": "application/json", **(headers or {})})
    begin = time.perf_counter()
    try:
        response = build_opener(ProxyHandler({})).open(req, timeout=180)
    except HTTPError as exc:
        response = exc
    with response:
        content = response.read().decode("utf-8")
        try:
            body = json.loads(content)
        except ValueError:
            body = content
        return {"http_status": response.status, "seconds": time.perf_counter() - begin,
                "headers": dict(response.headers), "body": body}


class LocalServer:
    def __init__(self, log_path, *, unavailable=False):
        self.port = free_port()
        self.base = f"http://127.0.0.1:{self.port}"
        self.log_path, self.unavailable = log_path, unavailable

    def __enter__(self):
        env = {**os.environ, "RAG_PROVIDER": "ollama", "RAG_EMBEDDING_MODEL": "bge-m3",
               "RAG_CHAT_MODEL": "qwen2.5:1.5b", "OLLAMA_BASE_URL": "http://127.0.0.1:11434"}
        if self.unavailable:
            env.update(OLLAMA_BASE_URL=f"http://127.0.0.1:{free_port()}", RAG_TIMEOUT="2")
        self.log = self.log_path.open("x", encoding="utf-8")
        self.process = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "backend.main:app", "--host", "127.0.0.1",
             "--port", str(self.port), "--workers", "1", "--log-level", "warning"],
            cwd=ROOT, env=env, stdout=self.log, stderr=subprocess.STDOUT,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        begin = time.perf_counter()
        try:
            while time.perf_counter() - begin < 60:
                if self.process.poll() is not None:
                    raise RuntimeError("Test API failed startup; inspect " + str(self.log_path))
                try:
                    self.initial_health = call(self.base, "/health")
                    self.startup_seconds = time.perf_counter() - begin
                    return self
                except (URLError, OSError):
                    time.sleep(0.1)
            raise RuntimeError("API startup timed out")
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *args):
        if self.process.poll() is None:
            # Signal only the ASGI child we created. Do not touch an existing server/Ollama.
            if os.name == "nt":
                # Windows venv executables can be redirector parents; include their ASGI child.
                subprocess.run(["taskkill", "/PID", str(self.process.pid), "/T", "/F"],
                               capture_output=True, timeout=10,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            else:
                self.process.terminate()
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=10)
        self.log.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new output path")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    report = {"run_at": datetime.now(timezone.utc).isoformat(), "kind": "fictional_demo_live_api_checks",
              "models": {"embedding": "bge-m3", "chat": "qwen2.5:1.5b"}, "cases": {}}
    cases = report["cases"]
    supported_question = "التوصيل العادي بكام وبيوصل في قد إيه؟"
    with LocalServer(args.output.with_suffix(".healthy.log")) as server:
        report["startup_seconds"] = server.startup_seconds
        cases["health_ready"] = {**server.initial_health,
            "passed": server.initial_health["http_status"] == 200 and server.initial_health["body"]["rag_ready"] is True}
        cases["supported"] = call(server.base, "/api/chat", payload={"question": supported_question})
        body = cases["supported"]["body"]
        cases["supported"]["passed"] = (cases["supported"]["http_status"] == 200 and body["abstained"] is False
            and {"demo-kb-004"} <= set(body["retrieved_ids"]) and "20 جنيه" in body["answer"] and "60 دقيقة" in body["answer"]
            and body["mock"] is True and bool(body["notice"]) and body["notice"] not in body["answer"])
        cases["unsupported"] = call(server.base, "/api/chat", payload={"question": "الأوردر رقم 654 المندوب بتاعه فين دلوقتي بالظبط؟"})
        body = cases["unsupported"]["body"]
        cases["unsupported"]["passed"] = (cases["unsupported"]["http_status"] == 200 and body["abstained"] is True
            and not body["retrieved_ids"] and bool(body["notice"]) and body["notice"] not in body["answer"]
            and not body["reason"].startswith("pipeline_unavailable:"))
        cases["malformed_json"] = call(server.base, "/api/chat", raw=b'{"question":')
        cases["empty_question"] = call(server.base, "/api/chat", payload={"question": " \n\t"})
        cases["overlong_question"] = call(server.base, "/api/chat", payload={"question": "x" * 2001})
        for name in ("malformed_json", "empty_question", "overlong_question"):
            cases[name]["passed"] = cases[name]["http_status"] == 422 and cases[name]["body"]["mock"] is True
        for name, origin, allowed in (("cors_allowed", "http://localhost:3000", True),
                                      ("cors_denied", "https://example.com", False)):
            cases[name] = call(server.base, "/api/chat", method="OPTIONS", headers={
                "Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "Content-Type"})
            allow_origin = next((v for k, v in cases[name]["headers"].items() if k.lower() == "access-control-allow-origin"), None)
            cases[name]["passed"] = (cases[name]["http_status"] == (200 if allowed else 400)
                                      and allow_origin == (origin if allowed else None))
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(call, server.base, "/api/chat", payload={"question": supported_question}) for _ in range(2)]
            busy = None
            for _ in range(20):
                sample = call(server.base, "/health")
                if sample["body"].get("busy"):
                    busy = sample
                    break
                time.sleep(0.05)
            responses = [future.result(timeout=180) for future in futures]
        cases["concurrent_requests"] = {"responses": responses, "busy_health": busy,
            "passed": all(r["http_status"] == 200 and not r["body"]["abstained"] for r in responses)
                      and busy is not None and busy["body"]["api_running"] and not busy["body"]["rag_ready"]}
        cases["health_after"] = call(server.base, "/health")
        first_index = server.initial_health["body"]["index"]
        last_index = cases["health_after"]["body"]["index"]
        cases["health_after"]["passed"] = (cases["health_after"]["body"]["rag_ready"]
            and first_index.get("collection") == last_index.get("collection")
            and first_index.get("fully_validated_at") == last_index.get("fully_validated_at"))
    # A different local closed port simulates unavailability without stopping the user's Ollama.
    with LocalServer(args.output.with_suffix(".unavailable.log"), unavailable=True) as server:
        cases["ollama_unavailable_health"] = server.initial_health
        health = server.initial_health["body"]
        cases["ollama_unavailable_health"]["passed"] = health["api_running"] and not health["rag_ready"] and not health["ollama"]["reachable"]
        cases["ollama_unavailable_chat"] = call(server.base, "/api/chat", payload={"question": supported_question})
        body = cases["ollama_unavailable_chat"]["body"]
        cases["ollama_unavailable_chat"]["passed"] = (cases["ollama_unavailable_chat"]["http_status"] == 200
            and body["abstained"] and body["reason"].startswith("pipeline_unavailable:")
            and body["mock"] and bool(body["notice"]) and body["notice"] not in body["answer"])
    report["passed"] = sum(bool(case["passed"]) for case in cases.values())
    report["total"] = len(cases)
    report["note"] = "Actual loopback HTTP with installed local models; synthetic policies only. Fault injection changed only the test server's loopback URL. Test ASGI children were stopped; Ollama was left running."
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"passed": report["passed"], "total": report["total"], "output": str(args.output),
                      "seconds": {name: round(case["seconds"], 4) for name, case in cases.items() if "seconds" in case}}, indent=2))
    return 0 if report["passed"] == report["total"] else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
