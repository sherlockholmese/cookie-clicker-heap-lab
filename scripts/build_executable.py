"""Build a native executable and zip it (with flag.txt) with its executable permissions intact."""

from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
NAME = "cookie-clicker-pwn"
FLAG = "bctf{t1m3_t0_g3t_st4rted}\n"


def main() -> None:
    is_macos = sys.platform == "darwin"
    is_windows = sys.platform == "win32"
    subprocess.run(
        [
            sys.executable,
            "-m",
            "PyInstaller",
            "--noconfirm",
            "--clean",
            "--noupx",
            "--name", NAME,
            "--paths", str(ROOT),
            "--distpath", str(ROOT / "dist"),
            "--workpath", str(ROOT / "build" / "pyinstaller"),
            "--specpath", str(ROOT / "build"),
            "--collect-data", "cookie_clicker",
            "--onedir" if is_macos else "--onefile",
            *(["--windowed"] if is_macos or is_windows else []),
            # PyInstaller converts the PNG to .ico/.icns (needs Pillow). Linux
            # executables have no embedded icon; the window icon is set at runtime.
            *(["--icon", str(ROOT / "cookie_clicker" / "assets" / "icon.png")] if is_macos or is_windows else []),
            str(ROOT / "scripts" / "executable_entry.py"),
        ],
        cwd=ROOT,
        check=True,
    )

    bundle = ROOT / "dist" / (f"{NAME}.app" if is_macos else f"{NAME}.exe" if is_windows else NAME)
    executable = bundle / "Contents" / "MacOS" / NAME if is_macos else bundle
    with tempfile.TemporaryDirectory() as workdir:
        subprocess.run([str(executable), "--help"], cwd=workdir, check=True, timeout=60)

    system = "macos" if is_macos else "windows" if is_windows else "linux"
    architecture = {"amd64": "x64", "x86_64": "x64", "aarch64": "arm64"}.get(
        platform.machine().lower(), platform.machine().lower()
    )
    archive = ROOT / "dist" / f"{NAME}-{system}-{architecture}.zip"
    archive.unlink(missing_ok=True)

    with tempfile.TemporaryDirectory() as stage_dir:
        stage = Path(stage_dir)
        (stage / "flag.txt").write_text(FLAG, encoding="utf-8")
        if is_macos:
            # ditto keeps the .app's framework symlinks and permissions; Python's
            # zipfile would follow the symlinks and break the code signature.
            subprocess.run(["ditto", str(bundle), str(stage / bundle.name)], check=True)
            subprocess.run(
                ["ditto", "-c", "-k", "--norsrc", "--noextattr", "--noacl", str(stage), str(archive)],
                check=True,
            )
        else:
            with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as output:
                # from_file records st_mode, so the Linux binary keeps its +x bit.
                for path, arcname in ((bundle, bundle.name), (stage / "flag.txt", "flag.txt")):
                    output.write(path, arcname)
    print(f"Built {archive}", flush=True)

if __name__ == "__main__":
    main()
