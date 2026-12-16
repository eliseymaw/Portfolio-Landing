'use strict'
const {createCanvas,loadImage}=require('@napi-rs/canvas')
const fs=require('node:fs'),path=require('node:path')
const {spawn}=require('node:child_process'),{once}=require('node:events')
const C=require('./cue.json')
process.chdir(__dirname)
const W=1600,H=900,U=1600,V=900
const tall=process.argv.includes('--tall')
const file=tall?'Before-the-cart-Shorts.mp4':'Before-the-cart.mp4'
const cv=createCanvas(tall?1080:W,tall?1920:H),q=cv.getContext('2d')
const ink='#0b2824',dark='#0b211f',salt='#f6f3e7',orange='#fc552b',mint='#d5fe55',white='#fffcf1',gray='#698075'
const cap=x=>Math.min(1,Math.max(0,x)),s=x=>cap(x)**2*(3-2*cap(x)),ease=x=>1-(1-cap(x))**3
const mix=(a,b,t)=>a+(b-a)*t, pop=x=>1+2.42*(cap(x)-1)**3+1.42*(cap(x)-1)**2
const cond=(n)=>n+'px Impact',mono=(n)=>'bold '+n+'px Consolas',serif=n=>'italic '+n+'px Georgia',sans=n=>'bold '+n+'px Arial'
let state=1887
function rand(){state=(Math.imul(state,1664525)+1013904223)>>>0;return state/4294967296}
function fill(x,y,w,h,c){q.fillStyle=c;q.fillRect(x,y,w,h)}
function rect(x,y,w,h,r,c){q.fillStyle=c;q.beginPath();q.roundRect(x,y,w,h,r);q.fill()}
function circle(x,y,r,c){q.fillStyle=c;q.beginPath();q.arc(x,y,r,0,Math.PI*2);q.fill()}
function line(x1,y1,x2,y2,c,w=1){
 q.strokeStyle=c;q.lineWidth=w;q.beginPath();q.moveTo(x1,y1);q.lineTo(x2,y2);q.stroke()
}
function text(str,x,y,font,c,align='left',max=2000){
 q.save();q.font=font;q.fillStyle=c;q.textAlign=align;q.textBaseline='alphabetic'
 const shrink=Math.min(1,max/q.measureText(str).width)
 q.translate(x,y);q.scale(shrink,1);q.fillText(str,0,0);q.restore()
}
function cut(x,y,w,h){q.beginPath();q.rect(x,y,w,h);q.clip()}
function texture(){
 const paper=createCanvas(1650,954),p=paper.getContext('2d')
 let d=p.createImageData(1650,954)
 for(let i=0;i<d.data.length;i+=4){const x=rand()<.49?0:255;d.data[i]=d.data[i+1]=d.data[i+2]=x;d.data[i+3]=Math.floor(rand()*16)}
 p.putImageData(d,0,0)
 for(let i=0;i<2400;i++){
   p.fillStyle='rgba(74,54,23,'+rand()*.082+')'
   p.fillRect(rand()*W,rand()*H,rand()*4,.6+rand())
 }
 return paper
}
const grain=texture()
function grainOverlay(i){
 q.save();q.globalAlpha=.76;q.drawImage(grain,-(i%4)*9,-(i%5)*7);q.restore()
}
function grid(c,dx=0){
 for(let x=-60+(dx%50);x<1700;x+=50)line(x,0,x,900,c,1)
 for(let y=-15;y<900;y+=50)line(0,y,W,y,c,1)
}
function stripes(x,y,w,h,c,step=5){
 q.save();cut(x,y,w,h)
 for(let d=-h;d<w;d+=step)line(x+d,y,x+d+h,y+h,c,2)
 q.restore()
}
function barcode(x,y,w,h,c){
 let d=0,n=21
 while(d<w){n=(n*31+17)%541;const b=[2,2,4,5,3,7,3][n%7];fill(x+d,y,b,h,c);d+=b+((n%4)+1)*1.84}
}
function spark(x,y,r,paint,tilt=0){
 q.save();q.translate(x,y);q.rotate(tilt);q.fillStyle=paint;q.beginPath()
 for(let j=0;j<24;j++){
    const a=2*Math.PI*j/24,l=j%2===0?r:r*.745
    q.lineTo(l*Math.cos(a),l*Math.sin(a))
 }
 q.closePath();q.fill();q.restore()
}
function shadow(blur=39,dx=9,dy=25,alpha=.27){
 q.shadowOffsetX=dx;q.shadowOffsetY=dy;q.shadowBlur=blur;q.shadowColor='rgba(0,10,7,'+alpha+')'
}
function clearShadow(){q.shadowColor='transparent';q.shadowBlur=0;q.shadowOffsetX=q.shadowOffsetY=0}
let cart,aisle,poster,prop,small,receipt,back
function cartCutout(){
 const img=createCanvas(1490,1234),p=img.getContext('2d')
 for(let j=0;j<20;j++){
    const v=j*2*Math.PI/20
    p.drawImage(cart,25+10*Math.cos(v),25+10*Math.sin(v))
 }
 p.globalCompositeOperation='source-in';p.fillStyle='#fffcf1';p.fillRect(0,0,1490,1234)
 p.globalCompositeOperation='source-over';p.drawImage(cart,25,25);return img
}
function backdrop(){
 const bg=createCanvas(2016,1190),g=bg.getContext('2d')
 g.drawImage(aisle,0,0,2016,1190)
 const d=g.getImageData(0,0,2016,1190)
 for(let i=0;i<d.data.length;i+=4){
   let l=(.29*d.data[i]+.57*d.data[i+1]+.14*d.data[i+2])/255
   d.data[i]=8+139*l;d.data[i+1]=32+151*l;d.data[i+2]=30+111*l
 }
 g.putImageData(d,0,0)
 return bg
}
function horizontalTop(i,light=true){
 const color=light?white:ink
 q.save()
 line(71,87,1529,87,color,1.3)
 fill(72,40,16,24,light?mint:orange)
 fill(93,40,6,24,light?mint:orange)
 text('BUSINESS FILES',117,62,mono(25),color)
 text('RETAIL',790,62,mono(24),color,'center')
 text('COSTCO     /     FY 2026',1529,62,mono(24),color,'right')
 q.restore()
}
function foot(message,color){
 text(message,74,850,mono(21),color)
}
function bgImage(i,a=0){
 const z=1.006+i*.0013
 const w=1680*z,h=w*1190/2016
 q.drawImage(back,800-w*.5-17*i/80,450-h*.47,w,h)
 const g=q.createLinearGradient(0,0,1540,8)
 g.addColorStop(0,'rgba(4,26,25,.96)');g.addColorStop(.47,'rgba(6,27,24,.70)');g.addColorStop(1,'rgba(5,24,22,.20)')
 q.fillStyle=g;q.fillRect(0,0,W,H)
 if(a)fill(0,0,W,H,'rgba(0,23,20,'+a+')')
}
function signature(x,y,size,c){
 for(let n=0;n<3;n++)rect(x+n*size*.34,y+n%2*size*.15,size*.239,size*(n%2?.62:.87),size*.065,c)
}
function opening(i){
 bgImage(i)
 const r=s((i-53)/35)
 q.save();q.translate(0,-r*15)
 horizontalTop(i)
 const u=ease((i+9)/18)
 text('COSTCO',70+(u-1)*74,366,cond(246),white,'left',689)
 q.save();cut(50,396,850,191)
 text('Before the cart',75,541+(1-ease((i-12)/17))*174,serif(104),mint,'left',725)
 q.restore()
 if(i>31){
   q.save();q.globalAlpha=ease((i-31)/12)
   line(79,634,328,634,orange,7)
   text('What do you buy first?',78,710,mono(38),white)
   q.restore()
 }
 foot('01   /   THE FIRST PURCHASE',white)
 q.restore()
 q.save()
 const x=1169+76*(1-ease((i+3)/30))+i*.352,y=485+17*Math.sin(i/24)-75*r
 q.translate(x,y);q.rotate(-.083+.072*s((i+5)/85))
 const w=829+i*1.04
 shadow(25,6,27,.56);q.drawImage(prop,-w*.5,-w*.414,w,w*1234/1490);clearShadow()
 q.restore()
}
function tile(x,y,z,angle,front=true,tone=mint){
 q.save();q.translate(x,y);q.scale(z,z);q.rotate(angle)
 shadow(35,0,20,.25)
 rect(-420,-246,840,492,34,front?tone:ink)
 clearShadow()
 const col=front?ink:white
 line(-376,-124,377,-124,col,2)
 signature(-370,-204,58,front?ink:mint)
 text('ANNUAL PASS',-287,-160,mono(34),col)
 text('12 MO.',367,-160,mono(34),col,'right')
 text('Membership',-374,40,cond(142),col,'left',751)
 line(-372,76,375,76,col,2)
 stripes(-368,114,213,74,front?ink:mint,11)
 text('ONE YEAR',367,176,mono(37),col,'right')
 q.restore()
}
function reveal(i){
 const t=pop((i-80)/13),u=s((i-88)/30)
 if(i<91)opening(i)
 else {fill(0,0,W,H,ink);bgImage(i,.16)}
 q.save()
 q.translate(0,(1-ease((i-81)/10))*1070)
 fill(-20,-20,1640,1010,orange)
 stripes(-30,0,1660,900,'rgba(110,24,9,.16)',16)
 for(let j=0;j<4;j++)text('ENTRY  ENTRY  ENTRY  ENTRY',-160-54*j+55*u,j*267+215,cond(262),'rgba(255,230,189,.13)')
 q.restore()
 tile(799,464+(1-t)*850,1.12+.071*u,-.091+.031*u-.18*(1-t),true,salt)
}
function receiptShape(){
 const out=createCanvas(800,1090),p=out.getContext('2d')
 p.fillStyle=white;p.beginPath();p.moveTo(0,12)
 for(let i=0;i<800;i+=20){p.lineTo(i+10,1);p.lineTo(i+20,12)}
 p.lineTo(800,1078)
 for(let i=800;i>0;i-=20){p.lineTo(i-10,1089);p.lineTo(i-20,1078)}
 p.closePath();p.fill()
 for(let i=0;i<12250;i++){p.fillStyle='rgba(69,49,26,'+rand()*.078+')';p.fillRect(rand()*800,rand()*1090,rand()*3,rand()+.32)}
 return out
}
function receiptFront(i){
 const u=s((i-118)/47),v=ease((i-164)/11)
 q.save()
 if(tall){
   const f=s((i-119)/76),z=.758+.052*f
   q.translate(438+911*(1-ease((i-111)/15)),678+11*(1-f));q.rotate(.038-.072*f);q.scale(z,z)
 }else{
   q.translate(1100-27*u,797+820*(1-ease((i-111)/18))-222*u-.37*(i-144));q.rotate(.039-.085*u)
   const z=.927+.032*u;q.scale(z,z)
 }
 q.translate(-400,-550)
 shadow(45,-2,20,.38);q.drawImage(receipt,0,0);clearShadow()
 text('COSTCO WHOLESALE',400,151,cond(70),ink,'center')
 text('52 WEEKS ENDED AUG 30, 2026',400,214,mono(29),ink,'center')
 barcode(181,253,438,53,ink)
 q.save();q.setLineDash([12,10]);line(63,355,737,355,ink,2.1);q.restore()
 text('REVENUE',62,426,mono(29),gray)
 text('USD MILLIONS',737,426,mono(29),gray,'right')
 text('Net sales',61,514,mono(42),ink)
 text('297,247',736,514,mono(42),ink,'right')
 q.save();q.translate(44,549);q.rotate(-.011)
 fill(0,0,715*v,82,mint);q.restore()
 text('Membership fees',61,601,mono(42),ink)
 text('5,907',736,601,mono(42),ink,'right')
 line(63,669,737,669,ink,2.5)
 text('TOTAL',62,765,mono(57),ink)
 text('303,154',737,765,mono(57),ink,'right')
 text('USD',62,835,mono(28),gray)
 text('FY 2026',736,835,mono(28),gray,'right')
 line(63,877,737,877,gray,1.2)
 text('ANNUAL FILING',399,951,mono(33),ink,'center')
 q.restore()
}
function filing(i){
 fill(0,0,W,H,ink)
 grid('rgba(180,254,214,.063)',i*.43)
 q.save();q.translate(-s((i-195)/15)*626,0)
 text('COSTCO',75,204,mono(38),mint)
 text('FY 2026',68,393,cond(194),white,'left',586)
 const k=ease((i-145)/14)
 fill(78,462,495*k,5,orange)
 q.save();cut(64,506,600,251)
 text('Where the',71,577+(1-k)*270,serif(85),salt)
 text('money comes in',71,677+(1-k)*270,serif(84),salt,'left',575)
 q.restore()
 foot('02   /   ANNUAL REPORT',white)
 q.restore()
 receiptFront(i)
 if(i<125){
   const u=s((i-110)/15)
   q.save();q.translate(-u*1550,0);tile(799,464,1.178,-.06-u*.33,true,salt);q.restore()
 }
}
function numberScene(i){
 const u=ease((i-201)/12),a=pop((i-203)/15),v=s((i-197)/83)
 if(i<213)filing(i)
 q.save();q.translate(0,(1-u)*999)
 fill(0,-34,W,980,mint)
 grid('rgba(10,48,37,.078)',2*i)
 q.save();q.translate(818,470);q.rotate(-.03+.04*v);q.scale(1+v*.028,1+v*.028)
 text('MEMBERSHIP FEES',-709,-263,mono(47),ink)
 line(-706,-221,664,-221,ink,3)
 q.save();cut(-737,-195,809,454)
 text('$'+(C.fees/1000).toFixed(1),-720,171+446*(1-a),cond(397),ink,'left',741)
 q.restore()
 text('billion',71,159,serif(174),ink,'left',620)
 q.restore()
 foot('COSTCO     /     FY 2026',ink)
 barcode(1250,797,272,58,ink)
 q.restore()
}
function fraction(i){
 const r=C.fees/C.revenue,u=ease((i-264)/15),a=ease((i-272)/16)
 if(i<279)numberScene(i)
 q.save();q.translate((1-u)*1710,0)
 fill(-13,0,1620,H,salt)
 horizontalTop(i,false)
 text('Membership fees',72,185,mono(39),ink)
 text((100*r).toFixed(2)+'%',67,477,cond(335),ink,'left',871)
 text('of total',969,328,serif(100),ink)
 text('revenue',964,447,serif(104),ink)
 const w=1442
 fill(77,559,w,92,'#c7d0bc')
 stripes(76,559,w,92,'rgba(10,58,48,.146)',10)
 fill(77,559,w*r*a,92,orange)
 line(77+w*r*a*.5,664,77+w*r*a*.5,705,orange,4)
 text('$5.907B in fees',77,764,mono(37),ink)
 text('$303.154B in revenue',1519,764,mono(37),ink,'right')
 foot('SOURCE    COSTCO FY 2026 FORM 10-K',gray)
 q.restore()
}
function renewal(i){
 const change=ease((i-328)/14)
 if(i<342)fraction(i)
 q.save();q.translate(0,945*(1-change))
 fill(0,-7,W,H+14,ink);bgImage(i-327,.64)
 const u=s((i-337)/108)
 q.save();q.translate(-20+20*u,0)
 line(77,98,1521,98,mint,2)
 text('COSTCO   /   MEMBERSHIPS',73,73,mono(28),white)
 text('FY 2026',1521,73,mono(28),white,'right')
 text('Worldwide',69,263,serif(107),white)
 text('renewal rate',68,400,serif(114),white,'left',741)
 q.restore()
 const a=ease((i-381)/20)
 if(i<381){
   text('?',75,714,cond(324),mint)
 }else{
   q.save();cut(61,430,878,339)
   text(C.renewal.toFixed(1)+'%',67,736+387*(1-ease((i-380)/10)),cond(337),mint,'left',861)
   q.restore()
 }
 // Cumulative segments in ten columns, last full unit is intentionally fractional.
 for(let j=0;j<10;j++){
    const t=ease((i-332-j*1.54)/12)
    const v=cap(C.renewal*.1*cap((i-384)/17)-j)
    const x=992+(j%2)*276,y=160+Math.floor(j/2)*126
    q.save();q.translate(x+469*(1-t),y);q.rotate(.007*u)
    rect(0,0,239,105,14,'#536c60')
    if(v>.0001){
      q.save();cut(0,0,239*v,106);rect(0,0,239,105,14,mint);q.restore()
    }
    const col=v>.4?ink:'#a7baad'
    signature(23,22,32,col)
    line(22,79,213,79,col,3)
    text(('0'+(j+1)).slice(-2),212,50,mono(28),col,'right')
    q.restore()
 }
 foot('SOURCE    COSTCO FY 2026 FORM 10-K',white)
 text('TRAILING RATE    /    AUG 30, 2026',1514,850,mono(22),white,'right')
 q.restore()
}
let portrait
function frame(i){
 if(tall)return portrait(i)
 q.save()
 fill(0,0,W,H,ink)
 if(i<81)opening(i)
 else if(i<111)reveal(i)
 else if(i<201)filing(i)
 else if(i<265)numberScene(i)
 else if(i<329)fraction(i)
 else renewal(i)
 grainOverlay(i)
 q.restore()
}
async function run(){
 cart=await loadImage('art/cart.png');aisle=await loadImage('art/aisle.png')
 back=backdrop();prop=cartCutout();receipt=receiptShape()
 if(tall)portrait=require('./portrait.cjs')({C,cv,q,back,prop,grain,ink,white,mint,salt,orange,dark,gray,s,ease,cap,pop,sans,cond,mono,serif,fill,rect,line,text,cut,barcode,tile,signature,shadow,clearShadow,receiptFront,stripes})
 if(tall&&process.argv.includes('--preview')){
   const o=createCanvas(1250,4*444),cx=o.getContext('2d')
   const cells=[0,24,55,80,89,102,120,139,170,197,208,223,246,274,308,329,353,381,397,444]
   for(let [j,i] of cells.entries()){
     frame(i);cx.drawImage(cv,(j%5)*250,Math.floor(j/5)*444,250,444)
   }
   fs.writeFileSync('phone.jpg',o.toBuffer('image/jpeg',93));return
 }
 if(process.argv.includes('--preview')){
   const o=createCanvas(1500,6*281),cx=o.getContext('2d')
   const cells=[0,24,56,84,93,110,120,139,170,197,208,223,254,284,317,367,396,432]
   for(let [j,i] of cells.entries()){
     frame(i);cx.drawImage(cv,(j%3)*500,Math.floor(j/3)*281,500,281)
   }
   fs.writeFileSync('overview.jpg',o.toBuffer('image/jpeg',93));return
 }
 const ff=spawn(process.env.FFMPEG||'ffmpeg',['-hide_banner','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s',cv.width+'x'+cv.height,'-r','25','-i','pipe:0','-i','mix.wav','-map','0:v','-map','1:a','-map_metadata','-1','-vf','scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p','-af','volume=-1.8dB','-c:v','libx264','-preset','fast','-threads','5','-crf','16','-maxrate','7500k','-bufsize','12500k','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart','-c:a','aac','-b:a','192k','-t','18',file],{stdio:['pipe','ignore','inherit']})
 const done=once(ff,'exit')
 for(let i=0;i<C.frames;i++){
    frame(i)
    if(!ff.stdin.write(Buffer.from(cv.data())))await once(ff.stdin,'drain')
 }
 ff.stdin.end()
 const [code]=await done
 if(code!==0)throw Error('ffmpeg '+code)
 console.log(file,fs.statSync(file).size)
}
run().catch(e=>{console.error(e);process.exitCode=1})
