// Original motion titles. Node with @napi-rs/canvas. Segoe UI and Georgia, Windows.
const {createCanvas}=require('@napi-rs/canvas')
const {spawn}=require('node:child_process'), {once}=require('node:events')
const fs=require('node:fs')
process.chdir(__dirname)
const W=1080,H=1920,cv=createCanvas(W,H),q=cv.getContext('2d')
const sat=x=>Math.min(1,Math.max(0,x)),ease=x=>1-Math.pow(1-sat(x),3),smooth=x=>sat(x)**2*(3-2*sat(x))
const white='#fffef6',yellow='#ffea89',dark='#002331'
function letterLine(label,x,y,w,font,fill,space=0){
  q.save()
  q.textAlign='left';q.font=font;q.fillStyle=fill;q.textBaseline='alphabetic'
  const widths=Array.from(label,l=>q.measureText(l).width)
  let span=widths.reduce((x,k)=>x+k,0)+space*(widths.length-1)
  let factor=w/span
  q.translate(x-w/2,y);q.scale(factor,factor)
  for(const [i,l] of Array.from(label).entries()){
    q.fillText(l,0,0);q.translate(widths[i]+space,0)
  }
  q.restore()
}
function badge(x,y,t,direction){
  q.save();q.translate(x,y)
  q.strokeStyle=yellow;q.lineWidth=4.8;q.lineCap='round'
  q.beginPath()
  for(let i=0;i<100;i++){
    let sx=(i-50)*.98
    let sy=4*Math.sin(sx*Math.PI/24+t*.09)
    i?q.lineTo(sx,sy):q.moveTo(sx,sy)
  }
  q.stroke()
  q.scale(1,direction);q.rotate(t*.009)
  q.beginPath();q.arc(0,-5,22,Math.PI+.2,-.2);q.stroke()
  for(let i=0;i<5;i++){
    const a=3.55+(Math.PI-.87)*i/4
    q.beginPath();q.moveTo(Math.cos(a)*34,Math.sin(a)*34-5);q.lineTo(Math.cos(a)*42,Math.sin(a)*42-5);q.stroke()
  }
  q.restore()
}
function titleFrame(i){
  q.clearRect(0,0,W,H)
  let down=i>=96&&i<272, t=down?i-96:(i>=272?i-288:i)
  if(t<48){
    const show=smooth((48-t)/8)*(down?smooth((t+1)/6):smooth((t+9)/12))
    const y=down?1266:1290
    q.save()
    let g=q.createLinearGradient(0,690,0,1920)
    if(down){g.addColorStop(0,'rgba(0,20,45,0)');g.addColorStop(.47,'rgba(0,18,26,.54)');g.addColorStop(1,'rgba(0,18,26,.14)')}
    else{g.addColorStop(0,'rgba(0,17,30,0)');g.addColorStop(.45,'rgba(0,30,36,.57)');g.addColorStop(1,'rgba(0,23,36,.34)')}
    q.globalAlpha=show;q.fillStyle=g;q.fillRect(0,0,W,H)
    let up=(1-ease((t+1)/12))*32-(1-smooth((48-t)/8))*19
    q.translate(0,up)
    badge(532,y-182,t,down?-1:1)
    q.shadowColor='rgba(0,24,29,.28)';q.shadowBlur=14;q.shadowOffsetY=4
    letterLine('Мальдивы',532,y,874,'bold 152px "Segoe UI", Arial',white,-6.2)
    q.globalAlpha=show*ease((t-2)/11)
    letterLine(down?'под водой':'с высоты',531,y+108+(1-ease((t-2)/11))*40,down?431:405,'italic 94px Georgia, serif',yellow,-2)
    q.restore()
  }
  // Diffused light on the two cuts through the surface.
  for(let [at,amount] of [[95.6,.38],[251.6,.27]]){
    const flash=Math.exp(-.5*((i-at)/1.34)**2)
    if(flash<.001)continue
    q.save();q.globalAlpha=amount*flash
    const grad=q.createLinearGradient(0,0,1020,H);grad.addColorStop(0,'#fffef0');grad.addColorStop(1,'#a5eaff')
    q.fillStyle=grad;q.fillRect(0,0,W,H);q.restore()
  }
}
async function run(){
 const p=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-loglevel','error','-y','-threads','4','-i','cuts/base.mp4','-f','rawvideo','-s','1080x1920','-r','25','-pix_fmt','rgba','-i','pipe:0','-i','score.wav','-filter_complex_threads','3','-filter_complex','[0:v][1:v]overlay=shortest=1:format=yuv420[v]','-map','[v]','-map','2:a:0','-map_metadata','-1','-c:v','libx264','-preset','fast','-threads','5','-crf','19','-maxrate','8500k','-bufsize','12500k','-pix_fmt','yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-c:a','aac','-b:a','192k','-af','volume=-1.05dB','-t','11.52','Lagon.mp4'],{stdio:['pipe','ignore','inherit']})
 const done=once(p,'exit')
 for(let i=0;i<288;i++){
    titleFrame(i)
    let data=cv.data()
    if(!p.stdin.write(data))await once(p.stdin,'drain')
 }
 p.stdin.end()
 const [code]=await done
 if(code!==0)throw Error('ffmpeg '+code)
 console.log('Lagon.mp4',fs.statSync('Lagon.mp4').size)
}
run().catch(e=>{console.error(e);process.exitCode=1})
