package main

import (
	"bytes"
	"debug/elf"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
)

// memoryRegion mirrors the generated linker's memory_regions in conversion-report.json.
type memoryRegion struct {
	Kind, Init, Section string
	Origin, Length      uint64
}

var regionName = regexp.MustCompile(`^\.kf_[A-Za-z_][A-Za-z0-9_]*$`)

func (r memoryRegion) contains(addr, size uint64) bool {
	return size > 0 && addr >= r.Origin && size <= r.Length && addr-r.Origin <= r.Length-size
}

// Only read uncompressed, allocated sections with an unambiguous load address.
func (r memoryRegion) section(f *elf.File, flash memoryRegion) (*elf.Section, error) {
	bad := fmt.Errorf("ELF 分区 %s 的地址、大小或初始化方式与转换报告不符", r.Section)
	if !regionName.MatchString(r.Section) || r.Origin >= 1<<32 || r.Length > 1<<32-r.Origin {
		return nil, bad
	}
	s := f.Section(r.Section)
	if s == nil || s.Addr != r.Origin || !r.contains(s.Addr, s.Size) ||
		s.Flags&(elf.SHF_ALLOC|elf.SHF_COMPRESSED) != elf.SHF_ALLOC {
		return nil, bad
	}
	var load *elf.Prog
	for _, p := range f.Progs {
		if p.Type == elf.PT_LOAD && p.Vaddr <= s.Addr && s.Addr+s.Size <= p.Vaddr+p.Memsz {
			if load != nil || p.Filesz > p.Memsz {
				return nil, bad
			}
			load = p
		}
	}
	if load == nil {
		return nil, bad
	}
	offset := s.Addr - load.Vaddr
	switch r.Init {
	case "uninit", "zero":
		if r.Kind != "ram" || s.Type != elf.SHT_NOBITS || load.Filesz > offset {
			return nil, bad
		}
	case "copy", "flash":
		if s.Type != elf.SHT_PROGBITS || offset+s.Size > load.Filesz || load.Off+offset != s.Offset {
			return nil, bad
		}
		addr := load.Paddr + offset
		if r.Init == "flash" {
			if r.Kind != "flash" || s.Flags&elf.SHF_WRITE != 0 || addr != s.Addr {
				return nil, bad
			}
		} else if r.Kind != "ram" || !flash.contains(addr, s.Size) {
			return nil, bad
		}
	default:
		return nil, bad
	}
	return s, nil
}

// Large fonts and resources should not require two in-memory copies.
func checkImage(path string, section *elf.Section) error {
	info, err := os.Lstat(path)
	if err != nil {
		return err
	}
	bad := fmt.Errorf("分区固件 %s 与 ELF 内容不符", path)
	if !info.Mode().IsRegular() || uint64(info.Size()) != section.Size || section.ReaderAt == nil {
		return bad
	}
	image, err := os.Open(path)
	if err != nil {
		return err
	}
	defer image.Close()
	var actual, expected [32 << 10]byte
	for offset := int64(0); offset < info.Size(); {
		n := min(int64(len(actual)), info.Size()-offset)
		if _, err := io.ReadFull(image, actual[:n]); err != nil {
			return err
		}
		if _, err := section.ReadAt(expected[:n], offset); err != nil || !bytes.Equal(expected[:n], actual[:n]) {
			return bad
		}
		offset += n
	}
	return nil
}

func verifyMemory(r Request, name string, f *elf.File) ([]artifact, error) {
	raw, err := os.ReadFile(filepath.Join(r.Output, "conversion-report.json"))
	if err != nil {
		return nil, err
	}
	var report struct {
		Regions []memoryRegion `json:"memory_regions"`
	}
	if err := json.Unmarshal(raw, &report); err != nil || len(report.Regions) == 0 {
		return nil, err
	}
	regions := report.Regions
	if len(regions) < 2 || regions[0].Kind != "flash" || regions[1].Kind != "ram" {
		return nil, errors.New("转换报告中缺少主代码区或主数据区")
	}
	vector := f.Section(".isr_vector")
	var buf [8]byte
	if vector == nil || vector.Addr != regions[0].Origin || vector.Size < 8 || vector.ReaderAt == nil {
		return nil, errors.New("向量表与主代码区起点不符")
	}
	if _, err := vector.ReadAt(buf[:], 0); err != nil {
		return nil, err
	}
	stack := uint64(f.ByteOrder.Uint32(buf[:4]))
	if stack%8 != 0 || !regions[1].contains(stack-4, 4) || uint64(f.ByteOrder.Uint32(buf[4:])) != f.Entry {
		return nil, errors.New("向量表栈顶或复位入口与生成的内存布局不符")
	}
	var images []artifact
	for _, region := range regions[2:] {
		section, err := region.section(f, regions[0])
		if err != nil {
			return nil, err
		}
		if region.Init == "flash" {
			label := strings.TrimPrefix(region.Section, ".kf_")
			filename := name + "." + label + ".bin"
			if err := checkImage(filepath.Join(r.Output, r.BuildDir, filename), section); err != nil {
				return nil, err
			}
			images = append(images, artifact{Name: filename, Bytes: int64(section.Size), Region: label,
				Address: fmt.Sprintf("0x%08X", region.Origin)})
		}
	}
	return images, nil
}
