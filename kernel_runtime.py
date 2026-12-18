"""The one Bonfires runtime used for gameplay and Chronicle queries."""
from importlib.metadata import PackageNotFoundError, version
import os
from pathlib import Path
import time

# Check before importing the runtime or opening a save. Local images can outlive a build.
try:
    KERNEL_VERSION = version("memory-kernel")
except PackageNotFoundError:
    raise RuntimeError("Spark Forest requires Bonfires Memory Kernel 2.4.0. The package is missing.") from None
if KERNEL_VERSION != "2.4.0":
    raise RuntimeError(f"Spark Forest requires Bonfires Memory Kernel 2.4.0. Found {KERNEL_VERSION}.")

from memory_kernel.runtime import ops_memory
from memory_kernel.pipeline import engine as pipeline
from memory_kernel.runtime.engine import RuntimeEngine, runtime_binary

__all__ = ["KERNEL_VERSION", "ops_memory", "start_engine"]


def _rosetta_child(pid, binary):
    """Identify the pinned FCG child under Docker Desktop on Apple Silicon.

    Rosetta exposes a translator outside the container as /proc/PID/exe. Verify
    the executable mapping of the guest binary as well as the launch arguments.
    The kernel still checks the binary digest, path, parent and user.
    """
    proc = Path("/proc") / str(pid)
    try:
        if os.readlink(proc / "exe") != "/run/rosetta/rosetta":
            return None
        stat = (proc / "stat").read_text().rsplit(")", 1)[1].split()
        parent, uid = int(stat[1]), proc.stat().st_uid
        if parent != os.getpid() or uid != os.getuid():
            return None
        argv = [os.fsdecode(s) for s in (proc / "cmdline").read_bytes().split(b"\0") if s]
        if not argv or argv[0] != str(binary):
            return None
        for line in (proc / "maps").read_text().splitlines():
            parts = line.split(None, 5)
            if len(parts) == 6 and "x" in parts[1] and parts[5] == str(binary):
                return dict(pid=pid, ppid=parent, uid=uid, exe=str(binary), argv=argv, start_ticks=stat[19])
    except (OSError, IndexError, ValueError):
        return None
    return None


def start_engine(output):
    engine = RuntimeEngine(9781, out=output, request_timeout=15.0)
    binary = runtime_binary(engine.data_dir)
    native = pipeline.proc_identity

    def identify(pid):
        # During launch, argv and the executable mapping can appear at
        # different times. Retry the full check only while identity is absent.
        for _ in range(100):
            found = native(pid)
            if found is not None or binary is None:
                return found
            translated = _rosetta_child(pid, binary)
            if translated is not None:
                return translated
            time.sleep(.01)
        return None

    # Only the launch of our own engine needs the compatibility lookup.
    pipeline.proc_identity = identify
    try:
        engine.start()
    finally:
        pipeline.proc_identity = native
    return engine
