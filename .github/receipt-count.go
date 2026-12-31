package main
import("os";"fmt";"go/ast";"go/token";"go/parser";"strings")
func main(){
for _,file:=range os.Args[1:]{
if file=="--" {continue}
fs:=token.NewFileSet()
f,err:=parser.ParseFile(fs,file,nil,0); if err!=nil {panic(err)}
for _,decl:=range f.Decls{
fn,ok:=decl.(*ast.FuncDecl); if !ok {continue}
cc:=1
ast.Inspect(fn,func(n ast.Node)bool{
switch v:=n.(type){
case *ast.IfStmt,*ast.ForStmt,*ast.RangeStmt:cc++
case *ast.CaseClause:if v.List!=nil {cc++}
case *ast.CommClause:if v.Comm!=nil {cc++}
case *ast.BinaryExpr:if v.Op==token.LAND||v.Op==token.LOR{cc++}
};return true})
fmt.Println("CC",file,fn.Name.Name,cc)
if strings.Contains(","+os.Getenv("LIMIT_FUNCTIONS")+",",","+fn.Name.Name+",")&&cc>15 {panic("over 15")}
}
}
}