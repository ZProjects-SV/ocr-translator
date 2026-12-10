# OCR Translator
# Copyright (C) 2026 ZProjects
#
# This file is part of OCR Translator.
# OCR Translator is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# OCR Translator is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with OCR Translator. If not, see <https://www.gnu.org/licenses/>.
from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from typing import Callable

from config import (
    APP_VERSION,
    GITHUB_RELEASES_API_URL,
    GITHUB_RELEASES_PAGE_URL,
)

UPDATER_EXE_NAME = "OCR_Translator_Updater.exe"


@dataclass(frozen=True)
class ReleaseInfo:
    """Metadata for a GitHub release."""

    version: str
    tag_name: str
    name: str
    body: str
    html_url: str
    asset_name: str
    download_url: str
    asset_size: int


def normalize_version(tag: str) -> str:
    """Strip whitespace and leading 'v'/'V' from a version tag."""
    return (tag or "").strip().lstrip("vV").strip()


def parse_version(version_str: str) -> tuple[int, ...]:
    """Extract numeric version components into a comparable tuple."""
    parts = re.findall(r"\d+", normalize_version(version_str))
    if not parts:
        return (0,)
    return tuple(int(p) for p in parts)


def is_newer_version(remote: str, current: str) -> bool:
    """Return True if remote version is strictly greater than current version."""
    r_tuple = parse_version(remote)
    c_tuple = parse_version(current)
    max_len = max(len(r_tuple), len(c_tuple))
    r_padded = r_tuple + (0,) * (max_len - len(r_tuple))
    c_padded = c_tuple + (0,) * (max_len - len(c_tuple))
    return r_padded > c_padded


def check_for_updates(timeout: float = 8.0) -> ReleaseInfo | None:
    """Query GitHub latest release and return ReleaseInfo if a newer version exists."""
    req = urllib.request.Request(
        GITHUB_RELEASES_API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"OCR-Translator/{APP_VERSION}",
        },
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if data.get("draft") or data.get("prerelease"):
        return None

    tag_name = str(data.get("tag_name") or "").strip()
    if not tag_name or not is_newer_version(tag_name, APP_VERSION):
        return None

    assets = data.get("assets") or []
    chosen_asset = None
    fallback_zip = None
    for asset in assets:
        name = str(asset.get("name") or "")
        lower_name = name.lower()
        if lower_name.endswith(".zip"):
            if "portable" in lower_name:
                chosen_asset = asset
                break
            if fallback_zip is None:
                fallback_zip = asset

    if chosen_asset is None:
        chosen_asset = fallback_zip

    asset_name = str(chosen_asset.get("name") or "") if chosen_asset else ""
    download_url = str(chosen_asset.get("browser_download_url") or "") if chosen_asset else ""
    asset_size = int(chosen_asset.get("size") or 0) if chosen_asset else 0

    return ReleaseInfo(
        version=normalize_version(tag_name),
        tag_name=tag_name,
        name=str(data.get("name") or tag_name),
        body=str(data.get("body") or ""),
        html_url=str(data.get("html_url") or GITHUB_RELEASES_PAGE_URL),
        asset_name=asset_name,
        download_url=download_url,
        asset_size=asset_size,
    )


def is_frozen_app() -> bool:
    """Return True when running from a frozen PyInstaller executable."""
    return bool(getattr(sys, "frozen", False))


def get_install_dir() -> str | None:
    """Return the directory containing the running executable when frozen."""
    if not is_frozen_app():
        return None
    return os.path.dirname(os.path.abspath(sys.executable))


def get_exe_name() -> str:
    """Return the executable filename."""
    if is_frozen_app():
        return os.path.basename(sys.executable)
    return "OCR_Translator.exe"


