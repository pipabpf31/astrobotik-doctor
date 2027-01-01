"""Standard-library-only command line interface."""
import argparse
import ctypes
import json
import os
import platform
import shutil
import socket
import subprocess
from pathlib import Path

from . import __version__

GIB = 1024 ** 3
SERVICES = {"LM Studio": 1234, "Ollama": 11434}
TOOLS = ("git", "python3", "python", "node", "code", "ollama", "lms")


def memory_bytes():
    """Return physical memory or None; never request elevated privileges."""
    os_name = platform.system()
    try:
        if os_name == "Darwin":
            return int(subprocess.check_output(
                ["/usr/sbin/sysctl", "-n", "hw.memsize"], timeout=2
            ).strip())
        if os_name == "Windows":
            class MemoryStatus(ctypes.Structure):
                _fields_ = [("length", ctypes.c_uint32),
                            ("load", ctypes.c_uint32)] + [
                    (name, ctypes.c_uint64) for name in
                    ("total", "available", "page_total", "page_available",
                     "virtual_total", "virtual_available", "extended_available")]
            mem = MemoryStatus()
            mem.length = ctypes.sizeof(mem)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)):
                return int(mem.total)
            return None
        return int(os.sysconf("SC_PHYS_PAGES")) * int(os.sysconf("SC_PAGE_SIZE"))
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None


def gib(value):
    return round(value / GIB, 1) if value is not None and value >= 0 else None


def check_port(port):
    """Check a fixed loopback port only; no HTTP requests or payloads."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.25):
            return True
    except OSError:
        return False


def report(probe_ai=False):
    """Produce a shareable report with no names, serials, paths or secrets."""
    try:
        disk = shutil.disk_usage(Path.home())
        storage = {"total_gib": gib(disk.total), "free_gib": gib(disk.free)}
    except OSError:
        storage = {"total_gib": None, "free_gib": None}
    return {
        "schema_version": 1,
        "app_version": __version__,
        "system": {"os": platform.system(), "release": platform.release(),
                   "architecture": platform.machine(), "logical_cpus": os.cpu_count(),
                   "physical_ram_gib": gib(memory_bytes())},
        "storage": storage,
        "tools_on_path": {name: shutil.which(name) is not None for name in TOOLS},
        "local_ai": {name: {"port": port, "loopback_reachable": check_port(port) if probe_ai else None}
                     for name, port in SERVICES.items()},
    }


def guidance(data, language="en"):
    """Conservative, deterministic guidance; no actions are performed."""
    ru = language == "ru"
    tips = []
    ram = data["system"]["physical_ram_gib"]
    free = data["storage"]["free_gib"]
    if ram is not None and ram < 12:
        tips.append("Начни с небольшой квантованной модели; не загружай несколько сразу." if ru
                    else "Start with a small quantized model; avoid loading several models at once.")
    elif ram is not None and ram < 24:
        tips.append("Для локального ИИ начни с 4–9B в 4-битном виде и короткого контекста; оцени память." if ru
                    else "For local AI, try a 4–9B 4-bit model with a short context and monitor memory.")
    elif ram is not None:
        tips.append("Подбирай размер модели по доступной памяти GPU/системы и длине контекста." if ru
                    else "Choose model size based on available GPU/system memory and context length.")
    else:
        tips.append("Не удалось определить RAM; проверь её в системных настройках." if ru
                    else "RAM could not be measured; check your system settings.")
    if free is not None and free < 30:
        tips.append("Мало свободного места: проверь крупные файлы перед скачиванием моделей." if ru
                    else "Low free storage: review large files before downloading models.")
    if not data["tools_on_path"]["git"]:
        tips.append("Git не найден в PATH. Для разработки проверь официальную установку." if ru
                    else "Git was not found on PATH. Check the official installation if needed.")
    if any(v["loopback_reachable"] is None for v in data["local_ai"].values()):
        tips.append("Для проверки локальных портов ИИ добавь --probe-ai." if ru
                    else "Add --probe-ai to test local AI service ports.")
    return tips


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only local workstation diagnostics.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("--json", action="store_true", help="Output a structured report")
    parser.add_argument("--probe-ai", action="store_true",
                        help="Check fixed loopback ports for LM Studio and Ollama (no requests to internet)")
    parser.add_argument("--lang", choices=["en", "ru"], default="en")
    args = parser.parse_args(argv)
    data = report(args.probe_ai)
    data["guidance"] = guidance(data, args.lang)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        system = data["system"]
        print("AstroBotik Doctor", __version__)
        print(f'{system["os"]} {system["release"]} | {system["architecture"]}')
        print(f'CPU threads: {system["logical_cpus"]} | RAM: {system["physical_ram_gib"]} GiB')
        print(f'Free disk: {data["storage"]["free_gib"]} GiB')
        for tool, found in data["tools_on_path"].items():
            print(f'  {tool}: {"found" if found else "not detected on PATH"}')
        for name, status in data["local_ai"].items():
            reachable = status["loopback_reachable"]
            print(f'  {name} (port {status["port"]}): '
                  + ("not checked" if reachable is None else "reachable" if reachable else "not reachable"))
        print("\n" + ("Рекомендации:" if args.lang == "ru" else "Recommendations:"))
        for tip in data["guidance"]:
            print("  - " + tip)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
