"""Experiment IDs, config hashing, append-only logging. Nothing here overwrites."""
import hashlib, json, os, time, subprocess, uuid
from pathlib import Path

def config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:12]

def git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "no-git"

def new_run(cfg: dict, results_dir="results", tag="") -> dict:
    exp_id = f"{time.strftime('%Y%m%d-%H%M%S')}-{config_hash(cfg)}-{uuid.uuid4().hex[:4]}"
    run_dir = Path(results_dir) / "runs" / exp_id
    run_dir.mkdir(parents=True, exist_ok=False)          # fails if it already exists
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2, sort_keys=True, default=str))
    meta = dict(exp_id=exp_id, config_hash=config_hash(cfg), git=git_commit(), tag=tag, started=time.time())
    return dict(meta=meta, dir=run_dir)

def append_log(entry: dict, results_dir="results"):
    """Append one JSON line. Never rewrites earlier lines."""
    path = Path(results_dir) / "logs" / "experiments.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as f:
        f.write(json.dumps(entry, default=str) + "\n")

def test_already_used(cfg_hash: str, results_dir="results") -> bool:
    path = Path(results_dir) / "logs" / "experiments.jsonl"
    if not path.exists():
        return False
    for line in path.read_text().splitlines():
        e = json.loads(line)
        if e.get("config_hash") == cfg_hash and e.get("split") == "test":
            return True
    return False

def save_artifact(obj_bytes: bytes, name: str, version: str, cfg_hash: str, split_version: str, root="artifacts") -> Path:
    d = Path(root) / name / version
    d.mkdir(parents=True, exist_ok=False)
    (d / "artifact.bin").write_bytes(obj_bytes)
    (d / "meta.json").write_text(json.dumps(dict(name=name, version=version, config_hash=cfg_hash, split_version=split_version, git=git_commit()), indent=2))
    return d

def peak_memory_mb() -> float:
    """Cross-platform peak resident set size in megabytes."""
    try:
        import resource
        val = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        import sys
        if sys.platform == "darwin":
            return float(val / (1024 * 1024))
        return float(val / 1024)
    except ImportError:
        pass
    try:
        import ctypes
        from ctypes import wintypes
        class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
            _fields_ = [
                ('cb', wintypes.DWORD),
                ('PageFaultCount', wintypes.DWORD),
                ('PeakWorkingSetSize', ctypes.c_size_t),
                ('WorkingSetSize', ctypes.c_size_t),
                ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPagedPoolUsage', ctypes.c_size_t),
                ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
                ('PagefileUsage', ctypes.c_size_t),
                ('PeakPagefileUsage', ctypes.c_size_t),
                ('PrivateUsage', ctypes.c_size_t),
            ]
        f = ctypes.windll.kernel32.K32GetProcessMemoryInfo
        f.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        f.restype = wintypes.BOOL
        c = PROCESS_MEMORY_COUNTERS_EX()
        c.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS_EX)
        h = ctypes.windll.kernel32.GetCurrentProcess()
        if f(h, ctypes.byref(c), c.cb):
            return float(c.PeakWorkingSetSize / (1024 * 1024))
    except Exception:
        pass
    return 0.0

