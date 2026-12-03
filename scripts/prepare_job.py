"""Prepare image instructions. Does not call a model or generate images."""
import argparse
import json
import re
from pathlib import Path

def load_job(path, require_images=True):
    path = Path(path).resolve()
    job = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(job, dict):
        raise ValueError("任务必须为 JSON 对象")
    for key in ("product", "language", "palette"):
        if not isinstance(job.get(key), str) or not job[key].strip():
            raise ValueError("缺少非空字符串: " + key)
    for key in ("facts", "unknowns", "reference_images"):
        if not isinstance(job.get(key), list) or any(not isinstance(x, str) or not x.strip() for x in job[key]):
            raise ValueError("需要字符串数组: " + key)
    if not job["reference_images"]:
        raise ValueError("需要至少一张产品参照图")
    refs = [(path.parent / x).resolve() for x in job["reference_images"]]
    if require_images and any(not x.is_file() for x in refs):
        raise ValueError("参照图不存在，请替换示例路径")
    shots = job.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("shots 不能为空")
    seen = set()
    for shot in shots:
        if not isinstance(shot, dict):
            raise ValueError("镜头必须为对象")
        ident = shot.get("id", "")
        if not isinstance(ident, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", ident):
            raise ValueError("图片 id 不合法")
        if ident.casefold() in seen:
            raise ValueError("图片 id 重复")
        seen.add(ident.casefold())
        if shot.get("role") not in ("clean", "information", "lifestyle"):
            raise ValueError("role 不支持")
        ratio = shot.get("ratio", "")
        if not isinstance(ratio, str) or not re.fullmatch(r"[1-9][0-9]?:[1-9][0-9]?", ratio):
            raise ValueError("ratio 应为正整数宽高比")
        if not isinstance(shot.get("scene"), str) or not shot["scene"].strip():
            raise ValueError("scene 不能为空")
        if not isinstance(shot.get("copy"), list) or any(not isinstance(x, str) or not x.strip() for x in shot["copy"]):
            raise ValueError("copy 应为文字数组，可为空数组")
    return job, refs

def prepare(path):
    job, refs = load_job(path)
    recipes = json.loads((Path(__file__).resolve().parent.parent / "references" / "shot-recipes.json").read_text(encoding="utf-8"))
    prepared = []
    for shot in job["shots"]:
        recipe = recipes[shot["role"]]
        prompt = "\n".join([
            "生成一张独立电商商品图片。产品参照图约束外形、组件及颜色。",
            "商品：" + job["product"], "已确认事实：" + json.dumps(job["facts"], ensure_ascii=False),
            "以下内容未确认，不可作为宣传事实：" + json.dumps(job["unknowns"], ensure_ascii=False),
            "目标比例：" + shot["ratio"], "配色：" + job["palette"],
            "用途：" + recipe["purpose"], "构图规则：" + recipe["composition"],
            "表面处理：" + recipe["surface"], "具体画面：" + shot["scene"],
            "文字语言：" + job["language"], "画面仅使用这些准确文案：" + json.dumps(shot["copy"], ensure_ascii=False),
            "没有文案则不添加文字。保留商品结构，不添加虚假性能、标志或认证。",
            "场景图检查重力、支撑、接触阴影、光向和镜面反射；主图保持干净。"
        ])
        prepared.append(dict(shot, prompt=prompt))
    return {"stage": "prepared-not-generated", "reference_images": [str(x) for x in refs], "shots": prepared}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("job")
    parser.add_argument("output")
    args = parser.parse_args()
    try:
        result = prepare(args.job)
        dest = Path(args.output)
        dest.mkdir(parents=True, exist_ok=True)
        target = dest / "prepared-job.json"
        if target.exists():
            raise ValueError("输出已存在，请选择新目录以保留旧任务")
        target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(str(target.resolve()))
        return 0
    except (ValueError, OSError, TypeError) as error:
        print("准备失败：" + str(error))
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
