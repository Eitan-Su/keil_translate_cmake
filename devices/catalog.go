// Package devices provides offline model lookup for the desktop inspector.
// Both the converter and the inspector read the same generated alias table.
package devices

import (
	_ "embed"
	"encoding/json"
	"strings"
	"sync"
)

//go:embed catalog.json
var catalog json.RawMessage

func Catalog() json.RawMessage { return catalog }

type Summary struct{ Model, CPU, Vendor string }

var index = sync.OnceValue(func() map[string]Summary {
	var data struct {
		Sources  map[string]struct{ Vendor string }
		Profiles []struct {
			Models []string
			Source string
			Cores  []struct{ CPU string }
		}
		Aliases map[string]string
	}
	if err := json.Unmarshal(catalog, &data); err != nil {
		panic(err)
	}
	result := make(map[string]Summary)
	for _, p := range data.Profiles {
		cpu := ""
		if len(p.Cores) == 1 {
			cpu = p.Cores[0].CPU
		}
		for _, model := range p.Models {
			result[strings.ToUpper(model)] = Summary{model, cpu, data.Sources[p.Source].Vendor}
		}
	}
	for alias, name := range data.Aliases {
		result[alias] = result[strings.ToUpper(name)]
	}
	return result
})

func Lookup(name string) Summary {
	name, _, _ = strings.Cut(name, ":")
	return index()[strings.ToUpper(strings.TrimLeft(strings.TrimSpace(name), "-"))]
}
