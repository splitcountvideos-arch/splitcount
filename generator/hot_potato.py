"""Hot potato: 8 country balls bounce in a circle, one carries a ticking BOMB.
Every touch passes the bomb. Every FUSE seconds it explodes and the holder is out.
Last country standing wins. Short 8-12 s, loop ending (everyone fades back to start).
Usage: FUSE=1.3 python3 generator/hot_potato.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','640')); RB=float(os.environ.get('RB','44'))
FUSE=float(os.environ.get('FUSE','1.3')); COOL=0.22; START_T=0.4
NAMES=["USA","BRA","TUR","GER","IND","JPN","ARG","FRA"]
COLS=[(50,100,230),(40,170,80),(230,40,50),(250,205,40),(255,150,40),(240,240,240),(120,195,245),(130,70,210)]
TXT=[(255,255,255),(255,230,60),(255,255,255),(20,20,20),(255,255,255),(220,30,50),(255,255,255),(255,255,255)]
N=8; rng=np.random.default_rng(SEED)
ang0=2*np.pi*np.arange(N)/N+rng.uniform(-0.2,0.2,N); rr=rng.uniform(150,R-RB-30,N)
START=np.stack([CX+np.cos(ang0)*rr,CY+np.sin(ang0)*rr],1); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
alive=np.ones(N,bool); holder=int(rng.integers(N)); h0=holder; lastpass=-9.0
fuse_t=START_T; booms=[]; passes=0; final_passes=0
sr=44100; MAXT=14; audio=np.zeros(sr*(MAXT+6)); lastsnd=np.full(N,-9.0)
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
def boom_snd(t):
    st=int(t*sr); m=int(0.7*sr); tt=np.arange(m)/sr
    nz=np.random.default_rng(st).normal(0,1,m); nz=np.convolve(nz,np.ones(30)/30,'same')
    s=(nz*3+np.sin(2*np.pi*(70-40*tt)*tt))*np.exp(-tt*6)*0.35
    if st+m<len(audio): audio[st:st+m]+=s
done=None; fr=0; HOLD=1.5; FADE=0.5; parts=[]; nexttick=START_T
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
dead_at=np.full(N,-1.0)
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    if done is None:
        # ticking, faster near the end of the fuse
        left=fuse_t+FUSE-t
        if t>=nexttick:
            tone(t,1500,0.03,0.08,80); nexttick=t+(0.25 if left>0.5 else 0.12)
        if t>=fuse_t+FUSE:
            alive[holder]=False; dead_at[holder]=t; vel[holder]=0; booms.append((t,NAMES[holder])); boom_snd(t)
            c=pos[holder].copy(); col=COLS[holder]
            for k in range(40):
                aa=rng.uniform(0,2*np.pi); sp=rng.uniform(200,900)
                parts.append([c[0],c[1],np.cos(aa)*sp,np.sin(aa)*sp,t,col if k%3 else (255,200,60)])
            if alive.sum()==1:
                done=t; holder=-1
                for k,f in enumerate([523,659,784,1047]): tone(t+0.25+0.08*k,f,0.5,0.22,4)
            else:
                idx=np.flatnonzero(alive); holder=int(rng.choice(idx)); fuse_t=t; lastpass=t
                if alive.sum()==2: final_passes=0
        h=dt/SUB
        for _ in range(SUB):
            pos+=vel*h
            for i in range(N):
                if not alive[i]: continue
                for j in range(i+1,N):
                    if not alive[j]: continue
                    d=pos[j]-pos[i]; dist=np.hypot(*d)
                    if dist<2*RB and dist>1e-6:
                        n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            vel[i]+=vr*n; vel[j]-=vr*n
                            if holder in (i,j) and t-lastpass>COOL and done is None:
                                holder=j if holder==i else i; lastpass=t; passes+=1
                                if alive.sum()==2: final_passes+=1
                                tone(t,880,0.12,0.18,18); tone(t+0.05,1320,0.1,0.12,20)
                            elif t-lastsnd[i]>0.08: lastsnd[i]=t; tone(t,300+30*i,0.06,0.05,45)
            for i in range(N):
                if not alive[i]: continue
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0: vel[i]-=2*vn*n
                    if t-lastsnd[i]>0.08: lastsnd[i]=t; tone(t,440+45*i,0.05,0.06,40)
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED*alive[:,None]
    else:
        w=int(np.flatnonzero(alive)[0]); pos[w]+=vel[w]*dt; vel[w]*=0.85
    if not DRY:
        img=Image.new("RGB",(W,H),(14,14,24)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+HOLD: fade=min(1,(t-done-HOLD)/FADE)
        flash=0
        for bt,_ in booms:
            if 0<=t-bt<0.12: flash=1
        dr.ellipse([CX-R-8,CY-R-8,CX+R+8,CY+R+8],outline=(255,120,80) if flash else (235,235,245),width=14)
        for p in parts:
            age=t-p[4]
            if 0<=age<0.6 and fade==0:
                x=p[0]+p[2]*age; y=p[1]+p[3]*age; s=10*(1-age/0.6)+2
                dr.ellipse([x-s,y-s,x+s,y+s],fill=p[5])
        for i in range(N):
            if not alive[i] and fade==0: continue
            p=pos[i]*(1-fade)+START[i]*fade
            col=COLS[i]
            if not alive[i]: col=tuple(int(14+(c-14)*fade) for c in col)
            win=done is not None and alive[i] and fade==0
            dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=col,outline=(255,255,255) if win else (30,30,40),width=6 if win else 3)
            if not alive[i] and fade<0.6: continue
            if i==5: dr.ellipse([p[0]-14,p[1]-14,p[0]+14,p[1]+14],fill=(220,30,50))
            else: dr.text((p[0],p[1]),NAMES[i],font=font(24),anchor="mm",fill=TXT[i])
        hb=holder if done is None else (h0 if fade>0.5 else -1)
        if hb>=0:
            p=pos[hb]*(1-fade)+START[hb]*fade if done is not None else pos[hb]
            left=max(0,fuse_t+FUSE-t)/FUSE if done is None else 1
            # countdown ring around holder
            dr.arc([p[0]-RB-12,p[1]-RB-12,p[0]+RB+12,p[1]+RB+12],-90,-90+360*left,fill=(255,60,40),width=8)
            bx,by=p[0]+RB*0.7,p[1]-RB*0.9
            dr.line([bx+10,by-14,bx+22,by-28],fill=(200,170,120),width=5)
            sc=8+4*(fr%4<2); dr.ellipse([bx+22-sc,by-28-sc,bx+22+sc,by-28+sc],fill=(255,220,60))
            dr.ellipse([bx-22,by-22,bx+22,by+22],fill=(20,20,20),outline=(255,60,40),width=3)
        text(dr,180,"Every touch passes the BOMB",58,(255,255,255))
        text(dr,265,"Which country survives?",70,(255,210,60))
        if done is not None and t-done>0.3 and fade<0.35:
            w=int(np.flatnonzero(alive)[0])
            text(dr,1420,f"{NAMES[w]} SURVIVES!",100,COLS[w] if w!=5 else (255,255,255),bg=True)
        else:
            text(dr,1395,f"{int(alive.sum()) if fade<0.5 else N} LEFT",54,(255,120,90))
            text(dr,1470,"Pick your country in the comments!",44,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
w=int(np.flatnonzero(alive)[0]) if alive.sum()==1 else None
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if w is None else NAMES[w],"passes",passes,"final_passes",final_passes,"dur",round(fr/FPS,2),"order",[b[1] for b in booms])
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as wv: wv.setnchannels(1);wv.setsampwidth(2);wv.setframerate(sr);wv.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
