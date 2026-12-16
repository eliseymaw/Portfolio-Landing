/* 1080p vertical. Canvas overlays and original LED illustrations.
   Offline screenshots (open, choices, pick, end) come from capture.cjs.
   Use: node edit.cjs [proof]. FFMPEG may point to a local binary. */
const {createCanvas,loadImage}=require('@napi-rs/canvas')
const fs=require('node:fs'),path=require('node:path')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const {starts:S,frames,rate}=require('./time.json')
process.chdir(__dirname)
const W=1080,H=1920,scale=2.5
const fg='#fffdf7',ink='#0d2028',aqua='#85f7c7',sub='#a5bec0',warm='#ffbe75'
const cv=createCanvas(W,H),q=cv.getContext('2d')
const clamp=x=>Math.max(0,Math.min(1,x)),sm=x=>clamp(x)**2*(3-2*clamp(x)),ease=z=>1-(1-clamp(z))**3
const rng=(a,b,t)=>a+(b-a)*t
const motion=(t,at,d=.28)=>sm((t-at)/d)
const pics={}
function rr(x,y,w,h,r=0){q.beginPath();q.roundRect(x,y,w,h,r)}
function box(x,y,w,h,c,r=0){rr(x,y,w,h,r);q.fillStyle=c;q.fill()}
function edge(x,y,w,h,c,r=0,l=2){rr(x,y,w,h,r);q.lineWidth=l;q.strokeStyle=c;q.stroke()}
function type(str,x,y,size,c=fg,wt=700,align='left',maxW=908,fam='Segoe UI'){
 wt=Math.min(900,Math.round(wt/100)*100)
 q.save();q.fillStyle=c;q.textAlign=align;q.textBaseline='alphabetic'
 q.font=wt+' '+size+'px "'+fam+'", Arial'
 let m=q.measureText(str).width
 if(m>maxW){size*=maxW/m;q.font=wt+' '+size+'px "'+fam+'", Arial'}
 q.fillText(str,x,y);q.restore()
}
function blur(x,y,r,inC,outC){const g=q.createRadialGradient(x,y,0,x,y,r);g.addColorStop(0,inC);g.addColorStop(1,outC);box(x-r,y-r,r*2,r*2,g)}
function stroke(x1,y1,x2,y2,c,l){q.beginPath();q.moveTo(x1,y1);q.lineTo(x2,y2);q.strokeStyle=c;q.lineWidth=l;q.stroke()}
function tap(x,y,t){
 if(t<0||t>.49)return
 let a=t/.49
 q.save();q.globalAlpha=clamp(1-a)*.85
 q.beginPath();q.arc(x,y,17+53*ease(a),0,Math.PI*2);q.fillStyle='#3874ff50';q.fill();q.strokeStyle='#255fe9';q.lineWidth=7;q.stroke()
 q.beginPath();q.arc(x,y,19,0,Math.PI*2);q.fillStyle='#2152c8';q.fill();q.restore()
}
function wordmark(t,stage){
 q.save();q.translate(88,126)
 edge(0,0,35,35,aqua,4,7);edge(17,17,35,35,fg,4,7)
 type('Сверка',77,41,46,fg,750)
 type('ДЕМО    /    0'+stage,897,40,35,sub,600,'right',520,'Consolas')
 q.restore()
 box(86,1669,894,5,'#29414b',2.5);box(86,1669,Math.max(6,894*t*rate/frames),5,aqua,2.5)
}
const caps=[
 [0,'Куда из сметы пропали','30 метров ленты?'],
 [S[1]-.02,'Вот заказ.','Лента есть,'],
 [S[1]+1.55,'а вместо цены —','прочерк.'],
 [S[2]-.03,'У поставщика','две похожие ленты.'],
 [S[3]-.03,'Одна светит','тёплым светом,'],
 [S[3]+1.57,'другая —','нейтральным.'],
 [S[4]-.03,'Клиент подтвердил','4 000 К.'],
 [S[5]-.03,'Выбираем вторую.',''],
 [S[6]-.03,'Итог вырос на','9 570 рублей.']
]
function captions(t){
 const [at,one,two]=caps.filter(a=>a[0]<=t).at(-1)
 q.save();q.translate(0,14*(1-ease((t-at)/.14)))
 type(one,525,two?1472:1510,68,fg,700,'center',865)
 type(two,525,1554,70,at===S[3]-.03?warm:aqua,750,'center',865)
 q.restore()
}
function title(one,two,dt,second=aqua){
 const dd=26*(1-ease(dt/.23))
 type(one,82,334+dd,100,fg,750,'left',905)
 type(two,82,462+dd,108,second,800,'left',905)
}
function ribbon(x,y,w,isWarm,power,shift=0){
 q.save()
 const rgb=isWarm?'255,162,63':'196,237,255'
 const shade=(a)=>'rgba('+rgb+','+(a*power)+')'
 const g=q.createLinearGradient(0,y-145,0,y+145)
 g.addColorStop(0,shade(0));g.addColorStop(.4,shade(.25));g.addColorStop(.5,shade(.45));g.addColorStop(.6,shade(.25));g.addColorStop(1,shade(0))
 box(x,y-145,w,290,g)
 box(x,y-35,w,70,'#38484c')
 box(x,y-32,w,64,'#697d7c')
 box(x,y-29,w,58,'#b1b8ae')
 box(x,y-19,w,38,'#776b46')
 q.save();rr(x,y-54,w,108);q.clip()
 for(let n=-2;n<26;n++){
   let cx=x+n*50+shift%50
   box(cx,y-13,42,26,'#fee9b8',6)
   box(cx+2,y-9,38,18,'#fff6e4',5)
 }
 q.restore()
 box(x,y-18,w,36,shade(.8),7)
 box(x,y-12,w,24,'rgba(255,255,255,'+(.78*power)+')',7)
 stroke(x,y-26,x+w,y-26,'#fffaf580',2)
 q.restore()
}
function lightSheet(t,dt,first){
 q.save();rr(83,546,906,781,34);q.clip()
 box(83,546,906,781,'#142d37')
 if(first){
  const p=ease(dt/.42)
  for(let i=0;i<4;i++){q.save();q.translate(515,650+200*i);q.rotate(-.30);ribbon(-690,0,1380,i%2===0,.34+p*.66,-t*98);q.restore()}
  box(200,805,665,260,'#0c1a21',18)
  type('30 м',532,1007,202,fg,800,'center')
 }else{
  const right=sm((dt-1.42)/.26),left=sm(dt/.22)*(1-.61*right)
  blur(209,858,398,'rgba(229,135,51,'+.27*left+')','#ed722900')
  blur(680,1220,470,'rgba(131,204,245,'+.27*right+')','#366b9800')
  type('3 000 К',142,686,78,warm,750)
  type('тёплый',916,682,45,fg,600,'right')
  ribbon(83,806,906,true,.15+left*.85,0)
  stroke(141,937,926,937,'#ffffff2e',2)
  type('4 000 К',142,1060,78,'#cbf3ff',750)
  type('нейтральный',916,1056,45,fg,600,'right')
  ribbon(83,1184,906,false,.13+right*.87,0)
 }
 q.restore();edge(83,546,906,781,'#8fefff25',34)
}
function screen(key,sy,hl,t,evt){
 let x=82,y=539,w=908,h=807,z=w/392
 q.save();rr(x,y,w,h,34);q.clip()
 q.imageSmoothingEnabled=true;q.imageSmoothingQuality='high'
 q.drawImage(pics[key],0,sy*scale,392*scale,h/z*scale,x,y,w,h)
 if(hl){
   let [ty,ht,p]=hl;const a=y+(ty-sy)*z,b=ht*z
   q.save();q.globalAlpha=p
   if(a>y)box(x,y,w,a-y,'#122c4350')
   if(a+b<y+h)box(x,a+b,w,y+h-(a+b),'#122c4350')
   edge(x+25,a,w-50,b,'#166bea',16,6)
   q.restore()
 }
 if(evt)tap(x+evt[0]*z,y+(evt[1]-sy)*z,t-evt[2])
 q.restore()
 edge(x,y,w,h,'#90dcda33',34,3)
}
function render(n){
 const t=n/rate,a=S[1]-.09,b=S[2]-.11,c=S[3]-.08,d=S[4]-.07,e=S[5]-.11,f=S[6]-.07
 const bg=q.createLinearGradient(0,0,W,H)
 bg.addColorStop(0,'#0c1920');bg.addColorStop(.55,'#0c2229');bg.addColorStop(1,'#0b171d')
 box(0,0,W,H,bg)
 blur(955,414,750,'rgba(37,111,125,.22)','#00384600')
 wordmark(t,t<b?1:t<d?2:3)
 if(t<a){
   title('Лента есть,','цены нет',t);lightSheet(t,t,true)
 }else if(t<b){
   title('Что попало','в расчёт?',t-a)
   const z=t-a
   const scroll=236+99*motion(z,.15,.61)+973*motion(t,b-.44,.38)
   screen(scroll>600?'choices':'open',scroll,[468,91,motion(z,.1,.4)*(1-motion(t,b-.65,.24))],t,[314,533,S[1]+1.4])
 }else if(t<c){
   title('Одна позиция,','две цены',t-b)
   screen('choices',1308,null,t)
 }else if(t<d){
   title('Отличаются','оттенком света',t-c,t-c<1.6?warm:'#ceefff')
   lightSheet(t,t-c,false)
 }else if(t<f){
   title(t<e?'Ответ клиента':'Выбор в прайсе',t<e?'4 000 К':'319 ₽ за метр',t<e?t-d:t-e)
   const picked=t>=S[4]+1.12,go=t>=S[5]+.75
   screen(go?'end':picked?'pick':'choices',1308-239*motion(t,f-.4,.36),
     [1458,95,motion(t,d+.25,.32)*(1-motion(t,e-.1,.28))],t,
     t<e?[51,1484,S[4]+1.12]:[206,1593,S[5]+.75])
 }else{
   const z=t-f
   title('30 м × 319 ₽','+9 570 ₽',z)
   screen('end',1069-111*motion(z,.4,.66),[1012,74,motion(z,1,.32)],t)
 }
 captions(t)
 return cv
}
async function run(){
 for(const n of ['open','choices','pick','end'])pics[n]=await loadImage(n+'.png')
 if(process.argv[2]==='proof'){
   let sheet=createCanvas(4*270,2*480),s=sheet.getContext('2d');s.imageSmoothingQuality='high'
   for(let [i,t] of [.6,4.7,7.3,9.3,10.6,12.76,14.55,17.2].entries())s.drawImage(render(Math.floor(t*rate)),(i%4)*270,Math.floor(i/4)*480,270,480)
   fs.writeFileSync('proof.png',sheet.toBuffer('image/png'));return
 }
 const ff=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',W+'x'+H,'-r',String(rate),'-i','pipe:0','-i','mix.wav','-filter:a','loudnorm=I=-15:TP=-1.8:LRA=7','-map','0:v','-map','1:a','-c:v','libx264','-preset','veryfast','-threads','4','-crf','16','-pix_fmt','yuv420p','-profile:v','high','-level','4.1','-g','60','-movflags','+faststart','-map_metadata','-1','-c:a','aac','-b:a','128k','-ar','48000','Sverka.mp4'],{stdio:['pipe','ignore','inherit']})
 const done=once(ff,'close')
 for(let n=0;n<frames;n++){
   const pixels=render(n).data()
   if(!ff.stdin.write(pixels))await once(ff.stdin,'drain')
   if(n%120===0)console.log(n+'/'+frames)
 }
 ff.stdin.end()
 const [code]=await done;if(code)throw Error('FFmpeg '+code)
 console.log(frames,'frames')
}
run().catch(e=>{console.error(e);process.exitCode=1})
