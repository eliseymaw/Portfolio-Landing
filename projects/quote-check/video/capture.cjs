// Capture the original offline sample at mobile resolution. Local files only.
const {chromium}=require('playwright')
const path=require('node:path')
const assert=require('node:assert/strict')
const fs=require('node:fs/promises')
const {pathToFileURL}=require('node:url')
const chrome=process.env.MY_CHROME || chromium.executablePath();
(async()=>{
 const b=await chromium.launch({executablePath:chrome,headless:true})
 try{
 const p=await b.newPage({viewport:{width:392,height:760},deviceScaleFactor:2.5,offline:true,reducedMotion:"reduce"})
 p.setDefaultTimeout(4800)
 await p.goto(pathToFileURL(path.resolve(__dirname,process.argv[2]||'../Sverka.html')).href)
 const shot=async n=>{
   const xy=await p.evaluate(()=>Object.fromEntries(['[data-pos="2"]','aside','#apply','.workspace','[aria-label="Выбрать TN-24-40"]','main','.entry'].map(s=>{let b=document.querySelector(s)?.getBoundingClientRect();return [s,b?[b.x,b.y+scrollY,b.width,b.height].map(Math.round):null]})))
   console.log(n,JSON.stringify(xy))
   await p.screenshot({path:path.resolve(__dirname,n+'.png'),fullPage:true,animations:'disabled'})
 }
 await shot('open')
 await p.locator('[data-pos="2"]').click()
 await shot('choices')
 await p.locator('[aria-label="Выбрать TN-24-40"]').check()
 await shot('pick')
 await p.locator('#apply').click()
 await shot('end')
 await p.locator('#export').click()
 const [file]=await Promise.all([p.waitForEvent('download'),p.locator('#saveJSON').click()])
 let data=JSON.parse(await fs.readFile(await file.path(),'utf8'))
 assert.equal(data.final_draft.ready,5)
 assert.equal(data.final_draft.pending,3)
 assert.equal(data.final_draft.total_kopeks,9357000)
 assert.equal(data.reviews[2].sku,'TN-24-40')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})
