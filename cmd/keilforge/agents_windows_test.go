package main

import (
	"os"
	"path/filepath"
	"testing"
)

// 使用空文件验证 npm 固定入口的解析。测试不执行 Node 或 Agent。
func TestWindowsAgentEntry(t *testing.T) {
	dir := t.TempDir()
	t.Setenv("PATH", dir)
	shim := filepath.Join(dir, "codex.cmd")
	node := filepath.Join(dir, "node.exe")
	entry := filepath.Join(dir, "node_modules", "@openai", "codex", "bin", "codex.js")
	if err := os.MkdirAll(filepath.Dir(entry), 0755); err != nil {
		t.Fatal(err)
	}
	a := supported[0]
	if bin, _ := agentCommand(a, shim); bin != "" {
		t.Fatalf("unexpected CLI %q", bin)
	}
	for _, file := range []string{shim, node, entry} {
		if err := os.WriteFile(file, nil, 0600); err != nil {
			t.Fatal(err)
		}
	}
	bin, args := agentCommand(a, shim)
	if bin != node || len(args) == 0 || args[0] != entry {
		t.Fatalf("got %q %q", bin, args)
	}
}
