"""Set up the portfolio's Python environment and Tailwind build tools."""

import hashlib
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
NODE_DIR = VENV / "node"
NODE_BIN = NODE_DIR if os.name == "nt" else NODE_DIR / "bin"
NODE_VERSION = "22.23.5"
# SHA-256 checksums published at https://nodejs.org/en/blog/release/v22.23.5/
NODE_ARCHIVES = {
    "win-x64.zip": "4a191082e9706866830379d577d2cc8a50c776fcd9436a8d061b063ed0d9a0e3",
    "win-arm64.zip": "c1856817f611738c77534efbff8a5a17990593eab24046bc8d2c23a77a160d13",
    "darwin-x64.tar.gz": "c53383238206b9ae4db23c5d8a63645e2e753bec8ab51a49cc81939aa64e9422",
    "darwin-arm64.tar.gz": "e7131995759b61a0170b646010d2ad35a5d37b4cb0d471f3e8317eac6f742f3d",
    "linux-x64.tar.gz": "c54118104acc524633b5abe106bbf44a53126ec8b4e5fa105cb92b5d7de8a1a1",
    "linux-arm64.tar.gz": "8bd3dc69eee8f3f226315a80d7d1d4faccf217a4c8fae500168ac2e38f3bdba3",
}


def install_node():
    system = {"Windows": "win", "Darwin": "darwin", "Linux": "linux"}.get(platform.system())
    machine = platform.machine().lower()
    architecture = {"amd64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(machine)
    extension = ".zip" if system == "win" else ".tar.gz"
    archive_key = f"{system}-{architecture}{extension}"
    checksum = NODE_ARCHIVES.get(archive_key)
    if checksum is None:
        sys.exit(f"Install Node.js 22 and npm on {platform.system()} {machine}, then rerun setup.")

    release = f"node-v{NODE_VERSION}-{system}-{architecture}"
    archive_name = release + extension
    print(f"Installing Node.js {NODE_VERSION} and npm into {NODE_DIR}", flush=True)
    with TemporaryDirectory(dir=VENV) as temporary:
        archive_path = Path(temporary) / archive_name
        url = f"https://nodejs.org/dist/v{NODE_VERSION}/{archive_name}"
        with urlopen(url, timeout=60) as response, archive_path.open("wb") as archive_file:
            shutil.copyfileobj(response, archive_file)
        with archive_path.open("rb") as archive_file:
            if hashlib.file_digest(archive_file, "sha256").hexdigest() != checksum:
                sys.exit(f"Checksum verification failed for {archive_name}.")

        if extension == ".zip":
            with ZipFile(archive_path) as archive:
                archive.extractall(temporary)
            # Copying also works in synced Windows folders that reject directory renames.
            shutil.copytree(Path(temporary) / release, NODE_DIR, dirs_exist_ok=True)
        else:
            with tarfile.open(archive_path) as archive:
                archive.extractall(temporary, filter="data")
            (Path(temporary) / release).rename(NODE_DIR)
        (NODE_DIR / ".installed").touch()


def main():
    if sys.version_info < (3, 12):
        sys.exit("Run setup with Python 3.12 or later.")

    python = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if Path(sys.prefix).resolve() != VENV.resolve():
        subprocess.run([sys.executable, "-m", "venv", str(VENV)], check=True)
    subprocess.run(
        [str(python), "-m", "pip", "install", "-r", "requirements/development.lock"],
        cwd=ROOT,
        check=True,
    )
    subprocess.run([str(python), "-m", "pip", "install", "--no-deps", "-e", "."], cwd=ROOT, check=True)
    subprocess.run([str(python), "-m", "pip", "check"], check=True)

    env = os.environ.copy()
    env["PATH"] = os.pathsep.join((str(NODE_BIN), env.get("PATH", os.defpath)))
    npm_name = "npm.cmd" if os.name == "nt" else "npm"
    incomplete_install = os.name == "nt" and NODE_DIR.exists() and not (NODE_DIR / ".installed").is_file()
    if incomplete_install or not (shutil.which(npm_name, path=env["PATH"]) and shutil.which("node", path=env["PATH"])):
        install_node()
    npm = shutil.which(npm_name, path=env["PATH"])
    if not npm:
        sys.exit("npm is unavailable after setup.")
    subprocess.run([npm, "ci"], cwd=ROOT, env=env, check=True)
    subprocess.run([npm, "run", "css:build"], cwd=ROOT, env=env, check=True)
    print(f"Setup complete. Build with \"{python}\" scripts/build.py")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Setup failed: {error}")
