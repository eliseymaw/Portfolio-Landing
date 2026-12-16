const fs=require('node:fs'),path=require('node:path'),sharp=require('sharp');
(async()=>{
for(const n of [0,1,2,3]){
 const file=path.join(__dirname,'scene','build','unit-'+n+'.png');
 const target=path.join(__dirname,'web','unit-'+n+'.webp');
 const source=await sharp(file).metadata();if(source.width!==940||source.height!==800||!source.hasAlpha)throw Error(file);
 const info=await sharp(file).webp({quality:90,alphaQuality:100,effort:5}).toFile(target);
 console.log(n,info.width,info.height,info.size);
 if(fs.readFileSync(target).includes('C:\\Users'))throw Error('metadata');
}
})().catch(err=>{console.error(err);process.exitCode=1});
