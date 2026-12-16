const fs=require('node:fs'),path=require('node:path'),{spawnSync}=require('node:child_process'),crypto=require('node:crypto')
process.chdir(__dirname)
const vid='Lagon.mp4',ff=process.env.FFMPEG||'ffmpeg'
if(fs.existsSync('raw')){
 const sums=fs.readdirSync('raw').filter(n=>n.endsWith('.mp4')).sort().map(f=>crypto.createHash('sha256').update(fs.readFileSync('raw/'+f)).digest('hex')+'  '+f+'\n').join('')
 if(!fs.existsSync('SHA256.txt')&&process.argv.includes('--source-hashes'))fs.writeFileSync('SHA256.txt',sums)
 if(sums!==fs.readFileSync('SHA256.txt','utf8').replace(/\r/g,''))throw Error('Source files differ')
}
let r=spawnSync(ff,['-nostdin','-hide_banner','-xerror','-i',vid,'-map','0:v:0','-vf','scale=72:128,format=gray','-fps_mode','passthrough','-f','rawvideo','-','-map','0:a:0','-af','ebur128=peak=true','-f','null','-'],{maxBuffer:12e6})
let log=r.stderr.toString()
if(r.status||!log.includes('1080x1920')||!log.includes('25 fps')||!log.includes('48000 Hz, stereo'))throw Error(log.slice(-760))
let im=r.stdout,len=72*128,frames=im.length/len,dist=[]
if(frames!==288)throw Error('frames '+frames)
for(let i=0;i<frames;i++){
 const a=im.subarray(i*len,(i+1)*len),b=i?im.subarray((i-1)*len,i*len):im.subarray((frames-1)*len)
 let diff=0,y=0;for(let j=0;j<len;j++){diff+=Math.abs(a[j]-b[j]);y+=a[j]}
 if(y/len<16||y/len>249)throw Error('blank '+i)
 dist.push([i,diff/len])
}
const movie=fs.readFileSync(vid)
if(movie.indexOf('moov')>movie.indexOf('mdat')||movie.indexOf('moov')<0)throw Error('moov')
console.log('288 frames | 1080 x 1920 | 25 fps | first-last mean difference',dist[0][1].toFixed(1),'| lowest mean frame change',Math.min(...dist.slice(1).map(z=>z[1])).toFixed(2))
console.log('Largest changes',dist.slice().sort((a,b)=>b[1]-a[1]).slice(0,12).map(k=>k[0]).join(' '))
console.log(log.slice(log.lastIndexOf('Summary:')).slice(0,500))
