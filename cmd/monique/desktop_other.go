//go:build !linux

package main

import "errors"

func defaultCommand() string { return "tui" }

func runDesktop() error { return errors.New("desktop chat is available on Linux") }
