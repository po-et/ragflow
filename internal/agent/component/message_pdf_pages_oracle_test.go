// Fork-only acceptance test. Place in internal/agent/component on the runner.
package component

import (
	"bytes"
	"encoding/xml"
	"fmt"
	"os/exec"
	"strings"
	"testing"

	"ragflow/internal/agent/canvas"
	"ragflow/internal/storage"
)

func TestMessagePDFLongTableRowVisibleOnPages(t *testing.T) {
	factory := storage.GetStorageFactory()
	previous := factory.GetStorage()
	store := storage.NewMemoryStorage()
	factory.SetStorage(store)
	t.Cleanup(func() { factory.SetStorage(previous) })

	const sections = 88
	var evidence, decisions strings.Builder
	for i := 1; i <= sections; i++ {
		fmt.Fprintf(&evidence, "E%03d Inspection notes record the observed condition. ", i)
		fmt.Fprintf(&decisions, "D%03d Review notes describe the resulting decision. ", i)
	}
	report := "ReportStart\n\n| Evidence | Decisions |\n| --- | --- |\n| " +
		evidence.String() + " | " + decisions.String() + " |\n| NextRecord | Verified |\n\nReportEnd"
	message, err := New(componentNameMessage, map[string]any{"text": report, "output_format": "pdf"})
	if err != nil {
		t.Fatal(err)
	}
	state := canvas.NewCanvasState("run-1", "task-1")
	state.Sys["tenant_id"] = "tenant-1"
	ctx := canvas.WithState(t.Context(), state)
	result, err := message.Invoke(ctx, nil, map[string]any{"stream": false})
	if err != nil {
		t.Fatal(err)
	}
	attachment, ok := result["attachment"].(map[string]any)
	if !ok || attachment["format"] != "pdf" {
		t.Fatalf("expected PDF attachment, got %#v", result["attachment"])
	}
	docID, _ := attachment["doc_id"].(string)
	if docID == "" {
		t.Fatal("missing attachment document ID")
	}
	pdf, err := store.Get(ctx, "tenant-1-downloads", docID)
	if err != nil {
		t.Fatal(err)
	}
	command := exec.CommandContext(ctx, "pdftotext", "-bbox", "-enc", "UTF-8", "-", "-")
	command.Stdin = bytes.NewReader(pdf)
	var stderr bytes.Buffer
	command.Stderr = &stderr
	output, err := command.Output()
	if err != nil {
		t.Fatalf("extract stored PDF coordinates: %v: %s", err, stderr.String())
	}
	var doc struct {
		Pages []struct {
			Width float64 `xml:"width,attr"`
			Words []struct {
				Text string  `xml:",chardata"`
				XMin float64 `xml:"xMin,attr"`
				XMax float64 `xml:"xMax,attr"`
				YMin float64 `xml:"yMin,attr"`
				YMax float64 `xml:"yMax,attr"`
			} `xml:"word"`
		} `xml:"body>doc>page"`
	}
	if err := xml.Unmarshal(output, &doc); err != nil {
		t.Fatal(err)
	}
	type position struct {
		page int
		y    float64
	}
	visible := make(map[string][]position)
	for index, page := range doc.Pages {
		for _, word := range page.Words {
			// The default export reserves 36 pt horizontal margins and ends its
			// body at 760 pt. Allow rounding in extracted glyph boxes.
			if word.XMin >= 35 && word.XMax <= page.Width-35 && word.YMin >= 54 && word.YMax <= 761 {
				visible[word.Text] = append(visible[word.Text], position{index + 1, word.YMin})
			}
		}
	}
	for _, control := range []string{"ReportStart", "Evidence", "Decisions", "NextRecord", "Verified", "ReportEnd"} {
		if len(visible[control]) != 1 {
			t.Fatalf("expected control %q once within page body; positions %v", control, visible[control])
		}
	}
	first := visible["ReportStart"][0]
	next := visible["NextRecord"][0]
	end := visible["ReportEnd"][0]
	t.Logf("attachment pages=%d; intro=%v; subsequent row=%v; conclusion=%v", len(doc.Pages), first, next, end)
	after := func(a, b position) bool { return a.page > b.page || a.page == b.page && a.y > b.y }
	if !after(end, next) {
		t.Fatal("conclusion does not follow the subsequent table row")
	}
	for _, prefix := range []string{"E", "D"} {
		previous := first
		firstMarkerPage, matched := 0, 0
		var invalid []string
		for i := 1; i <= sections; i++ {
			key := fmt.Sprintf("%s%03d", prefix, i)
			locations := visible[key]
			if len(locations) != 1 {
				if len(invalid) < 4 {
					invalid = append(invalid, key)
				}
				continue
			}
			loc := locations[0]
			if after(previous, loc) || !after(next, loc) {
				t.Fatalf("unexpected reading order at %s: previous=%v, marker=%v, next row=%v", key, previous, loc, next)
			}
			if firstMarkerPage == 0 {
				firstMarkerPage = loc.page
			}
			previous = loc
			matched++
		}
		t.Logf("column=%s unique visible markers=%d/%d, pages=%d..%d", prefix, matched, sections, firstMarkerPage, previous.page)
		if matched != sections {
			t.Errorf("column %s markers missing or repeated in visible body; examples %v", prefix, invalid)
		} else if firstMarkerPage >= previous.page {
			t.Errorf("expected column %s to continue onto a later page", prefix)
		}
	}
}
