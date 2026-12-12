
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import os
import sys
import time
import urllib.request
import urllib.error
from pathlib import Path


def fetch(url):
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0",
            "Accept": "*/*",
        },
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        body = response.read()
        content_type = response.headers.get("Content-Type", "")

    return body, content_type


def validate_m3u(content):
    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    if not lines or not lines[0].startswith("#EXTM3U"):
        preview = content[:500].replace("\n", "\\n")
        raise ValueError(
            f"Invalid M3U response. Content preview: {preview}"
        )

    channels = 0
    pending = False

    for line in lines[1:]:
        if line.startswith("#EXTINF:"):
            pending = True

        elif pending and not line.startswith("#"):
            if line.startswith(("http://", "https://")):
                channels += 1
                pending = False

    return channels


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("--url", required=True)
    parser.add_argument("--output", default="MiguTV.m3u")
    parser.add_argument("--timeout", type=int, default=180)

    args = parser.parse_args()

    output = Path(args.output)
    deadline = time.monotonic() + args.timeout

    last_error = None

    while time.monotonic() < deadline:
        try:
            print("Fetching:", args.url)

            body, content_type = fetch(args.url)

            content = body.decode(
                "utf-8-sig",
                errors="replace"
            )

            print("Content-Type:", content_type)
            print("Response bytes:", len(body))
            print("Response preview:", repr(content[:300]))

            count = validate_m3u(content)

            if count < 1:
                raise RuntimeError("M3U contains no playable channels")

            temp = output.with_suffix(".m3u.tmp")

            temp.write_text(
                content.rstrip() + "\n",
                encoding="utf-8"
            )

            os.replace(temp, output)

            print(f"SUCCESS: {count} channels")
            print(f"Saved: {output}")

            return

        except ValueError:
            # 非 M3U 响应属于明确错误，不再浪费15分钟重试
            raise

        except Exception as exc:
            last_error = exc
            print("Temporary failure:", repr(exc))
            time.sleep(15)

    raise RuntimeError(
        f"Fetch timeout: {last_error}"
    )


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("ERROR:", exc, file=sys.stderr)
        sys.exit(1)
