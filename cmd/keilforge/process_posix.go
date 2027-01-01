//go:build !windows

package main

import (
	"os/exec"
	"syscall"
)

// 编译器可能继续派生汇编器和链接器，取消时一起停止。
func supervise(cmd *exec.Cmd) {
	cmd.SysProcAttr = &syscall.SysProcAttr{Setpgid: true}
	cmd.Cancel = func() error { return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL) }
}
