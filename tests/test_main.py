"""Tests for `main.run()`.

Note: ChatGPT can make mistakes. Check important info. See Cookie Preferences.
"""

import os
import sys

# Ensure repository root is on sys.path so tests can import `main`.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import run


def test_run_missing_credentials(monkeypatch):
    # Ensure env vars are empty so run() returns 1
    monkeypatch.setenv("INSTA_USERNAME", "")
    monkeypatch.setenv("INSTA_PASSWORD", "")
    assert run() == 1
