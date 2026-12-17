"""Laser sweep: 8 country balls bounce in a circle, a laser arm spins from the center (and speeds up).
Any ball the laser touches pops. Last country left wins.
Short 8-12 s, loop ending (balls + laser fade back to the start).
Usage: OMEGA=1.6 ACC=0.35 python3 generator/laser_sweep.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,930,410; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','520')); RB=float(os.environ.get('RB','40'))
OMEGA=float(os.environ.get('OMEGA','1.6')); ACC=float(os.environ.get('ACC','0.35'))
ARMS=int(os.environ.get('ARMS','2')); HUB=34; MAXT=13
P=float(os.environ.get('P','1.0')); T0=float(os.environ.get('T0','0.5')); WIN=0.12
def firing(t): return t>=T0 and ((t-T0)%P)<WIN
NAMES=["USA","BRA","TUR","GER","IND","JPN","FRA","ARG"]
COLS=[(50,100,230),(40,170,80),(230,40,50),(250,205,40),(255,150,40),(240,240,240),(30,60,170),(120,190,240)]
TXT=[(255,255,255),(255,230,60),(255,255,255),(20,20,20),(255,255,255),(220,30,50),(255,255,255),(255,255,255)]
N=8; rng=np.random.default_rng(SEED)
LA0=rng.uniform(0,2*np.pi)
pts=[]
while len(pts)<N:
    ang=2*np.pi*len(pts)/N+np.pi/N+rng.uniform(-0.2,0.2); rr=rng.uniform(R*0.4,R-RB-15)
    pts.append(np.array([CX+np.cos(ang)*rr,CY+np.sin(ang)*rr]))
START=np.array(pts); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
alive=np.ones(N,bool); pop_t=np.full(N,-9.0); pop_p=np.zeros((N,2)); order=[]
sr=44100; audio=np.zeros(sr*(MAXT+6)); last=np.full(N,-9.0)
def tone(t,f,L,amp,dec,slide=0.0):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    ph=2*np.pi*np.cumsum(f*np.exp(-slide*tt))/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(ph)*np.exp(-tt*dec)*amp
def noise(t,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.random.default_rng(st).uniform(-1,1,m)*np.exp(-tt*dec)*amp
# laser hum
hum_t=np.arange(len(audio))/sr; audio+=np.sin(2*np.pi*110*hum_t)*0.025+np.sin(2*np.pi*220*hum_t)*0.012
la=LA0; om=OMEGA
done=None; winner=None; fr=0; HOLD=float(os.environ.get('HOLD','1.5')); FADE=0.5
def seg_dist(p,ang):
    u=np.array([np.cos(ang),np.sin(ang)]); d=p-[CX,CY]; s=np.clip(d@u,0,R); return np.hypot(*(d-u*s))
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
    prng=np.random.default_rng(5); SPARK=prng.uniform(0,2*np.pi,(N,14)); SPV=prng.uniform(120,380,(N,14))
la_end=None
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    h=dt/SUB
    for _ in range(SUB):
        if done is None or t<done+HOLD:
            om+=ACC*h if done is None else 0; la+=om*h
        if done is not None: continue
        if firing(t) and not firing(t-dt) and _==0: tone(t,180,0.25,0.25,9,slide=1.5); noise(t,0.12,0.15,30)
        pos[alive]+=vel[alive]*h
        idx=np.where(alive)[0]
        for a_ in range(len(idx)):
            for b_ in range(a_+1,len(idx)):
                i,j=idx[a_],idx[b_]; d=pos[j]-pos[i]; dist=np.hypot(*d)
                if 1e-6<dist<2*RB:
                    n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                    vr=(vel[j]-vel[i])@n
                    if vr<0:
                        vel[i]+=vr*n; vel[j]-=vr*n
                        if t-last[i]>0.08: last[i]=t; tone(t,330+30*i,0.07,0.05,40)
        for i in idx:
            d=pos[i]-[CX,CY]; dist=np.hypot(*d)
            if dist>R-RB:
                n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                if vn>0: vel[i]-=2*vn*n
                if t-last[i]>0.08: last[i]=t; tone(t,440+50*i,0.06,0.06,45)
            elif dist<HUB+RB:
                n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(HUB+RB)
                if vn<0: vel[i]-=2*vn*n
            if firing(t) and any(seg_dist(pos[i],la+2*np.pi*k/ARMS)<RB*0.8 for k in range(ARMS)):
                alive[i]=False; pop_t[i]=t; pop_p[i]=pos[i].copy(); order.append(i)
                noise(t,0.25,0.35,18); tone(t,900,0.3,0.18,10,slide=4)
        sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
        if alive.sum()==1:
            done=t; winner=int(np.where(alive)[0][0])
            for k,f in enumerate([523,659,784,1047]): tone(t+0.08*k,f,0.5,0.22,4)
    if not DRY:
        img=Image.new("RGB",(W,H),(10,8,18)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+HOLD:
            fade=min(1,(t-done-HOLD)/FADE)
            if la_end is None: la_end=la
        dr.ellipse([CX-R-7,CY-R-7,CX+R+7,CY+R+7],outline=(230,230,240),width=7)
        # balls
        for i in range(N):
            if fade>0:
                p=(pos[i] if alive[i] else START[i])*(1-fade)+START[i]*fade; r=RB*(1 if alive[i] else fade)
                if r<2: continue
                dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=COLS[i])
                if r>RB*0.7: dr.text((p[0],p[1]),NAMES[i],font=font(int(r*0.62)),anchor="mm",fill=TXT[i])
                continue
            if alive[i]:
                p=pos[i]; ol=(255,255,255) if (done is not None and i==winner) else (20,20,30)
                dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=COLS[i],outline=ol,width=7 if ol[0]==255 else 3)
                dr.text((p[0],p[1]),NAMES[i],font=font(25),anchor="mm",fill=TXT[i])
            else:
                age=t-pop_t[i]
                if age<0.45:
                    k=age/0.45
                    for s in range(14):
                        q=pop_p[i]+np.array([np.cos(SPARK[i,s]),np.sin(SPARK[i,s])])*SPV[i,s]*age; rr=9*(1-k)+1
                        dr.ellipse([q[0]-rr,q[1]-rr,q[0]+rr,q[1]+rr],fill=COLS[i])
                    rr=RB*(1+k*0.8); c=int(255*(1-k))
                    dr.ellipse([pop_p[i][0]-rr,pop_p[i][1]-rr,pop_p[i][0]+rr,pop_p[i][1]+rr],outline=(255,c,c),width=4)
                    if age<0.4: text(dr,pop_p[i][1]-RB-30,NAMES[i]+" OUT",34,(255,90,90),x=float(np.clip(pop_p[i][0],140,W-140)))
        # laser
        ang=la if fade==0 else la_end*(1-fade)+(LA0+np.ceil((la_end-LA0)/(2*np.pi/ARMS))*2*np.pi/ARMS)*fade
        for k in range(ARMS):
            u=np.array([np.cos(ang+2*np.pi*k/ARMS),np.sin(ang+2*np.pi*k/ARMS)]); e=[CX+u[0]*R,CY+u[1]*R]
            fire=done is None and firing(t)
            for wdt,col in ([(44,(90,0,20)),(28,(200,20,40)),(14,(255,80,90)),(5,(255,240,240))] if fire else [(6,(110,30,40)),(2,(200,70,80))]):
                dr.line([CX,CY,e[0],e[1]],fill=col,width=wdt)
        dr.ellipse([CX-HUB,CY-HUB,CX+HUB,CY+HUB],fill=(40,40,55),outline=(255,80,90),width=5)
        if done is None and t>=T0:
            ph=((t-T0)%P)/P; dr.arc([CX-HUB+8,CY-HUB+8,CX+HUB-8,CY+HUB-8],-90,-90+360*ph,fill=(255,200,200),width=6)
        text(dr,175,"The laser fires every second",56,(255,255,255))
        text(dr,255,"Which country survives?",64,(255,210,60))
        y=372; xs=np.linspace(130,W-130,N)
        for i in range(N):
            on=alive[i] or fade>0.5; r=34
            dr.ellipse([xs[i]-r,y-r,xs[i]+r,y+r],fill=COLS[i] if on else (45,45,55),outline=(255,255,255) if (done is not None and i==winner and fade==0) else None,width=5)
            dr.text((xs[i],y),NAMES[i],font=font(20),anchor="mm",fill=TXT[i] if on else (110,110,120))
            if not on:
                dr.line([xs[i]-22,y-22,xs[i]+22,y+22],fill=(230,60,60),width=7); dr.line([xs[i]-22,y+22,xs[i]+22,y-22],fill=(230,60,60),width=7)
        if done is not None and t-done>0.15 and fade<0.35:
            text(dr,1430,f"{NAMES[winner]} SURVIVES!",100,COLS[winner] if NAMES[winner] not in("FRA",) else (120,160,255),bg=True)
        else:
            text(dr,1430,"Pick your country in the comments!",48,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],
      "pops",[(NAMES[i],round(pop_t[i],2)) for i in order],"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=audio[:int(fr/FPS*sr)]; a=np.clip(a/max(1e-9,np.percentile(np.abs(a),99.9))*0.85,-0.98,0.98)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
