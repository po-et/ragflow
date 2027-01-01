package component

import (
    "bytes"
    "os/exec"
    iow "ragflow/internal/agent/component/io"
	"encoding/json"
	"net/url"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"ragflow/internal/agent/canvas"
	"ragflow/internal/storage"
)

func TestAgentWordFromPDF(t *testing.T) {
	factory := storage.GetStorageFactory()
	prev := factory.GetStorage()
	mem := storage.NewMemoryStorage()
	factory.SetStorage(mem)
	t.Cleanup(func() { factory.SetStorage(prev) })
	state := canvas.NewCanvasState("layout-run", "layout-task")
	state.Sys["tenant_id"] = "layout-tenant"
	ctx := canvas.WithState(t.Context(), state)
	pdf, err := iow.WritePDF("InvoiceStart\n\n"+strings.Repeat("Receipt summary from accounts.\n\n", 130)+"InvoiceEnd", iow.PDFOptions{})
    if err != nil { t.Fatal(err) }
    for _, tc := range []struct{name string; flags []string}{
        {"pages", nil}, {"plain", []string{"-nopgbrk"}},
    } {
    cmd:=exec.Command("pdftotext",append(tc.flags,"-enc","UTF-8","-","-")...)
    cmd.Stdin=bytes.NewReader(pdf)
    text,err:=cmd.Output()
    if err!=nil { t.Fatal(err) }
    content:=strings.TrimSpace(string(text))
    breaks:=strings.Count(content,"\f")
    t.Logf("PDF_CAPTURE %s formfeeds=%d",tc.name,breaks)
    if (breaks>0)!=(tc.name=="pages") || !strings.Contains(content,"InvoiceStart") || !strings.Contains(content,"InvoiceEnd"){ t.Fatal("unexpected input") }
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
	if err := os.WriteFile(filepath.Join(os.Getenv("RUNNER_TEMP"), tc.name+".docx"), data, 0600); err != nil { t.Fatal(err) }
}
}
