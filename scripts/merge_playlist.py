
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import hashlib
from pathlib import Path


def read_playlist(path):
    path = Path(path)

    if not path.exists():
        print(f"Skip missing file: {path}")
        return []

    content = path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    lines = [
        line.strip()
        for line in content.splitlines()
        if line.strip()
    ]

    if not lines or lines[0] != "#EXTM3U":
        raise ValueError(f"Invalid playlist: {path}")

    blocks = []
    current = []

    for line in lines[1:]:
        if line.startswith("#EXTM3U"):
            continue

        if line.startswith("#EXTINF:"):
            if current:
                blocks.append(current)
            current = [line]

        elif current:
            current.append(line)

    if current:
        blocks.append(current)

    return blocks


def block_key(block):
    url = next(
        (
            line for line in reversed(block)
            if line.startswith(("http://", "https://"))
        ),
        ""
    )

    extinf = next(
        (line for line in block if line.startswith("#EXTINF:")),
        ""
    )

    # 同名频道不同线路不删除
    raw = extinf + "|" + url

    return hashlib.sha256(
        raw.encode("utf-8")
    ).hexdigest()


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        action="append",
        required=True
    )

    parser.add_argument("--output", required=True)

    args = parser.parse_args()

    all_blocks = []
    seen = set()

    for filename in args.input:
        blocks = read_playlist(filename)

        print(f"{filename}: {len(blocks)} channels")

        for block in blocks:
            key = block_key(block)

            if key in seen:
                continue

            seen.add(key)
            all_blocks.append(block)

    if not all_blocks:
        raise RuntimeError("No channels to merge")

    result = ["#EXTM3U"]

    for block in all_blocks:
        result.extend(block)

    output = Path(args.output)
    temp = output.with_suffix(output.suffix + ".tmp")

    temp.write_text(
        "\n".join(result) + "\n",
        encoding="utf-8"
    )

    temp.replace(output)

    print("Merge completed.")
    print("Total channels:", len(all_blocks))
    print("Output:", output)


if __name__ == "__main__":
    main()
