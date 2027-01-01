"""Translate the fixed-selector HT32F52342/52 ARMASM startup, including BootProcess."""
import re


def startup(text):
    source = re.sub(r";[^\n]*", "", text)
    constants = {k: int(v, 0) for k, v in re.findall(
        r"(?m)^[ \t]*(\w+)[ \t]+EQU[ \t]+(0x[\da-fA-F]+|\d+)[ \t]*$", source)}
    selector = constants.get("USE_HT32_CHIP_SET")
    if not selector or selector != constants.get("HT32F52342_52"):
        raise ValueError("HT32F52342/52: the startup chip selector requires review")
    table = re.search(r"(?ms)^__Vectors[ \t]*\n(.*?)^Reset_Handler\s+PROC\b", source)
    body = re.search(r"(?ms)^BootProcess\s+PROC\b(.*?)^\s*ENDP\b", source)
    if not table or not body:
        raise ValueError("HT32F52342/52: incomplete startup")

    entries, active = [], [True]
    for raw in table[1].splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.startswith("IF "):
            values = []
            for term in line[3:].split("||"):
                match = re.fullmatch(r"\(USE_HT32_CHIP=(HT32\w+)\)", term.strip())
                if not match or match[1] not in constants:
                    raise ValueError(f"HT32: unsupported interrupt selector {line}")
                values.append(constants[match[1]])
            active.append(selector in values)
        elif line == "ELSE" and len(active) > 1:
            active[-1] = not active[-1]
        elif line == "ENDIF" and len(active) > 1:
            active.pop()
        elif word := re.fullmatch(r"DCD\s+(\w+)", line):
            if all(active):
                value = word[1]
                entries.append(hex(constants[value]) if value in constants else value)
        else:
            raise ValueError(f"HT32: unsupported vector directive {line}")
    if len(active) != 1 or len(entries) != 48 or entries[1] != "Reset_Handler":
        raise ValueError("HT32F52342/52: expected 48 vector entries")

    # Retain the original startup instructions and the branches between local
    # labels. Never replace a device-specific pre-SystemInit routine by a stub.
    routine = ['.section .text.BootProcess,"ax",%progbits', ".type BootProcess, %function",
               ".thumb_func", "BootProcess:"]
    for raw in body[1].splitlines():
        if not raw.strip():
            continue
        instruction = re.fullmatch(
            r"(?:(BP\d+)\s+)?(LDR|STR|CMP|BNE|BEQ|B|BX|LSLS|LSRS|DSB)(?:\s+([\w.,#=\[\] \t]+))?",
            raw.strip(),
        )
        if not instruction:
            raise ValueError(f"HT32: unsupported BootProcess instruction {raw.strip()}")
        label, op, args = instruction.groups()
        if label:
            routine.append(label + ":")
        routine.append(f"    {op} {args or ''}".rstrip())
    if not routine[-1].strip().upper().endswith("LR"):
        raise ValueError("HT32: incomplete BootProcess return")
    routine.extend([".size BootProcess, .-BootProcess", ".ltorg"])
    return entries, routine
