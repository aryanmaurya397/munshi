// bg, fg, out = move number used when leaving. data-a="effect@cue:ms;..." where cue is a spoken word.
const col=(x,w,html,a='')=>`<div class="p" style="left:${x}px;width:${w}px;top:0;bottom:0" ${a}>${html}</div>`;
const t=(x,y,s,txt,a='',css='')=>`<div class="p" style="left:${x}px;top:${y}px;font-size:${s}px;${css}" ${a}>${txt}</div>`;
const r=(x,y,w,h,c,a='',css='')=>`<div class="p" style="left:${x}px;top:${y}px;width:${w}px;height:${h}px;background:${c};${css}" ${a}></div>`;
const svg=(x,y,w,h,body)=>`<svg class="p" style="left:${x}px;top:${y}px" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${body}</svg>`;
const line=(d,c,a,w=3.5,ex='')=>`<path d="${d}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round" pathLength="1" data-a="${a}" ${ex}/>`;
const ST='#edebe6',SG='#d6e1c7',TL='#94c7b6',INK='#403b33',HOT='#d3643b';
const page=(o)=>{ // the memo, at the right side
 const six=o==='six',c=n=>o==='memo'?`data-a="${n}"`:'';
 return `<div class="p paper" style="left:262px;top:22px;width:342px;height:276px">
 <div ${c('up@page')} class="ph">${six?'Spend <span class="mk" data-a="mark@6lakh:500">₹6 lakh</span> on 3 creators':'Spend ₹10 lakh on 4 creators'}</div>
 ${[['Creator A-17','2 posts',.52,.2],['Creator B-04','1 post',.34,.34],['Creator C-22',six?'1 post':'2 posts',.44,.12],['Creator D-08','1 post',.3,.5]].map((q,i)=>`<div class="pr" ${o==='memo'?`data-a="up@who+${i*130}"`:six&&i===3?'data-a="dim@cut:500"':''}><b ${six&&i===3?'data-a="strikebg@cut:500"':''}>${q[0]}</b><span ${six&&i===2?'class="mk" data-a="mark@marks:500"':o==='memo'?`data-a="fade@costs+${i*90}"`:''}>${q[1]}</span><i><u style="left:${q[3]*100}%;width:${q[2]*100}%" ${o==='memo'?`data-a="x@range+${i*90}:600"`:''}></u></i></div>`).join('')}
 <div class="pf" ${c('up@gave')}><b>What we gave up</b><s></s></div><div class="pf" ${c('up@prove')}><b>What could prove us wrong</b><s style="width:80px"></s></div></div>${t(262,301,11,'Layout example','','color:#403b33')}`};
