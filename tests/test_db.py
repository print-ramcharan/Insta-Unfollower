import os
import sys

# Ensure repo root is on sys.path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from db import init_db, add_user, list_users, remove_user, remove_non_followers, get_connection


def test_db_add_list_remove(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    # initially empty
    assert list_users(str(db_file)) == []

    add_user(str(db_file), "alice", followed_back=0)
    add_user(str(db_file), "bob", followed_back=1)

    rows = list_users(str(db_file))
    assert len(rows) == 2
    assert rows[0]["username"] == "alice"
    assert rows[1]["username"] == "bob"

    # remove alice
    assert remove_user(str(db_file), "alice") is True
    rows = list_users(str(db_file))
    assert len(rows) == 1 and rows[0]["username"] == "bob"

    # remove non-followers (none)
    removed = remove_non_followers(str(db_file))
    assert removed == 0

    # add a non-follower and then remove
    add_user(str(db_file), "carol", followed_back=0)
    removed = remove_non_followers(str(db_file))
    assert removed == 1
