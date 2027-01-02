package main

import (
	"bufio"
	"bytes"
	"context"
	"debug/elf"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"strconv"
	"strings"
	"time"
)

type artifact struct {
	Name    string `json:"name"`
	Bytes   int64  `json:"bytes"`
	Region  string `json:"region,omitempty"`
	Address string `json:"address,omitempty"`
}

var steps = regexp.MustCompile(`^\[\s*(\d+)/(\d+)\]`)
var percent = regexp.MustCompile(`^\[\s*(\d+)%\]`)
var diagnostic = regexp.MustCompile(`(?i)(fatal error|error:|cmake error|undefined reference|cannot find|failed:|multiple definition|overflowed|错误|失败)`)

// 工具输出只作为日志，生成器以外的子进程不能插入桌面协议消息。
func stream(ctx context.Context, dir, program string, args []string, input []byte, onLine func(string)) error {
	cmd := exec.CommandContext(ctx, program, args...)
	cmd.Dir = dir
	cmd.Stdin = bytes.NewReader(input)
	cmd.Env = append(os.Environ(), "PYTHONUTF8=1", "PYTHONDONTWRITEBYTECODE=1")
	cmd.WaitDelay = 3 * time.Second
	supervise(cmd)
	stdout, err := cmd.StdoutPipe()
	if err != nil {
		return err
	}
	cmd.Stderr = cmd.Stdout
	if err = cmd.Start(); err != nil {
		return err
	}
	scan := bufio.NewScanner(stdout)
	scan.Buffer(make([]byte, 8192), 4<<20)
	for scan.Scan() {
		onLine(strings.ToValidUTF8(scan.Text(), "�"))
	}
	if scan.Err() != nil {
		_ = cmd.Cancel()
	}
	err = cmd.Wait()
	if ctx.Err() != nil {
		return ctx.Err()
	}
	return errors.Join(err, scan.Err())
}
func engine() (string, []string, error) {
	if bin := os.Getenv("KEILFORGE_ENGINE"); bin != "" {
		if !filepath.IsAbs(bin) {
			return "", nil, errors.New("需要绝对的生成器位置")
		}
		return bin, nil, nil
	}
	py := os.Getenv("KEILFORGE_PYTHON")
	if py == "" {
		py = "python3"
		if platform() == "windows" {
			py = "python"
		}
	}
	script, err := filepath.Abs(filepath.Join("tools", "desktop_engine.py"))
	return py, []string{"-B", script}, err
}

func generate(ctx context.Context, r Request) ([]string, error) {
	bin, args, err := engine()
	if err != nil {
		return nil, err
	}
	raw, err := json.Marshal(r)
	if err != nil {
		return nil, err
	}
	warnings := []string{}
	last := ""
	err = stream(ctx, "", bin, args, raw, func(s string) {
		var e struct {
			Phase, Message, Warning string
			Current, Total          int
		}
		if json.Unmarshal([]byte(s), &e) == nil {
			if e.Phase == "generate" {
				progress(e.Phase, e.Message, e.Current, e.Total)
				return
			}
			if e.Warning != "" {
				warnings = append(warnings, e.Warning)
				logLine(e.Warning)
				return
			}
		}
		if s != "" {
			last = s
			logLine(s)
		}
	})
	if err != nil {
		return warnings, fmt.Errorf("%w · %s", err, last)
	}
	return warnings, nil
}

func verifyArtifacts(r Request, name string) ([]artifact, error) {
	suffixes := []string{".elf", ".hex", ".bin"}
	if r.Compiler == "armclang" {
		suffixes = []string{".axf"}
	}
	results := []artifact{}
	var extra []artifact
	for _, suffix := range suffixes {
		path := filepath.Join(r.Output, r.BuildDir, name+suffix)
		st, err := os.Lstat(path)
		if err != nil {
			return nil, err
		}
		if !st.Mode().IsRegular() || st.Size() == 0 {
			return nil, fmt.Errorf("固件无效 %s", path)
		}
		if suffix == ".elf" {
			f, e := elf.Open(path)
			if e != nil {
				return nil, e
			}
			defer f.Close()
			if f.Machine != elf.EM_ARM || f.Class != elf.ELFCLASS32 || f.Type != elf.ET_EXEC || f.Data != elf.ELFDATA2LSB {
				return nil, errors.New("未生成 ARM ELF32 可执行固件")
			}
			extra, err = verifyMemory(r, name, f)
			if err != nil {
				return nil, err
			}
		}
		results = append(results, artifact{Name: st.Name(), Bytes: st.Size()})
	}
	return append(results, extra...), nil
}

