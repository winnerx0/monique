//go:build linux

package assistant

import (
	_ "embed"
	"os"
	"os/exec"
)

//go:embed desktop.py
var desktopScript string

func Run() error {
	cmd := exec.Command("python3", "-c", desktopScript)
	cmd.Stdout = os.Stdout
	cmd.Stderr = os.Stderr
	return cmd.Run()
}
