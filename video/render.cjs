// node render.cjs shots t1 t2 ...   |   node render.cjs video <workers>
const {chromium}=require(process.env.PW||process.env.HOME+'/projects/habit-os/node_modules/playwright-core'),{spawn}=require('child_process'),fs=require('fs');
const words=JSON.parse(fs.readFileSync(__dirname+'/out/words.json'));
const open=async b=>{const p=await b.newPage({viewport:{width:1920,height:1080}});const errs=[];p.on('pageerror',e=>{console.error('PAGE',e.message);process.exit(1)});await p.goto('file://'+__dirname+'/index.html');await p.evaluate(()=>Promise.all([document.fonts.load('600 20px J'),document.fonts.load('600 20px J','₹')]));return[p,await p.evaluate(w=>init(w),words)]};
(async()=>{const b=await chromium.launch({executablePath:process.env.HOME+'/.cache/ms-playwright/chromium_headless_shell-1260/chrome-headless-shell-linux64/chrome-headless-shell'}),[p,info]=await open(b);fs.writeFileSync(__dirname+'/out/info.json',JSON.stringify(info));
const args=process.argv.slice(3);
if(process.argv[2]==='shots'){for(const x of args){let t=+x;if(isNaN(t)){const[n,o]=x.split(':'),s=info.scenes.find(s=>s.name===n);t=o==='end'?s.b-.05:s.b+ +o}await p.evaluate(t=>seek(t),t);await p.screenshot({path:`${__dirname}/out/shot-${x.replace(':','_')}.jpg`,type:'jpeg',quality:80})}}
else{const N=+args[0]||3,F=Math.round(info.dur*info.fps),t0=Date.now();let done=0;
await Promise.all([...Array(N).keys()].map(async w=>{const pg=w?(await open(b))[0]:p,a=Math.round(F*w/N),z=Math.round(F*(w+1)/N);
const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-r',''+info.fps,'-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-threads','2',`${__dirname}/out/part${w}.mp4`],{stdio:['pipe','inherit','inherit']});let buf;
for(let f=a;f<z;f++){if(await pg.evaluate(t=>seek(t),f/info.fps)||!buf)buf=await pg.screenshot({type:'jpeg',quality:95});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));if(++done%600===0)console.log(done,'/',F,((Date.now()-t0)/1000|0)+'s')}
ff.stdin.end();await new Promise(r=>ff.on('close',r))}));console.log('frames',F,((Date.now()-t0)/1000|0)+'s')}
await b.close()})();
