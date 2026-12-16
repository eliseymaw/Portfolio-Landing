// Replays this page offline, with a touch indicator in the preview only.
const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path')
const {createCanvas,loadImage}=require('@napi-rs/canvas')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const root=__dirname,assets=path.join(root,'build')
fs.mkdirSync(assets,{recursive:true})
const bin=process.env.MY_CHROME||chromium.executablePath()
const text=fs.readFileSync(path.resolve(root,'index.html'),'utf8')
const fps=25, dur=12, W=780,H=1688
const steps=[[0,'initial'],[1.12,'30'],[1.24,'31'],[1.36,'32'],[1.48,'33'],[1.6,'34'],[1.72,'35'],[1.84,'36'],[3.56,'clay'],[5.68,'off'],[7.24,'on'],[8.88,'show']]
;(async()=>{
let b=await chromium.launch({executablePath:bin,headless:true})
const pics={}
try{
 const p=await b.newPage({viewport:{width:390,height:844},offline:true,deviceScaleFactor:2})
 p.setDefaultTimeout(2800);await p.setContent(text)
 for(const [t,name] of steps){
    const xy=await p.evaluate(n=>{
      let target=document.getElementById('width')
      if(+n){target.value=n;target.dispatchEvent(new Event('input'))}
      if(n==='clay'){target=document.querySelectorAll('.swatches button')[2];target.click()}
      if(n==='on'||n==='off'){target=document.getElementById('high');target.click()}
      if(n==='show'){target=document.getElementById('show');target.click()}
      const b=target.getBoundingClientRect()
      return [2*(b.x+(+n?11.5+(b.width-23)*(+n-24)/18:b.width/2)),2*(b.y+b.height/2)]
    },name)
    let file=await p.screenshot({animations:'disabled'})
    pics[name]=[xy,await loadImage(file)]
    if(['clay','off','show'].includes(name))fs.writeFileSync(path.resolve(assets,'tap-'+name+'.png'),file)
 }
}finally{await b.close()}
const pulse=(t,hz,vol)=>'if(between(t,'+t+','+(t+.33)+'),'+vol+'*sin(2*PI*'+hz+'*(t-'+t+'))*exp(-19*(t-'+t+'))*(1-exp(-1800*(t-'+t+'))),0)'
const fx=[[1.12,461],[1.84,583],[3.56,696],[5.68,518],[7.24,655],[8.88,778],[9.02,1037]].map(([t,hz])=>pulse(t,hz,.085)+'+'+pulse(t,hz*2,.021)).join('+')
const proc=spawn(process.env.FFMPEG||'ffmpeg',['-nostdin','-v','error','-y','-f','rawvideo','-s',W+'x'+H,'-pixel_format','rgba','-framerate','25','-i','pipe:0','-f','lavfi','-i',"aevalsrc='"+fx+"':s=48000:d="+dur,'-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-threads','4','-g','50','-crf','15','-pix_fmt','yuv420p','-vf','scale=780:1688:out_color_matrix=bt709','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','112k','-movflags','+faststart',path.join(assets,'Kitchen.mp4')],{stdio:['pipe','ignore','inherit']})
const wait=once(proc,'exit')
const cv=createCanvas(W,H),q=cv.getContext('2d')
for(let f=0;f<dur*fps;f++){
  const t=f/fps,[start,key]=steps.findLast(([s])=>s<=t)
  const [xy,img]=pics[key],e=t-start
  q.drawImage(img,0,0,W,H)
  if(key!=='initial'&&key!=='show'&&e<=.45){
    let u=e/.45,touch=+key>0&&+key<36
    q.save();q.globalAlpha=touch ? .83 : 1-u
    const radius=touch?26:15+36*Math.sin(u*Math.PI/2)
    q.beginPath();q.arc(...xy,radius,0,Math.PI*2);q.fillStyle='rgba(233,148,74,.24)';q.fill();q.strokeStyle='#aa571c';q.lineWidth=3.3;q.stroke();q.restore()
  }
  if(key==='show'&&e<.17){q.save();q.globalAlpha=1-e/.17;q.drawImage(pics.on[1],0,0,W,H);q.restore()}
  if(!proc.stdin.write(Buffer.from(cv.data())))await once(proc.stdin,'drain')
}
proc.stdin.end();const [status]=await wait;if(status)throw Error('encoder '+status)
console.log('Preview',dur*fps,fs.statSync(path.join(assets,'Kitchen.mp4')).size)
})().catch(err=>{console.error(err);process.exitCode=1})
