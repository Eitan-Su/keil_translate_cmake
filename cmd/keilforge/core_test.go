package main

import (
	"context"
	"os"
	"path/filepath"
	"runtime"
	"strings"
	"testing"
	"unicode/utf8"
)

func sample(t testing.TB) string {
	t.Helper()
	path, err := filepath.Abs("../../tests/samples/pulse/Pulse.uvprojx")
	if err != nil {
		t.Fatal(err)
	}
	return path
}

func TestInspect(t *testing.T) {
	p, err := inspect(sample(t))
	if err != nil {
		t.Fatal(err)
	}
	want := Target{Name: "Pulse", Vendor: "STMicroelectronics", Device: "STM32F103C8", Preset: "STM32F103C8", CPU: "Cortex-M3", Files: 1, Artifact: "Pulse"}
	if len(p.Targets) != 1 || p.Targets[0] != want {
		t.Fatalf("unexpected project %+v", p)
	}
}

func TestDevicePresets(t *testing.T) {
	src := filepath.Join(t.TempDir(), "chip.uvprojx")
	xml := `<Project><Targets>
	<Target><TargetName>A</TargetName><TargetOption><TargetCommonOption><Device>-GD32E230C8T6</Device></TargetCommonOption></TargetOption></Target>
	<Target><TargetName>B</TargetName><TargetOption><TargetCommonOption><Device>STM32H745ZIT6</Device></TargetCommonOption></TargetOption></Target>
	<Target><TargetName>C</TargetName><TargetOption><TargetCommonOption><Device>AT32F415RCT7</Device><Vendor>Custom</Vendor></TargetCommonOption>
	<TargetArmAds><ArmAdsMisc><AdsCpuType>"custom-core"</AdsCpuType></ArmAdsMisc></TargetArmAds></TargetOption></Target>
	</Targets></Project>`
	if err := os.WriteFile(src, []byte(xml), 0600); err != nil {
		t.Fatal(err)
	}
	p, err := inspect(src)
	if err != nil {
		t.Fatal(err)
	}
	a, b, c := p.Targets[0], p.Targets[1], p.Targets[2]
	if a.CPU != "Cortex-M23" || a.Vendor != "GigaDevice" || a.Preset != "GD32E230C8" ||
		b.Preset != "STM32H745ZITx" || b.CPU != "" || c.CPU != "custom-core" || c.Vendor != "Custom" {
		t.Fatalf("preset overrides: %+v", p)
	}
}

func TestMultipleTargetsAndFileExclusion(t *testing.T) {
	src := filepath.Join(t.TempDir(), "固件.UVPROJ")
	xml := `<Project><Targets><Target><TargetName> A </TargetName><Groups><Group><Files>
    <File><FilePath>skip.c</FilePath><FileOption><CommonProperty><IncludeInBuild>0</IncludeInBuild></CommonProperty></FileOption></File>
    <File><FilePath>build.c</FilePath></File>
  </Files></Group>
  <Group><GroupOption><CommonProperty><IncludeInBuild> 0 </IncludeInBuild></CommonProperty></GroupOption>
  <Files><File><FilePath>other_core/main.c</FilePath></File></Files></Group></Groups></Target>
  <Target><TargetName>固件</TargetName><TargetOption><TargetCommonOption><OutputName>main</OutputName></TargetCommonOption></TargetOption></Target>
  </Targets></Project>`
	if err := os.WriteFile(src, []byte(xml), 0600); err != nil {
		t.Fatal(err)
	}
	p, err := inspect(src)
	if err != nil || len(p.Targets) != 2 || p.Targets[0].Name != "A" || p.Targets[0].Files != 1 || p.Targets[1].Artifact != "main" {
		t.Fatalf("%+v (%v)", p, err)
	}
	if _, err := convert(context.Background(), Request{Project: src, Output: t.TempDir(), Target: "missing"}); err == nil {
		t.Fatal("missing target accepted")
	}
}

func TestInspectInvalid(t *testing.T) {
	for _, doc := range []string{"", "<Project/>", "<Project>"} {
		src := filepath.Join(t.TempDir(), "bad.uvprojx")
		if err := os.WriteFile(src, []byte(doc), 0600); err != nil {
			t.Fatal(err)
		}
		if _, err := inspect(src); err == nil {
			t.Fatalf("accepted %s", doc)
		}
	}
	if _, err := inspect("relative.uvprojx"); err == nil {
		t.Fatal("accepted relative path")
	}
}

func TestInspectProcessorAndFlashOnlyTarget(t *testing.T) {
	path := filepath.Join(t.TempDir(), "sample.uvprojx")
	doc := `<Project><Targets>
	<Target><TargetName>flash_mbr</TargetName><TargetOption><TargetCommonOption>
	<OutputDirectory>..\components\softdevice\mbr\hex\</OutputDirectory><OutputName>mbr.hex</OutputName>
	</TargetCommonOption></TargetOption></Target>
	<Target><TargetName>flash_app</TargetName><TargetOption><TargetCommonOption>
	<Device>nRF5340_xxAA</Device><Pname>Application</Pname><OutputName>app.hex</OutputName>
	</TargetCommonOption></TargetOption></Target>
	<Target><TargetName>network</TargetName><TargetOption><TargetCommonOption>
	<Device>nRF5340</Device></TargetCommonOption><TargetArmAds><Cads><VariousControls>
	<Define>DEBUG,NRF_NETWORK</Define></VariousControls></Cads></TargetArmAds></TargetOption></Target>
	</Targets></Project>`
	if err := os.WriteFile(path, []byte(doc), 0600); err != nil {
		t.Fatal(err)
	}
	project, err := inspect(path)
	if err != nil || len(project.Targets) != 3 {
		t.Fatalf("%+v: %v", project, err)
	}
	flash, app, net := project.Targets[0], project.Targets[1], project.Targets[2]
	if !flash.Prebuilt || app.Prebuilt || app.Processor != "Application" || net.Processor != "Network" {
		t.Fatalf("unexpected selection: %+v", project.Targets)
	}
	if _, err := convert(context.Background(), Request{Project: path, Output: t.TempDir(), Target: flash.Name}); err == nil || !strings.Contains(err.Error(), "HEX") {
		t.Fatalf("prebuilt target must stop before generation: %v", err)
	}
}

