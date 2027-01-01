/* 最小编译样例。用于检验工具链和向量表，不操作开发板。 */
static volatile unsigned int ticks;

void Reset_Handler(void) {
    ticks = 0;
    for (;;) {
        ++ticks;
    }
}

__attribute__((used, section(".isr_vector")))
const unsigned int vectors[] = { 0x20005000u, (unsigned int)Reset_Handler };
