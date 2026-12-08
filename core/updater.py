from dataclasses import dataclass
import os
import platform
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.request
import json
from typing import Callable, Optional

from core.version import APP_VERSION, GITHUB_REPO


@dataclass
class UpdateInfo:
    current_version: str
    latest_version: str
    is_available: bool
    asset_name: str
    download_url: str
    asset_size: int
    html_url: str
    release_notes: str


def format_version(version_str: str) -> str:
    clean = str(version_str or "").strip()
    if not clean:
        return "v0.0.0"
    return clean if clean.lower().startswith("v") else f"v{clean}"


def parse_version(version_str: str) -> tuple:
    nums = re.findall(r"\d+", str(version_str or ""))
    if not nums:
        return (0,)
    return tuple(int(n) for n in nums)


def is_newer_version(latest: str, current: str) -> bool:
    a = list(parse_version(latest))
    b = list(parse_version(current))
    width = max(len(a), len(b))
    a.extend([0] * (width - len(a)))
    b.extend([0] * (width - len(b)))
    return tuple(a) > tuple(b)


def _get_ssl_context() -> ssl.SSLContext:
    try:
        import certifi
        ca_path = certifi.where()
        if ca_path and os.path.exists(ca_path):
            return ssl.create_default_context(cafile=ca_path)
    except Exception:
        pass
    return ssl.create_default_context()


def _select_platform_asset(assets: list) -> tuple:
    if sys.platform.startswith("win32"):
        suffix = ".exe"
    elif sys.platform.startswith("linux"):
        suffix = ".appimage"
    elif sys.platform.startswith("darwin"):
        suffix = ".dmg"
    else:
        suffix = ""

    if not suffix:
        return "", "", 0

    candidates = []
    for asset in assets:
        name = str(asset.get("name") or "")
        url = str(asset.get("browser_download_url") or "")
        if name.lower().endswith(suffix) and url.startswith("https://"):
            candidates.append((name, url, int(asset.get("size") or 0)))

    if not candidates:
        return "", "", 0

    if sys.platform.startswith("darwin"):
        arch = platform.machine().lower()
        want_arm = arch in ("arm64", "aarch64")
        for name, url, size in candidates:
            low = name.lower()
            if want_arm and ("arm64" in low or "apple" in low):
                return name, url, size
            if not want_arm and ("x86_64" in low or "intel" in low):
                return name, url, size
        for name, url, size in candidates:
            low = name.lower()
            if want_arm and "x86_64" not in low and "intel" not in low:
                return name, url, size
            if not want_arm and "arm64" not in low:
                return name, url, size

    return candidates[0]


def fetch_latest_release(current_version: str = APP_VERSION, timeout: int = 15) -> UpdateInfo:
    api_url = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
    req = urllib.request.Request(
        api_url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "GoldFlashTool-Updater",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout, context=_get_ssl_context()) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="replace"))

    raw_latest = str(data.get("tag_name") or data.get("name") or "").strip()
    if not raw_latest:
        raise RuntimeError("Latest release tag missing from GitHub response.")

    asset_name, download_url, asset_size = _select_platform_asset(data.get("assets") or [])
    if not download_url:
        raise RuntimeError("No matching installer asset found for this platform in latest release.")

    return UpdateInfo(
        current_version=format_version(current_version),
        latest_version=format_version(raw_latest),
        is_available=is_newer_version(raw_latest, current_version),
        asset_name=asset_name,
        download_url=download_url,
        asset_size=asset_size,
        html_url=str(data.get("html_url") or f"https://github.com/{GITHUB_REPO}/releases/latest"),
        release_notes=str(data.get("body") or "").strip(),
    )


def _is_dir_writable(dir_path: str) -> bool:
    if not dir_path or not os.path.isdir(dir_path):
        return False
    probe = os.path.join(dir_path, f".gold_write_probe_{os.getpid()}")
    try:
        with open(probe, "wb") as f:
            f.write(b"1")
        os.remove(probe)
        return True
    except Exception:
        try:
            if os.path.exists(probe):
                os.remove(probe)
        except Exception:
            pass
        return False


def _get_darwin_app_bundle() -> str:
    if not sys.platform.startswith("darwin"):
        return ""
    exe_path = os.path.abspath(sys.executable)
    parts = exe_path.split(os.sep)
    for idx in range(len(parts) - 1, -1, -1):
        if parts[idx].endswith(".app"):
            cand = os.sep.join(parts[: idx + 1])
            if os.path.isdir(cand):
                return cand
    return ""


