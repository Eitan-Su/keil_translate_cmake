package devices

import (
	"encoding/csv"
	"os"
	"strings"
	"testing"
)

func TestCatalogMatchesFirmwareCases(t *testing.T) {
	file, err := os.Open("../tests/samples/presets.csv")
	if err != nil {
		t.Fatal(err)
	}
	defer file.Close()
	rows, err := csv.NewReader(file).ReadAll()
	if err != nil {
		t.Fatal(err)
	}
	vendors := map[string]bool{}
	for _, row := range rows[1:] {
		info := Lookup("-" + strings.ToLower(row[0]))
		if info.Model == "" || info.Vendor == "" || info.CPU != "Cortex-"+row[1] {
			t.Errorf("device %s resolved to %+v, expected %s", row[0], info, row[1])
		}
		vendors[info.Vendor] = true
	}
	if len(rows) < 51 || len(vendors) != 16 {
		t.Fatalf("unexpected coverage: %d cases, %d vendors", len(rows)-1, len(vendors))
	}
}

func TestCatalogAliases(t *testing.T) {
	for _, name := range []string{"", "nRF52832", "nRF52832_QFAZ", "CH32V203C8T6", "STM32F103C8junk"} {
		if got := Lookup(name); got.Model != "" {
			t.Errorf("ambiguous or unknown device %q resolved to %+v", name, got)
		}
	}
	for name, want := range map[string]string{
		"NRF52832-QFAB":     "nRF52832_xxAB",
		"STM32H745ZIT6:CM4": "STM32H745ZITx",
		"samd21g18a":        "ATSAMD21G18A",
	} {
		if got := Lookup(name); got.Model != want {
			t.Errorf("%s resolved to %+v, expected %s", name, got, want)
		}
	}
}

func TestProcessorSelection(t *testing.T) {
	for _, row := range []struct{ model, pname, cpu, defs, processor, wantCPU string }{
		{"STM32H745ZIT6:CM4", "", "Cortex-M7", "", "CM4", "Cortex-M4"},
		{"STM32H745ZIT6", "Cortex-M7", "", "", "CM7", "Cortex-M7"},
		{"STM32H745ZIT6", "", "", "CORE_CM4=1", "CM4", "Cortex-M4"},
		{"nRF5340", "", "Cortex-M33", "NRF_NETWORK,NRF_APPLICATION", "", ""},
		{"nRF5340", "", "", "NRF_NETWORK;DEBUG", "Network", "Cortex-M33"},
		{"LPC55S69", "", "Cortex-M33", "", "", ""},
		{"LPC55S69", "cm33_core1", "", "", "cm33_core1", "Cortex-M33"},
	} {
		got := LookupTarget(row.model, row.pname, row.cpu, row.defs)
		if got.Model == "" || got.CPU != row.wantCPU || got.Processor != row.processor {
			t.Errorf("%+v resolved to %+v", row, got)
		}
	}
	if got := LookupTarget("nRF52832", "", "", "NRF52832_XXAB"); got.Model != "nRF52832_xxAB" {
		t.Errorf("density macro was ignored: %+v", got)
	}
}
