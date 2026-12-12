
#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
M3U 播放列表合并工具

用法：
python scripts/merge_playlist.py \
    --input ShaanxiTV.m3u \
    --input MiguTV.m3u \
    --output IPTV.m3u
"""

import argparse
import os
import sys
import tempfile
from pathlib import Path


def read_playlist(path):
    """读取并解析 M3U 文件，返回频道块列表。"""

    file_path = Path(path)

    if not file_path.exists():
        raise FileNotFoundError(f"文件不存在：{path}")

    if not file_path.is_file():
        raise ValueError(f"不是有效文件：{path}")

    content = file_path.read_text(
        encoding="utf-8-sig",
        errors="replace"
    )

    lines = content.splitlines()

    # 去除空行
    lines = [line.strip() for line in lines if line.strip()]

    if not lines:
        raise ValueError(f"播放列表为空：{path}")

    # 兼容带属性的 M3U 文件头
    if not lines[0].startswith("#EXTM3U"):
        raise ValueError(
            f"Invalid playlist: {path}\n"
            f"实际文件头：{lines[0][:200]}"
        )

    blocks = []
    current_block = []

    for line in lines[1:]:

        # 新频道开始
        if line.startswith("#EXTINF:"):

            # 保存上一个频道
            if current_block:
                blocks.append(current_block)

            current_block = [line]

        elif current_block:
            # 当前频道的其他属性或播放地址
            current_block.append(line)

    # 保存最后一个频道
    if current_block:
        blocks.append(current_block)

    # 过滤没有播放地址的无效频道
    valid_blocks = []

    for block in blocks:
        has_url = any(
            not line.startswith("#")
            for line in block
        )

        if has_url:
            valid_blocks.append(block)

    if not valid_blocks:
        raise ValueError(f"没有找到有效频道：{path}")

    print(f"{path}: {len(valid_blocks)} channels")

    return valid_blocks


def get_stream_url(block):
    """从频道块中提取播放地址。"""

    for line in block:
        line = line.strip()

        if not line or line.startswith("#"):
            continue

        if line.startswith(("http://", "https://", "rtsp://", "rtmp://")):
            return line

    return None


def merge_playlists(input_files):
    """合并多个 M3U 播放列表，并按播放地址去重。"""

    merged_blocks = []
    seen_urls = set()

    total_count = 0
    duplicate_count = 0

    for filename in input_files:

        blocks = read_playlist(filename)

        for block in blocks:

            total_count += 1

            url = get_stream_url(block)

            if not url:
                print(
                    f"跳过无效频道：{block[0]}",
                    file=sys.stderr
                )
                continue

            # 按完整播放地址去重
            if url in seen_urls:
                duplicate_count += 1
                continue

            seen_urls.add(url)
            merged_blocks.append(block)

    print()
    print("========== 合并统计 ==========")
    print(f"输入频道：{total_count}")
    print(f"重复频道：{duplicate_count}")
    print(f"有效频道：{len(merged_blocks)}")

    if not merged_blocks:
        raise ValueError("合并后没有有效频道")

    return merged_blocks


def write_playlist(output_file, blocks):
    """安全写入合并后的 M3U 文件。"""

    output_path = Path(output_file)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # 统一使用标准 M3U 文件头
    lines = ["#EXTM3U"]

    for block in blocks:
        lines.extend(block)

    content = "\n".join(lines) + "\n"

    # 临时文件写入，成功后再替换目标文件
    fd, temp_path = tempfile.mkstemp(
        prefix="playlist_",
        suffix=".m3u",
        dir=str(output_path.parent)
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(content)

        os.replace(temp_path, output_path)

    except Exception:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise

    print()
    print("========== 输出结果 ==========")
    print(f"输出文件：{output_path}")
    print(f"频道数量：{len(blocks)}")
    print(f"文件大小：{output_path.stat().st_size} bytes")


def main():

    parser = argparse.ArgumentParser(
        description="合并多个 M3U IPTV 播放列表"
    )

    parser.add_argument(
        "--input",
        action="append",
        required=True,
        help="输入 M3U 文件，可重复指定"
    )

    parser.add_argument(
        "--output",
        required=True,
        help="输出 M3U 文件"
    )

    args = parser.parse_args()

    try:

        print("========== 开始合并 IPTV ==========")

        blocks = merge_playlists(args.input)

        write_playlist(args.output, blocks)

        print()
        print("SUCCESS: IPTV playlist merged successfully")

    except Exception as e:

        print(
            f"ERROR: {e}",
            file=sys.stderr
        )

        sys.exit(1)


if __name__ == "__main__":
    main()
