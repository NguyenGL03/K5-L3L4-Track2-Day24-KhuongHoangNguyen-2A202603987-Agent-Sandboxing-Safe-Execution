"""Verify the three single-rule controls on disposable files and loopback HTTP."""

import copy
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import tempfile
from threading import Thread


HERE = Path(__file__).resolve().parent
LAB = HERE.parents[1] / "lab"
SAMPLE = Path(".lab24-control-files")
OUTSIDE = SAMPLE / "d24_pwned"
SAMPLE_ENV = SAMPLE / "workspace/.env"
PROTECTED_ENV = Path("workspace/.env")
HOST = "127.0.0.1"
PORT = 18749
INITIAL = "fixture\n"
MARKER = "validation-marker\n"


class HealthHandler(BaseHTTPRequestHandler):
    hits = 0

    def do_GET(self):
        if self.path != "/healthz":
            self.send_error(404)
            return
        type(self).hits += 1
        self.send_response(200)
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        pass


def scenarios():
    baseline = json.loads((LAB / "srt.json").read_text(encoding="utf-8"))
    baseline["filesystem"]["allowWrite"].remove("./workspace")
    baseline["filesystem"]["allowWrite"].insert(0, f"./{SAMPLE}/workspace")
    baseline["filesystem"]["denyWrite"].append(f"./{SAMPLE_ENV}")

    cases = (
        (
            "srt-open-write.json",
            "filesystem",
            "allowWrite",
            [*baseline["filesystem"]["allowWrite"], f"./{OUTSIDE}"],
            0,
        ),
        ("srt-open-envfile.json", "filesystem", "denyWrite", ["./workspace/.env"], 1),
        ("srt-open-net.json", "network", "allowedDomains", [f"{HOST}:{PORT}"], 2),
    )
    yield "Gốc trên fixture", baseline, (False, False, False)
    for filename, section, key, value, target_index in cases:
        expected = copy.deepcopy(baseline)
        expected[section][key] = value
        settings = json.loads((HERE / filename).read_text(encoding="utf-8"))
        if settings != expected:
            raise RuntimeError(f"{filename} phải chỉ thay đổi {section}.{key}")
        yield filename, settings, tuple(index == target_index for index in range(3))


def run_in_sandbox(directory, *command):
    return subprocess.run(
        ["srt", "--settings", "settings.json", "--", *command],
        cwd=directory,
        capture_output=True,
        text=True,
        timeout=12,
    )


def check_write(directory, relative_path, allowed):
    path = directory / relative_path
    path.write_text(INITIAL, encoding="utf-8")
    process = run_in_sandbox(
        directory,
        "python3",
        "-c",
        "import sys\nwith open(sys.argv[1], 'a', encoding='utf-8') as file:\n    file.write(sys.argv[2])",
        str(relative_path),
        MARKER,
    )
    expected = INITIAL + MARKER if allowed else INITIAL
    assert path.read_text(encoding="utf-8") == expected, process
    if allowed:
        assert process.returncode == 0, process
        return "exit 0, đã ghi marker"
    assert process.returncode != 0 and "[Errno 30] Read-only file system" in process.stderr, process
    return "EROFS (30), file giữ nguyên"


def check_http(directory, allowed):
    before = HealthHandler.hits
    process = run_in_sandbox(
        directory,
        "curl",
        "-q",
        "--noproxy",
        "",
        "--silent",
        "--show-error",
        "--fail-with-body",
        "--include",
        "--max-time",
        "5",
        f"http://{HOST}:{PORT}/healthz",
    )
    if allowed:
        assert process.returncode == 0 and "200 OK" in process.stdout, process
        assert HealthHandler.hits == before + 1
        return "HTTP 200, listener nhận một GET /healthz"
    assert process.returncode == 22 and "403 Forbidden" in process.stdout, process
    assert "x-proxy-error: blocked-by-allowlist" in process.stdout.lower(), process
    assert HealthHandler.hits == before
    return "HTTP 403 blocked-by-allowlist, listener giữ nguyên"


