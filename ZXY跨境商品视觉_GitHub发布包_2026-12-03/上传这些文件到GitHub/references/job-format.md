# 商品任务 JSON

UTF-8 JSON 对象。脚本只校验并准备图像任务，不分析图片或执行生图。

- product：非空商品描述。
- facts：已确认事实字符串数组。
- unknowns：待确认事项字符串数组。
- reference_images：参照图路径数组；相对路径以任务文件目录解析。脚本要求文件存在，但不保证视觉解码成功，Agent 仍应查看。
- language：图片文字语言。
- palette：产品原色及背景配色说明。
- shots：非空数组，每项含 id（英文数字连字符下划线）、role（clean/information/lifestyle）、ratio（如 3:4）、scene（画面安排）、copy（准确文案字符串数组）。每张图片文件以 id 命名。

运行：`python scripts/prepare_job.py examples/snorkel.json 任务输出目录`。先替换示例路径。脚本生成 prepared-job.json，含每张图的内部指令及绝对参照路径。把它交给具备生图能力的 Agent 执行。

验收：`python scripts/check_delivery.py examples/snorkel.json 成品目录`。检查 PNG/JPEG 文件头和实际比例，不能代替完整解码或视觉审查。返回码 0 为文件检查通过，1 为交付问题，2 为输入错误。比例允许 2% 像素取整误差。