func TestSettings(t *testing.T) {
	out := t.TempDir()
	r := Request{Output: out}
	if err := validateOptions(&r); err != nil || r.Host != platform() || r.BuildDir != "build-gcc" || r.Generator != "Ninja" {
		t.Fatalf("%+v (%v)", r, err)
	}
	other := "macos"
	if runtime.GOOS == "darwin" {
		other = "linux"
	}
	for _, invalid := range []Request{
		{Output: out, Host: other, Validate: true},
		{Output: out, Host: "linux", Generator: "NMake Makefiles"},
		{Output: out, Host: "unknown"},
		{Output: out, Compiler: "custom"},
		{Output: out, BuildDir: "../escape"},
		{Output: out, BuildDir: "cmake"},
		{Output: "relative"},
	} {
		if err := validateOptions(&invalid); err == nil {
			t.Fatalf("invalid options accepted %+v", invalid)
		}
	}
}

func TestProtectProjectAndOtherOutput(t *testing.T) {
	base := t.TempDir()
	project := filepath.Join(base, "Board.uvprojx")
	if err := os.WriteFile(project, []byte("original"), 0600); err != nil {
		t.Fatal(err)
	}
	dir := filepath.Join(base, "out")
	r := Request{Project: project, Output: dir}
	for i := 0; i < 2; i++ {
		if err := claimOutput(r); err != nil {
			t.Fatal(err)
		}
	}
	if err := claimOutput(Request{Project: sample(t), Output: dir}); err == nil {
		t.Fatal("reused output for another input")
	}
	if err := claimOutput(Request{Project: project, Output: base}); err == nil {
		t.Fatal("output contains project")
	}
	unrelated := t.TempDir()
	if err := os.WriteFile(filepath.Join(unrelated, "main.c"), []byte("keep"), 0600); err != nil {
		t.Fatal(err)
	}
	if err := claimOutput(Request{Project: project, Output: unrelated}); err == nil {
		t.Fatal("claimed nonempty folder")
	}
	if runtime.GOOS != "windows" {
		if err := os.Symlink(project, filepath.Join(dir, "CMakeLists.txt")); err != nil {
			t.Fatal(err)
		}
		if err := claimOutput(r); err == nil {
			t.Fatal("accepted linked output")
		}
	}
}

func TestRejectWrongArchitectureOrEmptyArtifact(t *testing.T) {
	r := Request{Output: t.TempDir(), BuildDir: "build", Compiler: "gcc"}
	dir := filepath.Join(r.Output, r.BuildDir)
	if err := os.Mkdir(dir, 0755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(filepath.Join(dir, "Pulse.elf"), []byte("invalid"), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := verifyArtifacts(r, "Pulse"); err == nil {
		t.Fatal("invalid ELF accepted")
	}
	r.Compiler = "armclang"
	if err := os.WriteFile(filepath.Join(dir, "Pulse.axf"), nil, 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := verifyArtifacts(r, "Pulse"); err == nil {
		t.Fatal("empty AXF accepted")
	}
}

func TestPromptRedactsAndAsksForConsent(t *testing.T) {
	project := sample(t)
	output := filepath.Join(t.TempDir(), "workspace-private")
	raw := project + "\n" + output + "/main.o\nAPI_KEY=sample_do_not_send\n-----BEGIN PRIVATE KEY-----\nprivate_body\n-----END PRIVATE KEY-----\n"
	raw += `C:\Users\someone\work\file.c` + "\n/Users/someone/src/a.c\n" + strings.Repeat("编译失败", 2000) + "\nerror: missing board.h"
	prompt := makePrompt(Request{Project: project, Output: output, Details: raw})
	if !utf8.ValidString(prompt) || len(prompt) > 14000 {
		t.Fatalf("unexpected prompt size %d", len(prompt))
	}
	for _, secret := range []string{"sample_do_not_send", "private_body", "workspace-private", "someone", filepath.Dir(project)} {
		if strings.Contains(prompt, secret) {
			t.Fatal("sensitive content in prompt")
		}
	}
	for _, required := range []string{"Pulse.uvprojx", "STM32F103C8", "missing board.h", "Eitan-Su/keil_translate_cmake", "Issue", "PR", "单独明确同意"} {
		if !strings.Contains(prompt, required) {
			t.Errorf("missing %s", required)
		}
	}
}

func TestUnknownAgent(t *testing.T) {
	if _, err := assist(context.Background(), Request{Agent: "arbitrary", Prompt: "analyze"}); err == nil {
		t.Fatal("unknown agent accepted")
	}
	if _, err := assist(context.Background(), Request{Agent: "codex", Prompt: strings.Repeat("x", 65537)}); err == nil {
		t.Fatal("large request accepted")
	}
}

func BenchmarkInspect(b *testing.B) {
	file := sample(b)
	for b.Loop() {
		if _, err := inspect(file); err != nil {
			b.Fatal(err)
		}
	}
}