func build(ctx context.Context, r Request, name string) ([]artifact, error) {
	// 每次运行的完整日志只保存在本地，界面只保留最近的部分。
	report := Event{"status": "failed", "diagnostics": []string{}}
	folder := filepath.Join(r.Output, r.BuildDir)
	configure := []string{"-S", r.Output, "-B", folder, "-G", r.Generator, "-DCMAKE_BUILD_TYPE=Debug"}
	compile := []string{"--build", folder, "--parallel", "--config", "Debug"}
	if r.Generator != "Xcode" {
		compile = compile[:3]
	}
	var failure error
	var artifacts []artifact
	for _, step := range []struct {
		key, phase, label string
		args              []string
	}{
		{"configure", "configure", "配置 CMake", configure}, {"build", "compile", "编译源文件", compile},
	} {
		progress(step.phase, step.label, 0, 0)
		var buf strings.Builder
		first := ""
		linking := false
		child, stop := context.WithTimeout(ctx, 15*time.Minute)
		err := stream(child, r.Output, "cmake", step.args, nil, func(line string) {
			buf.WriteString(line + "\n")
			lower := strings.ToLower(line)
			if strings.Contains(lower, "linking ") {
				linking = true
				progress("link", "链接固件", 0, 0)
			} else if m := steps.FindStringSubmatch(line); !linking && m != nil {
				current, _ := strconv.Atoi(m[1])
				total, _ := strconv.Atoi(m[2])
				progress("compile", "编译源文件", current, total)
			} else if m := percent.FindStringSubmatch(line); !linking && m != nil {
				current, _ := strconv.Atoi(m[1])
				progress("compile", "编译源文件", current, 100)
			}
			if first == "" && diagnostic.MatchString(line) && !strings.HasPrefix(line, "FAILED:") {
				first = line
			}
			logLine(line)
		})
		stop()
		code := 0
		if err != nil {
			code = -1
			var exit *exec.ExitError
			if errors.As(err, &exit) {
				code = exit.ExitCode()
			}
			failure = fmt.Errorf("%s失败 · %w", step.label, err)
			if first != "" {
				failure = fmt.Errorf("%s · %s", step.label, first)
			}
			report["status"] = step.key + "_failed"
		}
		report[step.key] = Event{"command": append([]string{"cmake"}, step.args...), "return_code": code, "stdout": buf.String(), "stderr": "", "cancelled": ctx.Err() != nil}
		if err != nil {
			break
		}
	}
	if failure == nil {
		progress("artifact", "检查固件文件", 0, 0)
		artifacts, failure = verifyArtifacts(r, name)
		report["status"] = "success"
		if failure != nil {
			report["status"] = "artifact_failed"
		}
	}
	if failure != nil {
		report["diagnostics"] = []Event{{"category": report["status"], "message": failure.Error()}}
	}
	if ctx.Err() != nil {
		report["status"] = "cancelled"
	}
	raw, err := json.MarshalIndent(report, "", "  ")
	if err == nil {
		err = os.WriteFile(filepath.Join(r.Output, "build-validation.json"), raw, 0600)
	}
	return artifacts, errors.Join(failure, err)
}

func convert(ctx context.Context, r Request) (Event, error) {
	start := time.Now()
	progress("parse", "读取 Keil 工程", 0, 0)
	project, err := inspect(r.Project)
	if err != nil {
		return nil, err
	}
	if err = validateOptions(&r); err != nil {
		return nil, err
	}
	var target *Target
	for i, t := range project.Targets {
		if (r.Target == "" && !t.Prebuilt) || r.Target == t.Name {
			target = &project.Targets[i]
			break
		}
	}
	if (target == nil && r.Target == "") || (target != nil && target.Prebuilt) {
		return nil, errors.New("Nordic 预编译 HEX 仅用于烧录，请选择应用程序目标")
	}
	if target == nil {
		return nil, errors.New("原始工程中找不到所选目标")
	}
	if strings.ContainsAny(target.Artifact, "/\\:") || target.Artifact == "." || target.Artifact == ".." {
		return nil, errors.New("工程输出名必须为文件名")
	}
	if err = claimOutput(r); err != nil {
		return nil, err
	}
	logLine(fmt.Sprintf("Target %s · %s · %s", target.Name, target.Device, r.Generator))
	warnings, err := generate(ctx, r)
	if err != nil {
		return nil, err
	}
	if ctx.Err() != nil {
		return nil, ctx.Err()
	}
	info := Event{"target": target, "output": r.Output, "validated": r.Validate, "warnings": warnings, "buildDir": r.BuildDir}
	if r.Validate {
		files, e := build(ctx, r, target.Artifact)
		if e != nil {
			return nil, e
		}
		info["artifacts"] = files
	}
	info["elapsed"] = time.Since(start).Milliseconds()
	return info, nil
}
