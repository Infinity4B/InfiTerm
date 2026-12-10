package main

import (
	"bytes"
	"net/url"
	"os"
	"path/filepath"
	"testing"
	"time"

	"github.com/gorilla/websocket"
)

// Actual PTY -> replay -> WebSocket; only the loopback client and input
// transcript are fixtures. One request at a time prevents replay rollover.
func BenchmarkLocalTranscript(b *testing.B) {
	block := bytes.Repeat([]byte("\x1b[32m终端🙂\x1b[0m\n"), 8192)
	file := filepath.Join(b.TempDir(), "transcript")
	if err := os.WriteFile(file, block, 0600); err != nil {
		b.Fatal(err)
	}
	target := Target{ID: "bench", Kind: "command", Command: []string{"/bin/sh", "-c",
		`stty -echo -opost; printf '!'; while IFS= read -r line; do cat "$1" || exit 1; done`, "bench", file}}
	_, dial := startTestWSServer(b, target)
	ws := dial(url.Values{"target": {"bench"}})
	defer ws.Close()
	if m := readReady(b, ws); m.T != "ready" {
		b.Fatal(m)
	}
	_ = ws.SetReadDeadline(time.Now().Add(2 * time.Minute))
	mt, ready, err := ws.ReadMessage()
	if err != nil || mt != websocket.BinaryMessage || !bytes.Equal(ready, []byte("!")) {
		b.Fatalf("start %d %q %v", mt, ready, err)
	}
	b.SetBytes(int64(len(block)))
	b.ReportAllocs()
	for b.Loop() {
		if err := ws.WriteMessage(websocket.BinaryMessage, []byte("next\n")); err != nil {
			b.Fatal(err)
		}
		pos := 0
		for pos < len(block) {
			mt, chunk, err := ws.ReadMessage()
			if err != nil || mt != websocket.BinaryMessage || len(chunk) == 0 || len(chunk) > len(block)-pos ||
				!bytes.Equal(chunk, block[pos:pos+len(chunk)]) {
				b.Fatalf("mismatched stream at %d (%d bytes, type %d): %v", pos, len(chunk), mt, err)
			}
			pos += len(chunk)
		}
	}
}