def get_update_paths(asset_name: str) -> tuple:
    safe_name = os.path.basename(asset_name) or (
        "GoldFlashTool.exe"
        if sys.platform.startswith("win32")
        else ("GoldFlashTool-macOS.dmg" if sys.platform.startswith("darwin") else "GoldFlashTool-x86_64.AppImage")
    )
    if sys.platform.startswith("win32"):
        if getattr(sys, "frozen", False):
            current_exe = os.path.abspath(sys.executable)
            exe_dir = os.path.dirname(current_exe)
            if _is_dir_writable(exe_dir):
                staging = os.path.join(exe_dir, f".{os.path.basename(current_exe)}.{os.getpid()}.new")
                return staging, current_exe
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(downloads_dir):
            downloads_dir = tempfile.gettempdir()
        target = os.path.join(downloads_dir, safe_name)
        staging = f"{target}.{os.getpid()}.part"
        return staging, target

    if sys.platform.startswith("darwin"):
        staging = os.path.join(tempfile.gettempdir(), f"gold_flash_update_{os.getpid()}.dmg")
        current_app = _get_darwin_app_bundle()
        if current_app and _is_dir_writable(os.path.dirname(current_app)):
            return staging, current_app
        apps_dir = os.path.join(os.path.expanduser("~"), "Applications")
        try:
            os.makedirs(apps_dir, exist_ok=True)
        except Exception:
            pass
        if _is_dir_writable(apps_dir):
            return staging, os.path.join(apps_dir, "GoldFlashTool.app")
        downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
        if not os.path.isdir(downloads_dir) or not _is_dir_writable(downloads_dir):
            downloads_dir = tempfile.gettempdir()
        return staging, os.path.join(downloads_dir, "GoldFlashTool.app")

    appimage_path = os.environ.get("APPIMAGE", "").strip()
    if appimage_path:
        target = os.path.abspath(appimage_path)
        app_dir = os.path.dirname(target)
        if _is_dir_writable(app_dir):
            staging = os.path.join(app_dir, f".{os.path.basename(target)}.{os.getpid()}.new")
            return staging, target

    downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")
    if not os.path.isdir(downloads_dir) or not _is_dir_writable(downloads_dir):
        downloads_dir = os.path.expanduser("~")
        if not _is_dir_writable(downloads_dir):
            downloads_dir = tempfile.gettempdir()
    target = os.path.join(downloads_dir, safe_name)
    staging = f"{target}.{os.getpid()}.part"
    return staging, target


def download_update_file(
    download_url: str,
    staging_path: str,
    expected_size: int = 0,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
    timeout: int = 30,
) -> str:
    req = urllib.request.Request(
        download_url,
        headers={"User-Agent": "GoldFlashTool-Updater"},
    )
    parent = os.path.dirname(os.path.abspath(staging_path))
    if parent:
        os.makedirs(parent, exist_ok=True)

    downloaded = 0
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_get_ssl_context()) as resp:
            hdr_len = resp.headers.get("Content-Length")
            total = int(hdr_len) if hdr_len and hdr_len.isdigit() else int(expected_size or 0)
            if progress_callback:
                progress_callback(0, total)
            with open(staging_path, "wb") as out_f:
                while True:
                    if cancel_check and cancel_check():
                        raise InterruptedError("Download cancelled by user.")
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    out_f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback:
                        progress_callback(downloaded, total)

        if downloaded <= 0:
            raise RuntimeError("Downloaded file is empty.")
        if total > 0 and downloaded != total:
            raise RuntimeError(f"Incomplete download ({downloaded} / {total} bytes).")
        return staging_path
    except Exception:
        try:
            if os.path.exists(staging_path):
                os.remove(staging_path)
        except Exception:
            pass
        raise


def _clean_launch_env() -> dict:
    env = os.environ.copy()
    for key in (
        "APPIMAGE",
        "APPDIR",
        "OWD",
        "ARGV0",
        "PYTHONHOME",
        "PYTHONPATH",
        "QT_PLUGIN_PATH",
        "QML2_IMPORT_PATH",
        "QT_QPA_PLATFORM_PLUGIN_PATH",
        "_MEIPASS2",
        "_PYI_ARCHIVE_FILE",
        "LD_PRELOAD",
    ):
        env.pop(key, None)

    for path_key in ("LD_LIBRARY_PATH", "PATH", "XDG_DATA_DIRS"):
        raw = env.get(path_key, "")
        if not raw:
            continue
        sep = ";" if sys.platform.startswith("win32") else ":"
        kept = [
            seg for seg in raw.split(sep)
            if seg and ".mount_" not in seg and "_MEI" not in seg and "_internal" not in seg
        ]
        if kept:
            env[path_key] = sep.join(kept)
        else:
            env.pop(path_key, None)
    return env


