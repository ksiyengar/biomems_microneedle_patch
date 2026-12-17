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
const detail={9:['Each of the 37 needles carries 50 mN if the load is uniform. The tapered beam calculation gives the critical force for a dry needle with a fixed base. Dividing 112.02 mN by 50 mN gives 2.24. If one needle carries 75 mN, its margin falls to 1.49. Wider tips may require a larger force to puncture skin, so the next experiment measures force and depth together. Slide 32 gives the full tapered-column equation.','Group proposal, Supplement A8. Model/mechanics/sweep.csv.'].join("\n"),
10:['These are the one-dimensional forms of Fick’s second law in uniform material. Water and levodopa have different diffusivities. During startup we solve for water first and use the local hydration to update storage and drug mobility. The full model conserves mass in tapered needle segments and laterally connected dermis and backing cells. It includes partitioning and resistance at the skin–gel boundary, which permits movement in either direction.','Group proposal, Supplement A1 and Table A1. Lecture 6 on diffusion [11].'].join("\n"),
11:['The first equation extends the reversible binding model from Lecture 13. Bₘₐₓ is the total number of available sites per unit area in mol/m². Binding fills these sites. Release and catalysis empty them. The incoming flux is Jᵢₙ = dB/dt + k₃B. Only catalytic turnover generates product. The carbon electrode reduces dopaquinone, and the modeled current magnitude uses two electrons per turnover. F is the Faraday constant and η is the collection efficiency. The model assumes oxygen is available. The pulse runs track changes in bound levodopa explicitly.','Group proposal, Supplement A3 and Table A2.'].join("\n"),
12:['Our boundary is in dermal fluid, 300 µm below the tips. Fluid contacts the lower 350 µm of each needle. The graph shows what we impose at that boundary. It is an input, so the lines overlap throughout the first pulse. In the dry run, the dermis stays at 10 µM. The effective diffusivity is the fully wet value D times the square of local hydration, with a small numerical floor. A steady Michaelis–Menten boundary consumes drug at J = Jₘₐₓ Cₛ/(Kₘ + Cₛ). In the wet runs, we solve the time-dependent binding equation on slide 15. Both input pulses peak at 30 and 110 minutes and return to zero at 75 and 155 minutes. The second pulse begins at minute 80. The 10 µM challenge is an upper test case. Blood-to-ISF delay lies outside the simulation.','Proposal, Supplement A1–A4. Reference grid of 2,998 cells with a 5 s backward Euler step.'].join("\n"),
13:['The horizontal line marks half of each design’s own steady current. I∞ is the current once the sensor reaches equilibrium under a constant dermal concentration. We read the first time that the current crosses 50%. 50% uptake is the time to absorb half of each patch’s own water capacity. At ten minutes, the thicker backing held 2.36 µL versus 1.95 µL for the thinner one, yet it had filled only 30.5% of its capacity versus 46.0%. Total water uptake alone therefore cannot predict how quickly a signal appears.','Group proposal, Supplement A1–A2. Dry hydration and drug diffusion with a steady enzyme boundary.'].join("\n"),
14:['Both sensors use the same active area, enzyme law and interstitial input. The direct coating faces the dermis. The planar electrode receives drug after transport through the needle and backing. The first direct peak is 5.488 nA and the first planar peak is 1.222 nA. Added lag equals the time of the planar peak minus the time of the direct peak. Their delays from the input peak were 13.17 and 7.83 minutes, a 5.33 minute difference using the unrounded values. Recovery starts at minute 155 and ends when the current stays at or below a tenth of the second peak. Our design targets are 5 minutes added lag and 10 minutes recovery.','Group proposal, Supplement A3–A4. Model/results/transient_enzyme/array/cases.csv and traces.csv.'].join("\n"),
15:['Read across a row to see the effect of increasing drug diffusivity at fixed height. Read down a column to see the cost of a longer path. The table gives minutes from the final return to zero until current stays below 10% of its second peak. The five highlighted cases also satisfy the added lag target. Three are 450 µm needles and two are 500 µm needles. Diffusion time scales with L²/D. The 1× case assumes 3 × 10⁻¹⁰ m²/s in each needle and 2 × 10⁻¹⁰ m²/s in the backing. We leave the dermis unchanged. The tapered column margin is below 2 even at the shortest height. We therefore test a larger tip in a separate design.','Model/results/window/screen.csv and the buckling model in Supplement A8.'].join("\n"),
16:['We changed height, tip diameter and diffusivity together, so the table compares designs and cannot isolate the effect of any one change. The candidate assumes 6 × 10⁻¹⁰ m²/s in the needle and 4 × 10⁻¹⁰ m²/s in the backing. Its predicted critical force of 112.02 mN divided by 50 mN gives a margin of 2.24. The first peak arrives 10.92 minutes after the input peak versus 7.25 minutes for the matched direct sensor. The planar peak is 2.558 nA and its direct control gives 6.730 nA. That ratio is 38%. Its recovery is close to the limit, and a broader tip could need more force. Fabrication and insertion tests must establish whether a particular formulation achieves these conditions.','Group proposal, Supplement A1, A4 and A8. Model/results/candidate/startup.csv and pulses.csv.'].join("\n"),
17:['Read the dashed input and solid current on separate relative scales. For the dashed line, 100% means 10 µM. For current, it means 2.558 nA. The first input reaches zero at minute 75. At minute 80, just as the smaller pulse begins, the current is still 18% of its first peak. The trough occurs near minute 92, and the second peak occurs near minute 121. The residual reflects the whole modeled system, including transport and binding. To test whether the smaller rise remains visible in practice, repeat the unequal pulses in a perfused phantom and measure noise and drift.','Model/results/candidate/robustness_traces.csv, unequal-pulse case.'].join("\n"),
18:['Recovery starts when the second pulse ends at minute 155. It ends when the current stays at or below 10% of the second peak. We vary one parameter and rerun the coupled diffusion and binding model. With the unrounded nominal time of 9.807 minutes, the margin is about 12 seconds. The lower diffusivity case misses by just over a second, within the roughly three-second change from refining the numerical grid. Treat it as borderline. The partition coefficient describes the ratio of gel to fluid concentration at equilibrium. In the slower enzyme case we keep maximum flux and Kₘ fixed, so the implied density of binding sites changes. Shallower contact reduces the active area and the signal, even though recovery is faster.','Group proposal, Supplement A7 and Table A3. Model/results/candidate/robustness.csv.'].join("\n"),
19:['The concentration at the enzyme surface is fixed at 10 µM for the first minute and zero thereafter. At fixed concentration the binding equation is exponential. The exact result is t₉₀ = ln(10) τ₀/(1 + Cₛ/Kₘ), with washout time τ₀ = 10 s and Kₘ = 20 µM. The steady occupied fraction is 10/(20 + 10). The numerical step in this check is 0.025 s. Separately, a uniform 800 µm slab gave a pulse centroid delay of 388.459 s by analysis and 388.502 s with 64 cells. Centroid delay measures the shift in the center of the pulse and differs from the peak lag on slide 18. Doubling the candidate’s axial resolution and halving the 5 s step changed peak current by 0.44% and recovery by about 3 s. The model predicts performance under assumptions. We need measured inputs and a phantom test to check the device.','Group proposal, Supplement A5–A7. Lecture 13 on molecular binding [11].'].join("\n"),
20:['Record repeated blanks to estimate the standard deviation of the electrode current. For the candidate, the simulated 0.2 µM input gives a 51.2 pA peak. Dividing by three gives about 17.1 pA as the largest acceptable blank standard deviation. We have not measured the detection limit. Challenge the electrode with ascorbate, urate and other electroactive interferents, check oxygen dependence, and include an enzyme-free control. Use perfused agarose and measure the fluid concentration close to the tips independently so we can separate phantom delay from sensor delay. Compare the rising and falling signals of the candidate with a matched direct control.','Model/results/candidate/pulses.csv and group proposal, experimental validation plan.'].join("\n")}
function editText(n,j,txt,x,y,w,h,size,opts={}){
 s=deck.slides.items[n-1];let obj=s.shapes.items[j]
 tx('Explanation',txt,x,y,w,h,size,{obj,...opts})
}
editText(2,5,'The x-axis (across) shows hours. Each panel follows one person.\nThe y-axis (up) shows drug level in blood plasma (red) and skin fluid (blue) in µM. The lower gray line uses a separate movement score (MS).',587,436,658,184,21.8,{f:font,c:ink})
editText(2,4,'Reynoso and colleagues followed five people. In the four examples shown, blood and skin sensor peaks were about 10 to 40 minutes apart.',62,380,481,232,26)
editText(2,6,'Clinical measurements from Reynoso et al. [3], Fig. 5b–e. Parkinson’s disease context [1].',316,668,861,36,17.4,{a:'right',c:white,f:font})
editText(4,2,'Can the gel stay strong enough to enter the skin and still absorb fluid quickly?',64,191,485,134,26)
editText(4,4,'How do needle length and backing thickness affect how fast the sensor tracks a change in skin drug level?',64,388,486,159,25)
editText(4,5,'Levodopa travels through the wet needles and backing to the flat electrode behind them.',602,459,641,88,21.7,{c:muted,a:'center',f:font})
editText(7,2,'The starting design has 37 needles. Each is 600 µm tall, with a 400 µm base and a 10 µm tip. Centers are 700 µm apart.',62,181,561,163,24.5)
editText(8,3,'Ultraviolet (UV) light hardens the gel',430+232,432,559,38,25,{c:teal,f:display,b:true})
editText(8,4,'Use 360 nm light at 17 mW/cm² for 5 or 10 minutes. The longer exposure doubles the energy from 5.1 to 10.2 J/cm².',662,474,550,104,21.3)
editText(8,5,'4 recipes × 2 backing thicknesses × 2 exposure times × 3 casts = 48 patches per geometry',63,586,1153,52,21.5,{c:blue,a:'center',b:true,f:display})
start(6,'What Does Each Model Predict?','We check strength first. Then we follow water and levodopa through the gel to the sensor.','Proposed design goals on slide 9 draw on the five-minute sampling interval in Reynoso et al. [3].')
tab('Four models and their predictions',[
 ['Model and slide','Question','What we calculate'],
 ['M1  Needle strength\nSlide 13','Will a dry needle bend sideways as we press it into skin?','The force that makes it buckle, divided by the force we apply.'],
 ['M2  Water uptake\nSlide 14','How fast does fluid soak into the dry patch?','Minutes until the patch holds half the water it can absorb.'],
 ['M3  Drug diffusion\nSlide 14','How fast can levodopa travel through the wet gel?','The drug level at the electrode at each point in time.'],
 ['M4  Enzyme and current\nSlide 15','How does the drug become an electrical reading?','How many enzyme sites hold drug and how much current they produce.']
],[311,395,448],169,75,22.5,{left:3,head:22})
concl('M1 checks insertion separately. M2 tells M3 how wet the gel is. M3 gives M4 the drug level at the sensor.',564,23)
notes('The labels M1 to M4 stay the same throughout the talk. These are four parts of the calculation. Water uptake affects drug movement at first use. A wet patch skips this step. The drug and enzyme calculations work together at the electrode because the reaction consumes levodopa. We compare predicted current with a simulated direct sensor of equal area.','Proposal, Supplement A1–A4 and A8. M1 uses mechanics.py. M2 uses startup.py. M3 and M4 use array_transport.py, startup.py and simulate_array_enzyme.py.')
start(9,'M1. How Much Force Can a Dry Needle Take?','Buckling means bending sideways. We want the needle to resist twice the planned push.','M1 needle strength. Tapered column calculation on slide 32. Insertion study [8].',40)
eq('Strength margin = force that causes buckling ÷ force applied to one needle',177,63,1150,26)
tab('M1 predictions at 1 GPa and 50 mN per needle',[
 ['Needle height','Tip diameter','Buckling force','Strength margin'],
 ['600 µm','10 µm','20.47 mN','0.41'],
 ['500 µm','10 µm','29.48 mN','0.59'],
 ['600 µm','20 µm','77.79 mN','1.56'],
 ['500 µm','20 µm','112.02 mN','2.24']
],[280,269,270,334],230,49,23.5,{high:[4]})
bodyText('We assume a push of 50 millinewtons (mN) per needle and dry gel stiffness of 1 gigapascal (GPa).',496,53,64,1156,22)
concl('Only the 500 µm needle with a 20 µm tip clears our margin of 2. We still need to test how hard it is to insert.',555,23)
notes('The final row gives 112.02 divided by 50, or 2.24. A value of 1 would leave no reserve. This checks bending only.','M1. Model/mechanics/mechanics.py, comparison.csv and sweep.csv.')
start(10,'M2 and M3. How Do Water and Drug Move?','Fick’s second law describes how a substance spreads from a region with more of it to one with less.','M2 water uptake and M3 drug diffusion. Uniform gel equations from Lecture 6 [11] and Supplement A1.')
label('M2. Water fills the gel',182,63,548,27)
eq('∂u/∂t = Dw ∂²u/∂x²',235,63,547,31)
bodyText('The water fraction u goes from 0 (dry) to 1 (fully wet). The water diffusivity Dw tells us how easily water spreads.',295,136,63,530,24)
label('M3. Levodopa crosses the gel',182,649,562,27)
eq('∂C/∂t = D ∂²C/∂x²',235,649,562,31)
bodyText('C is the drug level at each point. A larger drug diffusivity D means the drug spreads faster through the gel.',295,136,649,552,24)
bodyText('In both equations, x means distance along the path and t means time. The left side tells us how fast the local water or drug level changes.',444,85,63,1152,23.5)
concl('Travel time scales with L²/D. In a uniform gel, doubling the path length L makes diffusion take about four times as long.',558,23)
notes('The subscript on water diffusivity distinguishes it from drug diffusivity. In the reference case we assume drug diffusivity of 3 × 10⁻¹⁰ m²/s in skin and needle, and 2 × 10⁻¹⁰ m²/s in the backing. The equations on screen are local, constant-coefficient examples. During startup we use D(u) = D × max(u, 0.02)².','M2 and M3. Model/simulation_code/startup.py and array_transport.py.')
start(11,'M4. How Does the Electrode Read Levodopa?','An enzyme called tyrosinase binds levodopa and turns it into a product the electrode can detect.','M4 enzyme binding and current. Molecular binding in Lecture 13 [11] and sensing chemistry [2, 3, 10].',40)
label('Step 1. Levodopa attaches to the enzyme',178,63,1140,26)
eq('dB/dt = k₁ Cₛ (Bₘₐₓ − B) − (k₂ + k₃) B',224,63,1130,29)
bodyText('B counts occupied sites per area. The drug level at the surface (Cₛ) helps fill free sites (Bₘₐₓ − B). The three rates describe binding (k₁), release (k₂) and conversion (k₃).',279,90,63,1147,23.5)
label('Step 2. The reaction produces an electrical signal',380,63,1140,26)
eq('|I| = 2Fη Σ Aᵢ k₃Bᵢ',426,63,1130,29)
bodyText('We add the signal from each small electrode area Aᵢ. Each product molecule takes up two electrons. F converts the reaction rate to current. We assume the electrode collects all the charge (η = 1).',478,89,63,1152,22.5)
concl('The current can stay high after the drug level falls. We measure how long that signal lasts.',576,22.3)
notes('An enzyme is a molecule that speeds up a chemical reaction. The dry startup calculation assumes the reaction adjusts immediately to the local drug level. The wet tests follow how many sites are occupied from moment to moment.','M4. Model/simulation_code/simulate_array_enzyme.py and startup.py.')
function readAxes(x,y,w,bottom,side){
 label('How to read the graph',y,x,w,25)
 bodyText('The x-axis (across) shows '+bottom,y+44,76,x,w,22.8)
 bodyText('The y-axis (up) shows '+side,y+119,95,x,w,22.8)
}
start(12,'The Drug Levels We Put Into the Wet Test','We give both sensor designs the same two rises and falls in skin fluid. These curves are test inputs.','Inputs for M3 drug diffusion and M4 enzyme current. The dry test holds the skin level at 10 µM.')
scatter(48,176,665,358,[curve('thin','Two 10 µM peaks',blue,2),curve('low','10 then 2 µM',teal,2,3.7,true)],['Minutes since the test began',0,210,30],['Skin fluid level (µM)',0,12,2])
readAxes(748,175,471,'minutes since the first rise began.','how much levodopa is in the skin fluid. Higher means more drug.')
label('What changes?',399,748,469,25)
bodyText('Both tests peak at 10 µM at minute 30. At minute 110, the next peak is either 10 µM or 2 µM.',446,103,748,467,23)
concl('A smaller second pulse tests whether the sensor can pick up a new rise while some of the old signal remains.',564,23)
notes('The drug profiles are prescribed inputs at the dermal boundary. They do not represent measured patient data or simulated blood concentrations.','M3 and M4 input protocol. Model/results/transient_enzyme/array/run.json and candidate/robustness_traces.csv.')
start(13,'A Thinner Backing Halves the Startup Time','M2 tracks water uptake. M3 and M4 predict the signal as the dry patch fills with water.','Dry patch with 600 µm needles. M2 water uptake, M3 diffusion and M4 steady enzyme response.')
scatter(46,174,670,369,[curve('h100','100 µm backing',teal),curve('h200','200 µm backing',rust),['Half signal',[0,60],[50,50],'#6B7481',2.4,true]],['Minutes after insertion',0,60,10],['Final current (%)',0,100,20])
readAxes(750,174,474,'minutes after we apply the dry patch.','the share of each patch’s own final current. At 50% the signal is halfway there.')
tab('Simulated time to half water and half steady current',[
 ['Backing','Half water','Half current'],['100 µm','11.78 min','12.26 min'],['200 µm','22.50 min','24.75 min']
],[132,155,182],397,49,21.5,{x:749,head:20.5,high:[1],marg:9})
concl('With the 100 µm backing, the signal reaches halfway in 12.26 minutes. The thicker backing takes 24.75 minutes.',563,23)
notes('Follow the gray 50% line to each crossing and look down to the time axis. The half-current time satisfies |I(t₅₀)| = 0.5 × |I∞|. Only the 100 µm backing meets both 15 minute targets.','M2–M4. Model/simulation_code/startup.py with Model/results/startup/cases.csv and traces.csv.')
start(14,'The Gel Delays and Weakens the First Peak','M3 drug diffusion and M4 enzyme current compare a sensor on the needles with one behind the gel.','Wet baseline patch. Both sensors have an area of 5.30 mm² and receive two 10 µM pulses.')
scatter(47,174,645,365,[curve('direct','On needles',blue),curve('thin','Behind gel',teal)],['Minutes since the first rise',0,210,30],['Current (nA)',0,6,1])
readAxes(723,174,495,'minutes since the skin drug level began to rise.','electrical current in nanoamps. A taller peak means a stronger signal.')
label('First peak behind the gel',386,723,505,24.5)
eq('1.222 ÷ 5.488 = 22.3%',430,723,495,26)
bodyText('The flat sensor peaks 5.33 minutes later than the one on the needles.',480,74,723,494,23)
concl('After the second pulse, the flat sensor needs 12.83 minutes to recover. The direct sensor takes 5.59 minutes.',560,23)
notes('Purple is the direct sensor on the needles. Teal is the planar sensor behind the gel. Compare their first peaks, then look for the point at which each curve falls back toward zero.','M3 and M4. Model/simulation_code/simulate_array_enzyme.py.')
start(15,'Five of 16 Designs Meet Both Timing Goals','M3 diffusion and M4 current predict timing. M1 checks needle strength separately.','Each design uses 10 µm tips, a 100 µm backing and 350 µm of contact with skin fluid.')
label('Minutes to recover after the second pulse',178,62,667,24.5)
const heights=[450,500,550,600],passes=[],rows=[['Height','1× D','1.5× D','2× D','2.5× D']]
for(const [i,h] of heights.entries()){
 const a=data['d'+h]
 rows.push([h+' µm',...a[1].map((n,j)=>{if(n<=10&&a[2][j]<=5)passes.push((i+1)+'-'+(j+1));return n.toFixed(2)})])
}
if(passes.length!==5)throw Error('Timing test failed')
tab('Recovery minutes by needle height and gel diffusivity',rows,[150,122,129,123,131],234,51,23,{x:62,head:22,pass:passes})
bodyText('Teal cells meet both timing goals.',509,44,63,654,22)
label('Reading the table',178,752,461,25)
bodyText('Each row is a needle height. Move right to let the drug spread faster in the gel. At 2× D, the diffusivity doubles.',221,131,752,467,22.5)
label('Timing goals',365,752,459,25)
bodyText('The flat sensor must peak within 5 minutes of the direct sensor and recover in 10 minutes or less.',412,128,752,468,22.5)
concl('M1 predicts that all 16 designs fall short of the strength margin of 2. We next widen the tip from 10 to 20 µm.',563,23)
notes('With a 500 µm needle, doubling D cuts recovery from 11.39 to 9.86 minutes. We then test a different tip diameter on the next slide.','M1 calculations in Model/mechanics/sweep.csv. M3 and M4 from Model/simulation_code/window.py.')
start(16,'The Candidate Meets the Model Targets','We compare the original patch (baseline) with a new design (candidate) that doubles gel diffusivity.','Both patches use 37 needles, a 100 µm backing and the same assumed force per needle.')
tab('Which model predicts each design outcome',[
 ['Model and prediction','Baseline','Candidate','Goal'],
 ['Needle height and tip diameter','600 and 10 µm','500 and 20 µm','Test insertion'],
 ['M1  Strength margin','0.41','2.24','At least 2'],
 ['M2  Time to half water capacity','11.78 min','8.65 min','Up to 15 min'],
 ['M2–M4  Time to half the final signal','12.26 min','6.22 min','Up to 15 min'],
 ['M3 + M4  Extra time to the first peak','5.33 min','3.67 min','Up to 5 min'],
 ['M3 + M4  Time to recover','12.83 min','9.81 min','Up to 10 min']
],[492,221,224,215],172,52,22.3,{head:22,high:[6]})
concl('M3 and M4 predict 38% of the matching direct sensor’s peak. The candidate meets the strength and timing goals if the gel has the assumed properties.',552,22.5)
notes('Baseline means the original patch geometry. Candidate means the design we want to test. These are calculated values for specified properties. We have yet to measure those properties in a recipe.','M1 from Model/mechanics/sweep.csv. M2–M4 from Model/simulation_code/candidate.py and Model/results/candidate/startup.csv and pulses.csv. Baseline startup and transient results are on slides 17 and 18.')
start(17,'Some Signal Remains Before the Next Pulse','M3 diffusion and M4 current track a large pulse followed by a smaller one in the wet candidate.','The second pulse begins at minute 80. We compare a 10 µM first peak with a 2 µM second peak.',40)
const low=data.low.map(v=>v.slice(0,181)),normInput=low[2].map(v=>v*10),normCurrent=low[1].map(v=>100*v/2.5583698506665766)
scatter(47,176,643,365,[['Skin drug level',low[0],normInput,blue,3.8,true],['Sensor current',low[0],normCurrent,teal,4]],['Minutes since the first rise',0,180,30],['First peak (%)',0,110,20])
readAxes(721,174,501,'minutes since the first rise. The skin level reaches zero at minute 75.','each line as a share of its own first peak. 100% means 10 µM for the drug and 2.558 nA for the current.')
label('Signal left at minute 80',411,721,508,24.5)
eq('0.461 ÷ 2.558 = 18.0%',456,721,500,27)
bodyText('This leftover signal is called carryover.',505,53,721,501,22.4)
concl('The current dips to 0.174 nA and then rises to 0.515 nA. That change reveals a second response that one reading could miss.',566,22.3)
notes('The dashed line is the drug level we specify. The solid line is current from the simulation. The two units differ, so we scale each curve using its own first peak.','M3 and M4. Model/simulation_code/robustness.py and Model/results/candidate/robustness.csv.')
start(18,'Recovery Meets the Goal by Just 12 Seconds','M3 diffusion and M4 current predict how one change at a time affects the wet candidate.','Added lag means extra time to peak compared with the matching direct sensor. See slide 9.',40.5)
eq('Time left before the limit = 10 − 9.807 minutes ≈ 12 seconds',171,63,1153,26)
tab('Effects on the signal when one input changes',[
 ['One change to the candidate','First peak','Added lag','Recovery'],
 ['Original assumptions','2.558 nA','3.67 min','9.81 min'],
 ['Drug spreads 10% more slowly in gel','2.435 nA','3.83 min','10.02 min'],
 ['Gel holds 60% of the fluid level, down from 80%','2.201 nA','3.75 min','10.07 min'],
 ['Enzyme sites clear more slowly (10 to 60 s)','2.534 nA','3.67 min','11.86 min'],
 ['Less needle touches fluid (350 to 250 µm)','1.590 nA','3.25 min','6.94 min']
],[560,193,184,215],220,52,21.5,{head:21.5,high:[1]})
concl('A slower enzyme response adds about 2 minutes. The 10.02 minute result is too close to the cutoff to judge reliably.',554,23)
notes('The gel-to-fluid concentration ratio at equilibrium is the partition coefficient. The 10 and 60 seconds specify the time constant for loss of occupied enzyme sites when surface concentration is zero. This includes both release and conversion.','M3 and M4. Model/simulation_code/robustness.py and Model/results/candidate/robustness.csv.')
start(19,'Does M4 Match a Calculation by Hand?','We check enzyme binding alone. We hold levodopa at 10 µM for 60 seconds and then remove it.','M4 binding check in Supplement A5–A7. AI assisted the Python implementation.')
const cal=data.cal
scatter(47,174,632,366,[['Formula',cal[0],cal[1].map(v=>100*v),blue,4],['Simulation',cal[0].filter((_,i)=>i%3===0),cal[2].filter((_,i)=>i%3===0).map(v=>v*100),teal,1.3,false,true]],['Seconds since drug arrived',0,120,20],['Sites holding drug (%)',0,40,10])
readAxes(704,174,514,'seconds since the drug first touched the enzyme.','the percentage of enzyme sites holding drug. At 30%, three in ten sites hold levodopa.')
label('Time to reach 30% of all sites',399,704,519,24.5)
bodyText('The formula gives 15.351 seconds. The simulation gives 15.379 seconds. Both curves fall when we remove the drug.',444,108,704,515,22.8)
concl('The two times differ by 0.028 seconds. This checks the binding calculation. The patch itself still needs a physical test.',562,22.5)
notes('M4 is checked with no delay from the gel. At a fixed concentration, one third of the sites eventually hold drug. We compare the time to reach 90% of that level, or 30% of all sites.','M4 only. Model/simulation_code/verify_transient_enzyme.py and Model/results/transient_enzyme/verification/fixed_surface.csv. The separate slab and grid checks below concern transport and the coupled model.')
start(20,'How Would We Test These Predictions?','We would compare the four models with measurements on real needles, gel films and electrodes.','Proposed tests. M3 and M4 predict the 0.2 µM signal on slide 33. Interference testing follows [3].')
tab('Measurements needed to check each model',[
 ['Model and test','What we would measure','Why it matters'],
 ['M1  Press dry needles into a skin sample','Force to enter, depth reached and any broken tips.','A stronger tip might also need more force to enter skin.'],
 ['M2 + M3  Soak a gel film','Water absorbed and drug levels on both sides of the film.','We can learn how quickly water and drug move in each recipe.'],
 ['M4  Test the electrode','Signal in drug-free fluid and with other molecules present.','A blank is a test without drug. Noise is the normal variation in that reading.'],
 ['M3 + M4  Flow fluid through a skin-like gel','Drug level near the tips and current during two unequal pulses.','We can check whether the signal falls enough to see the smaller pulse.']
],[284,413,455],172,74,21.5,{left:3,head:21})
concl('M3 and M4 predict 51.2 pA at 0.2 µM. To clear our goal of three times the noise, the blank should vary by less than about 17 pA.',563,22.3)
notes('Agarose serves as a skin-like material for a controlled flow experiment. Noise here means the standard deviation of repeated blank readings.','M3 and M4 estimate for the candidate. Model/results/candidate/pulses.csv.')
start(22,'What Do the Models Tell Us?','The proposed patch keeps the electrode flat so we can make and test it separately from the needles.','Simulation findings on slides 13 and 17–22. The validation plan is on slide 24.')
label('M1. A wider tip gives the dry needle more support',174,62,1153,25)
bodyText('A 500 µm needle with a 20 µm tip has a predicted strength margin of 2.24. We still need to check that the wider tip enters skin at the assumed force.',218,75,62,1156,23.6)
label('M2, M3 and M4. A thinner backing shortens the initial wait',311,62,1153,25)
bodyText('With 600 µm needles, reducing the backing from 200 to 100 µm cuts the time to half the final current from 24.75 to 12.26 minutes.',355,76,62,1156,23.6)
label('M3 and M4. A flat sensor gives a smaller, later peak',445,62,1153,25)
bodyText('The baseline keeps 22.3% of its direct sensor’s peak. The candidate keeps 38% of its own direct peak and meets the recovery goal by just 12 seconds.',488,74,62,1156,23.6)
concl('Test the 2 to 1 blend alongside the other recipes before choosing which one to make.',579,22)
notes('The matched direct controls differ because each design has its own geometry. The baseline comparison uses 5.488 nA and the candidate comparison uses 6.730 nA. No measured recipe has yet established these performance claims.','M1 from Model/mechanics/sweep.csv. M2–M4 from Model/results/startup/cases.csv, transient_enzyme/array/cases.csv and candidate/pulses.csv. See slides 13, 17, 18, 20 and 22.')
start(27,'How Would We Choose a Hydrogel Blend?','We would measure each recipe and put those values into the models. These tests are still to come.','Proposed material tests for M1–M3. The spacing check uses the geometry on slide 12.')
tab('Which properties have to be measured',[
 ['Measurement','Model input','What we learn'],
 ['Press on a dry needle','M1  Stiffness and force at failure','Can the needle enter skin without breaking or bending?'],
 ['Weigh and measure the wet patch','M2  Water uptake and swelling','How much does the gel grow as water enters?'],
 ['Time drug movement through a film','M3  Drug diffusivity','How quickly does levodopa cross a known gel thickness?'],
 ['Compare gel and fluid levels after they settle','M3  Partition coefficient','How much drug stays in the wet gel compared with the surrounding fluid?']
],[311,381,460],176,72,22,{left:3,head:22})
concl('Neighboring bases would touch at 1.75 times their dry width. This follows from 700 µm between centers divided by a 400 µm base diameter.',560,22.4)
notes('The spacing calculation assumes the centers stay fixed. We would compare each measured recipe with the properties assumed for the candidate.','Design inputs from Model/fabrication_plan.csv and BM-02 and BM-03. The spacing ratio is a geometry calculation.')
start(28,'M1. How Do We Predict Buckling?','We treat a needle as a tapered column. Its base stays fixed while a force pushes on the tip.','M1 needle strength. Supplement A8, tapered beam calculation and independent numerical check.')
label('Force that starts a sideways bend',177,63,610,25)
eq('Critical force = E I (ρβ/H)²',230,63,575,30)
eq('I = πb⁴/64       ρ = d/b',290,63,574,26)
eq('β + arctan[βρ/(1 − ρ)] = π',349,63,574,26)
bodyText('H is height, b is base diameter and d is tip diameter. The ratio ρ describes taper. The smallest positive solution for β gives the first bend.',410,137,63,553,22.6)
label('What sets the limit?',177,681,529,25)
bodyText('E measures the dry gel’s stiffness. I describes how the base shape resists bending. A wider base increases I.',227,123,681,526,23.4)
label('Required dry stiffness',366,681,516,25)
bodyText('For a 500 µm needle with a 20 µm tip, M1 predicts at least 0.893 GPa for twice the assumed push of 50 mN.',415,128,681,526,23.4)
concl('A physical test must also check whether the tip crushes or cracks before the needle bends.',563,22.7)
notes('The symbol I refers to the second moment of area here. On sensor slides I means electrical current. The term arctan means inverse tangent. We find the first positive root numerically.','M1. Model/mechanics/mechanics.py and comparison.csv, sweep.csv and verification.csv. See the force results on slide 13.')
start(29,'How Does Drug Level Affect Peak Current?','M3 drug diffusion and M4 enzyme current predict the first peak at six different skin drug levels.','M3 and M4 wet tests at 0.2, 0.5, 1, 2, 5 and 10 µM. The direct sensor matches the baseline geometry.',41)
scatter(47,174,657,370,[['Direct',...data.base0,blue,3.6,false,true],['Baseline',...data.base100,rust,3.6,false,true],['Candidate',...data.cand100,teal,3.6,false,true]],['Peak skin drug level (µM)',0,10,2],['Peak current (nA)',0,6,1])
readAxes(728,174,491,'the highest drug level in the skin fluid for each test.','the strongest electrical signal during the first pulse. A steeper line means more signal per unit of drug.')
label('Signal per extra 1 µM',413,728,498,24.5)
bodyText('The baseline gains about 0.122 nA, the candidate 0.256 nA and the direct sensor 0.549 nA.',459,99,728,489,22.5)
concl('The candidate gives about twice the baseline signal. We still need to measure background noise to see how small a change the sensor can detect.',565,22.4)
notes('This slope is peak sensitivity. The direct line uses the baseline needle geometry and has a 5.488 nA first peak at 10 µM. The comparison on slide 20 uses a different matched direct control, 6.730 nA. For electrode integration, print carbon working and counter electrodes with a silver/silver chloride reference, add enzyme after UV curing and seal the perimeter.','M3 and M4. Model/results/window/screen.csv and Model/results/candidate/pulses.csv.')
for(const [i,sl] of deck.slides.items.entries()){
 if(changes.includes(i+1)||!sl.shapes.items.length)continue
 const shape=sl.shapes.items.at(-1)
 if(/^\d+$/.test(shape.text.toString().trim()))shape.text=String(i+1)
}
await (await PresentationFile.exportPptx(deck)).save('edited.pptx')
