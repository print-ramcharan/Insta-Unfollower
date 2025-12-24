#!/usr/bin/env python3
"""Main entrypoint for demo insta-unfollower (instagrapi-based).

Commands:
 - run
 - add-user
 - list-users
 - remove-user
 - simulate-unfollow
 - sync-followers  (read-only; already implemented)
 - unfollow        (performs safe/unfollow worker; DRY_RUN defaults to true)

Note: Use a test Instagram account while developing. This automates actions and may
violate IG terms of service; proceed at your own risk.
"""

import sys
import os
import json
import time
import random
import logging
from typing import List, Optional, Set
from db import mark_unfollowed
from config import get_config
from session_manager import SessionManager
from db import init_db, list_users, upsert_user, remove_non_followers

# Configure logging for clearer diagnostics
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s: %(message)s")
logger = logging.getLogger(__name__)
# make instagrapi quieter by default (it logs a lot)
logging.getLogger("instagrapi").setLevel(logging.WARNING)


def run() -> int:
    """Initialize DB and attempt a placeholder login.

    Returns 0 on success, 1 on missing credentials.
    """
    cfg = get_config()
    init_db(cfg.database)
    sm = SessionManager()
    if not cfg.credentials_present():
        logger.error("Missing username/password. Set INSTA_USERNAME and INSTA_PASSWORD environment variables.")
        return 1
    try:
        sm.login(cfg.insta_username, cfg.insta_password)
    except ValueError:
        logger.exception("Login failed with provided credentials.")
        return 1
    logger.info("Setup complete. Ready to implement unfollow logic.")
    return 0


def _make_client_and_session(cfg):
    """
    Create instagrapi Client, attempt to load session_file (INSTA_SESSIONFILE or cfg.session_file),
    otherwise login and save settings.
    Returns an authenticated client or raises.
    """
    try:
        from instagrapi import Client
        from instagrapi.exceptions import TwoFactorRequired, ChallengeRequired, ClientError
    except Exception as e:
        logger.exception("instagrapi import failed. Is it installed? (pip install instagrapi)")
        raise

    # session file precedence
    session_file = os.environ.get("INSTA_SESSIONFILE") or getattr(cfg, "session_file", None) or "session_settings.json"

    client = Client()
    # try load session settings
    if session_file and os.path.exists(session_file):
        try:
            logger.info("Loading session settings from %s", session_file)
            with open(session_file, "r", encoding="utf-8") as f:
                settings = json.load(f)
            client.set_settings(settings)
            # quick verification
            try:
                client.user_info(client.user_id)
                logger.info("Restored session is valid.")
                return client
            except Exception:
                logger.info("Restored session seems invalid/expired; will attempt login.")
                client = Client()
        except Exception as e:
            logger.warning("Failed to load session file: %s. Will attempt login.", e)
            client = Client()

    # login programmatically
    if not getattr(client, "user_id", None):
        if not cfg.insta_username or not cfg.insta_password:
            raise ValueError("Missing insta credentials")
        try:
            logger.info("Logging in to Instagram (may trigger 2FA/checkpoint).")
            client.login(cfg.insta_username, cfg.insta_password)
            # save settings
            try:
                settings = client.get_settings()
                with open(session_file, "w", encoding="utf-8") as f:
                    json.dump(settings, f, ensure_ascii=False, indent=2)
                logger.info("Saved session settings to %s", session_file)
            except Exception as e:
                logger.warning("Could not save session settings: %s", e)
            return client
        except TwoFactorRequired as tfe:
            logger.exception("Two-factor auth required. Complete interactive auth or use a session file.")
            raise
        except ChallengeRequired as cre:
            logger.exception("Checkpoint/challenge required. Verify in browser and retry.")
            raise
        except ClientError as ce:
            logger.exception("ClientError during login: %s", ce)
            raise
        except Exception as e:
            logger.exception("Unexpected login error: %s", e)
            raise

    return client


