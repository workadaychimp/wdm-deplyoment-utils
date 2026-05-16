import sys

from config import Config
from utils import smb_wrapper, run_command
from pathlib import Path
from jinja2 import Template
from tempfile import NamedTemporaryFile
import shutil


def upload_driver_installer(remote_path: Path):
    with open(Path("to_upload/install_driver.cmd"), "r") as to_upload_file:
        try:
            with NamedTemporaryFile(delete=False) as temp:
                temp.write(Template(to_upload_file.read()).render(
                    {"DRIVER_NAME": Config.DRIVER_NAME,
                     "DRIVER_PATH": remote_path / Config.TARGET_SMB_DIR / f"{Config.DRIVER_NAME}.sys"}).encode())
                temp.flush()
            shutil.copy2(temp.name, remote_path / Config.TARGET_SMB_DIR / Config.REMOTE_DRIVER_INSTALLER_NAME)
        finally:
            Path(temp.name).unlink()


def remote_install_schtask():
    with Path("to_upload/schtask.xml").open("r", encoding="utf-16-le") as to_upload_file:
        try:
            with NamedTemporaryFile(delete=False) as temp:
                temp.write(Template(to_upload_file.read()).render(
                    {"SCHTASK_NAME": "sch_installer",
                     "INSTALL_DRIVER_PATH": fr"\\localhost\{Config.TARGET_SMB_TREE}\{Config.TARGET_SMB_DIR}\{Config.REMOTE_DRIVER_INSTALLER_NAME}"}).encode(
                    encoding="utf-16-le"))
            cmd = [
                "schtasks",
                "/Create",
                "/S", Config.DST_IP,
                "/U", Config.REMOTE_USERNAME,
                "/P", Config.REMOTE_PASSWORD,
                "/TN", Config.REMOTE_SCHTASK_NAME,
                "/XML", temp.name,
                "/F"
            ]
            print(run_command(cmd))
        finally:
            Path(temp.name).unlink()


@smb_wrapper(Config.DST_IP, Config.TARGET_SMB_TREE, Config.REMOTE_USERNAME, Config.REMOTE_PASSWORD)
def upload_driver(remote_path: Path):
    source = Config.BUILD_DIR / Path(f"{Config.DRIVER_NAME}.sys")
    target = remote_path / Config.TARGET_SMB_DIR / Path(f"{Config.DRIVER_NAME}.sys")
    shutil.copy2(source, target)


@smb_wrapper(Config.DST_IP, "ipc$", Config.REMOTE_USERNAME, Config.REMOTE_PASSWORD, is_share=False)
def stop_driver(_):
    try:
        print(run_command(fr"sc \\{Config.DST_IP} stop {Config.DRIVER_NAME}"))
    except:
        pass

def run_driver_reinstall():
    cmd = [
        "schtasks",
        "/Run",
        "/S", Config.DST_IP,
        "/U", Config.REMOTE_USERNAME,
        "/P", Config.REMOTE_PASSWORD,
        "/TN", Config.REMOTE_SCHTASK_NAME,
    ]
    print(run_command(cmd))


@smb_wrapper(Config.DST_IP, Config.TARGET_SMB_TREE, Config.REMOTE_USERNAME, Config.REMOTE_PASSWORD)
def setup(remote_path: Path):
    Path.mkdir(remote_path / Config.TARGET_SMB_DIR, exist_ok=True)

    print("upload driver installer file...")
    upload_driver_installer(remote_path)
    print("installing driver install schtask on target...")
    remote_install_schtask()
    print("Done setup")


def deploy():
    print("stopping driver...")
    stop_driver()
    print("uploading new driver...")
    upload_driver()
    print("Triggering reinstall on remote PC...")
    run_driver_reinstall()
    print("Done deployment")


# =========================================================
# Main
# =========================================================

if len(sys.argv) < 2:
    print("Usage:")
    print("  python deploy.py --setup")
    print("  python deploy.py --deploy")
    sys.exit(1)

command = sys.argv[1]

if command == "--setup":
    setup()

elif command == "--deploy":
    deploy()

else:
    print(f"Unknown command: {command}")
    sys.exit(1)
