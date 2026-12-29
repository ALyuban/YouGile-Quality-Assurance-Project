"""Запуск pytest и создание отдельного HTML-отчёта Allure 2."""

import argparse
import os
import shutil
import subprocess
import sys
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import urlsplit

import config


def _target(suite: str) -> str:
    hosts = set()
    if suite != "ui":
        hosts.add(urlsplit(config.BASE_URL).hostname)
    if suite != "api":
        hosts.add(urlsplit(config.WEB_URL).hostname)
    if hosts <= {"localhost", "127.0.0.1", "::1"}:
        return "LOCAL TEST STAND"
    return " / ".join(sorted(host for host in hosts if host))


def _build(results: Path, html: Path, suite: str, show: bool) -> int:
    cli = shutil.which("allure")
    if not cli:
        print("Установите Allure CLI 2 и добавьте его в PATH.")
        print(f'allure generate "{results}" --single-file -o "{html}"')
        return 2
    target = _target(suite)
    metadata = (
        f"Target={target}\nSuite={suite}\nPython={sys.version.split()[0]}\n"
    )
    if suite != "api":
        metadata += f"Browser={config.BROWSER}\n"
    (results / "environment.properties").write_text(
        metadata, encoding="ascii", errors="replace"
    )
    title = f"YouGile - {target} - {suite.upper()}"
    command = [
        cli,
        "generate",
        str(results),
        "--single-file",
        "--report-name",
        title,
        "-o",
        str(html),
    ]
    env = dict(os.environ, ALLURE_NO_ANALYTICS="1")
    status = subprocess.run(command, check=False, env=env).returncode
    index = (html / "index.html").resolve()
    if status or not index.is_file():
        print("Ошибка HTML. Проверьте java -version и allure --version.")
        return status or 2
    print(f"Отчёт Allure: {index}")
    if show:
        webbrowser.open(index.as_uri())
    return 0


def main() -> int:
    """Сохранить результат pytest даже при ошибке сборки отчёта."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "suite", choices=["all", "ui", "api"], nargs="?", default="all"
    )
    parser.add_argument(
        "--open", action="store_true", help="открыть HTML после сборки"
    )
    args = parser.parse_args()
    errors = config.configuration_errors(args.suite)
    if errors:
        print("\n".join(errors))
        return 2
    os.chdir(config.ROOT)
    folder = Path("reports") / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    results = folder / "results"
    results.mkdir(parents=True)
    command = [sys.executable, "-m", "pytest", "--alluredir", str(results)]
    if args.suite != "all":
        command.extend(["-m", args.suite])
    code = subprocess.run(command, check=False).returncode
    if not any(results.glob("*-result.json")):
        print("Нет данных для отчёта. См. ошибку pytest выше.")
        return code or 2
    print(f"Данные запуска: {results}")
    report_code = _build(results, folder / "html", args.suite, args.open)
    return code or report_code


if __name__ == "__main__":
    sys.exit(main())