def is_dir_writable(path: str) -> bool:
    """Return True if the current process can create and delete files in path."""
    probe = os.path.join(path, ".ocr_update_probe.tmp")
    try:
        with open(probe, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(probe)
        return True
    except OSError:
        try:
            if os.path.exists(probe):
                os.remove(probe)
        except OSError:
            pass
        return False


def download_update(
    download_url: str,
    dest_zip_path: str,
    progress_cb: Callable[[int, int], None] | None = None,
    cancel_event: threading.Event | None = None,
    timeout: float = 30.0,
) -> str:
    """Download an update archive in chunks, supporting progress callbacks and cancellation."""
    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": f"OCR-Translator/{APP_VERSION}"},
    )
    ctx = ssl.create_default_context()
    downloaded = 0

    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            total_header = resp.headers.get("Content-Length")
            total = int(total_header) if total_header and total_header.isdigit() else 0

            with open(dest_zip_path, "wb") as out_f:
                while True:
                    if cancel_event is not None and cancel_event.is_set():
                        raise InterruptedError("Download cancelled")
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if progress_cb is not None:
                        progress_cb(downloaded, total)
    except Exception:
        try:
            if os.path.exists(dest_zip_path):
                os.remove(dest_zip_path)
        except OSError:
            pass
        raise

    return dest_zip_path


def _find_payload_root(extract_dir: str) -> str:
    """Locate the directory containing the application executable inside extract_dir."""
    def _has_exe(folder: str) -> bool:
        if not os.path.isdir(folder):
            return False
        entries = os.listdir(folder)
        if "OCR_Translator.exe" in entries:
            return True
        return any(e.lower().endswith(".exe") for e in entries)

    if _has_exe(extract_dir):
        return extract_dir

    top_dirs = [
        os.path.join(extract_dir, d)
        for d in os.listdir(extract_dir)
        if os.path.isdir(os.path.join(extract_dir, d))
    ]
    if len(top_dirs) == 1 and _has_exe(top_dirs[0]):
        return top_dirs[0]

    for d in top_dirs:
        if os.path.isfile(os.path.join(d, "OCR_Translator.exe")):
            return d

    raise RuntimeError("No valid application executable found in update archive.")


def extract_update_zip(zip_path: str, extract_dir: str) -> str:
    """Safely extract zip_path into extract_dir and return the payload root directory."""
    os.makedirs(extract_dir, exist_ok=True)
    abs_extract = os.path.abspath(extract_dir)

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            target_path = os.path.abspath(os.path.join(abs_extract, member.filename))
            if not (target_path == abs_extract or target_path.startswith(abs_extract + os.sep)):
                raise RuntimeError(f"Unsafe path in archive: {member.filename}")
        zf.extractall(abs_extract)

    return _find_payload_root(abs_extract)


def _ps_escape(value: str) -> str:
    """Escape a string for single-quoted PowerShell literals."""
    return value.replace("'", "''")


