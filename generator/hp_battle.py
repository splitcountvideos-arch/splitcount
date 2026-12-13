"""HP battle: 6 color balls, 10 HP each, every WALL hit = -1 HP. 0 HP = pop.
Ball-ball hits cost nothing. Last color alive wins. Short 8-12 s, loop ending.
Usage: SPEED=760 HP=10 python3 generator/hp_battle.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','760')); RB=float(os.environ.get('RB','52')); HP0=int(os.environ.get('HP','10'))
NAMES=["RED","BLUE","GREEN","YELLOW","PURPLE","ORANGE"]
COLS=[(230,45,55),(50,110,235),(45,180,85),(250,210,40),(140,75,215),(255,140,35)]
TXT=[(255,255,255),(255,255,255),(255,255,255),(20,20,20),(255,255,255),(20,20,20)]
N=6; rng=np.random.default_rng(SEED)
ang0=2*np.pi*np.arange(N)/N+rng.uniform(-0.25,0.25,N); rr=rng.uniform(R-RB-90,R-RB-10,N)
START=np.stack([CX+np.cos(ang0)*rr,CY+np.sin(ang0)*rr],1); pos=START.copy()
# start moving mostly outward so the first wall hits land inside the first second
a=ang0+rng.uniform(-1.0,1.0,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
hp=np.full(N,HP0); alive=np.ones(N,bool); hits=[]; pops=[]; parts=[]; last=np.full(N,-9.0)
sr=44100; MAXT=15; audio=np.zeros(sr*(MAXT+6))
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
def pop_snd(t):
    st=int(t*sr); m=int(0.5*sr); tt=np.arange(m)/sr
    nz=np.random.default_rng(st).normal(0,1,m); nz=np.convolve(nz,np.ones(12)/12,'same')
    s=(nz*2+np.sin(2*np.pi*(220-150*tt)*tt))*np.exp(-tt*9)*0.3
    if st+m<len(audio): audio[st:st+m]+=s
done=None; fr=0; HOLD=1.5; FADE=0.5; first_hit=None; flips=0; leader=-1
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
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    if done is None:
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
                        if vr<0: vel[i]+=vr*n; vel[j]-=vr*n; tone(t,260,0.05,0.05,50)
            for i in range(N):
                if not alive[i]: continue
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0:
                        vel[i]-=2*vn*n
                        if t-last[i]>0.1 and done is None:
                            last[i]=t; hp[i]-=1; hits.append((t,i,pos[i]+n*RB)); first_hit=first_hit or t
                            tone(t,300+60*hp[i],0.09,0.16,25)
                            if hp[i]<=0:
                                alive[i]=False; vel[i]=0; pops.append((t,NAMES[i])); pop_snd(t)
                                for k in range(36):
                                    aa=rng.uniform(0,2*np.pi); sp=rng.uniform(150,480)
                                    parts.append([pos[i][0],pos[i][1],np.cos(aa)*sp,np.sin(aa)*sp,t,COLS[i]])
                                if alive.sum()==1:
                                    done=t
                                    for k,f in enumerate([523,659,784,1047]): tone(t+0.25+0.08*k,f,0.5,0.22,4)
                                    break
            # mild random steering so balls don't lock into a pattern
            ang=rng.normal(0,0.004,N); c,s=np.cos(ang),np.sin(ang)
            vel=np.stack([vel[:,0]*c-vel[:,1]*s,vel[:,0]*s+vel[:,1]*c],1)
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED*alive[:,None]
            if done is not None: break
        if done is None:
            m=hp*alive; L=int(np.argmax(m))
            if (m==m[L]).sum()==1 and L!=leader:
                if leader>=0: flips+=1
                leader=L
    else:
        w=int(np.flatnonzero(alive)[0]); vel[w]=vel[w] if np.any(vel[w]) else 0; pos[w]+=vel[w]*dt*0; 
    if not DRY:
        img=Image.new("RGB",(W,H),(14,14,24)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+HOLD: fade=min(1,(t-done-HOLD)/FADE)
        flash=any(0<=t-ht<0.08 for ht,_,_ in hits[-8:])
        dr.ellipse([CX-R-8,CY-R-8,CX+R+8,CY+R+8],outline=(255,235,235) if flash else (225,225,240),width=14)
        for p in parts:
            age=t-p[4]
            if 0<=age<0.6 and fade==0:
                x=p[0]+p[2]*age; y=p[1]+p[3]*age; s=10*(1-age/0.6)+2
                dr.ellipse([x-s,y-s,x+s,y+s],fill=p[5])
        for ht,i,hpnt in hits[-30:]:
            age=t-ht
            if 0<=age<0.5 and fade==0:
                dir_=(hpnt-[CX,CY])/R; x,y=hpnt-dir_*(RB*2.3+60*age)
                dr.text((x,y),"-1",font=font(40),anchor="mm",fill=COLS[i])
        for i in range(N):
            if not alive[i] and fade==0: continue
            p=pos[i]*(1-fade)+START[i]*fade
            col=COLS[i]
            if not alive[i]: col=tuple(int(14+(c-14)*fade) for c in col)
            win=done is not None and alive[i] and fade==0
            dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=col,outline=(255,255,255) if win else (30,30,40),width=6 if win else 3)
            if not alive[i] and fade<0.6: continue
            v=HP0 if fade>0.5 else hp[i]
            dr.text((p[0],p[1]),str(v),font=font(46),anchor="mm",fill=TXT[i])
        text(dr,180,"10 HP each · every wall hit = -1",54,(255,255,255))
        text(dr,265,"Which color survives last?",70,(255,210,60))
        # HP bars, inside safe zone below the circle
        if not (done is not None and t-done>0.3 and fade<0.35):
            bw=140; gx=(W-6*bw-5*14)/2
            for i in range(N):
                x0=gx+i*(bw+14); y0=1345
                v=HP0 if fade>0.5 else max(hp[i],0)
                dr.rounded_rectangle([x0,y0,x0+bw,y0+22],radius=8,fill=(40,40,55))
                if v>0: dr.rounded_rectangle([x0,y0,x0+bw*v/HP0,y0+22],radius=8,fill=COLS[i])
            text(dr,1410,f"{int(alive.sum()) if fade<0.5 else N} LEFT",50,(255,120,90))
            text(dr,1475,"Pick your color in the comments!",44,(200,200,220))
        else:
            w=int(np.flatnonzero(alive)[0])
            text(dr,1420,f"{NAMES[w]} SURVIVES! ({hp[w]} HP)",90,COLS[w],bg=True)
        ff.stdin.write(img.tobytes())
    fr+=1
w=int(np.flatnonzero(alive)[0]) if alive.sum()==1 else None
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if w is None else NAMES[w],"winHP",None if w is None else int(hp[w]),"first_hit",first_hit and round(first_hit,2),"flips",flips,"dur",round(fr/FPS,2),"pops",[(round(a,1),b) for a,b in pops])
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as wv: wv.setnchannels(1);wv.setsampwidth(2);wv.setframerate(sr);wv.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
