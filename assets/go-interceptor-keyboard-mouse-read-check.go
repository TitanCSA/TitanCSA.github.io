package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"syscall"

	read "github.com/TitanCSA/sdk-packages/projects/Interceptor-Keyboard-Mouse-READ/bindings/go"
)

func check() (any, error) {
	bridge, err := filepath.Abs("InterceptorReadC.dll")
	if err != nil {
		return nil, err
	}
	client, err := read.Open(bridge)
	if err != nil {
		return nil, err
	}
	devices, err := client.ListDevices()
	closeError := client.Close()
	if errors.Is(err, syscall.Errno(2)) {
		return map[string]int{"windows_error": 2}, nil
	}
	if err != nil {
		return nil, err
	}
	if closeError != nil {
		return nil, closeError
	}
	return map[string]int{"observed_endpoints": len(devices)}, nil
}

func main() {
	result, err := check()
	if err == nil {
		err = json.NewEncoder(os.Stdout).Encode(result)
	}
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
