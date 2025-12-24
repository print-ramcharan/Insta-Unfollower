"""Session manager placeholder.

Note: ChatGPT can make mistakes. Check important info. See Cookie Preferences.

This module provides a simple `SessionManager` wrapper around
`requests.Session` as a placeholder for a real Instagram session flow.
"""

import requests


class SessionManager:
    """Minimal session manager using `requests.Session`.

    This is a placeholder. Replace `login` with the real Instagram auth flow
    (Selenium/API) when implementing production logic.
    """

    def __init__(self):
        self.session = requests.Session()

    def login(self, username: str, password: str) -> bool:
        if not username or not password:
            raise ValueError("username/password required")
        # Placeholder: real login flow goes here.
        self.session.headers.update({"X-User": username})
        return True

    def get_session(self) -> requests.Session:
        return self.session
