# insta-unfollower

A Python tool to help you identify and manage unfollowers on Instagram. This project provides a simple interface to track your Instagram followers and detect who has unfollowed you.

## Features

- Track your Instagram followers over time
- Detect new unfollowers
- Store follower data in a local SQLite database
- Secure credential management with environment variables
- Docker support for easy deployment

## Prerequisites

- Python 3.7+
- Instagram account (for testing/development)
- pip (Python package manager)

## Quick Start

### 1. Clone & Setup

```bash
git clone <repo-url>
cd insta-unfollower
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Credentials

```bash
cp .env.example .env
```

Edit `.env` and add your Instagram credentials:

```
INSTA_USERNAME=your_instagram_username
INSTA_PASSWORD=your_instagram_password
```

### 3. Setup Session Data

```bash
cp session_settings.example.json session_settings.json
```

Fill in the real Instagram session data (see `SETUP.md` for details).

### 4. Run

```bash
python main.py
```

## Testing

```bash
pytest
```

## Docker

```bash
docker build -t insta-unfollower .
docker run --rm -e INSTA_USERNAME=your_username -e INSTA_PASSWORD=your_password insta-unfollower
```

## Project Structure

- `main.py` – Entry point
- `config.py` – Configuration management
- `db.py` – Database operations
- `session_manager.py` – Instagram session handling
- `requirements.txt` – Python dependencies
- `tests/` – Unit tests
- `SETUP.md` – Detailed setup instructions

## Security

**Important:** The following files contain sensitive information and are ignored in `.gitignore`:

- `.env` – Your Instagram credentials
- `session_settings.json` – Instagram session tokens
- `unfollower.db` – Your local database

Always use `.example` files as templates and never commit real credentials.

## Disclaimer

This project is for educational purposes. Use responsibly and comply with Instagram's Terms of Service. The authors are not responsible for any misuse or account restrictions.

## License

MIT

