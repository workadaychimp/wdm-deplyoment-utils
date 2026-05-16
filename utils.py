import subprocess
from pathlib import Path
from functools import wraps


def run_command(command):
    result = subprocess.run(
        command,
        shell=True,
        text=True,
        capture_output=True
    )

    if result.returncode != 0:
        raise RuntimeError(
            f"Command failed:\n{command}\n\n{result.stderr}"
        )

    return result.stdout.strip()


def smb_wrapper(remote_ip: str, smb_share: str, username: str, password: str):
    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            drive_letter = "Z:"
            unc_path = fr"\\{remote_ip}\{smb_share}"

            try:
                print(f"Connecting to {unc_path}")

                # Cleanup previous mapping
                subprocess.run(
                    f'net use {drive_letter} /delete /y',
                    shell=True,
                    capture_output=True
                )

                # Connect SMB share
                print(run_command(
                    f'net use {drive_letter} "{unc_path}" '
                    f'/user:{username} "{password}"'
                ))

                remote_path = Path(f"{drive_letter}\\")

                print(f"Connected to {remote_path}")

                # Inject remote_path into wrapped function
                return func(remote_path, *args, **kwargs)

            finally:
                print("Disconnecting SMB share...")

                subprocess.run(
                    f'net use {drive_letter} /delete /y',
                    shell=True,
                    capture_output=True
                )

                print("Disconnected")

        return wrapper

    return decorator
