package io

import (
	"bytes"
	"os/exec"
	"strings"
	"testing"
)

// This row fits a fresh page but cannot fit below the preceding rows.
func TestPDFKeepsFittingRowIntact(t *testing.T) {
	content := "| Heading |\n| --- |\n" + strings.Repeat("| Short |\n", 24) +
		"| StartMarker " + strings.Repeat("observation ", 80) + "EndMarker |\n\nFollowingParagraph"
	output, err := WritePDF(content, PDFOptions{})
	if err != nil {
		t.Fatal(err)
	}
	cmd := exec.Command("pdftotext", "-layout", "-", "-")
	cmd.Stdin = bytes.NewReader(output)
	text, err := cmd.Output()
	if err != nil {
		t.Fatal(err)
	}
	pages := bytes.Split(bytes.TrimSpace(text), []byte{'\f'})
	if len(pages) != 2 || bytes.Count(pages[0], []byte("Short")) != 24 ||
		!bytes.Contains(pages[1], []byte("StartMarker")) || !bytes.Contains(pages[1], []byte("EndMarker")) ||
		!bytes.Contains(pages[1], []byte("FollowingParagraph")) {
		t.Fatalf("ordinary row or following paragraph moved unexpectedly: %s", text)
	}
}
