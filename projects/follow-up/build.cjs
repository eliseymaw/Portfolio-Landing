const fs=require('node:fs');
const path=require('node:path');
const read=f=>fs.readFileSync(path.resolve(__dirname,f),'utf8');
const lib=read('core/followup.js');
if (lib.toLowerCase().includes('</script'))throw Error('Unsafe inlining');
const output=read('demo.html').replace('/*CORE*/',()=>lib);
fs.writeFileSync(path.resolve(__dirname,process.argv[2]||'preview.html'),output,'utf8');