def apply_and_relaunch(staging_path: str, target_path: str) -> None:
    staging = os.path.abspath(staging_path)
    target = os.path.abspath(target_path)
    clean_env = _clean_launch_env()
    pid = os.getpid()

    if sys.platform.startswith("win32"):
        bat_path = os.path.join(tempfile.gettempdir(), f"gold_flash_update_{pid}.bat")
        bat_lines = [
            "@echo off",
            "setlocal",
            f'set "SRC={staging}"',
            f'set "DST={target}"',
            "ping -n 2 127.0.0.1 >nul",
            "for /L %%i in (1,1,20) do (",
            '    move /Y "%SRC%" "%DST%" >nul 2>&1',
            '    if not exist "%SRC%" goto launched',
            "    ping -n 2 127.0.0.1 >nul",
            ")",
            ":launched",
            'if exist "%DST%" (',
            '    start "" "%DST%"',
            ') else if exist "%SRC%" (',
            '    start "" "%SRC%"',
            ")",
            'del "%~f0" >nul 2>&1',
        ]
        with open(bat_path, "w", encoding="utf-8") as bf:
            bf.write("\r\n".join(bat_lines) + "\r\n")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
        subprocess.Popen(
            ["cmd.exe", "/c", bat_path],
            env=clean_env,
            creationflags=flags,
            close_fds=True,
        )
        return

    if sys.platform.startswith("darwin"):
        sh_script = (
            'pid="$1"\n'
            'dmg="$2"\n'
            'dst_app="$3"\n'
            'i=0\n'
            'while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 40 ]; do\n'
            '    sleep 0.25\n'
            '    i=$((i + 1))\n'
            'done\n'
            'mnt=$(mktemp -d /tmp/gold_mnt.XXXXXX)\n'
            'if hdiutil attach "$dmg" -mountpoint "$mnt" -nobrowse -readonly -quiet; then\n'
            '    src_app=$(find "$mnt" -maxdepth 2 -name "*.app" -print -quit)\n'
            '    if [ -n "$src_app" ]; then\n'
            '        mkdir -p "$(dirname "$dst_app")"\n'
            '        rm -rf "${dst_app}.bak" 2>/dev/null || true\n'
            '        [ -e "$dst_app" ] && mv "$dst_app" "${dst_app}.bak" 2>/dev/null || true\n'
            '        if cp -R "$src_app" "$dst_app"; then\n'
            '            rm -rf "${dst_app}.bak" 2>/dev/null || true\n'
            '            xattr -dr com.apple.quarantine "$dst_app" 2>/dev/null || true\n'
            '        else\n'
            '            [ -e "${dst_app}.bak" ] && mv "${dst_app}.bak" "$dst_app" 2>/dev/null || true\n'
            '        fi\n'
            '    fi\n'
            '    hdiutil detach "$mnt" -quiet 2>/dev/null || hdiutil detach "$mnt" -force -quiet 2>/dev/null || true\n'
            'fi\n'
            'rmdir "$mnt" 2>/dev/null || true\n'
            'rm -f "$dmg" 2>/dev/null || true\n'
            'open -n "$dst_app" >/dev/null 2>&1 || true\n'
        )
        subprocess.Popen(
            ["/bin/sh", "-c", sh_script, "gold-updater", str(pid), staging, target],
            env=clean_env,
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
        )
        return

    os.chmod(staging, 0o755)
    sh_script = (
        'pid="$1"\n'
        'src="$2"\n'
        'dst="$3"\n'
        'i=0\n'
        'while kill -0 "$pid" 2>/dev/null && [ "$i" -lt 40 ]; do\n'
        '    sleep 0.25\n'
        '    i=$((i + 1))\n'
        'done\n'
        'if [ "$src" != "$dst" ]; then\n'
        '    mv -f "$src" "$dst" 2>/dev/null || { cp -f "$src" "$dst" && rm -f "$src"; }\n'
        'fi\n'
        'chmod +x "$dst"\n'
        'exec "$dst" >/dev/null 2>&1\n'
    )
    subprocess.Popen(
        ["/bin/sh", "-c", sh_script, "gold-updater", str(pid), staging, target],
        env=clean_env,
        start_new_session=True,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
