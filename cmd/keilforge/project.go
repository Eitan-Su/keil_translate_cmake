package main

import (
	"encoding/xml"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"

	"github.com/Eitan-Su/keil_translate_cmake/devices"
)

type Target struct {
	Name     string `json:"name"`
	Device   string `json:"device"`
	Preset   string `json:"preset,omitempty"`
	Vendor   string `json:"vendor"`
	CPU      string `json:"cpu"`
	Pack     string `json:"pack"`
	Artifact string `json:"artifact"`
	Files    int    `json:"files"`
}

type Project struct {
	Path    string   `json:"path"`
	Name    string   `json:"name"`
	Targets []Target `json:"targets"`
}
type keilTarget struct {
	AdsCPU  string                                                   `xml:"TargetOption>TargetArmAds>ArmAdsMisc>AdsCpuType"`
	Name    string                                                   `xml:"TargetName"`
	Options struct{ Device, Vendor, Cpu, PackID, OutputName string } `xml:"TargetOption>TargetCommonOption"`
	Files   []struct {
		Path    string `xml:"FilePath"`
		Include string `xml:"FileOption>CommonProperty>IncludeInBuild"`
	} `xml:"Groups>Group>Files>File"`
}

var cpuPattern = regexp.MustCompile(`(?i)CPUTYPE\(\s*["']?([^"')]+)`)

func inspect(path string) (Project, error) {
	p := Project{Path: path, Name: filepath.Base(path)}
	ext := strings.ToLower(filepath.Ext(path))
	if !filepath.IsAbs(path) || (ext != ".uvprojx" && ext != ".uvproj") {
		return p, errors.New("请选择 .uvprojx 或 .uvproj 工程文件")
	}
	f, err := os.Open(path)
	if err != nil {
		return p, err
	}
	defer f.Close()
	info, err := f.Stat()
	if err != nil || !info.Mode().IsRegular() || info.Size() > 64<<20 {
		return p, errors.New("需要有效的工程文件，大小上限 64 MB")
	}
	var document struct {
		Targets []keilTarget `xml:"Targets>Target"`
	}
	if err = xml.NewDecoder(f).Decode(&document); err != nil {
		return p, fmt.Errorf("无法读取 Keil XML • %w", err)
	}
	for _, raw := range document.Targets {
		o := raw.Options
		t := Target{Name: strings.TrimSpace(raw.Name), Device: strings.TrimSpace(o.Device), Vendor: strings.TrimSpace(o.Vendor), Pack: strings.TrimSpace(o.PackID), Artifact: strings.TrimSpace(o.OutputName)}
		if m := cpuPattern.FindStringSubmatch(o.Cpu); len(m) > 1 {
			t.CPU = m[1]
		} else {
			t.CPU = strings.Trim(strings.TrimSpace(raw.AdsCPU), "\"")
		}
		if info := devices.Lookup(t.Device); info.Model != "" {
			t.Preset = info.Model
			if t.CPU == "" {
				t.CPU = info.CPU
			}
			if t.Vendor == "" {
				t.Vendor = info.Vendor
			}
		}
		if t.Artifact == "" {
			t.Artifact = t.Name
		}
		if t.Artifact == "" {
			t.Artifact = strings.TrimSuffix(p.Name, filepath.Ext(p.Name))
		}
		for _, file := range raw.Files {
			if strings.TrimSpace(file.Path) != "" && strings.TrimSpace(file.Include) != "0" {
				t.Files++
			}
		}
		p.Targets = append(p.Targets, t)
	}
	if len(p.Targets) == 0 {
		return p, errors.New("工程缺少可用的 Target 节点，请检查原始 Keil 文件")
	}
	return p, nil
}

var buildName = regexp.MustCompile("^[a-zA-Z0-9_][a-zA-Z0-9._-]{0,79}$")

func validateOptions(r *Request) error {
	if r.Compiler == "" {
		r.Compiler = "gcc"
	}
	if r.Compiler != "gcc" && r.Compiler != "armclang" {
		return errors.New("不支持的编译器")
	}
	if r.Host == "" {
		r.Host = platform()
	}
	if r.Generator == "" {
		r.Generator = "Ninja"
	}
	platforms := map[string][]string{"windows": {"Ninja", "MinGW Makefiles", "NMake Makefiles", "Unix Makefiles"}, "linux": {"Ninja", "Unix Makefiles"}, "macos": {"Ninja", "Unix Makefiles", "Xcode"}}
	valid := false
	for _, gen := range platforms[r.Host] {
		if gen == r.Generator {
			valid = true
		}
	}
	if !valid {
		return errors.New("所选系统与 CMake 生成器不匹配")
	}
	if r.Validate && r.Host != platform() {
		return errors.New("跨系统导出时请关闭本机编译验证")
	}
	if r.BuildDir == "" {
		r.BuildDir = "build-" + r.Compiler
	}
	if !buildName.MatchString(r.BuildDir) || strings.EqualFold(r.BuildDir, "cmake") {
		return errors.New("构建目录需使用独立的子目录名")
	}
	if !filepath.IsAbs(r.Output) || filepath.Dir(r.Output) == r.Output {
		return errors.New("请选择独立的输出目录")
	}
	return nil
}

// 空目录或同一输入专属的工作目录可以重复生成。禁止覆盖用户的其他工程。
func claimOutput(r Request) error {
	input, err := filepath.EvalSymlinks(r.Project)
	if err != nil {
		return err
	}
	if err = os.MkdirAll(r.Output, 0755); err != nil {
		return err
	}
	if info, e := os.Lstat(r.Output); e != nil || !info.IsDir() {
		return errors.New("输出目录应为本机目录，请勿使用符号链接")
	}
	out, err := filepath.EvalSymlinks(r.Output)
	if err != nil {
		return err
	}
	if rel, e := filepath.Rel(out, input); e == nil && filepath.IsLocal(rel) {
		return errors.New("输出目录包含原始工程，请改用独立的子目录")
	}
	marker := filepath.Join(out, ".keilforge-project")
	entries, err := os.ReadDir(out)
	if err != nil {
		return err
	}
	if len(entries) == 0 {
		f, e := os.OpenFile(marker, os.O_CREATE|os.O_EXCL|os.O_WRONLY, 0600)
		if e != nil {
			return e
		}
		_, e = f.WriteString(input)
		closeErr := f.Close()
		return errors.Join(e, closeErr)
	}
	for _, n := range entries {
		if n.Type()&os.ModeSymlink != 0 {
			return fmt.Errorf("输出目录含符号链接 %s，请改用空目录", n.Name())
		}
	}
	if info, e := os.Lstat(marker); e != nil || !info.Mode().IsRegular() || info.Size() != int64(len(input)) {
		return errors.New("该目录已有其他文件，请选择空目录或新建输出目录")
	}
	original, err := os.ReadFile(marker)
	if err != nil || string(original) != input {
		return errors.New("输出目录属于另一工程，请改用独立目录")
	}
	return nil
}
