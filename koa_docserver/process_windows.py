"""Prevent transient console windows for local background subprocesses."""
import os
import subprocess


def quiet_process_kwargs():
    # CREATE_NO_WINDOW does not change pipes, exit codes, or shell semantics.
    # Do not use Windows-only flags on POSIX.
    return {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
