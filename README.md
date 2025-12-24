# insta-unfollower

Minimal project skeleton for an Instagram unfollower helper.

Getting started

- Create a virtualenv and install requirements:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

- Run the app (placeholder):

```bash
export INSTA_USERNAME="your_username"
export INSTA_PASSWORD="your_password"
python main.py
```

- Run tests:

```bash
pytest -q
```

Docker

```bash
docker build -t insta-unfollower .
docker run --rm -e INSTA_USERNAME=... -e INSTA_PASSWORD=... insta-unfollower
```

**Disclaimer:** ChatGPT can make mistakes. Check important info. See Cookie Preferences.