# Small helpers for safety features
def load_exempt_file(path: Optional[str]) -> Set[str]:
    """Load newline-separated handles to never unfollow."""
    if not path:
        return set()
    try:
        with open(path, "r", encoding="utf-8") as f:
            return {line.strip().lower() for line in f if line.strip() and not line.strip().startswith("#")}
    except Exception as e:
        logger.warning("Could not load exempt file %s: %s", path, e)
        return set()


def confirm_prompt(prompt: str) -> bool:
    """Simple Y/N prompt. Returns True if user types y/Y."""
    try:
        r = input(f"{prompt} [y/N]: ").strip().lower()
        return r == "y"
    except Exception:
        return False


def unfollow_worker(cfg, dry_run: bool = True, interactive: bool = False, exempt: Optional[Set[str]] = None) -> int:
    """
    Unfollow non-followers from local DB using instagrapi.
    Returns the count processed (attempted or actually unfollowed depending on dry_run).
    """
    if exempt is None:
        exempt = set()

    # config-driven parameters — fallback defaults
    MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", getattr(cfg, "max_per_run", 20)))
    DELAY_MIN = float(os.environ.get("DELAY_MIN", getattr(cfg, "delay_min", 30)))
    DELAY_MAX = float(os.environ.get("DELAY_MAX", getattr(cfg, "delay_max", 90)))
    MAX_RETRIES = int(os.environ.get("MAX_RETRIES", getattr(cfg, "max_retries", 4)))
    BACKOFF_FACTOR = float(os.environ.get("BACKOFF_FACTOR", getattr(cfg, "backoff_factor", 2.0)))

    # get candidates with stored insta_user_id if available
    rows = list_users(cfg.database)
    candidates = [(r["username"], r["insta_user_id"]) for r in rows if r["followed_back"] == 0]

    # apply exempt filter (case-insensitive)
    candidates = [(u, i) for (u, i) in candidates if u.lower() not in {e.lower() for e in exempt}]

    logger.info("Found %d local non-followers (candidates). Will process up to %d in this run.", len(candidates), MAX_PER_RUN)
    if not candidates:
        return 0

    client = _make_client_and_session(cfg)

    processed = 0
    for username, stored_id in candidates:
        if processed >= MAX_PER_RUN:
            logger.info("Reached MAX_PER_RUN (%d). Stopping for this run.", MAX_PER_RUN)
            break

        # prefer cached insta_user_id
        uid = stored_id if stored_id else None

        # If no cached id, resolve using polite fallbacks
        if not uid:
            # fast library helper
            try:
                uid = client.user_id_from_username(username)
            except Exception:
                uid = None

            # library user info fallback
            if not uid:
                try:
                    userobj = client.user_info_by_username(username)
                    uid = getattr(userobj, "pk", None) or getattr(userobj, "id", None)
                except Exception:
                    uid = None

            # public endpoint fallback (may be rate-limited)
            if not uid:
                try:
                    resp = client.public_request(f"https://www.instagram.com/api/v1/users/web_profile_info/?username={username}")
                    data = resp if isinstance(resp, dict) else (json.loads(resp) if isinstance(resp, str) else None)
                    if isinstance(data, dict):
                        user_obj = data.get("data", {}).get("user") or data.get("data") or data.get("user") or data
                        if isinstance(user_obj, dict):
                            insta_id = user_obj.get("id") or user_obj.get("pk") or user_obj.get("user_id")
                            if insta_id:
                                uid = int(insta_id)
                except Exception:
                    uid = None

            # cache resolved id back into DB if found
            if uid:
                try:
                    upsert_user(cfg.database, username, followed_back=0, insta_user_id=int(uid))
                    logger.debug("Cached insta_user_id=%s for %s", uid, username)
                except Exception as e:
                    logger.debug("Failed to cache insta_user_id for %s: %s", username, e)

        if not uid:
            logger.warning("Skipping %s because numeric id could not be resolved.", username)
            # small polite jitter to avoid aggressive loops
            time.sleep(random.uniform(0.5, 1.5))
            continue

        # interactive safety: confirm before performing the actual unfollow
        if interactive and not dry_run:
            ok = confirm_prompt(f"Unfollow {username} (id={uid})?")
            if not ok:
                logger.info("Skipped by user: %s", username)
                # tiny pause
                time.sleep(random.uniform(0.5, 1.5))
                continue

        # dry-run: log and continue
        if dry_run:
            logger.info("[DRY-RUN] Would unfollow %s (id=%s)", username, uid)
            processed += 1
            # small quick jitter to avoid bulk loops
            time.sleep(random.uniform(0.5, 1.5))
            continue

        # attempt unfollow with retry/backoff
        retry = 0
        while retry <= MAX_RETRIES:
            try:
                logger.info("Unfollowing %s (id=%s) — attempt %d/%d", username, uid, retry + 1, MAX_RETRIES + 1)
                client.user_unfollow(uid)
                logger.info("Unfollowed %s successfully.", username)
                processed += 1
                                
                try:
                    mark_unfollowed(cfg.database, username)
                except Exception as e:
                    logger.warning("Failed to mark %s as unfollowed in DB: %s", username, e)
                break
                # Do NOT automatically remove many rows here: keep DB sync responsibility to sync-followers
                # Optionally you can upsert or mark removed here, but we will leave a re-sync to update state.
                break
            except Exception as e:
                retry += 1
                backoff = BACKOFF_FACTOR ** retry
                logger.warning("Error unfollowing %s: %s. Backing off %.1fs (retry %d/%d)", username, e, backoff, retry, MAX_RETRIES)
                time.sleep(backoff)
                if retry > MAX_RETRIES:
                    logger.error("Max retries exceeded for %s. Skipping.", username)
        # human-like pause after each processed account
        sleep_t = 2.0
        logger.info("Sleeping %.1f seconds before next action.", sleep_t)
        time.sleep(sleep_t)

    logger.info("Unfollow worker done. Processed: %d", processed)
    return processed


