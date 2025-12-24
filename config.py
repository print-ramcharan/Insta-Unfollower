"""Configuration for insta-unfollower.

Note: ChatGPT can make mistakes. Check important info. See Cookie Preferences.
"""

from dataclasses import dataclass
from typing import Optional
from pathlib import Path
import os

# Optional: load a local .env during development if present
try:
	from dotenv import load_dotenv
	env_path = Path(__file__).parent / ".env"
	if env_path.exists():
		load_dotenv(dotenv_path=env_path)
except Exception:
	# If python-dotenv isn't installed or load fails, continue using OS env vars
	pass

# Basic configuration values; override with environment variables.
INSTA_USERNAME: Optional[str] = os.getenv("INSTA_USERNAME") or None
INSTA_PASSWORD: Optional[str] = os.getenv("INSTA_PASSWORD") or None
DATABASE: str = os.getenv("DATABASE", "unfollower.db")


@dataclass
class Config:
	insta_username: Optional[str] = INSTA_USERNAME
	insta_password: Optional[str] = INSTA_PASSWORD
	database: str = DATABASE

	def credentials_present(self) -> bool:
		return bool(self.insta_username and self.insta_password)


def get_config() -> Config:
	# Read environment variables at call time so tests or runtime changes are observed.
	insta_username = os.getenv("INSTA_USERNAME") or None
	insta_password = os.getenv("INSTA_PASSWORD") or None
	database = os.getenv("DATABASE", "unfollower.db")
	return Config(insta_username=insta_username, insta_password=insta_password, database=database)
