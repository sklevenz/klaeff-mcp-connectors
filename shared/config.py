# (c) 2026 KLAEFF Soft -- https://klaeff.com
# SPDX-License-Identifier: MIT

import os
from dotenv import load_dotenv

load_dotenv()


def require_env(key: str) -> str:
    """Read a required env variable -- raises a clear error if missing."""
    value = os.environ.get(key, "").strip()
    if not value:
        raise EnvironmentError(
            f"Required environment variable '{key}' is not set."
        )
    return value
