"""Translate the stock HC32 ARMASM operations before SystemInit."""

from pathlib import Path
import re


def reset(model: str, source: Path, entries: list[str]) -> list[str] | None:
    # Preserve the order and the addresses of the five SRAM3 wait-state writes.
    if model.startswith("HC32F460") and source.stem.lower() == "startup_hc32f46x":
        prefix = ["SET_SRAM3_WAIT"]
        writes = ((0x40050804, 0x77), (0x4005080C, 0x77), (0x40050800, 0x1100),
                  (0x40050804, 0x76), (0x4005080C, 0x76))
        for address, value in writes:
            prefix += [f"LDR R0, =0x{address:X}", f"MOV R1, #0x{value:X}", "STR R1, [R0]"]
        generated = ["    " + line.lower() for line in prefix[1:]]
        count = 160
    elif any(model.startswith(family) and source.stem.lower() == startup for family, startup in (
            ("HC32F072", "startup_hc32f072"), ("HC32L19", "startup_hc32l19x"),
            ("HC32L13", "startup_hc32l13x"))):
        prefix = ["LDR R0, =0x20000000", "LDR R2, =0x0", "MOVS R1, #0", "ADD R1, PC,#0",
                  "CMP R1, R0", "BLS RAMCODE", "ADD R2, R0,R2", "RAMCODE",
                  "LDR R0, =0xE000ED08", "STR R2, [R0]"]
        generated = ["    ldr r0, =0x20000000", "    movs r2, #0", "    mov r1, pc",
                     "    cmp r1, r0", "    bls .Lhc32_vtor", "    adds r2, r0, r2",
                     ".Lhc32_vtor:", "    ldr r0, =0xe000ed08", "    str r2, [r0]"]
        count = 48
    else:
        return None
    text = re.sub(r";[^\n]*", "", source.read_text(encoding="utf-8", errors="ignore"))
    body = re.search(r"(?ms)^Reset_Handler\s+PROC\b(.*?)^\s*ENDP\b", text)
    expected = ["EXPORT Reset_Handler [WEAK]", "IMPORT SystemInit", "IMPORT __main", *prefix,
                "LDR R0, =SystemInit", "BLX R0", "LDR R0, =__main", "BX R0"]
    if (not body or " ".join(body[1].split()) != " ".join(expected)
            or len(entries) != count or entries[:2] != ["__initial_sp", "Reset_Handler"]):
        raise ValueError(f"{model} 的复位指令或向量表与标准启动文件有差异，请核对 {source.name}")
    return [*generated, "    bl SystemInit"]


def flash_sections(sources: list[Path], origin: int) -> str:
    icg, commands = [], []
    for source in sources:
        if source.name.lower() == "hc32f46x_icg.c" and source.is_file():
            text = source.read_text(encoding="utf-8", errors="ignore")
            if 'section(".icg_sec")' in text and "at(0x400)" in text:
                if origin:
                    raise ValueError("HC32F460 ICG 配置要求 0x400 固定地址，请核对应用分区")
                icg.extend([
                    "  .icg_sec 0x400 : { KEEP(*(.icg_sec)) } > FLASH",
                    '  ASSERT(SIZEOF(.icg_sec) == 0 || SIZEOF(.icg_sec) == 32, "Invalid HC32 ICG length")',
                ])
        if source.name == "console.c" and source.is_file() and source.with_suffix(".h").is_file():
            text = source.read_text(encoding="utf-8", errors="ignore")
            header = source.with_suffix(".h").read_text(encoding="utf-8", errors="ignore")
            if ('section("ConsoleCmdTab")' in header and "__console_cmd_start" in text
                    and "__console_cmd_end" in text):
                commands.extend([
                    "  .console_cmd : ALIGN(4) { __console_cmd_start = .;",
                    "    KEEP(*(ConsoleCmdTab ConsoleCmdTab.*)) __console_cmd_end = .; } > FLASH",
                    '  ASSERT(SIZEOF(.console_cmd) > 0, "Empty ConsoleCmdTab")',
                ])
    # Keep the fixed address before variable-length command tables in any project order.
    return "\n".join(icg + commands)
