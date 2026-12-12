"""Run from the workspace root: python -m backend.rag.cli --help."""
import argparse
from dataclasses import replace
import importlib.metadata
import json
from pathlib import Path
import sys

from ..api_runtime import RagRuntime
from .config import BACKEND, Config
from .evaluation import evaluate
from .ingestion import load_corpus
from .ollama import Ollama, ProviderError
from .retrieval import Retriever


def main(argv=None):
    parser = argparse.ArgumentParser(description="Phase 2/3 offline retrieval and local-model tools")
    parser.add_argument("--output", type=Path, help="Save JSON to a new file; existing files are never overwritten")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("audit", help="Validate and list ingestion exclusions without contacting a model")
    sub.add_parser("index", help="Index approved passages only")
    for command in ("retrieve", "ask"):
        sub.add_parser(command).add_argument("question")
    sub.add_parser("doctor", help="Check installed dependencies, server, and recommended models")
    ev = sub.add_parser("evaluate")
    ev.add_argument("--eval", type=Path, default=BACKEND / "data/calibration_facts.json")
    smoke = sub.add_parser("smoke", help="Explicit model transport test, not policy or dialect evaluation")
    smoke.add_argument("--embedding-model")
    smoke.add_argument("--chat-model")
    args = parser.parse_args(argv)
    if args.output and args.output.exists():
        parser.error("Output already exists; choose a new path")
    code = 0
    try:
        config = Config.from_env()
        corpus = load_corpus(config.kb_path)
        ollama = Ollama(config.ollama_url, config.timeout)
        retriever = Retriever(corpus, config, ollama)
        if args.command == "audit":
            result = {"approved_passages": len(corpus.passages),
                      "verified_passages": 0 if corpus.is_mock else len(corpus.passages),
                      "approved_demo_passages": len(corpus.passages) if corpus.is_mock else 0,
                      "data_kind": "fictional_demo" if corpus.is_mock else "reviewed_sources", "excluded": corpus.excluded,
                      "corpus_fingerprint": corpus.fingerprint}
        elif args.command == "index":
            result = retriever.build()
        elif args.command == "retrieve":
            result = {"question": args.question, "passages": retriever.retrieve(args.question)}
        elif args.command == "ask":
            result = RagRuntime(config).chat(args.question)
        elif args.command == "evaluate":
            runtime = RagRuntime(config)
            result = evaluate(args.eval, runtime.retriever, runtime.config, runtime.client, runtime=runtime)
        elif args.command == "doctor":
            try:
                chroma = importlib.metadata.version("chromadb")
            except importlib.metadata.PackageNotFoundError:
                chroma = None
            models = ollama.models()
            missing = []
            for model in (config.embedding_model,):
                try:
                    ollama.model_identity(model)
                except ProviderError:
                    missing.append(model)
            result = {"chromadb_version": chroma, "installed_models": [m["name"] for m in models],
                      "missing_models": missing, "approved_passages": len(corpus.passages),
                      "verified_passages": 0 if corpus.is_mock else len(corpus.passages), "mock": corpus.is_mock,
                      "provider": config.provider, "ready": bool(chroma and not missing and corpus.passages),
                      "note": "No downloads or provider activation performed"}
            code = 0 if result["ready"] else 2
        else:
            config = replace(config, embedding_model=args.embedding_model or config.embedding_model,
                             chat_model=args.chat_model or config.chat_model)
            ollama.model_identity(config.embedding_model)
            ollama.model_identity(config.chat_model)
            vectors = ollama.embed(["اختبار تقني لتوصيل المكونات"], config.embedding_model)
            response = ollama.chat([{"role": "user", "content": "قول أهلاً في جملة قصيرة بالمصري."}], config.chat_model)
            result = {"status": "transport_smoke_only", "embedding_model": config.embedding_model,
                      "chat_model": config.chat_model, "embedding_dimensions": len(vectors[0]),
                      "response": response, "policy_accuracy_tested": False, "dialect_quality_tested": False}
    except (ValueError, RuntimeError, OSError, ImportError, KeyError) as exc:
        result, code = {"status": "blocked", "error_type": type(exc).__name__, "message": str(exc)}, 2
    rendered = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(rendered)
    print(rendered, end="")
    return code


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
