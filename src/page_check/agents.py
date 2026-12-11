import os
import re
import subprocess
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

AGENT_TIMEOUT = 3600
NO_NESTED_ENV = "POLYTYPST_NO_NESTED_AGENTS"
FATAL_LOG_PATTERNS = (
    re.compile(r"No API key", re.IGNORECASE),
    re.compile(r"\b(?:HTTP/?\d?(?:\.\d)?\s+|status\s+|error\s+)?429\b"),
    re.compile(r"RESOURCE_EXHAUSTED"),
    re.compile(r"User location is not supported", re.IGNORECASE),
)

type Runner = Callable[[str, str, str, Path], int]


@dataclass(frozen=True)
class Job:
    prompt: str
    log: Path


def fatal_log_error(log: Path) -> str | None:
    """The first fatal API/auth/quota line in `log`, or None."""
    if not log.exists():
        return None
    for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
        if any(pattern.search(line) for pattern in FATAL_LOG_PATTERNS):
            return line.strip()
    return None


def omp(runbook: str, prompt: str, model: str, log: Path) -> int:
    if os.environ.get(NO_NESTED_ENV):
        log.parent.mkdir(parents=True, exist_ok=True)
        log.write_text(f"refused: {NO_NESTED_ENV} is set; do not start nested omp agents\n", encoding="utf-8")
        return 2
    log.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["omp", "-p", "--no-session", "--model", model]
    if "\n" not in runbook and Path(runbook).is_file():
        cmd.extend([f"@{runbook}", prompt])
    else:
        cmd.append(f"{runbook}\n\n{prompt}")
    with log.open("w", encoding="utf-8") as out:
        code = subprocess.run(
            cmd,
            stdout=out, stderr=subprocess.STDOUT, timeout=AGENT_TIMEOUT, check=False,
        ).returncode
    if code == 0 and fatal_log_error(log):
        return 1
    return code


def run_agents(
    runbook: str, jobs: Sequence[Job], model: str, parallel: int, runner: Runner = omp
) -> Iterator[tuple[Job, int]]:
    with ThreadPoolExecutor(parallel) as pool:
        yield from pool.map(lambda job: (job, runner(runbook, job.prompt, model, job.log)), jobs)
