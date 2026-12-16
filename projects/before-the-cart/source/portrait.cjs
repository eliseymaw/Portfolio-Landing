'use strict'
const cues=require('./words.json')
module.exports=function({C,q,back,prop,grain,ink,white,mint,salt,orange,dark,gray,s,ease,cap,pop,sans,cond,mono,serif,fill,rect,line,text,cut,barcode,tile,signature,shadow,clearShadow,receiptFront,stripes}){
 const center=432
 function top(col=white,accent=mint){
   rect(71,142,14,24,1,accent);rect(91,142,6,24,1,accent)
   text('BUSINESS FILES',114,164,mono(25),col)
   text('COSTCO  /  FY 2026',802,164,mono(25),col,'right')
   line(71,190,802,190,col,1.3)
 }
 function room(t,hide){
   const h=1610+t*.92,w=h*2016/1190
   q.drawImage(back,475-w*.5-.79*t,-5,h*2016/1190,h)
   const g=q.createLinearGradient(0,0,0,1600)
   g.addColorStop(0,'rgba(4,28,25,.89)');g.addColorStop(.52,'rgba(5,27,24,.38)');g.addColorStop(1,'rgba(4,24,22,.95)')
   q.fillStyle=g;q.fillRect(0,0,900,1600)
   if(hide)fill(0,0,900,1600,'rgba(3,28,24,.57)')
 }
 function grid(i,c){
   for(let x=-70+(i%60);x<920;x+=60)line(x,0,x,1600,c,1)
   for(let y=10;y<1620;y+=60)line(0,y,900,y,c,1)
 }
 function intro(i){
    room(i,false);top()
    const angle=-.087+.089*s((i+5)/85)
    q.save()
    q.translate(center,0)
    text('COSTCO',0,438+67*(1-ease((i+8)/19)),cond(256),white,'center',700)
    q.save();cut(-410,455,820,135)
    text('Before the cart',0,547+(1-ease((i-8)/14))*171,serif(89),mint,'center',705)
    q.restore()
    q.translate(60*(1-ease((i+2)/29))+i*.24,819+14*Math.sin(i/23)-18*s((i-50)/30))
    q.rotate(angle)
    const w=636+1.23*i
    shadow(23,5,21,.46);q.drawImage(prop,-w*.5,-w*.414,w,w*1234/1490);clearShadow()
    q.restore()
 }
 function membership(i){
    if(i<92)intro(i)
    const t=pop((i-80)/13),u=s((i-88)/30)
    q.save()
    q.translate(0,(1-ease((i-81)/10))*1680)
    fill(-20,-20,950,1670,orange)
    stripes(-21,0,950,1600,'rgba(120,39,19,.17)',19)
    for(let j=0;j<7;j++)text('ENTRY ENTRY ENTRY',-160-54*j+55*u,j*242+193,cond(235),'rgba(255,230,189,.16)')
    q.restore()
    tile(443,690+(1-t)*1375,.851+.036*u,-.09+.025*u-.14*(1-t),true,salt)
 }
 function report(i){
    fill(0,0,900,1600,ink)
    grid(i*.55,'rgba(188,254,214,.085)')
    top()
    receiptFront(i)
    if(i<126){
      const u=ease((i-110)/15)
      tile(443-1040*u,690,.885,-.065-u*.34,true,salt)
    }
 }
 function fee(i){
    const t=ease((i-201)/12),a=pop((i-203)/15),v=s((i-201)/73)
    if(i<214)report(i)
    q.save();q.translate(0,(1-t)*1650)
    fill(0,-12,900,1640,mint);grid(1.17*i,'rgba(10,48,37,.087)')
    top(ink,orange)
    q.save();q.translate(center,700);q.rotate(-.048+.065*v);q.scale(1+v*.035,1+v*.035)
    text('MEMBERSHIP FEES',0,-346,mono(46),ink,'center')
    line(-329,-306,329,-306,ink,2.4)
    q.save();cut(-351,-288,700,390)
    text('$'+(C.fees/1000).toFixed(1),0,58+464*(1-a),cond(363),ink,'center',673)
    q.restore()
    text('billion',0,246,serif(178),ink,'center',636)
    barcode(-131,320,262,52,ink)
    q.restore();q.restore()
 }
 function part(i){
    const r=C.fees/C.revenue,u=ease((i-264)/15),a=ease((i-272)/16)
    if(i<280)fee(i)
    q.save();q.translate((1-u)*960,0)
    fill(-13,0,940,1600,salt);top(ink,orange)
    text('Membership fees',center,331,mono(44),ink,'center')
    text((100*r).toFixed(2)+'%',center,605,cond(295),ink,'center',706)
    text('of total revenue',center,722,serif(86),ink,'center',692)
    const w=696,x=85
    fill(x,805,w,71,'#c7d0bc');stripes(x,805,w,71,'rgba(10,58,48,.146)',10)
    fill(x,805,w*r*a,71,orange)
    line(x+w*r*a*.5,888,x+w*r*a*.5,938,orange,3)
    text('$5.907B in fees',x,987,mono(34),ink)
    text('$303.154B in revenue',x,1037,mono(34),ink)
    text('SOURCE   COSTCO FY 2026 FORM 10-K',x,1106,mono(24),gray)
    q.restore()
 }
 function repeat(i){
    const t=ease((i-328)/14)
    if(i<343)part(i)
    q.save();q.translate(0,1630*(1-t));room(i-328,true);top()
    text('Worldwide',center,342,serif(95),white,'center')
    text('renewal rate',center,452,serif(101),white,'center',704)
    q.save();cut(58,478,745,308)
    if(i<381)text('?',center,745,cond(292),mint,'center')
    else text(C.renewal.toFixed(1)+'%',center,746+333*(1-ease((i-380)/10)),cond(281),mint,'center',704)
    q.restore()
    for(let j=0;j<10;j++){
      const move=ease((i-332-j*1.54)/12)
      const v=cap(C.renewal*.1*cap((i-384)/17)-j)
      const x=83+(j%5)*143,y=815+Math.floor(j/5)*97
      q.save();q.translate(x+914*(1-move),y)
      rect(0,0,128,79,10,'#52695e')
      if(v>.0001){
        q.save();cut(0,0,128*v,82);rect(0,0,128,79,10,mint);q.restore()
      }
      const col=v>.4?ink:'#bed1c2'
      signature(12,13,28,col);line(13,57,115,57,col,3)
      text(('0'+(j+1)).slice(-2),115,35,mono(23),col,'right')
      q.restore()
    }
    text('TRAILING RATE    /    AUG 30, 2026',center,1052,mono(24),white,'center')
    text('SOURCE   COSTCO FY 2026 FORM 10-K',center,1095,mono(24),white,'center')
    q.restore()
 }
 function caption(i){
    const cue=cues.find(p=>p.words[0][0]<=i&&i<p.end)
    if(!cue)return
    q.save()
    q.font=sans(56)
    const space=q.measureText(' ').width
    const widths=cue.words.map(([,w])=>q.measureText(w).width)
    const len=widths.reduce((x,a)=>x+a,0)+space*(widths.length-1)
    const shrink=Math.min(1,672/len)
    const active=cue.words.findLastIndex(([start])=>i>=start)
    q.translate(center,1213);q.scale(shrink,shrink)
    shadow(15,0,4,.23);rect(-len*.5-29,-68,len+58,104,19,dark);clearShadow()
    let x=-len*.5
    for(let j=0;j<cue.words.length;j++){
       if(j===active)rect(x-6,-53,widths[j]+12,74,10,mint)
       text(cue.words[j][1],x,2,sans(56),j===active?ink:white)
       x+=widths[j]+space
    }
    q.restore()
 }
 return i=>{
    q.save();q.scale(1.2,1.2)
    fill(0,0,900,1600,ink)
    if(i<81)intro(i)
    else if(i<111)membership(i)
    else if(i<201)report(i)
    else if(i<265)fee(i)
    else if(i<329)part(i)
    else repeat(i)
    q.save();q.translate(900,0);q.rotate(Math.PI/2);q.globalAlpha=.78;q.drawImage(grain,-(i%4)*9,-(i%5)*7);q.restore()
    caption(i)
    q.restore()
 }
}
