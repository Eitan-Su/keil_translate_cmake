"""Generate the GitHub project index from the four application test catalogs."""

from pathlib import Path
import sys
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sdk_sources import load_catalog
from tools.check_applications import SUITES, expected_targets


INDEX = ROOT / "docs/application_targets.md"


def render():
    catalogs = {group: load_catalog(path, [], {}) for group, path in SUITES.items()}
    counts = {}
    for group, catalog in catalogs.items():
        cases = expected_targets(catalog)
        counts[group] = len({k[:2] for k in cases}), len(cases), sum(case["sources"] for case in cases.values())
    lines = [
        "# 公开应用、SDK 与配套固件的构建目标", "",
        "按原始工程文件去重，每个构建目标单列。点击工程文件名可查看对应版本的 Keil 工程。"
        "编译单元数按该目标启用的 Keil 文件计算。RTE、链接记录和组件补充项另列在"
        "[验证基线](regression_baseline.md)。[批量验证说明](batch_validation.md#第三方应用工程)"
        "包含运行命令，[累计记录](verified_keil_projects.md)另含本地 Pack 工程和未通过项。", "",
        "| 检查组 | 工程 | 目标 | 编译单元 |", "| --- | ---: | ---: | ---: |",
    ]
    for group, (projects, targets, sources) in counts.items():
        lines.append(f"| [{group}](#{group}) | {projects} | {targets} | {sources:,} |")
    totals = [sum(col) for col in zip(*counts.values())]
    lines.extend([f"| 合计 | {totals[0]} | {totals[1]} | {totals[2]:,} |", "",
                  "索引由 `python -B tools/application_index.py` 生成。各组 JSON 记录归档 SHA-256、完整目录、"
                  "业务函数、向量与分区预期。以下表格只显示部分检查项。"])
    for group, catalog in catalogs.items():
        lines.extend(["", f"## {group}", "", f"[{SUITES[group].name}](../tools/{SUITES[group].name})"])
        for sdk in catalog:
            _, owner, repo, _, ref = urlsplit(sdk["source"]["url"]).path.split("/")
            github = f"https://github.com/{owner}/{repo}"
            lines.extend(["", f"### {sdk['id']} · [{owner}/{repo} `{ref[:12]}`]({github}/tree/{ref})", "",
                          "| 工程 | 目标 | 器件 | 编译单元 | 部分检查项 |", "| --- | --- | --- | ---: | --- |"])
            for (_, path, target), case in expected_targets([sdk]).items():
                url = f"{github}/blob/{ref}/{quote(path)}"
                file = f"[`{Path(path).name}`]({url})"
                checks = case["modules"] + case["functions"][:2]
                label = "、".join(f"`{item}`" for item in checks)
                lines.append(f"| {file} | `{target}` | `{case['device']}` | {case['sources']} | {label} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    INDEX.write_text(render(), encoding="utf-8", newline="\n")
