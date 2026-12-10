"""Observe this machine's local model latency/residency; no simultaneous-model assumption."""
import argparse
import ctypes
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from backend.rag.config import Config
from backend.rag.ollama import Ollama


def snapshot(client):
    result = {"at": datetime.now(timezone.utc).isoformat(), "models": []}
    try:
        result["models"] = [{k: row.get(k) for k in ("name", "size", "size_vram", "context_length")}
                            for row in client.request("/api/ps").get("models", [])]
        proc = subprocess.run(["nvidia-smi", "--query-gpu=memory.total,memory.used,memory.free", "--format=csv,noheader,nounits"],
                              capture_output=True, text=True, timeout=5,
                              creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if proc.returncode == 0:
            total, used, free = [int(x.strip()) for x in proc.stdout.strip().split(",")]
            result["gpu_mib"] = {"total": total, "used": used, "free": free}
        if os.name == "nt":
            class Memory(ctypes.Structure):
                _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
                    (key, ctypes.c_ulonglong) for key in
                    ("physical_total", "physical_free", "page_total", "page_free", "virtual_total", "virtual_free", "extended_free")]
            memory = Memory()
            memory.length = ctypes.sizeof(memory)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
                result["system_ram_bytes"] = {"total": memory.physical_total, "available": memory.physical_free}
    except Exception as exc:
        result["sampling_error"] = type(exc).__name__
    return result


def measure(client, operation, model, call):
    observations, done = [], threading.Event()
    def monitor():
        observer = Ollama(client.base_url, timeout=5)
        while not done.is_set():
            observations.append(snapshot(observer))
            done.wait(0.25)
    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    begin = time.perf_counter()
    try:
        value = call()
        result = {"status": "passed", "wall_seconds": time.perf_counter() - begin,
                  "result": value, "api_metrics": client.metrics[-1] if client.metrics else None}
    except Exception as exc:
        result = {"status": "failed", "wall_seconds": time.perf_counter() - begin,
                  "error": f"{type(exc).__name__}: {exc}"}
    finally:
        done.set()
        thread.join(timeout=10)
    result.update(operation=operation, model=model, samples=observations, after=snapshot(client))
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Choose a new report path")
    config = Config.from_env()
    client = Ollama(config.ollama_url, config.timeout)
    installed = client.models()
    for model in (config.embedding_model, config.chat_model):
        client.model_identity(model)
    report = {"kind": "fictional_demo_model_benchmark", "run_at": datetime.now(timezone.utc).isoformat(),
              "installed_models": installed, "disk_before": shutil.disk_usage(ROOT)._asdict(),
              "baseline": snapshot(client), "runs": [], "residency_probes": [],
              "note": "Two serialized adapter calls per model with keep_alive=0. Separate short keep-alive probes observe residency; polling is a sampled lower bound on peak memory. No simultaneous residency required."}
    for attempt in range(2):
        report["runs"].append(measure(client, "embed", config.embedding_model,
            lambda: {"dimensions": len(client.embed(["اختبار طلب أكل تجريبي.", "اختبار استرداد تجريبي."], config.embedding_model)[0])}))
    for attempt in range(2):
        report["runs"].append(measure(client, "chat", config.chat_model,
            lambda: {"reply": client.chat([{"role": "user", "content": "قول أهلاً في جملة قصيرة بالمصري، من غير أي سياسات أو معلومات شركة."}], config.chat_model)}))
    executable = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Ollama/ollama.exe"
    for operation, model in (("embed", config.embedding_model), ("chat", config.chat_model)):
        try:
            payload = {"model": model, "keep_alive": "3s"}
            if operation == "embed":
                payload.update(input="اختبار إقامة الموديل في الذاكرة.", truncate=False)
            else:
                payload.update(messages=[{"role": "user", "content": "أهلاً"}], stream=False,
                               options={"num_ctx": 4096, "num_predict": 16})
                if model.startswith("qwen3"):
                    payload["think"] = False
            client.request("/api/" + operation, payload)
            probe = {"model": model, "operation": operation, "resident": snapshot(client)}
        except Exception as exc:
            probe = {"model": model, "status": "failed", "error": str(exc)}
        finally:
            stopped = subprocess.run([str(executable), "stop", model], capture_output=True, text=True, timeout=15,
                                     creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            probe["stop_returncode"] = stopped.returncode
            probe["after_stop"] = snapshot(client)
        report["residency_probes"].append(probe)
    report["disk_after"] = shutil.disk_usage(ROOT)._asdict()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"output": str(args.output), "runs": [{k: r[k] for k in ("operation", "model", "status", "wall_seconds")} for r in report["runs"]]}, indent=2))
    return 0 if all(r["status"] == "passed" for r in report["runs"]) else 2


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
