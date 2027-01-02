"""旧版 ARMCC 嵌入汇编与寄存器接口。只在已核对的输入上生成兼容副本。"""

import hashlib
from pathlib import Path
import re


def fingerprint(*paths):
    return hashlib.sha256(b"\0".join(p.read_bytes().replace(b"\r\n", b"\n") for p in paths)).hexdigest()


def _cm3_assembly(text):
    """V7.2.0 的五个无栈帧入口。保留原寄存器表、优先级表达式和异常返回方式。"""
    wanted = {"vPortSVCHandler", "vPortStartFirstTask", "xPortPendSVHandler",
              "vPortSetInterruptMask", "vPortClearInterruptMask"}

    def convert(m):
        name = m[1]
        if name not in wanted:
            raise ValueError("FreeRTOS CM3 入口不匹配")
        wanted.remove(name)
        instructions = ['".syntax unified\\n"']
        for line in re.sub(r"/\*.*?\*/", "", m[2], flags=re.S).splitlines():
            line = line.strip()
            if not line or line == "PRESERVE8" or line.startswith("extern "):
                continue
            line = line.replace("configMAX_SYSCALL_INTERRUPT_PRIORITY",
                                '" KF_STRING(configMAX_SYSCALL_INTERRUPT_PRIORITY) "')
            instructions.append('"' + line + '\\n"')
        code = "\n        ".join(instructions)
        return f'__attribute__((naked)) void {name}(void)\n{{\n    __asm volatile(\n        {code});\n}}'

    body = re.sub(r"(?ms)^__asm void (\w+)\(\s*void\s*\)\s*\{(.*?)^\}", convert, text)
    if wanted:
        raise ValueError("FreeRTOS CM3 移植层的汇编入口不完整")
    return "#define KF_STR(x) #x\n#define KF_STRING(x) KF_STR(x)\n" + body


def stage_port(source, cpu, includes, destination, translate_cm0):
    """匹配移植层源码和头文件，禁止仅凭版本或目录名替换任务切换代码。"""
    src = source.parent
    inc = src.parent / "Inc" if src.name == "Src" else src
    macro = inc / "portmacro.h"
    if not macro.is_file() or not source.is_file():
        return None
    identity = fingerprint(source, macro)
    header = macro.read_bytes().replace(b"\r\n", b"\n")
    if cpu == "cortex-m3" and identity == "2d1375ed7944fdeff52c932bf3bf29e2e2d718a2f9e7c708397a89e1fb5ce44f":
        version = "7.2.0/ARM_CM3"
        code = _cm3_assembly(source.read_text(encoding="utf-8"))
        # 头文件与任务源码处于同一个目录，双引号包含须继续使用原目录。
        include = None
    elif cpu == "cortex-m0plus" and (identity, inc != src) in {
        ("07da754b033d77ab3e350d56f8815739e9144461785be39f01a579ba892736b0", False),
        ("40618ee4b002ca9183ab404cf65f23f5c39f1923f1fdd12d4c1465ad9dbcd0de", True),
    }:
        if str(inc) not in includes:
            return None
        include = inc
        text = source.read_text(encoding="utf-8", errors="surrogateescape")
        # 新版内核在 ALIGN 后标记缩进范围。
        code, ok = translate_cm0(text.replace("/* *INDENT-ON* */", ""))
        if not ok:
            raise ValueError("FreeRTOS CM0 上下文切换指令转换不完整")
        header = header.replace(b"__disable_irq()", b'__asm volatile ("cpsid i" ::: "memory")')
        header = header.replace(b"__enable_irq()", b'__asm volatile ("cpsie i" ::: "memory")')
        if inc == src:
            version = "9.0.0/ARM_CM0"
            configs = [Path(d) / "FreeRTOSConfig.h" for d in includes if (Path(d) / "FreeRTOSConfig.h").is_file()]
            if len(configs) == 1 and re.search(rb"#define\s+configCPU_CLOCK_HZ\s+\(\s*SystemCoreClock\s*\)",
                                               configs[0].read_bytes()):
                candidates = {p.resolve() for d in includes for p in Path(d).glob("system_*.h")
                              if re.search(rb"\bextern\s+uint32_t\s+SystemCoreClock\s*;", p.read_bytes())}
                if len(candidates) != 1:
                    raise ValueError("FreeRTOS 需要唯一的 SystemCoreClock 声明，请核对系统头文件")
                code = f'#include "{candidates.pop().name}"\n' + code
        else:
            version = "11.1.0/ARM_CM0"
            header, count = re.subn(rb"__asm\s*\{\s*/\*[^/]*\*/\s*mrs ulCurrentInterrupt, ipsr\s*/\*[^/]*\*/\s*\}",
                                    b'__asm volatile ("mrs %0, ipsr" : "=r"(ulCurrentInterrupt));', header)
            if count != 1:
                raise ValueError("无法核对 CM0 的中断上下文判断")
    else:
        return None

    output = destination / "cmake" / "sources" / "FreeRTOS" / version
    output.mkdir(parents=True, exist_ok=True)
    if inc != src:
        # The kernel's portable.h includes portmacro.h with quotes. Keep
        # matching kernel headers together, leaving application headers alone.
        for p in inc.glob("*.h"):
            if p.is_file() and p != macro and not p.is_symlink():
                data = p.read_bytes()
                if b"FreeRTOS Kernel V11.1.0" in data[:500]:
                    (output / p.name).write_bytes(data)
    (output / "port.c").write_bytes(code.encode("utf-8", errors="surrogateescape"))
    (output / "portmacro.h").write_bytes(header)
    return include, output.resolve()


