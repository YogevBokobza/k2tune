"""Where each user's own data lives: printer profile, experiment log, photos, notes.

Nothing personal is kept in the repository. The data folder is, in order:
1. the K2TUNE_HOME environment variable, if set;
2. Windows: %APPDATA%\\k2tune
3. macOS: ~/Library/Application Support/k2tune
4. Linux and others: $XDG_CONFIG_HOME/k2tune or ~/.config/k2tune

Layout:
    printer.toml              your printer: address, model, upgrades, measured values (`k2tune init`)
    experiments/log.jsonl     one line per tuning round (log_experiment)
    experiments/photos/       print photos you want to keep next to the log
    experiments/belt_zero.json  belt tensioner zero offsets (`k2tune belt`)
    notes/*.md                your own notes; the agent reads them through `my_printer`
"""
import os
import sys
from pathlib import Path


def home():
    if env := os.environ.get("K2TUNE_HOME"):
        return Path(env).expanduser()
    if sys.platform == "win32" and os.environ.get("APPDATA"):
        return Path(os.environ["APPDATA"]) / "k2tune"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "k2tune"
    return Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "k2tune"


def profile_path():
    return home() / "printer.toml"


def log_path():
    return home() / "experiments" / "log.jsonl"


def belt_zero_path():
    return home() / "experiments" / "belt_zero.json"


def notes_dir():
    return home() / "notes"
