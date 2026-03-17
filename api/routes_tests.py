"""
routes_tests.py — GET/POST /api/tests
Lance les tests via subprocess, stream SSE.
"""
import asyncio
import json
import subprocess
import time
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

router = APIRouter()

# État en mémoire des derniers résultats
_last_results: dict = {}

KNOWN_TESTS = ["llm", "stt", "tts", "tools"]


@router.get("/api/tests")
async def get_tests():
    tests = []
    for name in KNOWN_TESTS:
        if name in _last_results:
            tests.append(_last_results[name])
        else:
            tests.append({
                "name": name,
                "status": "idle",
                "duration_ms": 0,
                "message": "Pas encore lancé",
            })
    return {"tests": tests}


async def _run_test_stream(test_names: list):
    for name in test_names:
        start = time.time()
        try:
            result = subprocess.run(
                ["python", "-m", "pytest", f"tests/test_{name}.py", "-v", "--tb=short", "--no-header"],
                capture_output=True,
                text=True,
                timeout=60,
            )
            duration_ms = int((time.time() - start) * 1000)
            status = "ok" if result.returncode == 0 else "fail"
            output = result.stdout + result.stderr
            message = output.strip().split("\n")[-1] if output.strip() else ("Succès" if status == "ok" else "Échec")
        except subprocess.TimeoutExpired:
            duration_ms = 60000
            status = "fail"
            message = "Timeout (60s)"
        except Exception as e:
            duration_ms = int((time.time() - start) * 1000)
            status = "fail"
            message = str(e)

        entry = {
            "test": name,
            "name": name,
            "status": status,
            "duration_ms": duration_ms,
            "message": message,
        }
        _last_results[name] = entry
        yield f"data: {json.dumps(entry)}\n\n"
        await asyncio.sleep(0.05)

    yield "data: {\"done\": true}\n\n"


@router.post("/api/tests/run")
async def run_all_tests():
    return StreamingResponse(
        _run_test_stream(KNOWN_TESTS),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/api/tests/run/{test_name}")
async def run_one_test(test_name: str):
    if test_name not in KNOWN_TESTS:
        return StreamingResponse(
            iter([f"data: {{\"error\": \"Test inconnu: {test_name}\"}}\n\n"]),
            media_type="text/event-stream",
        )
    return StreamingResponse(
        _run_test_stream([test_name]),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
