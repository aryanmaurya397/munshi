// Every frame is a pure function of time: seek(seconds) draws it.
(()=>{const FPS=30,LEAD=.7,TAIL=.4,MOVE=.95,END=2.6,W=640,H=360,S=document.getElementById('stage'),C=document.getElementById('cap');
const norm=s=>s.toLowerCase().replace(/[^a-z0-9]/g,''),clamp=x=>Math.max(0,Math.min(1,x)),out=p=>1-Math.pow(1-p,3),io=p=>p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;
let T=[],caps=[],cur='',mv=null,els=[],last='';
window.init=words=>{let t=LEAD;T=[];caps=[];
 words.forEach((w,i)=>{const s={...w,...SC[w.name],v:t,a:i?t-.1-MOVE:0,b:t+w.dur+TAIL};if(!SC[w.name])throw w.name;T.push(s);
  // Split each sentence into even subtitle lines (38 characters at most), preferring commas.
  let se=[];const put=()=>{const n=se.length,len=(i,j)=>se.slice(i,j).map(q=>q[0]).join(' ').length,best=[[0,0]];if(!n)return;const goal=len(0,n)/Math.ceil(len(0,n)/36);
   for(let j=1;j<=n;j++){best[j]=[1e9,0];for(let i=0;i<j;i++){const l=len(i,j);if(l>38&&j-i>1)continue;const c=best[i][0]+(l-goal)**2+60+(j<n&&!/[,:]$/.test(se[j-1][0])?70:0);if(c<best[j][0])best[j]=[c,i]}}
   const o=[];for(let j=n;j;j=best[j][1])o.unshift(se.slice(best[j][1],j));caps.push(...o);se=[]};
  w.words.forEach(([x,a,b])=>{se.push([x,t+a,t+b]);if(/[.?!:]$/.test(x))put()});put();t=s.b+MOVE+.1});
 T.at(-1).b+=END;return{dur:T.at(-1).b,scenes:T.map(s=>({name:s.name,v:s.v,b:s.b})),caps,fps:FPS}};
const cue=(s,q)=>{const m=q.match(/^(.*?)(?:#(\d))?([+-]\d+)?$/),k=norm(m[1]);let n=+(m[2]||1);for(const[x,a]of s.words)if(norm(x)===k&&!--n)return a+(+(m[3]||0))/1000;throw Error('no cue '+q+' in '+s.name)};
const parse=(root,s)=>[...root.querySelectorAll('[data-a]')].map(e=>({e,txt:e.textContent,fx:e.dataset.a.split(';').map(z=>{const[f,r]=z.trim().split('@'),[q,d]=r.split(':');return{f,at:cue(s,q),d:(+d||400)/1000}})}));
const apply=(L,t)=>L.map(({e,txt,fx})=>{let op=1,tr=[],cl='',sig='';for(const{f,at,d}of fx){const q=clamp((t-at)/d),p=out(q);sig+=q.toFixed(3);
 if(f==='up'){op*=clamp(q*2);tr.push(`translateY(${(1-p)*18}px)`)}else if(f==='rise')cl=`inset(${(1-io(q))*100}% 0 0 0)`;else if(f==='fade')op*=q;else if(f==='dim')op*=1-.55*q;else if(f==='faint')op*=1-.78*q;else if(f==='out')op*=1-q
 else if(f==='wipe')cl=`inset(0 ${(1-io(q))*100}% 0 0)`;else if(f==='x'){tr.push(`scaleX(${io(q)})`);e.style.transformOrigin='0 50%'}else if(f==='y'){tr.push(`scaleY(${p})`);e.style.transformOrigin='50% 100%'}
 else if(f==='pop'){tr.push(`scale(${p})`);e.style.transformOrigin='50% 50%'}else if(f==='draw'){e.style.strokeDasharray='1 1.1';e.style.strokeDashoffset=1-io(q);if(!q)op=0}
 else if(f==='type'){const n=Math.round(q*txt.length);e.innerHTML='';e.append(txt.slice(0,n));const r=document.createElement('span');r.style.opacity=0;r.textContent=txt.slice(n);e.append(r)}
 else if(f==='strike'||f==='strikebg'){e.style.backgroundImage='linear-gradient(#d3643b,#d3643b)';e.style.backgroundRepeat='no-repeat';e.style.backgroundPosition='0 58%';e.style.backgroundSize=`${io(q)*100}% ${f==='strike'?4:3}px`}
 else if(f==='mark'){e.style.backgroundImage='linear-gradient(#94c7b6,#94c7b6)';e.style.backgroundRepeat='no-repeat';e.style.backgroundSize=`${io(q)*100}% 100%`}else throw Error('fx '+f)}
 if(e.ownerSVGElement)e.style.transformBox='fill-box';e.style.opacity=op;e.style.transform=tr.join(' ');if(cl)e.style.clipPath=cl;return sig}).join();
const html=s=>`<div class="scr" style="background:${s.bg};color:${s.fg||'#403b33'}">${s.h}</div>`;
const still=(s,t)=>{const d=document.createElement('div');d.innerHTML=html(s);S.appendChild(d);apply(parse(d,s),t);const h=d.innerHTML;d.remove();return h};
const move=(A0,B0,fn)=>{S.innerHTML='<div class="lay"></div><div class="lay"></div>';const[A,B]=S.children,an=[];A.innerHTML=A0;B.innerHTML=B0;
 const a=(el,k,o={})=>{const{from=0,to=1,ease='cubic-bezier(.6,0,.1,1)',...r}=o;for(const e of(el&&el.length!==undefined&&!el.nodeType?[...el]:[el])){const n=e.animate(k,{delay:from*1000,duration:Math.max(1,(to-from)*1000),fill:'both',easing:ease,...r});n.pause();n.currentTime=0;an.push(n)}};
 const mk=(css='',h='',p=S)=>{const d=document.createElement('div');d.style.cssText='position:absolute;'+css;d.innerHTML=h;p.appendChild(d);return d};
 const box=e=>{const s=S.getBoundingClientRect(),r=e.getBoundingClientRect(),z=s.width/W;return{x:(r.x-s.x)/z,y:(r.y-s.y)/z,w:r.width/z,h:r.height/z,cx:(r.x-s.x+r.width/2)/z,cy:(r.y-s.y+r.height/2)/z}};
 const cut=(L,cols,rows=1)=>{const o=[],w=W/cols,h=H/rows;for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const x=Math.round(i*w),y=Math.round(j*h),x2=Math.round((i+1)*w),y2=Math.round((j+1)*h),d=mk(`left:${x}px;top:${y}px;width:${x2-x}px;height:${y2-y}px;overflow:hidden`),c=L.cloneNode(true);c.style.cssText=`position:absolute;left:${-x}px;top:${-y}px;width:640px;height:360px`;d.appendChild(c);o.push({el:d,i,j,x,y,w:x2-x,h:y2-y})}L.style.visibility='hidden';return o};
 fn({S,A,B,W,H,a,mk,box,cut,q:(L,s)=>L.querySelector(s),qa:(L,s)=>[...L.querySelectorAll(s)]});return p=>an.forEach(n=>n.currentTime=p*1000)};
window.seek=t=>{let i=T.findIndex(s=>t<s.b);if(i<0)i=T.length-1;const s=T[i];let sig;
 if(i&&t<s.v-.1){const k='m'+i,P=T[i-1];if(cur!==k){cur=k;const A=still(P,P.b-P.v),B=still(s,-.1);if(!MOVES[P.out])throw Error('move '+P.out);mv=move(A,B,MOVES[P.out])}const p=clamp((t-P.b)/MOVE);mv(p);sig=k+p}
 else{if(cur!=='s'+i){cur='s'+i;S.innerHTML=html(s);els=parse(S,s)}sig=cur+apply(els,t-s.v)}
 let c=caps.findIndex((c,j)=>t>=c[0][1]-.06&&t<Math.min(caps[j+1]?caps[j+1][0][1]-.06:1e9,c.at(-1)[2]+.45)),h='';
 if(c>=0){let on=caps[c].findLastIndex(w=>t>=w[1]-.02);if(on<0)on=0;if(t>caps[c].at(-1)[2]+.1)on=-1;h='<div>'+caps[c].map((w,j)=>`<span class="${j===on?'on':''}">${w[0]}</span>`).join('')+'</div>'}
 if(h!==C._h)C.innerHTML=C._h=h;sig+=h;const ch=sig!==last;last=sig;return ch};
})();