def _cli(argv=None) -> int:
    import argparse

    parser = argparse.ArgumentParser(prog="insta-unfollower")
    sub = parser.add_subparsers(dest="cmd")

    sub.add_parser("run", help="Run setup/login check (default)")

    p_add = sub.add_parser("add-user", help="Add a user to the local DB")
    p_add.add_argument("username")
    p_add.add_argument("--followed", action="store_true", help="Mark user as followed back")

    sub.add_parser("list-users", help="List users in the DB")

    p_remove = sub.add_parser("remove-user", help="Remove a specific user from DB")
    p_remove.add_argument("username")

    sub.add_parser("simulate-unfollow", help="Remove users who don't follow back (simulate unfollow)")

    sub.add_parser("sync-followers", help="Sync followers/following from Instagram (read-only)")

    p_unfollow = sub.add_parser("unfollow", help="Unfollow users in local DB who don't follow back")
    p_unfollow.add_argument("--yes-really", action="store_true", help="Actually perform unfollows (by default it's a dry-run)")
    p_unfollow.add_argument("--max", type=int, help="Override MAX_PER_RUN for this run (optional)")
    p_unfollow.add_argument("--interactive", action="store_true", help="Ask for confirmation before each unfollow")
    p_unfollow.add_argument("--exempt", type=str, help="Path to file with usernames (one per line) to never unfollow")

    args = parser.parse_args(argv)

    if args.cmd in (None, "run"):
        cfg = get_config()
        return run()

    cfg = get_config()
    init_db(cfg.database)

    if args.cmd == "add-user":
        from db import add_user
        add_user(cfg.database, args.username, followed_back=1 if args.followed else 0)
        print(f"Added user {args.username}")
        return 0

    if args.cmd == "list-users":
        rows = list_users(cfg.database)
        if not rows:
            print("(no users)")
            return 0
        for r in rows:
            print(f"{r['username']}  followed_back={r['followed_back']}  insta_user_id={r.get('insta_user_id')}")
        return 0

    if args.cmd == "remove-user":
        from db import remove_user
        ok = remove_user(cfg.database, args.username)
        print("removed" if ok else "not found")
        return 0

    if args.cmd == "simulate-unfollow":
        n = remove_non_followers(cfg.database)
        print(f"Removed {n} non-followers")
        return 0

    if args.cmd == "sync-followers":
        # Reuse the instagrapi sync logic you already had
        try:
            from instagrapi import Client
        except Exception:
            logger.exception("instagrapi import failed. Is it installed?")
            return 1

        if not cfg.insta_username or not cfg.insta_password:
            logger.error("Missing INSTA_USERNAME/INSTA_PASSWORD in environment/.env. Cannot sync.")
            return 1

        # use helper to create authenticated client (it saves session settings)
        try:
            client = _make_client_and_session(cfg)
        except Exception as e:
            logger.exception("Failed to obtain authenticated client: %s", e)
            print("Try creating a session interactively or check credentials.")
            return 1

        try:
            followers_dict = client.user_followers(client.user_id)
            followers = set(u.username for u in followers_dict.values())
            logger.info("Fetched %d followers", len(followers))
        except Exception as e:
            logger.exception("Failed to fetch followers: %s", e)
            return 1

        try:
            following_dict = client.user_following(client.user_id)
            followees = set(u.username for u in following_dict.values())
            logger.info("Fetched %d followees", len(followees))
        except Exception as e:
            logger.exception("Failed to fetch followees: %s", e)
            return 1

        # upsert into DB (store numeric ids when available to avoid repeated resolution)
        # upsert followees (we have user objects in following_dict)
        try:
            for uid, user in following_dict.items():
                username = getattr(user, "username", None)
                insta_id = getattr(user, "pk", None) or uid
                if username:
                    upsert_user(cfg.database, username, followed_back=1 if username in followers else 0, insta_user_id=insta_id)
        except Exception as e:
            logger.warning("Failed to upsert followees with ids: %s", e)

        # upsert followers with ids
        try:
            for uid, user in followers_dict.items():
                username = getattr(user, "username", None)
                insta_id = getattr(user, "pk", None) or uid
                if username:
                    upsert_user(cfg.database, username, followed_back=1, insta_user_id=insta_id)
        except Exception as e:
            logger.warning("Failed to upsert followers with ids: %s", e)

        rows = list_users(cfg.database)
        non_followers = [r["username"] for r in rows if r["followed_back"] == 0]
        logger.info("Local DB updated. Non-followers (will be unfollow candidates): %d", len(non_followers))
        if non_followers:
            sample = non_followers[:50]
            for s in sample:
                logger.info(" - %s", s)
            if len(non_followers) > len(sample):
                logger.info(" - ... and %d more", len(non_followers) - len(sample))

        logger.info("Sync complete. This was a read-only sync; no unfollows were performed.")
        return 0

    if args.cmd == "unfollow":
        # decide dry-run vs real run
        dry_run = not args.yes_really
        if args.max:
            os.environ["MAX_PER_RUN"] = str(args.max)
        exempt_set = load_exempt_file(args.exempt) if getattr(args, "exempt", None) else set()
        try:
            n = unfollow_worker(cfg, dry_run=dry_run, interactive=bool(args.interactive), exempt=exempt_set)
            if dry_run:
                print(f"[DRY-RUN] Processed (would have unfollowed): {n}")
            else:
                print(f"Processed (actually unfollowed): {n}")
            return 0
        except Exception as e:
            logger.exception("Unfollow worker failed: %s", e)
            return 1

    return 1


if __name__ == "__main__":
    sys.exit(_cli())
