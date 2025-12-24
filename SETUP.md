# Setup Instructions

## Initial Setup

1. **Clone the repository:**
   ```bash
   git clone <repo-url>
   cd insta-unfollower
   ```

2. **Create a virtual environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Create `.env` file** (contains private credentials):
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and fill in your Instagram credentials:
   ```
   INSTA_USERNAME=your_username
   INSTA_PASSWORD=your_password
   ```

5. **Create `session_settings.json`** (contains Instagram session data):
   ```bash
   cp session_settings.example.json session_settings.json
   ```
   Then update with your real Instagram session data (UUIDs, session ID, etc.)
   - These values are generated after successful login to Instagram
   - Check your browser cookies/requests to extract the real values

6. **Run the app:**
   ```bash
   python main.py
   ```

## About Ignored Files

The following files are ignored in `.gitignore` for security:
- `.env` – Contains your Instagram credentials
- `session_settings.json` – Contains your session tokens and device identifiers  
- `unfollower.db` – Your local database (auto-generated on first run)

Always use `.example` files as templates when setting up!
