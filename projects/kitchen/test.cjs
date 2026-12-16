const {chromium}=require('playwright'),fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const text=fs.readFileSync(path.resolve(__dirname,'index.html'),'utf8')
const bin=process.env.MY_CHROME||chromium.executablePath()
;(async()=>{
let b=await chromium.launch({executablePath:bin,headless:true})
try{
  const logs=path.join(__dirname,'build');fs.mkdirSync(logs,{recursive:true})
  const alerts=[];let checked=0
  for(const w of [390,320,360,760,768,820,960,1100,1440]){
    const p=await b.newPage({viewport:{width:w,height:w<380?680:844},offline:true,deviceScaleFactor:1})
    p.setDefaultTimeout(2300)
    p.on('request',req=>alerts.push(req.url()))
    p.on('pageerror',err=>alerts.push(String(err)))
    await p.setContent(text)
    if([320,390,768,1440].includes(w))await p.screenshot({path:path.resolve(logs,w+'.png'),fullPage:true})
    if(w===390){
       const data=await p.evaluate(()=>{
         const out=[]
         for(let t=0;t<3;t++){
           document.querySelectorAll('.swatches button')[t].click()
           for(let v=24;v<=42;v++){
             const width=document.getElementById('width');width.value=v;width.dispatchEvent(new Event('input'));
             for(let h of [true,false]){
               const high=document.getElementById('high');if(high.checked!==h)high.click()
               out.push([t,v,h,document.querySelector('#amount').textContent.replace(/\D/g,''),document.getElementById('view').getAttribute('aria-label')])
             }
           }
         }
         return out
       })
       for(let [t,v,h,price,alt] of data){assert.equal(+price,([2800,2500,3100][t]+(h?800:0))*v);assert.ok(alt.includes(['Шалфей','Лён','Глина'][t]));checked++}
    }
    await p.locator('.swatches button').nth(2).click()
    await p.locator('#width').focus();await p.keyboard.press('End')
    if(!await p.locator('#high').isChecked())await p.locator('#high').check()
    await p.locator('#show').click()
    const d=await p.locator('#detail').innerText();assert.ok(d.includes('Глина')&&d.includes('4,2')&&d.replace(/\s/g,'').includes('163800'))
    if(w===390)await p.screenshot({path:path.resolve(logs,'enquiry.png')})
    const sizes=await p.evaluate(()=>[document.body.scrollWidth,innerWidth,document.querySelector('dialog').getBoundingClientRect().right,document.querySelector('#show').getBoundingClientRect().bottom])
    assert.ok(sizes[0]<=w&&sizes[2]<=w);console.log(w,sizes.join(','))
    await p.keyboard.press('Escape');assert.ok(!await p.locator('dialog').isVisible());await p.close()
  }
  assert.equal(checked,114);assert.deepEqual(alerts,[]);console.log('OK',checked)
}finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
