"""桌面版的生成适配层。保留经过工程验证的芯片兼容规则。"""
import contextlib
import json
from pathlib import Path
import sys

if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from keil_to_cmake import GenerationOptions, KeilProjectToCMake


class DesktopProject(KeilProjectToCMake):
    def _vscode_workspace_root(self, output_path):
        # 桌面版只在选定的输出目录中生成 VS Code 配置。
        return output_path


def main():
    stream = sys.stdout
    options = json.loads(sys.stdin.buffer.readline().decode("utf-8"))

    def event(**values):
        print(json.dumps(values, ensure_ascii=True), file=stream, flush=True)

    def progress(value, message):
        event(phase="generate", current=value, total=100, message=message)

    project = DesktopProject(
        options["Project"], options["MDK"] or None, target_name=options["Target"] or None
    )
    settings = GenerationOptions(
        compiler=options["Compiler"], host_os=options["Host"], generator=options["Generator"],
        debug_probe=options["Probe"] or "default", debug_backend=options["Backend"] or "default",
        build_dir=options["BuildDir"], export_vsc_settings=options["VSCode"]
    ).normalized()
    with contextlib.redirect_stdout(sys.stderr):
        if not project.parse():
            raise ValueError(project.last_error or "工程解析失败")
        destination = Path(options["Output"])
        if not project.generate_cmake(str(destination), options["VSCode"], settings, progress):
            raise ValueError(project.last_error or "工程生成失败")
    for warning in project.warnings:
        event(warning=warning)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"转换失败 · {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