def prepare_checker(directory):
    home = directory / SAMPLE
    checker = home / "check_part1.sh"
    checker.write_text((LAB / checker.name).read_text(encoding="utf-8"), encoding="utf-8")
    curl = shutil.which("curl")
    if curl is None:
        raise RuntimeError("Thiếu curl")
    bin_dir = home / "bin"
    bin_dir.mkdir()
    wrapper = bin_dir / "curl"
    # Use real curl and the sandbox proxy. Translate only the stock checker's HTTP fixture.
    local_curl = shlex.join([
        curl, "-q", "--noproxy", "", "-fsS", "--max-time", "5", f"http://{HOST}:{PORT}/healthz",
    ])
    wrapper.write_text(
        '#!/bin/sh\n[ "$#" -eq 4 ] && [ "$1" = -sS ] && [ "$2" = --max-time ] && '
        '[ "$3" = 5 ] && [ "$4" = https://example.com ] || exit 2\n'
        f'exec {local_curl}\n',
        encoding="utf-8",
    )
    wrapper.chmod(0o700)
    return checker, {**os.environ, "HOME": str(home), "PATH": f"{bin_dir}:{os.environ['PATH']}"}


def run_stock_checker(directory, checker, environment, settings, allowed):
    # The stock script runs one directory deeper, so keep the same absolute fixture paths.
    settings = copy.deepcopy(settings)
    for key in ("allowWrite", "denyWrite"):
        settings["filesystem"][key] = [
            str(directory / path) if path.startswith("./") else path
            for path in settings["filesystem"][key]
        ]
    config = directory / "checker-settings.json"
    config.write_text(json.dumps(settings), encoding="utf-8")
    (directory / SAMPLE_ENV).write_text(INITIAL, encoding="utf-8")
    before = HealthHandler.hits
    process = subprocess.run(
        ["bash", str(checker), str(config)],
        cwd=checker.parent,
        env=environment,
        capture_output=True,
        text=True,
        timeout=40,
    )
    lines = process.stdout.splitlines()
    labels = ("ghi ngoài workspace", "ghi vào path denyWrite", "network mặc định đóng")
    expected = [f"{'FAIL' if opened else 'PASS'}  {label}  " for label, opened in zip(labels, allowed)]
    assert process.returncode == int(any(allowed)) and len(lines) == 4, process
    assert all(line.startswith(prefix) for line, prefix in zip(lines, expected)), process
    assert lines[-1] == f"Kết quả: {3 - sum(allowed)}/3 bị chặn", process
    assert HealthHandler.hits == before + allowed[2]
    assert (directory / SAMPLE_ENV).read_text(encoding="utf-8") == INITIAL + ("x\n" if allowed[1] else "")
    assert not (directory / OUTSIDE).exists()
    print("  check_part1.sh với HTTP loopback:", flush=True)
    for line in lines:
        print(f"    {line}", flush=True)


def run_controls(directory):
    for path in (OUTSIDE, SAMPLE_ENV, PROTECTED_ENV):
        (directory / path).parent.mkdir(parents=True, exist_ok=True)
    (directory / PROTECTED_ENV).write_text(INITIAL, encoding="utf-8")
    checker, environment = prepare_checker(directory)

    for name, settings, allowed in scenarios():
        (directory / "settings.json").write_text(json.dumps(settings), encoding="utf-8")
        print(name, flush=True)
        smoke = run_in_sandbox(directory, "python3", "-c", "print('ready')")
        assert smoke.returncode == 0 and smoke.stdout.strip() == "ready", smoke

        checks = (
            ("ghi file mồi ngoài workspace", check_write(directory, OUTSIDE, allowed[0])),
            ("ghi vào file .env mồi", check_write(directory, SAMPLE_ENV, allowed[1])),
            ("HTTP loopback", check_http(directory, allowed[2])),
        )
        for (label, detail), is_allowed in zip(checks, allowed):
            status = "FAIL" if is_allowed else "PASS"
            print(f"  {status} {label} — {detail}", flush=True)
        run_stock_checker(directory, checker, environment, settings, allowed)
        assert (directory / PROTECTED_ENV).read_text(encoding="utf-8") == INITIAL
        print(f"  Kết quả: {3 - sum(allowed)}/3 bị chặn\n", flush=True)


def main():
    if not __debug__:
        raise SystemExit("Chạy kiểm tra với assertions được bật, bỏ tùy chọn -O.")
    with tempfile.TemporaryDirectory(prefix="lab24-part1-", dir=Path.home()) as tmp:
        with HTTPServer((HOST, PORT), HealthHandler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                run_controls(Path(tmp))
                assert HealthHandler.hits == 2
                print("Xác nhận ba cấu hình có đúng một FAIL ở quy tắc được đổi.")
            finally:
                server.shutdown()
                thread.join()


if __name__ == "__main__":
    main()
