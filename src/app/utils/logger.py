from datetime import datetime

def log(
    message: str,
    level: str = "INFO",
    component: str = "SYSTEM"
) -> None:
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    print(
        f"{timestamp} "
        f"[{level}] "
        f"[{component}] "
        f"{message}"
    )