import fs from 'node:fs'
import {Workbook,SpreadsheetFile} from '@oai/artifact-tool'
const [out,title,preview]=process.argv.slice(2)
const tabs=JSON.parse(fs.readFileSync(out+'/architecture.json','utf8'))
const wb=Workbook.create()
const desc=['Décisions proposées et limites de validation','Partition brute · Les distances portent sur les vecteurs de toutes les formulations.','Lecture métier · Les métriques finales se rapportent au cluster principal.','Destinations et conditions avant publication','Liens observés et recommandations à valider','Relations et niveau de couverture des pages','Questions ouvertes, responsables et pièces à réunir','Sources, limites et comparaison des seuils de distance']
for(const [j,{name,head,rows}] of tabs.entries()){
 const s=wb.worksheets.add(name),n=head.length
 const rg=(r,c,h,w)=>s.getRangeByIndexes(r,c,h,w)
 s.showGridLines=false
 const widths=head.map((h,i)=>j===0?[35,16,86][i]:j===7?(i===9?96:i===0?27:15):/justification|arbitrage|preuve|condition|contrôle|micro-intentions|requête$|questions geo|secondaires|manque|réponse|différences|lecture|risque|centroïde brut/i.test(h)&&h!=='ID requête'?53:/URL|source|besoin|relation|problème|conversion|membres|entités|intention|page|section|thématique|ancre/i.test(h)?35:22)
 widths.forEach((w,i)=>rg(3,i,1,1).format.columnWidth=w)
 for(const [i,t] of [title+'   /   '+name,desc[j]].entries()){
   let a=rg(i,0,1,Math.min(n,6));a.merge();a.values=[[t]]
   a.format={fill:i?'#E4F1EE':'#122F48',font:{size:i?11:16,bold:!i,color:i?'#155B54':'#FFFFFF'},rowHeight:i?28:40,verticalAlignment:'center'}
 }
 const hdr=rg(3,0,1,n);hdr.values=[head];hdr.format={fill:'#16655F',font:{bold:true,color:'#FFFFFF'},rowHeight:43,wrapText:true,verticalAlignment:'center'}
 s.freezePanes.freezeRows(4)
 if(!rows.length)continue
 const body=rg(4,0,rows.length,n)
 body.values=rows.map(row=>row.map(v=>typeof v==='string'&&v.startsWith('=')?"'"+v:v))
 body.format={wrapText:true,verticalAlignment:'center',font:{size:10,color:'#16314B'}}
 for(const [i,row] of rows.entries()){
   let a=rg(i+4,0,1,n)
   if(i%2===0)a.format.fill='#F0F6F8'
   let lines=Math.max(...row.map((v,c)=>String(v??'').split('\n').reduce((sum,t)=>sum+Math.ceil(t.length/(widths[c]*.84)),0)))
   a.format.rowHeight=Math.min(385,Math.max(33,lines*16+12))
 }
 if(!j){let r=rg(4,1,rows.length,1);r.format.font={bold:true,size:14,color:'#0A655B'}}
 for(const c of ([[],[3,4,5,7,8],[8,9,10,26,29,35,36],[],[4],[],[],[1,4,5,6,7,8]][j]))rg(4,c,rows.length,1).setNumberFormat('0.0000')
 if(preview==='1'&&j<3)fs.writeFileSync(out+'/clusters-'+j+'.png',new Uint8Array(await(await wb.render({sheetName:name,range:j?'A1:F8':'A1:C15',format:'png',scale:.8})).arrayBuffer()))
}
await(await SpreadsheetFile.exportXlsx(wb)).save(out+'/clusters.xlsx')
