const fs=require('node:fs'),path=require('node:path');
const src=path.join(__dirname,'web');
const out=path.resolve(__dirname,'Kochi.html');
const uri=(file,mime)=>'data:'+mime+';base64,'+fs.readFileSync(path.join(src,file)).toString('base64');
const read=f=>fs.readFileSync(path.join(src,f),'utf8');
let html=read('index.html');
let css=read('compare.css');
for(const font of ['fraunces','dm-sans'])css=css.replace(font+'.woff2',uri(font+'.woff2','font/woff2'));
const js=read('compare.js').replace(/\/\*EMBED\*\/\s*null/,JSON.stringify([0,1,2,3].map(n=>uri('unit-'+n+'.webp','image/webp'))));
html=html.replace(/<link[^>]+compare\.css[^>]*>/,()=>'<style>'+css+'</style>')
 .replace(/<script[^>]+compare\.js[^>]*><\/script>/,()=>'<script>'+js+'</script>');
if(!html.includes('data:image/webp')||/src="compare.js"|href="compare.css"/.test(html))throw Error('Missing embeds');
fs.writeFileSync(out,html);
console.log(out,fs.statSync(out).size);