def launch_updater_script(
    source_dir: str,
    install_dir: str,
    exe_name: str,
    temp_root: str,
) -> bool:
    """Write and launch a detached PowerShell script to replace files and relaunch the app."""
    temp_dir = tempfile.gettempdir()
    script_path = os.path.join(temp_dir, "ocr_translator_apply_update.ps1")
    log_path = os.path.join(temp_dir, "ocr_translator_update.log")
    lock_path = os.path.join(temp_dir, "ocr_translator_instance.lock")
    old_pid = os.getpid()

    ps_content = f"""$ErrorActionPreference = 'Stop'
$OldPid = {old_pid}
$SourceDir = '{_ps_escape(os.path.abspath(source_dir))}'
$InstallDir = '{_ps_escape(os.path.abspath(install_dir))}'
$ExeName = '{_ps_escape(exe_name)}'
$TempRoot = '{_ps_escape(os.path.abspath(temp_root))}'
$LogFile = '{_ps_escape(log_path)}'
$LockFile = '{_ps_escape(lock_path)}'

function Write-Log($msg) {{
    $ts = Get-Date -Format 'yyyy-MM-dd HH:mm:ss'
    Add-Content -Path $LogFile -Value "[$ts] $msg" -Encoding UTF8
}}

try {{
    Write-Log "Updater started. Waiting for PID $OldPid to exit..."
    $waited = 0
    while ($waited -lt 15000) {{
        $proc = Get-Process -Id $OldPid -ErrorAction SilentlyContinue
        if (-not $proc) {{ break }}
        Start-Sleep -Milliseconds 300
        $waited += 300
    }}
    $proc = Get-Process -Id $OldPid -ErrorAction SilentlyContinue
    if ($proc) {{
        Write-Log "Process $OldPid still running, forcing termination..."
        Stop-Process -Id $OldPid -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }}

    $lockWait = 0
    while ((Test-Path $LockFile) -and ($lockWait -lt 3000)) {{
        Start-Sleep -Milliseconds 250
        $lockWait += 250
    }}

    $SourceInternal = Join-Path $SourceDir '_internal'
    $InstallInternal = Join-Path $InstallDir '_internal'
    if (Test-Path $SourceInternal) {{
        Write-Log "Mirroring _internal..."
        & robocopy $SourceInternal $InstallInternal /MIR /R:5 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
        if ($LASTEXITCODE -ge 8) {{
            throw "robocopy _internal failed with exit code $LASTEXITCODE"
        }}
    }}

    Write-Log "Copying root files..."
    & robocopy $SourceDir $InstallDir /E /XD '_internal' /R:5 /W:1 /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) {{
        throw "robocopy root failed with exit code $LASTEXITCODE"
    }}

    $ExePath = Join-Path $InstallDir $ExeName
    Write-Log "Relaunching $ExePath"
    Start-Process -FilePath $ExePath -WorkingDirectory $InstallDir
}} catch {{
    Write-Log "ERROR: $_"
}} finally {{
    try {{
        if (Test-Path $TempRoot) {{
            Remove-Item -Path $TempRoot -Recurse -Force -ErrorAction SilentlyContinue
        }}
    }} catch {{}}
    try {{
        Remove-Item -Path $MyInvocation.MyCommand.Path -Force -ErrorAction SilentlyContinue
    }} catch {{}}
}}
"""

    with open(script_path, "w", encoding="utf-8-sig") as f:
        f.write(ps_content)

    verb = "open" if is_dir_writable(install_dir) else "runas"
    result = ctypes.windll.shell32.ShellExecuteW(
        None,
        verb,
        "powershell.exe",
        f'-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "{script_path}"',
        None,
        0,
    )
    return int(result) > 32


def launch_external_updater(
    install_dir: str,
    exe_name: str,
    download_url: str,
    version: str,
    lang: str = "en",
) -> bool:
    """Copy OCR_Translator_Updater.exe to %TEMP% and launch it detached with GUI."""
    src_updater = os.path.join(install_dir, UPDATER_EXE_NAME)
    if not os.path.isfile(src_updater):
        raise FileNotFoundError(f"{UPDATER_EXE_NAME} not found in {install_dir}")

    temp_dir = tempfile.gettempdir()
    temp_updater = os.path.join(temp_dir, UPDATER_EXE_NAME)
    try:
        shutil.copy2(src_updater, temp_updater)
    except OSError:
        temp_updater = os.path.join(temp_dir, f"OCR_Translator_Updater_{os.getpid()}.exe")
        shutil.copy2(src_updater, temp_updater)

    params = (
        f'--pid {os.getpid()} '
        f'--install-dir "{install_dir}" '
        f'--exe-name "{exe_name}" '
        f'--url "{download_url}" '
        f'--version "{version}" '
        f'--lang "{lang}"'
    )
    verb = "open" if is_dir_writable(install_dir) else "runas"
    result = ctypes.windll.shell32.ShellExecuteW(
        None,
        verb,
        temp_updater,
        params,
        temp_dir,
        1,
    )
    return int(result) > 32
