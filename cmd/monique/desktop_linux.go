//go:build linux

package main

import "monique/internal/assistant"

func defaultCommand() string { return "desktop" }

func runDesktop() error { return assistant.Run() }
