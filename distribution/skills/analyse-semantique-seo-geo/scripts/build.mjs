import {Workbook,SpreadsheetFile} from '@oai/artifact-tool'
import fs from 'node:fs'
const {rows,vectors,matrix,model,title,notes,anchor,preview}=JSON.parse(fs.readFileSync('input.json'))
const out=process.argv[2], n=rows.length, end=n+7, codes=rows.map(r=>r.id), dim=vectors[0].length
function col(i){return (i>26?col(Math.floor((i-1)/26)):'')+String.fromCharCode(65+(i-1)%26)}
const order=matrix.map((m,i)=>m.map((_,j)=>j).filter(j=>j!==i).sort((a,b)=>Math.round((1-m[a])*1e12)-Math.round((1-m[b])*1e12)||a-b))
const fields=['source','intent','url','action','proof','impressions','clicks']
const safe=x=>typeof x==='string'&&x.startsWith('=')?"'"+x:x
for (const prox of [false,true]){
 const wb=Workbook.create(), file=prox?'proximite':'similarites'
 function sheet(name,headers,widths,values){
   let s=wb.worksheets.add(name), area=(r,c,h,w)=>s.getRangeByIndexes(r-1,c-1,h,w)
   s.showGridLines=false
   for(let i=0;i<headers.length;i++)area(7,i+2,1,1).format.columnWidth=widths[i]||15
   s.getRange('A1').format.columnWidth=3
   for(const [i,v] of [title+' · '+name, n+' formulations   /   '+n*(n-1)/2+' paires   /   '+dim+' dimensions',...notes].entries()){
     let r=area(i+1,2,1,Math.min(headers.length,8));r.merge(); r.values=[[safe(v)]]
     r.format={fill:i?'#F0F5FA':'#15314C',font:{bold:i===0,size:i?11:15,color:i?'#254461':'#FFFFFF'},rowHeight:i?23:35,wrapText:true}
   }
   const head=area(7,2,1,headers.length)
   head.values=[headers.map(safe)];head.format={fill:'#215E78',font:{bold:true,color:'#FFFFFF'},rowHeight:28,wrapText:true}
   if(values){let body=area(8,2,values.length,values[0].length);body.values=values.map(row=>row.map(safe));body.format.wrapText=true;body.format.rowHeight=48}
   s.freezePanes.freezeRows(7)
   return s
 }
 const p=prox?sheet('Proximité',['Code','Formulation','Rang','Cosinus','Distance','Intention','Page','Action'],[19,54,10,14,14,27,34,30]):null
 const q=sheet('Requêtes',['Code','Requête ou question','Cosinus B5','Voisin','Cos. voisin','Requête la plus proche'],[19,54,16,16,16,54],rows.map((r,i)=>[r.id,r.text,null,codes[order[i][0]],matrix[i][order[i][0]],rows[order[i][0]].text]))
 const main=p||q
 const m=sheet('Matrice',['Code',...codes],[19],matrix.map((row,i)=>[codes[i],...row.map((x,j)=>i===j?null:x)]))
 m.getRange('C8:'+col(n+2)+end).setNumberFormat('0.0000')
 const c=sheet('Contenus',['Code','Origine','Intention','Page','Action','Preuve','Impressions','Clics'],[19,30,32,35,30,35,17,12],rows.map(r=>[r.id,...fields.map(k=>r[k]??null)]))
 const v=sheet('Vecteurs',['Code','Formulation',...vectors[0].map((_,i)=>'D'+(i+1))],[19,54],rows.map((r,i)=>[r.id,r.text,...vectors[i]]))
 v.getRange('B5:'+col(Math.min(8,dim+3))+'5').merge(); v.getRange('B5').values=[[model]]
 v.getRange('D8:'+col(dim+3)+end).setNumberFormat('0.0000')
 main.getRange('B5').values=[[anchor]]
 main.getRange('B5').format={fill:'#D1F5E8',font:{bold:true,color:'#1357AD'},rowHeight:30}
 main.getRange('B5').dataValidation={rule:{type:'list',formula1:prox?"'Requêtes'!$B$8:$B$"+end:'$B$8:$B$'+end}}
 main.getRange('C5').values=[['Choisir le code de référence en B5']]
 if(prox)q.getRange('B5').formulas=[["=IF('Proximité'!B5=\"\",\"\",'Proximité'!B5)"]]
 const match="MATCH($B$5,'Matrice'!$B$8:$B$"+end+",0)"
 q.getRange('D8:D'+end).formulas=rows.map((r,i)=>['=IF($B$5="","",IF(B'+(i+8)+'=$B$5,1,INDEX(\'Matrice\'!$C$'+(8+i)+':$'+col(n+2)+'$'+(8+i)+',1,'+match+')))'])
 for(const l of ['D','F'])q.getRange(l+'8:'+l+end).setNumberFormat('0.0000')
 if(prox){
  sheet('Ordre',['Rang',...codes],[19],order[0].map((_,j)=>[j+1,...order.map(o=>o[j]+1)]))
  const formulas=order[0].map((_,j)=>{
    const k=8+j, pos="INDEX('Ordre'!$C$"+k+":$"+col(n+2)+"$"+k+",1,"+match+")"
    const lookup=(s,l)=>"INDEX('"+s+"'!$"+l+"$8:$"+l+"$"+end+","+pos+",1)"
    return [lookup('Requêtes','B'),lookup('Requêtes','C'),String(j+1),lookup('Requêtes','D'),'1-E'+k,...['D','E','F'].map(l=>lookup('Contenus',l)+'&""')].map(f=>'=IF($B$5="","",'+f+')')
  })
  let body=p.getRange('B8:I'+(end-1)); body.formulas=formulas;body.format.wrapText=true;body.format.rowHeight=54
  p.getRange('E8:F'+(end-1)).setNumberFormat('0.0000')
 }
 for(const id of [codes[0],codes[n-1],'',anchor]){
   main.getRange('B5').values=[[id]];wb.recalculate()
   const a=codes.indexOf(id), scores=q.getRange('D8:D'+end).values.flat()
   if(scores.some((x,i)=>a<0?!!x:typeof x!=='number'||Math.abs(x-matrix[a][i])>1e-9))throw Error('Sélection '+id+JSON.stringify(scores.slice(0,5)))
   if(prox&&p.getRange('B8:B'+(end-1)).values.flat().some((x,j)=>a<0?!!x:x!==codes[order[a][j]]))throw Error('Tri '+id)
 }
 if(preview)fs.writeFileSync(out+'/'+file+'.png',new Uint8Array(await (await wb.render({sheetName:main.name,range:'A1:'+(prox?'I':'G')+Math.min(end-(prox?1:0),15),format:'png',scale:0.85})).arrayBuffer()))
 await (await SpreadsheetFile.exportXlsx(wb)).save(out+'/'+file+'.xlsx')
}
