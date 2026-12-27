# (c) 2026 KLAEFF Soft -- http://klaeff.com
# SPDX-License-Identifier: Apache-2.0

import os

from dotenv import load_dotenv

load_dotenv()


def require_env(key: str) -> str:
    """Read a required env variable -- raises a clear error if missing."""
    value = os.environ.get(key, "").strip()
    if not value:
        raise OSError(f"Required environment variable '{key}' is not set.")
    return value
