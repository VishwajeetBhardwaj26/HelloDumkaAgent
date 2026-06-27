import os
from datetime import datetime


def log(
    message: str,
    level: str = "INFO",
    component: str = "SYSTEM"
) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    safe_message = str(message).encode("ascii", "replace").decode("ascii")

    print(
        f"{timestamp} "
        f"[{level}] "
        f"[{component}] "
        f"{safe_message}"
    )