package io
import("testing"; "github.com/xuri/excelize/v2")
func TestWriteXLSX_CombinedCaptionPrecision(t *testing.T) {
 f:=openXLSX(t,"Table Name: Order | Amount\n--- | ---\n| - | - |\n9007199254740992 | 125\n9007199254740993 | 250")
 sheets:=f.GetSheetList()
 if len(sheets)!=1||sheets[0]=="Data"{t.Fatal(sheets)}
 for cell,want:=range map[string]string{"A1":"Table Name: Order","A2":"-","A3":"9007199254740992","A4":"9007199254740993","B3":"125","B4":"250"}{
  got,err:=f.GetCellValue(sheets[0],cell,excelize.Options{RawCellValue:true});if err!=nil||got!=want{t.Fatal(cell,got,err)}
  typ,err:=f.GetCellType(sheets[0],cell); if err!=nil{t.Fatal(err)}
  if (typ==excelize.CellTypeSharedString||typ==excelize.CellTypeInlineString)!=(cell[0]=='A'){t.Fatal(cell,typ)}
  t.Logf("COMBINED %s=%s type=%v",cell,got,typ)
 }
}
