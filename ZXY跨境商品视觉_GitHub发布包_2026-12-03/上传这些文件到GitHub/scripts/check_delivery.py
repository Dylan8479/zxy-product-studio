"""Check PNG and JPEG delivery headers and aspect ratios; not a visual review."""
import argparse
import json
import struct
from pathlib import Path
from prepare_job import load_job

def dimensions(path):
    data = path.read_bytes()
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 33 and data[12:16] == b"IHDR" and b"IEND" in data[-12:]:
        return struct.unpack(">II", data[16:24])
    if data.startswith(b"\xff\xd8") and data.endswith(b"\xff\xd9"):
        pos = 2
        while pos < len(data):
            if data[pos] != 255:
                raise ValueError("JPEG 标记损坏")
            while pos < len(data) and data[pos] == 255:
                pos += 1
            marker = data[pos]; pos += 1
            if marker in (0xD9, 0xDA):
                break
            if marker == 0x01 or 0xD0 <= marker <= 0xD7:
                continue
            length = int.from_bytes(data[pos:pos+2], "big")
            if length < 2 or pos + length > len(data):
                raise ValueError("JPEG 段损坏")
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                height, width = struct.unpack(">HH", data[pos+3:pos+7])
                return width, height
            pos += length
    raise ValueError("只支持有效 PNG/JPEG 文件头；其他格式请先另存或人工检查")

def check(job_path, folder):
    job, _ = load_job(job_path, require_images=False)
    folder = Path(folder)
    if not folder.is_dir():
        raise ValueError("成品目录不存在")
    results = []
    for shot in job["shots"]:
        files = [p for p in folder.iterdir() if p.is_file() and p.stem.casefold() == shot["id"].casefold() and p.suffix.lower() in (".png", ".jpg", ".jpeg")]
        item = {"id": shot["id"], "passed": False}
        try:
            if len(files) != 1:
                raise ValueError("需要且只能有一个同名 PNG/JPEG 成品")
            width, height = dimensions(files[0])
            if width <= 0 or height <= 0:
                raise ValueError("图片尺寸无效")
            a, b = map(int, shot["ratio"].split(":"))
            if abs((width / height) / (a / b) - 1) > 0.02:
                raise ValueError("实际比例与任务不符: %dx%d" % (width, height))
            item.update(passed=True, path=str(files[0].resolve()), width=width, height=height)
        except (ValueError, OSError, IndexError, struct.error) as error:
            item["error"] = str(error)
        results.append(item)
    return {"file_checks_passed": all(x["passed"] for x in results), "visual_review": "not-performed-by-script", "items": results}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("folder")
    args = parser.parse_args()
    try:
        report = check(args.job, args.folder)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if report["file_checks_passed"] else 1
    except (ValueError, OSError, TypeError) as error:
        print("输入失败：" + str(error))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
