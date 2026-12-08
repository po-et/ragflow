package component

import (
	"encoding/json"
	"net/url"
	"os"
	"path/filepath"
	"testing"

	"ragflow/internal/agent/canvas"
	"ragflow/internal/storage"
)

func TestDocxClockAttachmentOracle(t *testing.T) {
	factory := storage.GetStorageFactory()
	prev := factory.GetStorage()
	mem := storage.NewMemoryStorage()
	factory.SetStorage(mem)
	t.Cleanup(func() { factory.SetStorage(prev) })
	state := canvas.NewCanvasState("clock-run", "clock-task")
	state.Sys["tenant_id"] = "clock-tenant"
	ctx := canvas.WithState(t.Context(), state)
	for _, variant := range []string{"default", "disabled"} {
		t.Run(variant, func(t *testing.T) {
			params := map[string]any{
				"output_format": "docx",
				"filename": variant,
				"content": "Quarterly report reference 4287",
				"footer_text": "Finance operations",
				"add_page_numbers": false,
			}
			if variant == "disabled" {
				params["add_timestamp"] = false
			}
			step, err := New("DocGenerator", params)
			if err != nil { t.Fatal(err) }
			out, err := step.Invoke(ctx, nil, map[string]any{})
			if err != nil { t.Fatal(err) }
			if out["stored"] != true { t.Fatal("missing stored attachment", out["stored"]) }
			var ticket struct{ DocID string `json:"doc_id"`; URL string `json:"url"` }
			if err := json.Unmarshal([]byte(out["download"].(string)), &ticket); err != nil { t.Fatal(err) }
			link, err := url.ParseRequestURI(ticket.URL)
			if err != nil || ticket.DocID == "" || link.Path != "/api/v1/agents/attachments/"+ticket.DocID+"/download" { t.Fatalf("bad attachment descriptor %+v: %v", ticket, err) }
			doc, err := mem.Get(ctx, "clock-tenant-downloads", ticket.DocID)
			if err != nil { t.Fatal(err) }
			if err := os.WriteFile(filepath.Join(os.Getenv("RUNNER_TEMP"), variant+".docx"), doc, 0600); err != nil { t.Fatal(err) }
		})
	}
}
