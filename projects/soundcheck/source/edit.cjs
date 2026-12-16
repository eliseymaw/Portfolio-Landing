'use strict'
const {createCanvas,loadImage}=require('@napi-rs/canvas')
const {spawn}=require('node:child_process'), {once}=require('node:events')
const fs=require('node:fs'),path=require('node:path')
const lcd=require('./screen.cjs')
process.chdir(__dirname)
const plan=require('./cuts.json')
const root=process.env.DINO_SOURCE||__dirname
const kind=process.argv[2]||'wide'
const c=plan[kind], tall=kind==='tall', sample=process.argv.includes('--preview')
if(!c)throw Error('Use wide or tall')
const sound=require('./'+kind+'.json')
const W=tall?720:1280,H=tall?1280:720
const cv=createCanvas(W,H),q=cv.getContext('2d')
q.imageSmoothingEnabled=true;q.imageSmoothingQuality='high'
const cap=n=>Math.min(1,Math.max(0,n)),smooth=t=>cap(t)**2*(3-2*cap(t))
const fp=(n,d=2)=>String(n).padStart(d,'0')
const shots=[],reuse=new Map()
async function plate(file){
 if(!reuse.has(file)){
   if(reuse.size>=4)reuse.delete(reuse.keys().next().value)
   reuse.set(file,await loadImage(file))
 }
 return reuse.get(file)
}
function crop(img,fx,fy,zoom=1){
 const scale=Math.max(W/img.width,H/img.height)*zoom
 const w=img.width*scale,h=img.height*scale
 const x=Math.min(0,Math.max(W-w,W*.5-w*fx)),y=Math.min(0,Math.max(H-h,H*.5-h*fy))
 q.drawImage(img,x,y,w,h)
 return [x,y,w,h]
}
function subtitle(line,opacity){
 q.save()
 const y=tall?972:631
 const grad=q.createLinearGradient(0,y-(tall?146:104),0,y+(tall?174:150))
 grad.addColorStop(0,'rgba(9,10,19,0)')
 grad.addColorStop(.42,'rgba(7,11,15,.36)')
 grad.addColorStop(.78,'rgba(6,10,18,.37)')
 grad.addColorStop(1,'rgba(7,7,11,0)')
 q.globalAlpha=opacity;q.fillStyle=grad;q.fillRect(0,y-171,W,365)
 const size=tall?61:56
 q.font='900 '+size+'px "Segoe UI", "Arial Black", sans-serif'
 const total=line.map(([t])=>q.measureText(t).width).reduce((a,b)=>a+b,0)
 const scale=Math.min(1,W*(tall?.84:.84)/total)
 q.translate(W*.497,y+(1-opacity)*6)
 q.scale(scale,scale);q.lineJoin='round';q.lineWidth=7;q.textBaseline='middle'
 let x=-total*.5
 for(let [text,color] of line){
  q.strokeStyle='#151a20';q.shadowColor='#080a0d';q.shadowBlur=9;q.shadowOffsetY=4
  q.strokeText(text,x,0)
  q.shadowColor='transparent';q.fillStyle=color;q.fillText(text,x,0)
  x+=q.measureText(text).width
 }
 q.restore()
}
const white='#fffdf6',gold='#ffd76b'
function captions(i){
 const a=c.one,b=c.two
 if(i>=a-1&&i<c.dino)subtitle([['Скажите ',white],['«раз».',gold]],smooth((i-a+2)/2))
 if(i>=b-1&&i<b+25)subtitle([['Чуть ',white],['погромче,',gold]],smooth((i-b+2)/2))
 if(i>=b+25&&i<c.end)subtitle([['пожалуйста.',white]],1)
}
function studioFrame(i){
 if(i<c.dino)return 0
 if(i>=c.shock&&i<c.roar)return 1+i-c.shock
 if(i>=c.blink&&i<c.blink+8)return 14+i-c.blink
 if(i>=c.two&&i<c.end){
   const f=i-c.two
   if(f<7)return [23,23,24,24,25,25,26][f]
   if(f<32)return 26
   return [26,25,25,24,24,23,23][f-32]||0
 }
 return 0
}
async function compose(i){
 q.fillStyle='#061522';q.fillRect(0,0,W,H)
 if((i>=c.dino&&i<c.shock)||(i>=c.roar&&i<c.blink)){
   const f=i-c.dino+c.trim+1
   if(tall){
     let file='portrait/v'+fp(f)+'.png'
     if(sample&&!fs.existsSync(file))file='portrait/test'+fp([7,28,45,58,71].sort((a,b)=>Math.abs(a-f)-Math.abs(b-f))[0])+'.png'
     const img=await plate(file)
     crop(img,.5,.5)
   }else{
     const img=await plate(path.join(root,'frames','shot-'+fp(f,3)+'.png'))
     const after=i>=c.roar
     crop(img,.599,after?.528:.48,after?1.073:1)
   }
   shots.push([i,'turn',f])
 }else if(i>=c.end){
   const j=i-c.end
   const f=1+Math.min(26,j<=16?j:Math.max(16,j-c.hold))
   let file='reaction/r'+fp(f)+'.png'
   if(sample&&!fs.existsSync(file))file='reaction/test'+(f<7?'01':f<20?'14':'23')+'.png'
   const img=await plate(file)
   const u=smooth(j/14)
   const z=1.006+.048*smooth(j/(c.length-c.end+5))+(tall?0:.086)
   crop(img,.546-.033*u,.481-.02*u,z)
   shots.push([i,'reaction',f])
 }else{
   const first=i<c.dino,over=i>=c.shock&&i<c.roar
   const f=studioFrame(i)
   const file='studio/p'+fp(sample&&!fs.existsSync('studio/p'+fp(f)+'.json')?(f>=23?0:8):f)
   const img=await plate(file+'.png')
   const marks=JSON.parse(fs.readFileSync(file+'.json','utf8'))
   let z=first?1.005+.039*smooth(i/c.dino):over?1.153+.046*smooth((i-c.shock)/9):1.21-.143*smooth((i-c.blink)/(c.two-c.blink))+.039*smooth((i-c.two+2)/(c.end-c.two+6))
   let x=first?.488:over?.515:.5
   let y=first?.505:over?.453:.47
   if(tall){
     x=first?.488:over?.515:.505
     z=first?1+.041*smooth(i/c.dino):over?1.213:1.104+.087*smooth((i-c.blink)/(c.end-c.blink))
     y=first?.486:.461
   }
   const rect=crop(img,x,y,z)
   lcd(q,i,c,sound,marks,...rect)
   if(over){
     const u=1-smooth((i-c.shock)/12)
     const g=q.createRadialGradient(W*.5,H*.432,0,W*.5,H*.432,W*.67)
     g.addColorStop(0,'rgba(255,87,15,0)');g.addColorStop(1,'rgba(255,97,36,'+(.136*u)+')')
     q.fillStyle=g;q.fillRect(0,0,W,H)
   }
   shots.push([i,'studio',f])
 }
 captions(i)
}
async function sampleSheet(){
 const cells=tall?[c.one+3,c.one+23,c.dino+1,c.dino+20,c.shock-2,c.shock+6,c.roar+3,c.blink+2,c.recover+4,c.two+11,c.two+34,c.end+1,c.end+13,c.end+21+c.hold,c.length-2]:
 [c.one+1,c.one+16,c.one+23,c.dino,c.dino+22,c.shock-2,c.shock+2,c.shock+7,c.roar+2,c.blink+2,c.recover-3,c.recover+3,c.two+9,c.two+29,c.end+1,c.end+14,c.end+22+c.hold,c.length-2]
 const cols=tall?5:3
 const w=tall?231:442,h=Math.round(w*H/W)
 const out=createCanvas(cols*w,cells.length/cols*h),ctx=out.getContext('2d')
 ctx.imageSmoothingQuality='high'
 for(let [id,i] of cells.entries()){
   await compose(i)
   const x=(id%cols)*w,y=Math.floor(id/cols)*h
   ctx.drawImage(cv,x,y,w,h)
   ctx.fillStyle='rgba(0,0,0,.62)';ctx.fillRect(x,y,31,18)
   ctx.fillStyle='#fff';ctx.font='12px Arial';ctx.fillText(String(i),x+4,y+12)
 }
 fs.writeFileSync(kind+'-sheet.jpg',out.toBuffer('image/jpeg',92))
}
async function encode(){
 const name=tall?'Soundcheck-Shorts.mp4':'Soundcheck.mp4'
 const p=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-r','24','-i','pipe:0','-i',kind+'.wav','-map','0:v','-map','1:a','-map_metadata','-1','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-threads','4','-crf','15','-maxrate','7500k','-bufsize','13000k','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-c:a','aac','-b:a','192k','-t',String(c.length/24),name],{stdio:['pipe','ignore','inherit']})
 const done=once(p,'exit')
 for(let i=0;i<c.length;i++){
    await compose(i)
    if(!p.stdin.write(Buffer.from(cv.data())))await once(p.stdin,'drain')
 }
 p.stdin.end()
 const [code]=await done
 if(code!==0)throw Error('ffmpeg '+code)
 if(shots.length!==c.length)throw Error('frame count')
 fs.writeFileSync(kind+'-edits.json',JSON.stringify(shots))
 console.log(name,fs.statSync(name).size)
}
;(sample?sampleSheet():encode()).catch(e=>{console.error(e);process.exitCode=1})
