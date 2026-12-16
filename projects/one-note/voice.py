"""Scratch read, not a human voice. Voice assets must be supplied separately."""
from pathlib import Path
import math,sys,hashlib,wave,json
import numpy as np
from piper_tts import PiperVoice, SynthesisConfig
here=Path(__file__).absolute().parent
path=here/'denis'/'ru_RU-denis-medium.onnx'
assert hashlib.sha256(path.read_bytes()).hexdigest()=='879bc365cb14d1380e3f5ed6044162ccf54c99f6161871569b7f830aec3ce841'
p=PiperVoice.load(path)
source=json.loads((here/'script.json').read_text(encoding="utf-8"))
folder=here/'takes'
folder.mkdir(exist_ok=True)
chosen=list(map(int,sys.argv[1:]))
for i,(_section,text,_effect) in enumerate(source,1):
    if chosen and i not in chosen: continue
    line=text.replace('Бёйс-Баллот','Бёйс Баллот').replace('—',',')
    speed=1.008 if i in (1,5,11,12,13,14,16,19,20) else .97
    cfg=SynthesisConfig(length_scale=speed,noise_scale=.41,noise_w_scale=.29,normalize_audio=True)
    parts=[]
    for part in p.synthesize(line,syn_config=cfg):
        s=part.audio_float_array
        chosen_pts=np.flatnonzero(abs(s)>.0085)
        if not len(chosen_pts): continue
        s=s[max(chosen_pts[0]-450,0):chosen_pts[-1]+1180].copy()
        s[:75]*=np.linspace(0,1,75)
        s[-180:]*=np.linspace(1.,0.,180)
        if len(parts):parts.append(np.zeros(round(.23*22050)))
        parts.append(s)
    data=np.concatenate(parts)
    fn=folder/f'{i:02}.wav'
    with wave.open(str(fn),'wb') as w:
        w.setnchannels(1);w.setframerate(22050);w.setsampwidth(2)
        w.writeframes((data.clip(-.992,.992)*32767).astype('<i2').tobytes())
    print(fn.name,round(len(data)/22050,2),flush=True)
