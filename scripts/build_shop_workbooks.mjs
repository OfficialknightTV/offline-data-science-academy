import fs from 'node:fs/promises';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { Workbook, SpreadsheetFile } from '@oai/artifact-tool';
const repo=process.env.MBANI_SHOP_REPO;
if(!repo)throw Error('Set MBANI_SHOP_REPO to the Academy repository.');
const python=process.env.MBANI_SHOP_PYTHON||path.resolve(path.dirname(process.execPath),'../../python/python.exe');
const prepare=String.raw`import csv,json,os
from pathlib import Path
root=Path(os.environ['MBANI_SHOP_REPO'])/'content/case-packs/shop-revenue-v1'
def rows(p):
 with p.open(encoding='utf-8',newline='') as f:return list(csv.DictReader(f))
print(json.dumps({v:{'sales':rows(root/'raw'/v/'sales_export.csv'),'products':rows(root/'raw'/v/'product_prices.csv'),'decisions':rows(root/'solutions'/v/'decision_log.csv'),'lookup':rows(root/'solutions'/v/'resolved_product_lookup.csv'),'expected':json.loads((root/'solutions'/v/'expected_metrics.json').read_text(encoding='utf-8'))} for v in ['worked','independent']}))
`;
const input=JSON.parse(execFileSync(python,['-c',prepare],{encoding:'utf8',env:process.env,maxBuffer:2_000_000}));
const output=path.join(repo,'outputs','01a18c5c-a701-7ae2-b3b7-a5b3d6814992','shop');
await fs.mkdir(output,{recursive:true});
const headers=['export_row_id','transaction_line_id','order_id','date_text','date_format_hint','record_type','original_transaction_line_id','product_id','quantity','unit_price','line_amount','currency'];
const productHeaders=['product_id','product_name','category','unit_price','currency','price_record_id'];
const money=value=>value===''?null:Number(value);
function styleTable(sheet,range,heading){
 const used=sheet.getRange(range);used.format.font={name:'Arial',size:11,color:'#242424'};used.format.rowHeight=24;
 used.format.verticalAlignment='center';used.format.columnWidth=17;
 sheet.getRange(heading).format={fill:'#242424',font:{name:'Arial',size:11,bold:true,color:'#ffffff'},rowHeight:42,wrapText:true,horizontalAlignment:'center',verticalAlignment:'center'};
 sheet.showGridLines=false;
}
const reports=[];
for(const [name,variant,worked] of [['worked_sales','worked',true],['learner_template','independent',false]]){
 const d=input[variant],wb=Workbook.create();
 const summary=wb.worksheets.add('Summary'),working=wb.worksheets.add('Working'),raw=wb.worksheets.add('Raw'),lookup=wb.worksheets.add('Lookup'),products=wb.worksheets.add('Products raw');
 summary.tabColor='#242424';working.tabColor='#9A5B00';const n=d.sales.length+1;
 const decisions=new Map(d.decisions.map(x=>[x.export_row_id,x]));
 raw.getRange('A1').write([headers,...d.sales.map(r=>headers.map(h=>r[h]))]);
 products.getRange('A1').write([productHeaders,...d.products.map(r=>productHeaders.map(h=>r[h]))]);
 lookup.getRange('A1:E1').values=[['product_id','product_name','category','unit_price','currency']];
 lookup.getRange('A2:E9').values=worked?d.lookup.map(r=>[r.product_id,r.product_name,r.category,Number(r.unit_price_cents)/100,r.currency]):Array.from({length:8},()=>Array(5).fill(null));
 working.getRange('A1:U1').values=[[...headers,'Reviewed action','Reviewed date','Lookup price','Effective price','Amount','Signed amount','Month','Counted amount','Decision reason']];
 const rows=d.sales.map(r=>{const decision=decisions.get(r.export_row_id);return [...headers.map(h=>['quantity','unit_price','line_amount'].includes(h)?money(r[h]):['record_type','product_id','currency'].includes(h)?r[h].trim().toUpperCase():r[h]),worked?decision.action:null,worked&&decision.normalized_date?new Date(decision.normalized_date+'T00:00:00Z'):null,null,null,null,null,null,null,worked?decision.reason:null];});
 working.getRange('A2').write(rows);
 working.getRange('O2').formulas=[['=IF(COUNTIF(Lookup!$A$2:$A$9,H2)<>1,"unresolved",IF(COUNTIFS(Lookup!$A$2:$A$9,H2,Lookup!$D$2:$D$9,">0")<>1,"unresolved",VLOOKUP(H2,Lookup!$A$2:$E$9,4,FALSE)))']];
 working.getRange('P2').formulas=[['=IF(ISNUMBER(J2),J2,O2)']];
 working.getRange('Q2').formulas=[['=IF(ISNUMBER(K2),K2,IF(AND(ISNUMBER(I2),ISNUMBER(P2)),ROUND(I2*P2,2),"unresolved"))']];
 working.getRange('R2').formulas=[['=IF(ISNUMBER(Q2),IF(F2="RETURN",-ABS(Q2),IF(F2="SALE",ABS(Q2),"unresolved")),"unresolved")']];
 working.getRange('S2').formulas=[['=IF(ISNUMBER(N2),TEXT(N2,"yyyy-mm"),"unresolved")']];
 working.getRange('T2').formulas=[['=IF(M2="include",IF(AND(ISNUMBER(R2),ISNUMBER(N2)),IF(AND(N2>=DATE(2026,3,1),N2<DATE(2026,5,1)),R2,"review pending"),"unresolved"),IF(OR(M2="duplicate",M2="quarantine",M2="exclude"),0,"review pending"))']];
 working.getRange('O2:T'+n).fillDown();
 working.getRange('M2:M'+n).dataValidation={rule:{type:'list',values:['include','duplicate','quarantine','exclude']}};
 styleTable(working,'A1:U'+n,'A1:U1');styleTable(raw,'A1:L'+n,'A1:L1');styleTable(products,'A1:F'+(d.products.length+1),'A1:F1');styleTable(lookup,'A1:E9','A1:E1');
 working.freezePanes.freezeRows(1);working.freezePanes.freezeColumns(2);raw.freezePanes.freezeRows(1);raw.freezePanes.freezeColumns(2);products.freezePanes.freezeRows(1);
 for(const s of [raw,products])s.getUsedRange().setNumberFormat('@');
 working.getRange('I2:I'+n).setNumberFormat('0');working.getRange('J2:K'+n).setNumberFormat('0.00');working.getRange('N2:N'+n).setNumberFormat('yyyy-mm-dd');working.getRange('O2:R'+n).setNumberFormat('0.00');working.getRange('T2:T'+n).setNumberFormat('0.00');
 working.getRange('M2:N'+n).format.fill='#F5EAD8';working.getRange('U2:U'+n).format.fill='#F5EAD8';working.getRange('U1:U'+n).format.columnWidth=34;
 working.getRange('B1:B'+n).format.columnWidth=23;working.getRange('G1:G'+n).format.columnWidth=32;raw.getRange('B1:B'+n).format.columnWidth=23;raw.getRange('G1:G'+n).format.columnWidth=32;working.getRange('L2:L'+n).format.horizontalAlignment='center';working.getRange('S2:S'+n).format.horizontalAlignment='center';working.getRange('D1:D'+n).format.columnWidth=18;working.getRange('N1:N'+n).format.columnWidth=15;
 lookup.getRange('A2:E9').format.fill='#F5EAD8';lookup.getRange('D2:D9').setNumberFormat('0.00');lookup.getRange('E2:E9').format.horizontalAlignment='center';lookup.getRange('B1:B9').format.columnWidth=24;
 working.getRange('T2:T'+n).conditionalFormats.add('containsText',{text:'unresolved',format:{fill:'#FCE9E5',font:{color:'#8A261B'}}});
 working.getRange('T2:T'+n).conditionalFormats.add('containsText',{text:'review pending',format:{fill:'#F5EAD8',font:{color:'#6C4000'}}});
 summary.showGridLines=false;summary.getRange('A1:D23').format={font:{name:'Arial',size:11,color:'#242424'},rowHeight:26,verticalAlignment:'center'};
 summary.getRange('A1:A23').format.columnWidth=48;summary.getRange('B1:C23').format.columnWidth=18;summary.getRange('D1:D23').format.columnWidth=16;
 summary.getRange('A2').values=[[worked?'Shop revenue worked example':'Shop investigation template']];summary.getRange('A2').format.font={name:'Arial',size:16,bold:true};
 summary.getRange('A4').values=[['Fictional classroom shop. March and April 2026.']];
 summary.getRange('A6:D12').values=[['Metric','March','April','Unit'],['Gross sales',null,null,'ZAR'],['Refunds',null,null,'ZAR'],['Net revenue',null,null,'ZAR'],['Sale lines',null,null,'lines'],['Return lines',null,null,'lines'],['Net units',null,null,'units']];
 summary.getRange('A6:D6').format={fill:'#242424',font:{name:'Arial',size:11,bold:true,color:'#ffffff'},horizontalAlignment:'center',rowHeight:30};
 const pending='COUNTIF(Working!$T$2:$T$'+n+',"review pending")+COUNTIF(Working!$T$2:$T$'+n+',"unresolved")';
 for(const [col,month] of [['B','2026-03'],['C','2026-04']]){
  const sum=kind=>'SUMIFS(Working!$T$2:$T$'+n+',Working!$S$2:$S$'+n+',"'+month+'",Working!$F$2:$F$'+n+',"'+kind+'")';
  summary.getRange(col+'7').formulas=[['=IF('+pending+'>0,"Review pending",'+sum('SALE')+')']];
  summary.getRange(col+'8').formulas=[['=IF('+pending+'>0,"Review pending",-'+sum('RETURN')+')']];
  summary.getRange(col+'9').formulas=[['=IF(AND(ISNUMBER('+col+'7),ISNUMBER('+col+'8)),'+col+'7-'+col+'8,"Review pending")']];
  for(const [row,kind] of [[10,'SALE'],[11,'RETURN']])summary.getRange(col+row).formulas=[['=IF('+pending+'>0,"Review pending",COUNTIFS(Working!$S$2:$S$'+n+',"'+month+'",Working!$F$2:$F$'+n+',"'+kind+'",Working!$M$2:$M$'+n+',"include"))']];
  summary.getRange(col+'12').formulas=[['=IF('+pending+'>0,"Review pending",SUMIFS(Working!$I$2:$I$'+n+',Working!$S$2:$S$'+n+',"'+month+'",Working!$F$2:$F$'+n+',"SALE",Working!$M$2:$M$'+n+',"include")-SUMIFS(Working!$I$2:$I$'+n+',Working!$S$2:$S$'+n+',"'+month+'",Working!$F$2:$F$'+n+',"RETURN",Working!$M$2:$M$'+n+',"include"))']];
 }
 summary.getRange('D7:D12').format.horizontalAlignment='center';summary.getRange('B7:C9').setNumberFormat('"R" #,##0.00');summary.getRange('B10:C12').setNumberFormat('0');
 summary.getRange('A14:A17').values=[['Total net revenue (ZAR)'],['April change from March'],['Rows awaiting review'],['Physical raw rows']];
 summary.getRange('B14').formulas=[['=IF(AND(ISNUMBER(B9),ISNUMBER(C9)),B9+C9,"Review pending")']];summary.getRange('B14').setNumberFormat('"R" #,##0.00');
 summary.getRange('B15').formulas=[['=IF(AND(ISNUMBER(B9),ISNUMBER(C9)),IF(B9=0,"unavailable",C9/B9-1),"unavailable")']];summary.getRange('B15').setNumberFormat('0.00%');
 summary.getRange('B16').formulas=[['='+pending]];summary.getRange('B17').formulas=[['=COUNTA(Raw!A2:A'+n+')']];
 summary.getRange('A19').values=[['Amber cells hold reviewed decisions, dates and lookup inputs.']];
 summary.getRange('A20').values=[['Formulas calculate from those decisions. Review return links and conflicting keys.']];
 summary.getRange('A21').values=[['Preserve Raw and Products raw. Explain each change in your decision log.']];
 summary.getRange('A19:A21').format.font={name:'Arial',size:10,color:'#595B59'};
 raw.getRange('A'+(n+3)).values=[['Source: raw/'+variant+'/sales_export.csv. Original synthetic text preserved.']];
 products.getRange('A'+(d.products.length+4)).values=[['Source: raw/'+variant+'/product_prices.csv. See PROVENANCE.md and POLICY.json.']];
 wb.recalculate();
 const totals=summary.getRange('B9:C9').values[0];
 if(worked&&(Math.round(totals[0]*100)!==d.expected.months['2026-03'].net_revenue_cents||Math.round(totals[1]*100)!==d.expected.months['2026-04'].net_revenue_cents))throw Error('Worked formula totals diverge: '+JSON.stringify(totals));
 if(!worked&&totals.some(x=>x!=='Review pending'))throw Error('Template implies complete results before review: '+JSON.stringify(totals));
 const scan=await wb.inspect({kind:'match',searchTerm:'#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!',options:{useRegex:true,maxResults:20},maxChars:2000});console.log(name+' formula scan: '+scan.ndjson);
 for(const [sheetName,range] of [['Summary','A1:D22'],['Working','H1:U8'],['Raw','A1:F8'],['Lookup','A1:E9'],['Products raw','A1:F10']]){
  if(process.env.MBANI_SKIP_UNCHANGED_RENDER==='1')continue;
  if(sheetName==='Products raw'||(!worked&&sheetName==='Lookup')){try{await fs.access(path.join(output,name+'-'+sheetName.replaceAll(' ','-')+'.png'));continue;}catch{}}
  const image=await wb.render({sheetName,range,scale:1,format:'png'});await fs.writeFile(path.join(output,name+'-'+sheetName.replaceAll(' ','-')+'.png'),new Uint8Array(await image.arrayBuffer()));
 }
 const file=await SpreadsheetFile.exportXlsx(wb);await file.save(path.join(output,name+'.xlsx'));
 reports.push({file:name+'.xlsx',variant,raw_rows:d.sales.length,baseline_net_zar:totals,engine:'artifact-tool 2.8.58+, formula calculation/export; native Excel checks recorded separately'});
}
await fs.writeFile(path.join(output,'artifact-validation.json'),JSON.stringify(reports,null,2));
console.log(JSON.stringify(reports));
