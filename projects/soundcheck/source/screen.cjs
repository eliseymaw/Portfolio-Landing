'use strict'
const {createCanvas}=require('@napi-rs/canvas')
const surface=createCanvas(944,444)
const a=surface.getContext('2d')
const aqua='#7cf7e7', ice='#ccfff2', amber='#ffcb69', warning='#ff7853'
const unit=n=>Math.min(1,Math.max(0,n))
const s=t=>unit(t)**2*(3-2*unit(t))
const blink=(t,k)=>Math.exp(-((t-k)**2)/1.01)
function line(x1,y1,x2,y2,w,color){
 a.lineCap='round';a.lineJoin='round';a.lineWidth=w;a.strokeStyle=color
 a.beginPath();a.moveTo(x1,y1);a.lineTo(x2,y2);a.stroke()
}
function pill(x,y,w,h,color){
 a.fillStyle=color;a.beginPath();a.roundRect(x-w/2,y-h/2,w,h,Math.min(w,h)*.498);a.fill()
}
function glow(strength,color){
 a.shadowBlur=strength;a.shadowColor=color
}
function mouth(level,i,form){
 if(form==='shocked'){
   line(411,271,489,271,23,amber)
 }else if(form==='flat'){
   pill(450,265,80,20,aqua)
 }else if(level<.058){
   a.strokeStyle=aqua;a.lineWidth=22;a.lineCap='round';a.beginPath()
   a.moveTo(386,246);a.bezierCurveTo(402,287,493,287,514,246);a.stroke()
 }else{
   for(let j=-4;j<=4;j++){
     let h=13+100*level*(.34+.66*Math.cos(j*.5+i*.32)**2)*(.16+.84*(1-Math.abs(j/5)**2))
     pill(450+j*19,260,12,h,ice)
   }
 }
}
function draw(i,c,sound){
 a.clearRect(0,0,surface.width,surface.height)
 a.save()
 a.translate(22,22)
 const hot=i>=c.shock&&i<c.blink
 const stunned=i>=c.blink&&i<c.recover
 const first=i<c.dino
 const delta=i-c.recover
 const speaking=sound.talk[i]
 const level=speaking*.59+(sound.talk[i-1]||0)*.20+(sound.talk[i+1]||0)*.21
 const entry=first?s((i+2)/4):1
 const power=hot?1:stunned?Math.max(.06,1-(i-c.blink)/12):level
 const color=hot?warning:(stunned?amber:aqua)
 const zone=a.createRadialGradient(450,185,10,450,185,510)
 zone.addColorStop(0,hot?'rgba(246,74,26,.17)':'rgba(34,221,199,.115)')
 zone.addColorStop(1,'rgba(0,18,24,0)');a.fillStyle=zone;a.fillRect(0,0,900,400)
 glow(19,color)
 if(hot){
    for(let k of [-1,1]){
      const x=450+160*k
      line(x+60*k,74,x-46*k,150,33,amber)
      line(x-46*k,150,x+60*k,211,33,amber)
    }
    for(let k=-13;k<=13;k++){
      const n=(1-Math.abs(k)/22)
      const h=21+64*n*(.45+.55*Math.abs(Math.sin(k*1.194+.94*i)))
      pill(450+k*26,308,18,h,Math.abs(k)<5?amber:'#ff6246')
    }
 }else if(stunned){
    for(let k of [-1,1]){
      const x=450+161*k
      pill(x,146,52,54,amber)
    }
    mouth(0,i,'shocked')
    for(let k=-10;k<=10;k++)pill(450+k*25,346,15,12,Math.abs(k)<=power*11?warning:'#442523')
 }else{
    const talk2=i-c.two
    const blinkNow=first?blink(i,c.one+12.2):Math.max(blink(delta,-.07),blink(talk2,22))
    const b=(1-blinkNow)*entry
    const qmark=first?0:s((talk2+5)/9)*(1-s((talk2-21)/12))
    let glance=first?(-33+31*s((i-c.one-3)/4)-38*s((i-c.one-24)/4)):(-33+31*s((talk2+1)/7)-13*s((talk2-30)/8))
    for(let k of [-1,1]){
       const x=450+k*165+glance
       const y=156+(qmark*9*k)-5*s((i-c.one-20)/3)+2.4*Math.cos(i*.32)
       const h=22+104*b*(1-qmark*.10*k)
       const w=104-25*b
       pill(x,y,w,h,aqua)
       if(b>.38) pill(x-5,y-h*.208,w*.77,h*.413,ice)
       // Raised eyebrows are drawn independently of the eye blink.
       const yTop=y-102+qmark*(k<0?-11:13)+9*(1-b)+(first?6*Math.sin(.28*i):0)
       const slope=first?-k*(3+7*level):k*(-1+8*qmark)+7*qmark
       line(x-41,yTop-slope,x+41,yTop+slope,15,aqua)
    }
    mouth(level,i,!first&&i<c.two?'flat':'smile')
    for(let side of [-1,1]){
      for(let j=0;j<4;j++){
        const x=450+side*(330+j*22)
        const h=9+Math.max(0,level-.04)*54*(.32+.68*Math.sin(j*.83+i*.52)**2)
        pill(x,251,11,h,j===3&&level>.59?amber:'#4dd4c4')
      }
    }
 }
 glow(0,'transparent')
 a.globalCompositeOperation='source-atop';a.globalAlpha=.16;a.fillStyle='#061d24'
 for(let y=1;y<400;y+=7)a.fillRect(0,y,900,2)
 a.restore()
 return surface
}
module.exports=function paintLCD(q,i,c,sound,marks,x,y,w,h){
 const frame=draw(i,c,sound)
 const {tl,tr,bl,br}=marks
 function vectors(d,g,offset){
   let u=(tr[d]-tl[d]+br[d]-bl[d])*.5*g
   let v=(bl[d]-tl[d]+br[d]-tr[d])*.5*g
   let mid=(tl[d]+tr[d]+bl[d]+br[d])*.25*g+offset
   return [u/900,v/400,mid-(u+v)*.5]
 }
 const [a,b,e]=vectors(0,w,x),[d,f,g]=vectors(1,h,y)
 q.save();q.transform(a,d,b,f,e,g);q.drawImage(frame,-22,-22);q.restore()
}