window.SC={
money:{bg:ST,out:1,h:`${t(36,34,22,'One creator campaign')}${t(32,70,92,'₹','','font-weight:700;line-height:1.1')}${t(101,70,92,'10,00,000','data-k="say" ','color:#d3643b;font-weight:700;letter-spacing:-.05em;line-height:1.1')}
 ${r(42,222,556,4,INK,'data-a="x@pay:1500"')}
 ${[[36,'Brand pays','pay'],[250,'Posts go live','anyone'],[470,'Result known','work']].map(([x,l,c],i)=>r(x,213,22,22,INK,`data-a="pop@${c}"`,'border-radius:50%')+t(x,246,20,l,`data-a="up@${c}"`,'font-weight:650')).join('')}`},
problem:{bg:INK,fg:ST,out:71,h:`${t(36,26,46,'How do brands choose?','data-a="out@Usually:350"','font-weight:700;letter-spacing:-.04em;line-height:1.15')}${t(36,26,46,'Pick by follower count','data-k="say" data-a="up@follower"','font-weight:700;letter-spacing:-.04em;line-height:1.15')}
 ${svg(36,112,170,120,Array.from({length:48},(_,i)=>`<circle cx="${10+i%8*20}" cy="${10+(i/8|0)*20}" r="6.5" fill="${[9,20,27,38,41].includes(i)?HOT:ST}" data-a="pop@followers+${i*9}:250${[9,20,27,38,41].includes(i)?'':';faint@watching:500'}"/>`).join(''))}
 ${t(36,246,19,'Few still watch','data-a="up@watching"','font-weight:650')}
 ${svg(235,112,170,120,line('M4 112C40 108 48 14 74 12S108 100 166 110',TL,'draw@trend:1300',5)+line('M124 4V116',HOT,'draw@live:400',4))}
 ${t(235,246,19,'Post lands too late','data-a="up@live"','font-weight:650')}
 ${[34,42,38,46,112].map((h,i)=>r(434+i*34,232-h,24,h,i===4?HOT:SG,`data-a="y@${i===4?'inflated':'numbers+'+i*60}:450"`)).join('')}
 ${t(434,246,19,'Inflated numbers','data-a="up@inflated"','font-weight:650')}`},
brief:{bg:ST,out:23,h:`${t(36,28,19,'EnCode challenge, with Live2.ai','','font-weight:650')}
 ${t(36,64,31,'“Launching a sunscreen for college students. We have ₹10 lakh.”','data-a="type@Take:2300"','width:568px;font-weight:650;letter-spacing:-.025em;line-height:1.22')}
 ${[['Who to back','who',SG],['How much each','how',TL],['What to expect','expect',SG]].map(([l,c,b],i)=>`<div class="p" style="left:${36+i*192}px;top:168px;width:184px;height:62px;background:${b};padding:18px 14px;font-size:20px;font-weight:650" data-a="wipe@${c}:450">${l}</div>`).join('')}
 <div class="p" style="right:36px;top:246px;background:${HOT};color:#fff;font-size:20px;font-weight:650;padding:11px 18px" data-a="up@change">“Why not this creator?”</div>`},
score:{bg:SG,out:8,h:`${t(36,28,34,'How we are judged','','font-weight:700;letter-spacing:-.035em')}
 ${[[36,227,INK,ST,'40%','Experience','40'],[263,227,HOT,'#fff','40%','Prediction and reasoning','40#2'],[490,114,TL,INK,'20%','Engineering','20']].map(([x,w,b,f,n,l,c])=>`<div class="p" style="left:${x}px;top:88px;width:${w}px;height:116px;background:${b};color:${f};padding:14px;overflow:hidden" data-a="wipe@${c}:500"><div style="font-size:40px;font-weight:700;letter-spacing:-.04em;line-height:1.15">${n}</div><div style="font-size:16px;font-weight:600;margin-top:9px;white-space:nowrap">${l}</div></div>`).join('')}
 ${t(36,222,23,'Great model, poor interface','data-a="up@great;strike@enough:450"','font-weight:600')}${t(36,258,23,'Chatbot, no trained model','data-a="up@Neither;strike@trained:450"','font-weight:600')}`},
data:{bg:ST,out:85,h:`${t(36,26,36,'Real posts, real results','','font-weight:700;letter-spacing:-.035em')}
 ${[['Instagram research set','Needs the author’s approval','Instagram','approval',88],['YouTube live API','Stats kept 30 days at most','YouTubes','30',146]].map(([a,b,c,d,y])=>`<div class="p row" style="top:${y}px" data-a="up@${c};dim@${d}+900"><b data-a="strike@${d}+500:400">${a}</b><span data-a="fade@${d}">${b}</span></div>`).join('')}
 <div class="p" style="left:36px;top:212px;width:568px;height:84px;background:${TL};padding:12px 16px" data-a="wipe@YouNiverse:600"><div style="display:flex;justify-content:space-between;align-items:center;height:60px"><div style="font-size:29px;font-weight:700;letter-spacing:-.03em">YouNiverse</div><div style="font-size:18px;font-weight:600;text-align:right;line-height:1.35"><div data-a="fade@73million">73 million videos</div><div data-a="fade@weekly">Weekly subscriber history</div></div></div></div>`},
history:{bg:INK,fg:ST,out:58,h:`${t(36,26,34,'Only what was known that day','','font-weight:700;letter-spacing:-.035em')}
 ${svg(36,84,568,190,line('M4 176C80 168 130 160 190 140S300 118 350 96',TL,'draw@weekly:2400',6)+line('M350 96C400 74 440 44 564 14',ST,'faint@posted:10',4,'stroke-dasharray=".02 .02"'))}
 ${r(386,84,218,190,HOT,'data-a="x@today:700"','opacity:1')}
 ${r(384,84,4,190,ST,'data-a="y@day:500"')}
 ${t(212,238,19,'Day of the post','data-a="up@day"','font-weight:650;width:160px;text-align:right')}
 ${t(406,150,24,'The future.<br>Not allowed in.','data-a="up@peeking"','font-weight:700;color:#fff;line-height:1.2')}
 ${t(36,96,19,'Subscribers, week by week','data-a="up@weekly"','font-weight:600')}`},
approach:{bg:ST,out:37,h:`<div class="p" style="inset:0" data-a="out@So:350">${t(36,26,36,'Three designs','','font-weight:700;letter-spacing:-.035em')}
 ${[['Agents that chat','Uses up free limits','Agents','limits',96],['Model runs live','Heavier hosting','Running','heavier',162]].map(([a,b,c,d,y])=>`<div class="p row" style="top:${y}px" data-a="up@${c}"><b data-a="strike@${d}+500:400">${a}</b><span data-a="fade@${d}">${b}</span></div>`).join('')}
 <div class="p row" style="top:228px" data-a="up@heavier+900"><b>Predict first, plan live</b><span>Our pick</span></div></div>
 ${[[0,INK,ST,'Predict offline','predict',['Learn from past posts','Score every creator','Run the four checks']],[320,TL,INK,'Plan live','plan',['Read the goal','Spend the budget','Explain and revise']]].map(([x,b,f,h,c,l])=>`<div class="p" style="left:${x}px;top:0;width:320px;height:360px;background:${b};color:${f};padding:38px 36px" data-a="rise@${c}:550"><div style="font-size:35px;font-weight:700;letter-spacing:-.04em;margin-bottom:22px;white-space:nowrap">${h}</div>${l.map((q,i)=>`<div style="font-size:21px;font-weight:600;line-height:2" data-a="up@${c}+${450+i*130}">${q}</div>`).join('')}</div>`).join('')}`},
agents:{bg:SG,out:96,h:`${[[36,'Influencer Intel','Influencer','Predicts views'],[235,'Trend Scout','Trend','Forecasts topics'],[434,'Campaign Auditor','Campaign','Checks trust']].map(([x,n,c,d])=>r(x,34,170,4,INK,`data-a="x@${c}:500"`)+t(x,48,20,n,`data-a="up@${c}"`,'font-weight:700;letter-spacing:-.02em')+t(x,262,19,d,`data-a="up@${c}+500"`,'font-weight:600')).join('')}
 ${r(62,96,16,148,HOT,'data-a="y@low:900"','border-radius:8px')}${[['High',96,'high'],['Likely',158,'likely'],['Low',222,'low']].map(([l,y,c])=>r(54,y+7,32,5,INK,`data-a="pop@${c}"`)+t(100,y-4,20,l,`data-a="up@${c}"`,'font-weight:650')).join('')}
 ${svg(235,96,170,150,line('M4 132C30 126 60 118 92 86',INK,'draw@Scout:700',6)+line('M92 86C116 62 136 34 164 14',HOT,'draw@forecasts:900',6))}${r(325,96,3,148,INK,'data-a="y@forecasts:400"')}
 ${[0,1,2].map(i=>r(434,104+i*48,34,34,i===1?HOT:INK,`data-a="pop@checks+${i*160}"`,'border-radius:50%')+r(480,112+i*48,i===1?116:80+i*8,16,i===1?HOT:TL,`data-a="x@checks+${i*160+100}:500"`)).join('')}`},
disagree:{bg:ST,out:25,h:`${t(36,26,46,'When they disagree','data-a="out@A:300"','font-weight:700;letter-spacing:-.04em;line-height:1.15')}${[[36,'Topic rising','M4 62C50 56 100 30 164 6','topic',TL],[228,'Subscribers jump','M4 58L92 54L100 10L164 6','subscribers',HOT],[420,'Views stay flat','M4 40L40 36L80 42L120 38L164 40','views',INK]].map(([x,l,d,c,k])=>svg(x,32,170,70,line(d,k,`draw@${c}:700`,6))+t(x,110,20,l,`data-a="up@${c}"`,'font-weight:650')).join('')}
 ${[[36,TL,INK,'Clear','Use the likely estimate','Clear'],[228,INK,ST,'Check','One post, low estimate, 15% at most','Check'],[420,HOT,'#fff','Hold','Left out, and we say why','Hold']].map(([x,b,f,h,d,c])=>`<div class="p" style="left:${x}px;top:158px;width:184px;height:138px;background:${b};color:${f};padding:14px 15px" data-a="rise@${c}:450"><div style="font-size:32px;font-weight:700;letter-spacing:-.035em">${h}</div><div style="font-size:17px;font-weight:600;line-height:1.3;margin-top:8px">${d}</div></div>`).join('')}`},
planner:{bg:INK,fg:ST,out:42,h:`${t(36,28,27,'Planner spends','','font-weight:700;letter-spacing:-.03em')}
 ${[128,92,64,36].map((h,i)=>r(36+i*58,236-h,46,h,[HOT,TL,SG,ST][i],`data-a="y@who+${i*140}:500"`)).join('')}${t(36,250,18,'Budget per creator','data-a="up@money"','font-weight:600')}
 ${r(302,28,2,262,'#7a7368')}${t(330,28,27,'Language model','data-a="up@language"','font-weight:700;letter-spacing:-.03em')}
 ${t(330,74,19,'Reads the goal','data-a="up@read"','font-weight:600')}${t(330,102,19,'Writes the explanation','data-a="up@write"','font-weight:600')}
 <div class="p" style="left:330px;top:152px;width:274px;height:108px;background:${ST};color:${INK};padding:16px;font-size:23px;font-weight:650;line-height:1.55" data-a="wipe@never:500">Expect about<br><span style="display:inline-block;width:104px;height:32px;background:${TL};position:relative;vertical-align:-7px"><span style="position:absolute;inset:0;background:${HOT};color:#fff;line-height:32px;text-align:center" data-a="wipe@fills:450">42,000</span></span> views</div>
 ${t(330,268,14,'Example number, filled in by code','data-a="up@fills"','font-weight:500')}`},
memo:{bg:SG,out:3,h:`${t(36,26,44,'One page,<br>not three reports','','font-weight:700;letter-spacing:-.045em;line-height:1.05;width:215px')}${page('memo')}`},
push:{bg:SG,out:4,h:`${t(36,26,44,'Push back','','font-weight:700;letter-spacing:-.045em;line-height:1.05;width:215px')}
 <div class="p" data-k="dial" style="left:320px;top:180px;width:0;height:0"></div>
 ${[['Why not E-31?','Why',94,INK],['Cut it to ₹6 lakh','Cut',212,HOT]].map(([l,c,y,b])=>`<div class="p" style="left:36px;top:${y}px;background:${b};color:#fff;font-size:18px;font-weight:650;padding:11px 13px;white-space:nowrap" data-a="wipe@${c}:450">${l}</div>`).join('')}
 ${t(36,146,17,'Put in, solved again,<br>cost shown','data-a="up@put"','font-weight:600;line-height:1.35')}${page('six')}`},
time:{bg:INK,fg:ST,out:82,h:`<div class="p" style="left:36px;top:26px;font-size:50px;font-weight:700;letter-spacing:-.045em"><span data-a="out@jump:300">1 July 2019</span><span class="p" style="left:0;top:0;white-space:nowrap" data-a="up@jump+250">Weeks later</span></div>
 <div class="p" style="right:36px;top:38px;background:${HOT};color:#fff;font-size:20px;font-weight:650;padding:10px 20px" data-a="up@Approve;out@jump:300">Approve</div>
 ${[[120,250,220],[190,200,300],[90,270,180],[240,220,522]].map(([x,w,d],i)=>t(36,108+i*44,18,['A-17','B-04','C-22','D-08'][i],`data-a="up@demo+${i*90}"`,'font-weight:650')+r(100+x*.9,112+i*44,w*.9,18,TL,`data-a="x@demo+${i*90+100}:600"`)+r(96+d*.9,107+i*44,28,28,i===3?HOT:ST,`data-a="pop@${i===3?'misses':'real+'+i*150}"`,`border-radius:50%;border:4px solid ${INK}`)).join('')}
 ${t(36,281,14,'Bar: our range. Dot: real views. Example only.','data-a="up@real"','font-weight:500')}${t(536,284,19,'A miss','data-a="up@misses"','font-weight:700')}`},
checks:{bg:TL,out:99,h:`${t(36,22,34,'Four checks','','font-weight:700;letter-spacing:-.035em')}
 ${[['1','Test on later posts','Test'],['2','Beat own average and LLM guess','Compare'],['3','80% range holds 80% of results','See'],['4','Beat the most followed, same budget','picks']].map(([n,l,c],i)=>`<div class="p" style="left:36px;top:${76+i*55}px;width:568px;height:55px;border-top:2px solid ${INK};display:flex;align-items:center;gap:20px;font-size:23px;font-weight:650;letter-spacing:-.02em" data-a="up@${c}"><b style="font-size:32px;width:24px">${n}</b>${l}</div>`).join('')}
 ${[0,1,2,3,4,5,6,7,8,9].map(i=>r(474+i*13,209,9,9,i<8?INK:HOT,`data-a="pop@holds+${i*70}"`,'border-radius:50%')).join('')}`},
limits:{bg:ST,out:100,h:`${t(36,22,22,'What we will say openly','','font-weight:650')}
 ${[['Data is from 2019','data'],['Views recorded once','once'],['Prices are simulated','Prices'],['Viewer country unknown','country']].map(([l,c],i)=>t(36,62+i*57,42,l,`data-a="wipe@${c}:500"`,'font-weight:700;letter-spacing:-.045em;white-space:nowrap')).join('')}`},
build:{bg:SG,out:5,h:`${t(36,24,34,'Eleven days','','font-weight:700;letter-spacing:-.035em')}
 ${Array.from({length:11},(_,i)=>t(36+i*51.6,78,17,[27,28,29,30,31,1,2,3,4,5,6][i],'',`font-weight:650;width:48px;text-align:center`)).join('')}${t(36,284,14,'Dec 27 to Jan 6. Jan 4 is for testing with new people.','','font-weight:500')}
 ${r(36,106,568,3,INK)}
 ${[[0,4,INK,ST,'Data and model','First',122],[4,1,HOT,'#fff','','agents',122],[5,3,TL,INK,'Page, deploy','page',174],[9,1,INK,ST,'','report',226],[10,1,HOT,'#fff','','Round',226]].map(([d,n,b,f,l,c,y])=>`<div class="p" style="left:${36+d*51.6}px;top:${y}px;width:${n*51.6-3}px;height:44px;background:${b};color:${f};font-size:18px;font-weight:650;padding:10px 11px;white-space:nowrap" data-a="wipe@${c}:500">${l}</div>`).join('')}
 ${t(300,133,18,'Agents, planner','data-a="up@agents"','font-weight:650')}${t(366,237,18,'Report, video','data-a="up@report"','font-weight:650;width:126px;text-align:right')}${t(541,276,18,'Submit','data-a="up@Round"','font-weight:650')}${t(36,184,18,'Python, LightGBM, FastAPI','data-a="up@model"','font-weight:600')}${t(36,208,18,'React, Vercel','data-a="up@page"','font-weight:600')}`},
close:{bg:HOT,fg:'#fff',h:`${t(30,44,138,'Munshi','data-a="up@Munshi:600"','font-weight:700;letter-spacing:-.06em;line-height:1.1')}
 ${t(38,204,23,'The clerk who keeps the books','data-a="up@clerk"','font-weight:600')}${t(38,244,33,'What would you change?','data-a="wipe@What:600"','font-weight:700;letter-spacing:-.035em')}`},
};
