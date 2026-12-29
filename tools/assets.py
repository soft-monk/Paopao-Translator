"""Entry point for initial installation only. The desktop never imports this module."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import time
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = json.loads((ROOT / "assets.lock.json").read_text(encoding="utf8"))


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ensure(item, download):
    file = ROOT / item["path"]
    if file.is_file() and digest(file) == item["sha256"]:
        return file
    if not download:
        raise ValueError(f"{file.name} missing or SHA-256 mismatch")
    file.parent.mkdir(exist_ok=True)
    tmp = file.with_name(file.name + ".part")
    print("Downloading", item["path"], flush=True)
    for attempt in range(4):
        try:
            n = tmp.stat().st_size if tmp.exists() else 0
            headers = {"Range": f"bytes={n}-"} if n else {}
            req = urllib.request.Request(item["url"], headers=headers)
            with urllib.request.urlopen(req, timeout=90) as reply:
                append = reply.status == 206 and reply.headers.get("Content-Range", "").startswith(
                    f"bytes {n}-"
                )
                if reply.status == 206 and not append:
                    raise OSError("Server returned an incorrect byte range")
                with tmp.open("ab" if append else "wb") as stream:
                    shutil.copyfileobj(reply, stream, 1024 * 1024)
            if digest(tmp) != item["sha256"]:
                raise ValueError(f"Checksum mismatch in {tmp.name}")
            tmp.replace(file)
            return file
        except (ValueError, OSError) as e:
            if isinstance(e, ValueError) or getattr(e, "code", 0) == 416:
                tmp.write_bytes(b"")
            if attempt == 3:
                raise
            time.sleep(1 + 2 * attempt)


def component(name):
    return name.startswith(("ggml-cpu-", "LICENSE")) or name in {
        "llama-server.exe",
        "llama-server-impl.dll",
        "llama.dll",
        "llama-common.dll",
        "ggml.dll",
        "ggml-base.dll",
        "ggml-vulkan.dll",
        "libomp.dll",
        "mtmd.dll",
        "llama-fit-params-impl.dll",
    }


def install(download=False, target=ROOT, *, prepare_local=False):
    extract = download or prepare_local or target != ROOT
    for item in LOCK:
        file = ensure(item, download)
        if file.suffix == ".zip":
            runtime = target / "runtime"
            if extract:
                runtime.mkdir(exist_ok=True, parents=True)
            with zipfile.ZipFile(file) as archive:
                for key in archive.namelist():
                    name = Path(key).name
                    if not component(name):
                        continue
                    path = runtime / name
                    expected = archive.read(key)
                    if path.exists() and path.read_bytes() == expected:
                        continue
                    if extract:
                        path.write_bytes(expected)
                    else:
                        raise ValueError(f"Missing or corrupt runtime component {name}")
        elif target != ROOT:
            dest = target / item["path"]
            dest.parent.mkdir(exist_ok=True, parents=True)
            if not dest.exists() or digest(dest) != item["sha256"]:
                shutil.copy2(file, dest)
            if digest(dest) != item["sha256"]:
                raise ValueError(f"Checksum mismatch after copying {dest.name}")
    print(f"Verified {len(LOCK)} pinned downloads and the local runtime.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Verify the Paopao assets and local runtime.")
    mode = p.add_mutually_exclusive_group()
    mode.add_argument(
        "--download", action="store_true", help="Download missing files and repair checksum failures"
    )
    mode.add_argument(
        "--prepare-local",
        action="store_true",
        help="Extract the runtime from the verified local ZIP without network access",
    )
    args = p.parse_args()
    install(args.download, prepare_local=args.prepare_local)
