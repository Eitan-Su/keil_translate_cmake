package main

import (
	"bytes"
	"debug/elf"
	"encoding/binary"
	"os"
	"path/filepath"
	"testing"
)

func TestCheckMultiRegion(t *testing.T) {
	r := Request{Output: t.TempDir(), BuildDir: "build-gcc"}
	folder := filepath.Join(r.Output, r.BuildDir)
	if err := os.Mkdir(folder, 0700); err != nil {
		t.Fatal(err)
	}
	write := func(path string, contents []byte) {
		t.Helper()
		if err := os.WriteFile(path, contents, 0600); err != nil {
			t.Fatal(err)
		}
	}
	write(filepath.Join(r.Output, "conversion-report.json"), []byte(`{"memory_regions":[
		{"kind":"flash","origin":0,"length":1024},
		{"kind":"ram","origin":4096,"length":1024},
		{"kind":"ram","origin":8192,"length":256,"section":".kf_POOL","init":"uninit"},
		{"kind":"flash","origin":65536,"length":65536,"section":".kf_ICONS","init":"flash"}
	]}`))
	vectors := []byte{0, 20, 0, 0, 9, 0, 0, 0}
	resources := bytes.Repeat([]byte{1, 2, 3}, 12000)
	image := filepath.Join(folder, "test.ICONS.bin")
	write(image, resources)
	n := uint64(len(resources))
	f := &elf.File{
		FileHeader: elf.FileHeader{ByteOrder: binary.LittleEndian, Entry: 9},
		Sections: []*elf.Section{
			{SectionHeader: elf.SectionHeader{Name: ".isr_vector", Size: 8}, ReaderAt: bytes.NewReader(vectors)},
			{SectionHeader: elf.SectionHeader{Name: ".kf_POOL", Type: elf.SHT_NOBITS,
				Addr: 8192, Flags: elf.SHF_ALLOC | elf.SHF_WRITE, Size: 64}},
			{SectionHeader: elf.SectionHeader{Name: ".kf_ICONS", Type: elf.SHT_PROGBITS,
				Addr: 65536, Flags: elf.SHF_ALLOC, Size: n}, ReaderAt: bytes.NewReader(resources)},
		},
		Progs: []*elf.Prog{
			{ProgHeader: elf.ProgHeader{Type: elf.PT_LOAD, Vaddr: 8192, Memsz: 64}},
			{ProgHeader: elf.ProgHeader{Type: elf.PT_LOAD, Vaddr: 65536, Paddr: 65536, Filesz: n, Memsz: n}},
		},
	}
	check := func() {
		t.Helper()
		if _, err := verifyMemory(r, "test", f); err == nil {
			t.Fatal("invalid load or image accepted")
		}
	}
	got, err := verifyMemory(r, "test", f)
	if err != nil || len(got) != 1 || got[0].Name != "test.ICONS.bin" || got[0].Address != "0x00010000" {
		t.Fatalf("images: %+v, %v", got, err)
	}
	vectors[1]++
	check()
	vectors[1]--
	f.Progs[0].Filesz = 1
	check()
	f.Progs[0].Filesz = 0
	f.Sections[1].Addr++
	check()
	f.Sections[1].Addr--
	f.Progs[1].Paddr--
	check()
	f.Progs[1].Paddr++
	write(image, append(bytes.Clone(resources[:n-1]), 0))
	check()
	if err := os.Remove(image); err != nil {
		t.Fatal(err)
	}
	check()
}

func TestCopyMustLoadFromCodeRegion(t *testing.T) {
	flash := memoryRegion{Kind: "flash", Origin: 100, Length: 400}
	r := memoryRegion{Kind: "ram", Section: ".kf_DATA", Init: "copy", Origin: 5000, Length: 256}
	s := &elf.Section{SectionHeader: elf.SectionHeader{Name: r.Section, Type: elf.SHT_PROGBITS,
		Addr: 5000, Flags: elf.SHF_ALLOC | elf.SHF_WRITE, Size: 64}}
	p := &elf.Prog{ProgHeader: elf.ProgHeader{Type: elf.PT_LOAD, Vaddr: 5000, Paddr: 436, Filesz: 64, Memsz: 64}}
	f := &elf.File{Sections: []*elf.Section{s}, Progs: []*elf.Prog{p}}
	if _, err := r.section(f, flash); err != nil {
		t.Fatal(err)
	}
	p.Paddr++
	if _, err := r.section(f, flash); err == nil {
		t.Error("copied from outside flash")
	}
	p.Paddr--
	s.Name, r.Section = ".kf_../other", ".kf_../other"
	if _, err := r.section(f, flash); err == nil {
		t.Error("unsafe section name")
	}
}
