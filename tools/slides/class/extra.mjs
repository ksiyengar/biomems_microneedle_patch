import fs from 'node:fs/promises'
import path from 'node:path'
import {FileBlob,PresentationFile} from '@oai/artifact-tool'
const src='source/'+(await fs.readdir('source')).find(f=>f.endsWith('.pptx'))
const deck=await PresentationFile.importPptx(await FileBlob.load(src))
const data=JSON.parse(await fs.readFile('../../paper/data.json'))
const ink='#142944',blue='#501487',teal='#006E69',muted='#445C72',rust='#B34622',white='#FFFFFF',grid='#CBD7DF',font='Arial',display='Alexandria',body='Albert Sans SemiBold'
let s,cur,prev
const changes=[6,9,10,11,12,13,14,15,16,17,18,19,20,22,27,28,29]
function tx(name,value,x,y,w,h,size,{b=false,c=ink,f=body,a='left',obj}={}){
 const pos={left:x,top:y,width:w,height:h}
 const t=obj||s.shapes.add({name,geometry:'textbox',position:pos,fill:'none',line:{fill:'none',width:0}})
 if(obj)t.position=pos
 t.text=value
 t.text.style={typeface:f,fontSize:size,bold:b,color:c,alignment:a,verticalAlignment:'top',autoFit:'none',wrap:'square',insets:{top:0,bottom:0,left:0,right:0}}
 return t
}
function start(n,t,lead,caption,size=42){
 cur=n;s=deck.slides.items[n-1];prev=s.speakerNotes.text.toString().split('\n').map(t=>t.trim()).filter(Boolean).slice(1)
 const shapes=s.shapes.items.slice(),title=shapes.find(q=>q.text.toString().trim()),footer=shapes.at(-2),num=shapes.at(-1)
 for (const sh of shapes) if (![title,footer,num].includes(sh))sh.delete()
 for (const table of [...s.tables.items])s.tables.deleteById(table.id)
 for (const im of [...s.images.items].slice(1))im.delete()
 tx('Title',t,60,32,1173,66,size,{b:true,c:blue,f:display,obj:title})
 tx('Question',lead,62,107,1165,61,25,{c:ink})
 // The source and slide number always occupy the empty right side of the supplied school footer.
 tx('Source',caption,317,668,861,37,17.4,{a:'right',c:white,f:font,obj:footer})
 tx('Folio',String(cur),1205,666,43,33,20,{a:'right',b:true,c:white,f:font,obj:num})
}
function notes(t,extra=''){
 s.speakerNotes.text=[t,extra,detail[cur],...prev].filter(Boolean).join('\n\n')
}
function concl(t,y=557,sz=24){tx('Design implication',t,62,y,1158,639-y,sz,{f:display,b:true,c:blue})}
function label(t,y,x=773,w=452,sz=26){tx(t,t,x,y,w,40,sz,{f:display,c:teal,b:true})}
function bodyText(t,y,h,x=773,w=452,sz=24){tx('Explanation',t,x,y,w,h,sz)}
function eq(t,y,x=773,w=452,sz=26){tx('Equation',t,x,y,w,42,sz,{f:'Arial',c:blue,b:true})}
function tab(name,values,widths,y,rh,sz=23,{x=63,left=1,pass=[],high=[],head=21,marg=14}={}){
 const R=values.length,C=widths.length
 const obj=s.tables.add({name,rows:R,columns:C,left:x,top:y,width:widths.reduce((a,b)=>a+b),height:R*rh,columnWidths:widths,values})
 obj.styleOptions={headerRow:false,bandedRows:false,firstColumn:false,lastColumn:false}
 obj.borders.assign({style:'solid',fill:white,width:2})
 for(let i=0;i<R;i++){
   obj.rows[i].height=rh
   for(let j=0;j<C;j++){
    const cell=obj.getCell(i,j),hit=high.includes(i)||pass.includes(i+'-'+j)
    cell.fill=!i?ink:hit?'#D8EFEC':i%2?'#EEF2F7':'#F6F8FB'
    cell.margins={left:marg,right:marg,top:4,bottom:4};cell.anchor='center'
    cell.text.style={typeface:'Arial',fontSize:i?sz:head,bold:!i||!j||hit,color:i?hit?teal:ink:white,alignment:j<left?'left':'right',verticalAlignment:'middle',autoFit:'none'}
   }
 }
 return obj
}
const ts=(sz=18,c=muted,b=false)=>({typeface:font,fontSize:sz,fill:c,bold:b})
function scatter(x,y,w,h,series,xa,ya,legend=true){
 const makeAxis=([label,min,max,major,fmt],vertical)=>({title:{text:label,textStyle:ts(20,ink,true)},visible:true,min,max,majorUnit:major,numberFormatCode:fmt||'0',textStyle:ts(18),tickLabelPosition:'low',line:{fill:grid,width:1},majorGridlines:vertical?{fill:grid,width:.85}:null})
 let ch=s.charts.add('scatter',{position:{left:x,top:y,width:w,height:h},hasLegend:legend,legend:{position:'bottom',overlay:false,textStyle:ts(19,ink)},series:series.map(([name,xValues,values,color,width=4,dashed=false,mark=false])=>({name,xValues:xValues.map(k=>+k.toFixed(7)),values:values.map(k=>+k.toFixed(7)),fill:color,line:{fill:color,width,style:dashed?'dashed':'solid'},marker:mark?{symbol:'circle',size:xValues.length>100?3:6,fill:color}:{symbol:'none'},smooth:false})),scatterOptions:{style:'lineWithMarkers'},xAxis:makeAxis(xa,false),yAxis:makeAxis(ya,true),chartFill:white,plotAreaFill:white,chartLine:{fill:'none',width:0}})
 return ch
}
const curve=(id,label,color,idx=1,width=4,dash=false)=>[label,data[id][0].slice(0,id.startsWith("h")?61:211),data[id][idx].slice(0,id.startsWith("h")?61:211),color,width,dash,false]
const detail={}
if(process.argv[2]==='terms'){
start(6,'The Patch and Its Parts','Levodopa is a medicine. We want to measure how much of it is in the fluid just under the skin.','Device terms and units used in the design study [2–6].')
tab('Terms used throughout the presentation',[
 ['Term','What it means here'],
 ['Interstitial fluid (ISF)','The liquid between skin cells. It carries the drug to the needles.'],
 ['Microneedles and backing','Tiny points enter the skin. The sheet behind them links the 37 needles to the sensor.'],
 ['Hydrogel, HA and MeHA','The gel holds water. HA is hyaluronic acid. MeHA is a form of HA that we can harden with ultraviolet (UV) light.'],
 ['Direct or planar electrode','An electrode collects an electrical signal. A direct sensor sits on a needle. A planar sensor lies flat behind the gel.'],
 ['Drug level (µM)','Micromolar tells us how much drug is in a fixed amount of fluid.'],
 ['Current (nA or pA)','Current measures how fast charge moves. One nanoamp (nA) equals 1,000 picoamps (pA).']
],[327,825],158,56,21.6,{left:2,head:22,marg:13})
concl('Lowercase µm means micrometers of length. Uppercase µM tells us the drug level.',580,22.5)
prev=[]
notes('ISF is the liquid in the spaces around cells. In this design, levodopa travels through water in the hydrogel before reaching an enzyme on the electrode. One millimeter equals 1,000 micrometers. One µM is one micromole of drug per liter. Current is reported as a positive magnitude. MeHA stands for methacrylated hyaluronic acid. UV light links polymer chains together, a process known as crosslinking.','Group proposal, device design and Supplement A1–A4. Direct sensors [2, 3], hydrogel sampling [4, 5] and crosslinking [6].')
}else{
start(6,'Dry and Wet Patches Answer Different Questions','Both tests begin with no drug in the gel. The difference is how much water the gel holds at the start.','Dry startup uses Models 2–4. Wet tracking uses Models 3 and 4. Test inputs appear on slide 16.',40.5)
tab('Comparing the two simulated starting conditions',[
 ['Test condition','Dry patch at insertion','Wet patch during use'],
 ['What is in the gel?','The needles and backing start dry. Water must soak in.','The gel is already full of water. Levodopa can move through it.'],
 ['What is in the skin?','We hold the drug level steady at 10 µM from the start.','We raise and lower the drug level twice. Each rise and fall is a pulse.'],
 ['What do we time?','We time two halfway points. When is the gel half full of water? When does the signal reach half its final value?','Added lag is how much later the flat sensor peaks than the sensor on the needles.'],
 ['What counts as success?','We want both halfway points within 15 minutes.','We allow 5 minutes of added lag and 10 minutes for the signal to recover.']
],[269,443,440],171,76,21.6,{left:3,head:22,marg:13})
concl('Recovery starts when the second pulse ends. It ends when the signal drops to 10% of its second peak and stays that low.',565,22.5)
prev=[]
notes('The dry test represents the first use of a patch. Its water capacity is the amount it can hold once fully wet. For each design, the steady current is the eventual reading when the skin drug level stays constant. The wet simulation starts hydrated and free of levodopa so that we can isolate repeated exchange. It is a separate run, not a restart of the dry run. A peak is the highest point on a curve. A delayed fall can leave carryover from an earlier pulse. The 5, 10 and 15 minute goals are proposed engineering criteria.','Model/results/startup/README.md and Model/results/transient_enzyme/README.md. Proposal, Supplement A1–A4. The pilot in [3] motivated the timing goals.')
}
for(const p of [...deck.slides.items])if(p!==s)p.delete()
await(await PresentationFile.exportPptx(deck)).save(process.argv[2]+'.pptx')
