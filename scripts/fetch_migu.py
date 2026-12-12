
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import os
import sys
import time
import urllib.request
from pathlib import Path


def fetch(url, timeout):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 IPTV-Migu-Updater/1.0",
            "Accept": "*/*",
        },
    )

    with urllib.request.urlopen(
        request, timeout=timeout
    ) as response:
        data = response.read()

    return data.decode("utf-8-sig", errors="replace")


def validate_m3u(content):
    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    if not lines or lines[0] != "#EXTM3U":
        raise ValueError("Invalid M3U header")

    channels = 0
    pending = False

    for line in lines:
        if line.startswith("#EXTINF:"):
            pending = True
        elif pending and not line.startswith("#"):
            if line.startswith(("http://", "https://")):
                channels += 1
                pending = False

    if channels < 1:
        raise ValueError("No valid channels found")

    return channels


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--url", required=True)
    parser.add_argument("--output", default="MiguTV.m3u")
    parser.add_argument("--timeout", type=int, default=900)

    args = parser.parse_args()

    output = Path(args.output)
    deadline = time.monotonic() + args.timeout

    last_error = None

    while time.monotonic() < deadline:
        try:
            print("Fetching:", args.url)

            content = fetch(args.url, 30)
            count = validate_m3u(content)

            # 原子写入，失败不覆盖旧文件
            temp = output.with_suffix(output.suffix + ".tmp")
            temp.write_text(
                content.rstrip() + "\n",
                encoding="utf-8"
            )
            os.replace(temp, output)

            print(f"Success: {count} channels")
            print(f"Saved: {output}")

            return

        except Exception as exc:
            last_error = exc
            print("Waiting for Migu service:", exc)
            time.sleep(15)

    raise RuntimeError(
        f"Migu fetch failed: {last_error}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        sys.exit(1)
