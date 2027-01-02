// Keil2CMake 的本地命令。请求和进度事件均使用单行 UTF-8 JSON。
package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"runtime"
	"strings"

	"github.com/Eitan-Su/keil_translate_cmake/devices"
)

type Request struct {
	Project   string
	Output    string
	Target    string
	Compiler  string
	Generator string
	Host      string
	Probe     string
	Backend   string
	BuildDir  string
	MDK       string
	VSCode    bool
	Validate  bool
	Phase     string
	Details   string
	Agent     string
	AgentPath string
	Prompt    string
}

type Event map[string]any

func emit(event Event) {
	if err := json.NewEncoder(os.Stdout).Encode(event); err != nil {
		os.Exit(1)
	}
}
func progress(phase, message string, current, total int) {
	emit(Event{"type": "progress", "phase": phase, "message": message, "current": current, "total": total})
}
func logLine(line string) { emit(Event{"type": "log", "message": line}) }
func platform() string {
	if runtime.GOOS == "darwin" {
		return "macos"
	}
	return runtime.GOOS
}
func dispatch(ctx context.Context, op string, req Request) (any, error) {
	switch op {
	case "devices":
		return devices.Catalog(), nil
	case "inspect":
		return inspect(req.Project)
	case "doctor":
		return doctor(ctx), nil
	case "agents":
		return discoverAgents(), nil
	case "prompt":
		return makePrompt(req), nil
	case "assist":
		return assist(ctx, req)
	case "convert":
		return convert(ctx, req)
	default:
		return nil, fmt.Errorf("未知操作 %q", op)
	}
}
func main() {
	if len(os.Args) != 2 {
		fmt.Fprintln(os.Stderr, "keilforge <inspect|devices|doctor|convert|prompt|agents|assist>  (JSON via stdin)")
		os.Exit(2)
	}
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	in := bufio.NewScanner(os.Stdin)
	in.Buffer(make([]byte, 4096), 2<<20)
	var req Request
	if !in.Scan() || json.Unmarshal(in.Bytes(), &req) != nil {
		emit(Event{"type": "error", "message": "请求必须是一行 JSON 数据"})
		os.Exit(2)
	}
	// 桌面程序退出并关闭管道时同步停止子进程。一次性命令允许标准输入到达 EOF。
	go func() {
		for in.Scan() {
			if strings.TrimSpace(in.Text()) == "cancel" {
				cancel()
				return
			}
		}
		if os.Getenv("KEILFORGE_DESKTOP") == "1" {
			cancel()
		}
	}()
	result, err := dispatch(ctx, os.Args[1], req)
	if errors.Is(ctx.Err(), context.Canceled) {
		emit(Event{"type": "cancelled", "message": "任务取消"})
		return
	}
	if err != nil {
		emit(Event{"type": "error", "message": err.Error()})
		os.Exit(1)
	}
	emit(Event{"type": "result", "data": result})
}