def register_overload(text, folders):
    """ArmCC 的 uint32_t 在 GCC 上可能是 unsigned long。保留 volatile 访问，禁止跨类型引用强转。"""
    if not re.search(r'\bSetReg\s*\(', text):
        return text
    for match in re.finditer(r'(?m)^[ \t]*#\s*include\s+"([\w.-]+\.hpp)"[^\n]*', text):
        header = next((Path(d) / match[1] for d in folders if (Path(d) / match[1]).is_file()), None)
        if not header or fingerprint(header) != "085794ee1590e96a74df834bc624cd7bc31f4a4dc91e765079aa74edecdf0cb3":
            continue
        body = header.read_text(encoding="utf-8").split("inline void SetReg", 1)[1].split("void HardWare_Init", 1)[0]
        overload = ('\nstatic_assert(sizeof(unsigned long) == 4, "32-bit GPIO registers");\n'
                    'inline void SetReg' + body.replace("volatile unsigned int", "volatile unsigned long"))
        return text[:match.end()] + overload + text[match.end():]
    return text


def helix_assembly(source, cpu):
    """Translate the directives in two known Helix Thumb-2 files, retaining instruction order."""
    known = {
        "asmmisc_rvds.s": "f2f5e30a84f33011b08604831e6042ff52f86c5cbc18acfc41132b3b874e2c5d",
        "asmpoly_thumb2_rvds.s": "32be6194f22e1cb6aef679762ada77360b6d7aa2240b4e65017b86306c6a27ab",
    }
    if (cpu not in ("cortex-m3", "cortex-m4", "cortex-m7") or source.name not in known
            or not source.is_file() or fingerprint(source) != known[source.name]):
        return None
    output = [".syntax unified", ".thumb", ".text", ".balign 4"]
    macro = False
    for raw in source.read_text(encoding="utf-8").splitlines():
        line, _, comment = raw.partition(";")
        line = line.strip()
        if comment:
            output.append("@ " + comment)
        words = line.split()
        if not words or words[0] in {"AREA", "THUMB", "REQUIRE8", "PRESERVE8", "END", "GBLA"}:
            continue
        if macro:
            output.append(".macro " + line.replace("$", ""))
            macro = False
        elif line == "MACRO":
            macro = True
        elif line == "MEND":
            output.append(".endm")
        elif words[1:2] == ["RN"]:
            output.append(f"{words[0]} .req {words[2]}")
        elif words[1:2] == ["SETA"]:
            output.append(f".equ {words[0]}, {line.split('SETA', 1)[1].strip()}")
        elif words[0] == "EXPORT":
            output.append(".global " + words[1])
        elif words[1:2] == ["PROC"]:
            function = words[0]
            output.extend([f".type {function}, %function", ".thumb_func", function + ":"])
        elif line == "ENDP":
            output.append(f".size {function}, .-{function}")
        elif line in ("LoopPS", "LoopPM"):
            output.append(line + ":")
        else:
            output.append("    " + line.replace("$", "\\"))
    return "\n".join(output) + "\n"
