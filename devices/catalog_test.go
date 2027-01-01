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
