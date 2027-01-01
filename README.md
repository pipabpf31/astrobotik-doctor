# AstroBotik Doctor

A small, privacy-first, read-only diagnostic tool for people setting up local AI workstations. It helps answer: **What hardware and free space do I have, are development tools available, and are local AI service ports reachable?**

## Quick start

Requires Python 3.9 or later; no external Python dependencies.

After downloading and extracting the source, open a terminal in its folder:

```sh
python3 -m astrobotik_doctor --lang ru
python3 -m astrobotik_doctor --json
python3 -m astrobotik_doctor --probe-ai
```

On Windows use `py -3` or `python` instead of `python3`.

By default no network connection is attempted. With `--probe-ai`, it checks only TCP connectivity to the default local ports for LM Studio (1234) and Ollama (11434). This does **not** prove which process is listening, whether a model is loaded, or whether the AI service works. An unreachable port is not a diagnosis of a broken installation. Other ports are not checked.

The report gives physical RAM, CPU thread count, platform, free storage (home directory volume), tool availability on PATH, and conservative guidance. Total RAM is not available RAM or GPU VRAM. A model's practical fit depends on its runtime, quantization and context length; suggestions aren't guarantees.

### Privacy and security

- No remote connections, telemetry, account credentials, usernames, hostnames, file paths or serial numbers in the report.
- No changes to system preferences, permissions, firewall, VPN, apps, startup items or files.
- The output can identify OS version and architecture; review it before sharing.
- No privilege escalation. No command execution from model output. No automatic fixes.

### Testing

```sh
python3 -m unittest discover -s tests -v
```

v0.1 is an **early prototype**. Automated cross-platform tests are configured but have not yet been run on GitHub Actions. Platform-specific behavior needs real Windows and macOS validation.

### Roadmap

1. Validate on real Apple Silicon and Windows computers.
2. Add optional, clearly scoped checks for free memory and supported local AI runtimes.
3. Add a desktop interface and user-reviewed diagnostic export.
4. Add optional local-model explanations without remote connections or automated system changes.

Contributions and reproducible bug reports are welcome. Never include API keys, raw logs containing personal information, or secrets.

## Русский

AstroBotik Doctor проверяет готовность компьютера к локальному ИИ. Он не меняет настройки и не требует администратора. Отчёт показывает память, свободное место, доступность инструментов и даёт простые рекомендации. Проверка двух локальных портов ИИ включается отдельно параметром `--probe-ai`. Это первая версия; реальные проверки Windows и macOS ещё впереди.

```sh
python3 -m astrobotik_doctor --lang ru
```
