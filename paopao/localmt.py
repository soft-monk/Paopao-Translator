"""One private, loopback-only llama.cpp child. No prompts or screenshots on disk."""

from __future__ import annotations

import ctypes as ct
import http.client
import json
import os
import re
import secrets
import socket
import subprocess
import threading
import time
from ctypes import wintypes as wt

from .core import MT, SERVER, Cancelled, check

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _job(proc):
    """Close Windows child with parent even after a crash, when jobs are available."""
    if os.name != "nt":
        return None
    k = ct.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wt.HANDLE
    k.CreateJobObjectW.argtypes = [ct.c_void_p, wt.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD]
    k.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    k.CloseHandle.argtypes = [wt.HANDLE]
    job = k.CreateJobObjectW(None, None)
    if not job:
        return None
    # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, x64 Windows. LimitFlags offset 16.
    limits = ct.create_string_buffer(144)
    wt.DWORD.from_buffer(limits, 16).value = 0x2000
    if not k.SetInformationJobObject(
        job, 9, limits, ct.sizeof(limits)
    ) or not k.AssignProcessToJobObject(job, proc._handle):
        k.CloseHandle(job)
        return None
    return k, job


def _gpu():
    try:
        out = subprocess.run(
            [str(SERVER), "--list-devices"],
            check=False,
            capture_output=True,
            timeout=10,
            creationflags=HIDDEN,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    devices = (out.stdout + out.stderr).decode(errors="replace")
    return next(
        (d for d, name in re.findall(r"(Vulkan\d+): ([^\n]+)", devices) if "NVIDIA" in name.upper()),
        None,
    )


class LocalMT:
    def __init__(self):
        self.process = None
        self.mode = self.actual = None
        self._job = None
        self._lock = threading.Lock()
        self.port = 0
        self.key = ""
        self.ready = False
        self._gpu_name = None
        self._pending = None
        self._warm_task = None
        self._warm_stop = threading.Event()
        self._warm_attempted = False

    def prefetch(self, mode):
        """One speculative load, with no user text. Do not delay the fast path."""
        if self.ready or self._warm_attempted or self._warm_stop.is_set():
            return
        import psutil

        try:
            mem = psutil.virtual_memory()
        except (OSError, psutil.Error):
            return
        if mem.total < 12 * 1024**3 or mem.available < 4 * 1024**3:
            return
        self._warm_attempted = True
        self._warm_task = threading.Thread(
            target=self._prepare, args=(mode,), daemon=True, name="paopao-load"
        )
        self._warm_task.start()

    def _prepare(self, mode):
        try:
            self._start(mode, self._warm_stop)
            if self.actual == "gpu":
                self.complete("将以下文本翻译为简体中文：\nHello", 5, self._warm_stop)
        except (Cancelled, RuntimeError, OSError, ValueError, http.client.HTTPException):
            self._dispose()

    def interrupt(self):
        """Abort outstanding generation without blocking the Qt thread."""
        if self._warm_task and self._warm_task.is_alive() and not self._warm_stop.is_set():
            return
        conn = self._pending
        sock = conn.sock if conn is not None else None
        if sock:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass

    def close(self):
        self._warm_stop.set()
        self.interrupt()
        self._dispose()
        if self._warm_task and self._warm_task.is_alive():
            self._warm_task.join(timeout=1.0)

    def _dispose(self):
        with self._lock:
            proc, job = self.process, self._job
            self.process = self._job = None
            self.ready = False
            if proc is not None and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    proc.kill()
            if job:
                job[0].CloseHandle(job[1])

    def request(self, path, body=None, timeout=2):
        # No environment HTTP proxies and no following redirects.
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            self._pending = conn
            data = json.dumps(body, ensure_ascii=False).encode() if body else None
            conn.request(
                "POST" if data else "GET",
                path,
                data,
                {"Content-Type": "application/json", "Authorization": "Bearer " + self.key},
            )
            reply = conn.getresponse()
            content = reply.read()
            if reply.status != 200:
                raise ConnectionError(f"本机翻译引擎状态 {reply.status}")
            return json.loads(content)
        finally:
            self._pending = None
            conn.close()

    def start(self, mode, cancel):
        if self._warm_task:
            while self._warm_task.is_alive():
                check(cancel)
                self._warm_task.join(0.04)
        self._start(mode, cancel)

    def _start(self, mode, cancel):
        check(cancel)
        if self.ready and self.mode == mode and self.process and self.process.poll() is None:
            return
        self._dispose()
        if not MT.is_file() or not SERVER.is_file():
            raise FileNotFoundError("离线模型或引擎缺失，请检查 models 和 runtime 目录")
        if mode == "gpu" and self._gpu_name is None:
            self._gpu_name = _gpu() or ""
        for dev in [self._gpu_name, None] if mode == "gpu" and self._gpu_name else [None]:
            check(cancel)
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                self.port = s.getsockname()[1]
            self.key = secrets.token_hex(24)
            env = {k: v for k, v in os.environ.items() if not k.startswith(("LLAMA_", "GGML_"))}
            env.update(LLAMA_API_KEY=self.key, OMP_NUM_THREADS="4")
            args = [
                str(SERVER),
                "-m",
                str(MT),
                "--offline",
                "--host",
                "127.0.0.1",
                "--port",
                str(self.port),
                "--no-webui",
                "--no-slots",
                "--log-disable",
                "--parallel",
                "1",
                "-t",
                "4",
                "-tb",
                "5",
                "-c",
                "2048",
                "-b",
                "512",
                "--device",
                dev or "none",
                "-ngl",
                "all" if dev else "0",
                "--cache-ram",
                "0",
                "--no-warmup",
                "--fit",
                "off",
            ]
            if dev:
                # The 1650 produced multi-second latency spikes with short,
                # partially cached prompts. Cache finished translations only.
                args += ["--no-cache-prompt"]
            try:
                with self._lock:
                    check(cancel)
                    proc = self.process = subprocess.Popen(
                        args,
                        cwd=SERVER.parent,
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        env=env,
                        creationflags=HIDDEN,
                    )
                    self._job = _job(proc)
                until = time.monotonic() + 65
                while time.monotonic() < until and proc.poll() is None:
                    check(cancel)
                    try:
                        if self.request("/health", timeout=0.6).get("status") == "ok":
                            self.mode, self.actual = mode, "gpu" if dev else "cpu"
                            self.ready = True
                            return
                    except (OSError, http.client.HTTPException, ValueError):
                        pass
                    cancel.wait(0.08)
            except Cancelled:
                self._dispose()
                raise
            self._dispose()
        raise RuntimeError("无法启动离线引擎，请检查 runtime 文件、模型及可用内存")

    def complete(self, prompt, limit, cancel):
        check(cancel)
        payload = {
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": limit,
            "stream": False,
            "cache_prompt": self.actual != "gpu",
            "seed": 42,
            "repeat_penalty": 1.02,
        }
        try:
            reply = self.request("/v1/chat/completions", payload, 65)
        except (OSError, http.client.HTTPException, ValueError):
            check(cancel)
            raise
        check(cancel)
        choice = reply["choices"][0]
        if choice.get("finish_reason") == "length":
            return ""
        return (choice["message"].get("content") or "").strip()
