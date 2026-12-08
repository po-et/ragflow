package component

import (
	"encoding/json"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"ragflow/internal/agent/canvas"
	"ragflow/internal/storage"
)

func TestAgentWordListingLayout(t *testing.T) {
	factory := storage.GetStorageFactory()
	prev := factory.GetStorage()
	mem := storage.NewMemoryStorage()
	factory.SetStorage(mem)
	t.Cleanup(func() { factory.SetStorage(prev) })
	state := canvas.NewCanvasState("layout-run", "layout-task")
	state.Sys["tenant_id"] = "layout-tenant"
	ctx := canvas.WithState(t.Context(), state)
	content := strings.Join([]string{
		"Runbook example", "",
		"```yaml", "pipeline:", "  mode: literal", "", "  label: A & B", "```", "",
		"Indented example", "", "    north-route", "    south-route", "",
		"Ordinary prose", "continues here.", "",
		"End of report",
	}, "\r\n")
	step, err := New("DocGenerator", map[string]any{
		"output_format": "docx", "filename": "runbook", "add_timestamp": false, "content": content,
	})
	if err != nil { t.Fatal(err) }
	out, err := step.Invoke(ctx, nil, map[string]any{})
	if err != nil { t.Fatal(err) }
	if out["stored"] != true { t.Fatal("missing stored attachment") }
	var ticket struct{ ID string `json:"doc_id"`; URL string `json:"url"` }
	if err := json.Unmarshal([]byte(out["download"].(string)), &ticket); err != nil { t.Fatal(err) }
	link, err := url.ParseRequestURI(ticket.URL)
	if err != nil || ticket.ID == "" || link.Path != "/api/v1/agents/attachments/"+ticket.ID+"/download" { t.Fatalf("bad attachment descriptor: %+v", ticket) }
	data, err := mem.Get(ctx, "layout-tenant-downloads", ticket.ID)
	if err != nil { t.Fatal(err) }
	if err := os.WriteFile(filepath.Join(os.Getenv("RUNNER_TEMP"), "runbook.docx"), data, 0600); err != nil { t.Fatal(err) }
}
