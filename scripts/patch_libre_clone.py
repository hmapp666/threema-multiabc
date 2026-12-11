#!/usr/bin/env python3
"""
Turns the `libre` flavor of threema-android into an installable clone with its
own package name, label, media folder and icon background colour, so several
copies can run side by side with the official Threema app in one Android profile.

Usage:
    python3 patch_libre_clone.py <threema-android dir> --id a --name "Threema A" [--icon-bg "#1E5BD8"]

    -> package ch.threema.app.libre.a, label "Threema A", media folder "ThreemaA"

The script only touches three lines of the libre block in app/build.gradle.kts
(plus one colour in res/values/colors.xml). If upstream changes those lines,
it stops with an error instead of silently building the wrong app.
"""
import argparse
import re
import sys
from pathlib import Path

PACKAGE_PREFIX = "ch.threema.app.libre."
ABI_TO_RUST = {"arm64-v8a": "arm64", "armeabi-v7a": "arm", "x86_64": "x86_64", "x86": "x86"}


def find_block(text: str, header: str) -> tuple[int, int]:
    start = text.find(header)
    if start < 0:
        sys.exit(f"{header!r} not found - upstream build file changed")
    depth = 0
    for i in range(text.index("{", start), len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return start, i + 1
    sys.exit(f"could not find end of {header!r}")


def sub_once(text: str, pattern: str, repl: str, what: str) -> str:
    new, n = re.subn(pattern, lambda _m: repl, text)
    if n != 1:
        sys.exit(f"{what}: expected exactly one match for {pattern!r}, got {n} - upstream changed")
    return new


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo", type=Path)
    ap.add_argument("--id", required=True, help="package suffix, e.g. 'a'")
    ap.add_argument("--name", required=True, help="label on the home screen")
    ap.add_argument("--icon-bg", help="icon background colour, e.g. '#1E5BD8'")
    ap.add_argument("--abis", default="",
                    help="comma-separated Android ABIs to build, e.g. 'arm64-v8a' "
                         "(default: all four upstream ABIs). Fewer ABIs = much lighter build.")
    args = ap.parse_args()

    if not re.fullmatch(r"[a-z][a-z0-9_]*", args.id):
        sys.exit("id must be lowercase letters/digits/underscore, starting with a letter")
    if args.icon_bg and not re.fullmatch(r"#[0-9A-Fa-f]{6}", args.icon_bg):
        sys.exit("icon-bg must look like #RRGGBB")
    if '"' in args.name or "\\" in args.name or "$" in args.name:
        sys.exit("name must not contain quotes, backslashes or $")

    app_id = PACKAGE_PREFIX + args.id
    media_path = re.sub(r"[^A-Za-z0-9]", "", args.name) or f"Threema{args.id}"

    gradle = args.repo / "app" / "build.gradle.kts"
    text = gradle.read_text(encoding="utf-8")
    start, end = find_block(text, 'create("libre") {')
    block = text[start:end]
    block = sub_once(block, r'applicationId = "ch\.threema\.app\.libre"',
                     f'applicationId = "{app_id}"', "applicationId")
    block = sub_once(block, r'appName = "Threema Libre"',
                     f'appName = "{args.name}"', "appName")
    block = sub_once(block, r'stringBuildConfigField\("MEDIA_PATH", "ThreemaLibre"\)',
                     f'stringBuildConfigField("MEDIA_PATH", "{media_path}")', "MEDIA_PATH")
    text = text[:start] + block + text[end:]

    abis = [a.strip() for a in args.abis.split(",") if a.strip()]
    if abis:
        unknown = [a for a in abis if a not in ABI_TO_RUST]
        if unknown:
            sys.exit(f"unknown ABI(s) {unknown}; allowed: {', '.join(ABI_TO_RUST)}")
        # Rust targets for libthreema (rust-android plugin) ...
        rust = ", ".join(f'"{ABI_TO_RUST[a]}"' for a in abis)
        text = sub_once(text, r'targets = listOf\("x86_64", "arm64", "arm", "x86"\)',
                        f"targets = listOf({rust})", "cargo targets")
        # ... and the ABIs packaged into the APK.
        inc = ", ".join(f'"{a}"' for a in abis)
        text = sub_once(text, r'include\("armeabi-v7a", "x86", "arm64-v8a", "x86_64"\)',
                        f"include({inc})", "ABI splits")

    gradle.write_text(text, encoding="utf-8")

    if args.icon_bg:
        colors = args.repo / "app" / "src" / "main" / "res" / "values" / "colors.xml"
        ctext = colors.read_text(encoding="utf-8")
        ctext = sub_once(ctext, r'<color name="ic_launcher_background">#[0-9A-Fa-f]{6,8}</color>',
                         f'<color name="ic_launcher_background">{args.icon_bg}</color>', "icon colour")
        colors.write_text(ctext, encoding="utf-8")

    print(f"patched: package={app_id} name={args.name!r} media={media_path} "
          f"icon_bg={args.icon_bg or 'unchanged'} abis={args.abis or 'all'}")


if __name__ == "__main__":
    main()
