// Lagon. Sources listed in README, silent cuts. Run node shots.cjs.
const fs=require('node:fs'),{spawnSync}=require('node:child_process')
process.chdir(__dirname)
const ff=process.env.FFMPEG||'ffmpeg'
const fly='4010941',beach='4635265',shell='18131670',shoal='28512800',ray='18932612'
const top='eq=contrast=1.025:saturation=.79:brightness=-.030,colorbalance=rs=-.034:gs=.002:bs=.047:rm=.028:gm=-.044:bm=.10:rh=.036:gh=-.008:bh=.012'
const air='eq=contrast=1.01:saturation=.94:brightness=.012,colorbalance=rs=-.033:gs=.015:bs=.034:rh=.053:gh=.025'
const tort='eq=contrast=1.20:saturation=1.22:brightness=.019,colorbalance=rs=-.103:gs=.008:bs=.084:rm=-.095:gm=.015:bm=.092:rh=.021:bh=.018'
const ocean='eq=contrast=1.04:saturation=.98:brightness=.026,colorbalance=rs=-.03:gs=.036:bs=.008:rm=.026:gm=.023:bh=-.017'
const sea='eq=contrast=1.27:saturation=1.01:brightness=-.012,colorbalance=rs=-.045:gs=.023:bs=.031:rh=.058'
const cuts=[
 // source, start time, number of frames, speed, crop centre x in original, y, crop factor, grade
 [fly,21.90,48,2.1,'.537-.010*t',.5,1,top],
 [beach,.12,24,7,'.405',.5,1,air],
 [fly,1.52,24,2.55,'.34+.048*t',.50,1,top],
 [shell,9.25,24,1.07,'.51+.043*t',.5,1,tort],
 [shoal,5.95,24,1.58,'.5',.5,1,ocean],
 [shoal,24.38,12,1.36,'.5',.47,1.17,ocean],
 [ray,7.44,36,1.65,'.524',.408,1.91,sea],
 [shoal,29.24,30,.81,'.50',.5,1,ocean],
 [shell,26.06,30,1.14,'.417+.021*t',.5,1,tort],
 [fly,17.58,36,3,'.55-.009*t',.50,1,top]
]
if(cuts.reduce((x,k)=>x+k[2],0)!==288)throw Error('timing')
fs.mkdirSync('cuts',{recursive:true})
const commands=[]
let offset=0
for(let [n,[id,at,frames,rate,x,y,zoom,grade]] of cuts.entries()){
  let dest='cuts/cut-'+n+'.mp4'
  commands.push("file 'cut-"+n+".mp4'")
  if(process.argv.length>2 && !process.argv.slice(2).includes(''+n)){offset+=frames;continue}
  let filter=['settb=AVTB','setpts=(PTS-STARTPTS)/'+rate,'fps=25','trim=end_frame='+frames,
    'crop=trunc(ih*9/16/'+zoom+'/2)*2:trunc(ih/'+zoom+'/2)*2:iw*('+x+')-ow/2:ih*'+y+'-oh/2',
    'scale=1080:1920:flags=lanczos:out_color_matrix=bt709','setsar=1',grade,'format=yuv420p','setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709'].join(',')
  const p=spawnSync(ff,['-hide_banner','-y','-loglevel','error','-ss',''+at,'-threads','4','-i','raw/'+id+'.mp4','-an','-filter_threads','3','-vf',filter,'-frames:v',''+frames,'-c:v','libx264','-preset','veryfast','-threads','4','-crf','14','-map_metadata','-1','-video_track_timescale','25000',dest],{stdio:'inherit'})
  if(p.status!==0)throw Error('source '+id)
  console.log(n,id,offset,offset+frames,fs.statSync(dest).size)
  offset+=frames
}
fs.writeFileSync('cuts/list.txt',commands.join('\n')+'\n')
const join=spawnSync(ff,['-hide_banner','-y','-loglevel','error','-f','concat','-safe','1','-i','cuts/list.txt','-c','copy','cuts/base.mp4'],{stdio:'inherit'})
if(join.status!==0)throw Error('join')
