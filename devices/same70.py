"""Port the SAME70 Xplained internal-flash MDK template without changing the SDK."""
from dataclasses import dataclass
from pathlib import Path
import re


@dataclass(frozen=True)
class FlashLayout:
    stack: int
    heap: int
    sdram: int
    sdram_size: int


def flash_layout(text, flash_start, flash_size, ram_start, ram_size):
    """Accept only the board's known split into RW data, heap and stack."""
    normalized = " ".join(re.sub(r";[^\n]*", "", text).split())
    match = re.fullmatch(
        r"LR_IROM1 (0x\w+) (0x\w+) \{ Vector_region (0x\w+) \+0 \{ startup_sam\.o \(vectors, \+First\) \} "
        r"ROM \+0 \{ \.ANY \(\+RO\) \} RW_IRAM1 (0x\w+) (0x\w+) \{ \.ANY \(\+RW \+ZI\) \} "
        r"ARM_LIB_HEAP \+0 ALIGN 8 EMPTY (0x\w+) \{ \} ARM_LIB_STACK \+0 EMPTY (0x\w+) \{ \} "
        r"SDRAM (0x\w+) (0x\w+) \{ \.ANY \(sdram_region\) \} \}", normalized)
    if not match:
        raise ValueError("SAME70 仅识别内置 Flash 的标准分区，请核对 SDRAM、TCM 或 QSPI 设置")
    flash, size, vectors, ram, rw, heap, stack, sdram, external = map(lambda n: int(n, 16), match.groups())
    if ((flash, size, ram, rw + heap + stack) != (flash_start, flash_size, ram_start, ram_size)
            or vectors != flash or not stack or stack % 8 or heap % 8):
        raise ValueError("SAME70 工程的内存配置与分区文件有差异")
    return FlashLayout(stack, heap, sdram, external)


def startup(text):
    """Keep the SDK vector list, TCM settings and LowLevelInit in the original order."""
    if not all(item in text for item in ('#include "same70.h"', 'LowLevelInit();', 'SCB->VTOR',
                                          'Image$$ARM_LIB_STACK$$ZI$$Limit', 'Image$$Vector_region$$Base')):
        raise ValueError("SAME70 启动文件与标准模板有差异")
    changes = [
        ('__INLINE void Reset_Handler(void);', 'void Reset_Handler(void);'),
        ('#pragma arm section rodata = "vectors"', '__attribute__((used, section(".isr_vector")))'),
        ('extern void __main(void);', """
extern unsigned int _sdata, _edata, _sidata, _sbss, _ebss;
extern void __libc_init_array(void);
extern int main(void);"""),
        ('__main();', """
    const unsigned int *from = &_sidata;
    for (volatile unsigned int *p = &_sdata; p < &_edata; ++p) *p = *from++;
    for (volatile unsigned int *p = &_sbss; p < &_ebss; ++p) *p = 0;
    __libc_init_array();
    (void)main();"""),
    ]
    for old, new in changes:
        if text.count(old) != 1:
            raise ValueError(f"SAME70 启动文件需要核对 {old}")
        text = text.replace(old, new)
    return (text.replace("#pragma arm section", "")
            .replace("Image$$ARM_LIB_STACK$$ZI$$Limit", "_estack")
            .replace("Image$$Vector_region$$Base", "_vector_base")
            .replace("extern int Image$$Vector_region$$Limit;", ""))


def translate(source: Path):
    text = source.read_text(encoding="utf-8")
    if source.name == "startup_sam.c":
        return startup(text)
    if source.name == "workaround.s":
        # The MDK object only references the vector table for retention.
        if " ".join(text.split()) == "AREA WORKAROUND,CODE,READONLY EXTERN __vector_table LDR r0,=__vector_table ALIGN END":
            return ".syntax unified\n.thumb\n.section .text.WORKAROUND,\"ax\"\nldr r0,=__vector_table\n.balign 4\n.ltorg\n"
    if source.name == "retarget.c" and "DBG_PutChar(ch);" in text and "#include <stdio.h>" in text:
        return text.replace("#include <stdio.h>", "#include <stdio.h>\n#undef ferror") + """
__attribute__((weak)) int _write(int fd, char *buf, int len) {
    (void)fd;
    for (int i = 0; i < len; ++i) DBG_PutChar((uint8_t)buf[i]);
    return len;
}
"""
    raise ValueError(f"SAME70 需要核对 {source.name} 的编译器接口")
