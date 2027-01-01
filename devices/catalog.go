// Package devices provides offline model lookup for the desktop inspector.
// Both the converter and the inspector read the same generated alias table.
package devices

import (
	_ "embed"
	"encoding/json"
	"regexp"
	"strings"
	"sync"
)

//go:embed catalog.json
var catalog json.RawMessage

func Catalog() json.RawMessage { return catalog }

type Summary struct{ Model, CPU, Vendor, Processor string }

type core struct {
	Name, CPU string
	Defines   []string
}

type entry struct {
	model, vendor string
	cores         []core
}

var index = sync.OnceValue(func() map[string]entry {
	var data struct {
		Sources  map[string]struct{ Vendor string }
		Profiles []struct {
			Models []string
			Source string
			Cores  []core
		}
		Aliases map[string]string
	}
	if err := json.Unmarshal(catalog, &data); err != nil {
		panic(err)
	}
	result := make(map[string]entry)
	for _, p := range data.Profiles {
		for _, model := range p.Models {
			result[strings.ToUpper(model)] = entry{model, data.Sources[p.Source].Vendor, p.Cores}
		}
	}
	for alias, name := range data.Aliases {
		result[alias] = result[strings.ToUpper(name)]
	}
	return result
})

func Lookup(name string) Summary {
	return LookupTarget(name, "", "", "")
}

func processorKey(s string) string {
	s = strings.ToUpper(strings.TrimSpace(s))
	s = strings.Replace(s, "CORTEX-M", "CM", 1)
	return strings.Replace(strings.Replace(s, "CM0PLUS", "CM0P", 1), "CM0+", "CM0P", 1)
}

var defineSeparator = regexp.MustCompile(`[,;\s]+`)

// LookupTarget follows the same precedence as devices.lookup. Two M33s
// require an explicit processor name or a unique core-specific define.
func LookupTarget(name, processor, cpu, definitions string) Summary {
	model, suffix, _ := strings.Cut(name, ":")
	if suffix != "" {
		processor = suffix
	}
	key := strings.ToUpper(strings.TrimLeft(strings.TrimSpace(model), "-"))
	record := index()[key]
	defined := make(map[string]bool)
	for _, token := range defineSeparator.Split(definitions, -1) {
		macro, _, _ := strings.Cut(token, "=")
		defined[macro] = true
	}
	if record.model == "" && strings.HasPrefix(key, "NRF5") && len(key) == 8 {
		for d := range defined {
			if strings.HasPrefix(d, key+"_") && strings.ToUpper(index()[d].model) == d {
				if record.model != "" {
					return Summary{}
				}
				record = index()[d]
			}
		}
	}
	result := Summary{Model: record.model, Vendor: record.vendor}
	unique := func(matches func(core) bool) bool {
		var selected *core
		for i, c := range record.cores {
			if matches(c) {
				if selected != nil {
					return false
				}
				selected = &record.cores[i]
			}
		}
		if selected == nil {
			return false
		}
		result.CPU = selected.CPU
		if len(record.cores) > 1 {
			result.Processor = selected.Name
		}
		return true
	}
	if processor != "" {
		p := processorKey(processor)
		if !unique(func(c core) bool { return p == processorKey(c.Name) }) {
			unique(func(c core) bool { return p == processorKey(c.CPU) })
		}
	} else if len(record.cores) == 1 {
		result.CPU = record.cores[0].CPU
	} else if !unique(func(c core) bool { return processorKey(cpu) == processorKey(c.CPU) }) {
		unique(func(c core) bool {
			for _, d := range c.Defines {
				if defined[d] && (d == "NRF_NETWORK" || d == "NRF_APPLICATION" ||
					strings.HasPrefix(d, "CORE_") || strings.HasPrefix(d, "CPU_")) {
					return true
				}
			}
			return false
		})
	}
	return result
}
