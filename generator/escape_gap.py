"""Escape the gap: 6 country balls bounce inside a spinning circle with one gap.
First ball through the gap wins. Short 8-12 s, loop ending (balls fade back to start).
Usage: GAP=26 OMEGA=1.6 python3 generator/escape_gap.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','620')); RB=float(os.environ.get('RB','42'))
GAP=np.radians(float(os.environ.get('GAP','26'))); OMEGA=float(os.environ.get('OMEGA','1.6')); MAXT=13
NAMES=["USA","BRA","TUR","GER","IND","JPN"]
COLS=[(50,100,230),(40,170,80),(230,40,50),(250,205,40),(255,150,40),(240,240,240)]
TXT=[(255,255,255),(255,230,60),(255,255,255),(20,20,20),(255,255,255),(220,30,50)]
N=6; rng=np.random.default_rng(SEED)
ang0=2*np.pi*np.arange(N)/N+rng.uniform(-0.3,0.3,N); rr=rng.uniform(80,R-RB-30,N)
START=np.stack([CX+np.cos(ang0)*rr,CY+np.sin(ang0)*rr],1); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
inside=np.ones(N,bool); passing=np.zeros(N,bool); gap_a=rng.uniform(0,2*np.pi)
sr=44100; audio=np.zeros(sr*(MAXT+6)); last=np.full(N,-9.0)
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
def angdiff(x,y): return (x-y+np.pi)%(2*np.pi)-np.pi
MARG=np.arcsin(RB/R)*0.9
done=None; winner=None; fr=0; HOLD=1.6; FADE=0.5; near=0
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(90,90,110),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
gap0=gap_a
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    if done is not None and winner is not None:
        pos[winner]+=vel[winner]*dt; vel[winner]*=0.9
    if done is None:
        h=dt/SUB
        for _ in range(SUB):
            gap_a+=OMEGA*h
            pos+=vel*h
            for i in range(N):
                for j in range(i+1,N):
                    d=pos[j]-pos[i]; dist=np.hypot(*d)
                    if dist<2*RB and dist>1e-6:
                        n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            vel[i]+=vr*n; vel[j]-=vr*n
                            if t-last[i]>0.08: last[i]=t; tone(t,300+35*i,0.06,0.05,45)
            for i in range(N):
                d=pos[i]-[CX,CY]; dist=np.hypot(*d); th=np.arctan2(d[1],d[0])
                ad=abs(angdiff(th,gap_a))
                if ad<GAP/2+0.25 and dist>R-RB*2.5: near=max(near,1)
                if dist>R-RB and not passing[i]:
                    if ad<GAP/2-MARG: passing[i]=True
                    else:
                        n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                        if vn>0: vel[i]-=2*vn*n
                        if t-last[i]>0.08: last[i]=t; tone(t,440+55*i,0.06,0.07,40)
                if passing[i] and dist>R+RB*0.2 and done is None:
                    done=t; winner=i
                    for k,f in enumerate([523,659,784,1047]): tone(t+0.08*k,f,0.5,0.22,4)
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
            if done is not None: break
    if not DRY:
        img=Image.new("RGB",(W,H),(14,14,24)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+HOLD: fade=min(1,(t-done-HOLD)/FADE)
        ga=gap_a*(1-fade)+(gap0+2*np.pi*round((gap_a-gap0)/(2*np.pi)))*fade if fade>0 else gap_a
        # ring as arc excluding the gap
        st=np.degrees(ga+GAP/2); en=np.degrees(ga-GAP/2+2*np.pi)
        dr.arc([CX-R-8,CY-R-8,CX+R+8,CY+R+8],st,en,fill=(235,235,245),width=14)
        for s in (-1,1):
            e=ga+s*GAP/2; dr.ellipse([CX+np.cos(e)*(R+1)-9,CY+np.sin(e)*(R+1)-9,CX+np.cos(e)*(R+1)+9,CY+np.sin(e)*(R+1)+9],fill=(255,80,80))
        for i in range(N):
            p=pos[i]*(1-fade)+START[i]*fade
            ol=(255,255,255) if (done is not None and i==winner and fade==0) else (30,30,40)
            dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=COLS[i],outline=ol,width=6 if ol[0]==255 else 3)
            if i==5: dr.ellipse([p[0]-14,p[1]-14,p[0]+14,p[1]+14],fill=(220,30,50))
            else: dr.text((p[0],p[1]),NAMES[i],font=font(26),anchor="mm",fill=TXT[i])
        text(dr,180,"Only ONE gap. It keeps spinning.",56,(255,255,255))
        text(dr,265,"Which country escapes first?",66,(255,210,60))
        if done is not None and t-done>0.15 and fade<0.35:
            text(dr,1420,f"{NAMES[winner]} ESCAPES FIRST!",96,COLS[winner] if winner!=5 else (255,255,255),bg=True)
        else:
            text(dr,1420,"Pick your country in the comments!",48,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
