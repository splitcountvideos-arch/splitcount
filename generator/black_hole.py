"""Black hole: 6 color balls bounce in a circle, a black hole sits in the middle and pulls gently.
Any ball that touches it is swallowed and the hole grows. Last color left wins.
Short 8-12 s, loop ending (everything fades back to the start).
Usage: python3 generator/black_hole.py OUT.mp4 SEED [--dry]   (--dry: print timings for seed search)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,930,420; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','560')); RB=float(os.environ.get('RB','44'))
BH0=float(os.environ.get('BH0','40')); GROW=float(os.environ.get('GROW','12')); TGROW=float(os.environ.get('TGROW','18'))
PULL=float(os.environ.get('PULL','0')); MAXT=13
NAMES=["RED","BLUE","GREEN","YELLOW","PURPLE","ORANGE"]
COLS=[(240,60,70),(60,130,255),(60,210,100),(250,215,50),(170,90,240),(255,140,40)]
N=6; rng=np.random.default_rng(SEED)
pts=[]
while len(pts)<N:
    ang=2*np.pi*len(pts)/N+rng.uniform(-0.25,0.25); rr=rng.uniform(R*0.55,R-RB-12)
    pts.append(np.array([CX+np.cos(ang)*rr,CY+np.sin(ang)*rr]))
START=np.array(pts); pos=START.copy()
rel=START-[CX,CY]; tang=np.stack([-rel[:,1],rel[:,0]],1)/np.linalg.norm(rel,axis=1,keepdims=True)
rad=rel/np.linalg.norm(rel,axis=1,keepdims=True); mix=rng.uniform(-0.5,0.5,(N,1))
vel=tang*np.sign(rng.uniform(-1,1,(N,1)))+rad*mix; vel=vel/np.linalg.norm(vel,axis=1,keepdims=True)*SPEED
alive=np.ones(N,bool); eaten_t=np.full(N,-9.0); eaten_p=np.zeros((N,2)); order=[]
bh=BH0; sr=44100; audio=np.zeros(sr*(MAXT+6))
def tone(t,f,L,amp,dec,slide=0):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    ph=2*np.pi*np.cumsum(f*np.exp(-slide*tt))/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(ph)*np.exp(-tt*dec)*amp
last_bounce=np.full(N,-9.0)
done=None; winner=None; fr=0; END_HOLD=float(os.environ.get('HOLD','1.5')); FADE=0.5; close=0
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(90,90,110),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
    # star field
    srng=np.random.default_rng(1); STARS=[(srng.uniform(0,W),srng.uniform(0,H),srng.uniform(1,2.5),srng.integers(60,140)) for _ in range(120)]
while True:
    t=fr/FPS
    if done is not None and t>done+END_HOLD+FADE: break
    if t>MAXT: break
    if done is None:
        h=dt/SUB
        for _ in range(SUB):
            bh+=TGROW*h
            for i in range(N):
                if not alive[i]: continue
                d=np.array([CX,CY])-pos[i]; dist=np.hypot(*d)
                vel[i]+=d/dist*PULL*(bh/BH0)**2*h
            pos[alive]+=vel[alive]*h
            idx=np.where(alive)[0]
            for a_ in range(len(idx)):
                for b_ in range(a_+1,len(idx)):
                    i,j=idx[a_],idx[b_]; d=pos[j]-pos[i]; dist=np.hypot(*d)
                    if dist<2*RB and dist>1e-6:
                        n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            vel[i]+=vr*n; vel[j]-=vr*n
                            if t-last_bounce[i]>0.08: last_bounce[i]=t; tone(t,330+40*i,0.07,0.05,40)
            for i in idx:
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0: vel[i]-=2*vn*n
                    if t-last_bounce[i]>0.08: last_bounce[i]=t; tone(t,440+60*i,0.06,0.06,45)
                elif dist<bh+RB*0.55:
                    alive[i]=False; eaten_t[i]=t; eaten_p[i]=pos[i].copy(); order.append(i); bh+=GROW
                    tone(t,520,0.6,0.30,4,slide=3.0)
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
            if done is None and alive.sum()==1:
                done=t; winner=int(np.where(alive)[0][0])
                for k,f in enumerate([523,659,784,1047]): tone(t+0.08*k,f,0.5,0.22,4)
                break
        if alive.sum()==2 and done is None:
            idx=np.where(alive)[0]; close=max(close,0) ;
    if not DRY:
        img=Image.new("RGB",(W,H),(8,8,16)); dr=ImageDraw.Draw(img)
        for (sx,sy,ss,sb) in STARS: dr.ellipse([sx-ss,sy-ss,sx+ss,sy+ss],fill=(sb,sb,sb+20))
        fade=0.0
        if done is not None and t>done+END_HOLD: fade=min(1,(t-done-END_HOLD)/FADE)
        dr.ellipse([CX-R-7,CY-R-7,CX+R+7,CY+R+7],outline=(230,230,240),width=7)
        # black hole: glow rings + black core
        b=bh*(1-fade)+BH0*fade
        for k in range(6,0,-1):
            g=b+k*9; c=int(40+20*(6-k))
            dr.ellipse([CX-g,CY-g,CX+g,CY+g],fill=(c,int(c*0.45),int(c*1.1)))
        dr.ellipse([CX-b,CY-b,CX+b,CY+b],fill=(0,0,0),outline=(200,120,255),width=4)
        for i in range(N):
            if fade>0:
                p=pos[i] if alive[i] else np.array([CX,CY]); p=p*(1-fade)+START[i]*fade; r=RB*(fade if not alive[i] else 1)
                if r<2: continue
                dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=COLS[i]); continue
            if alive[i]:
                p=pos[i]; r=RB
                ol=(255,255,255) if (done is not None and i==winner) else None
                dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=COLS[i],outline=ol,width=7)
            else:
                age=t-eaten_t[i]
                if age<0.35:
                    k=age/0.35; ang=k*4.0
                    off=(eaten_p[i]-[CX,CY])*(1-k); c,s=np.cos(ang),np.sin(ang)
                    p=np.array([CX+off[0]*c-off[1]*s,CY+off[0]*s+off[1]*c]); r=RB*(1-k)
                    dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=COLS[i])
        text(dr,175,"The black hole eats every ball it touches",56,(255,255,255))
        text(dr,255,"Which color survives?",64,(255,210,60))
        # alive row
        y=375; xs=np.linspace(170,W-170,N)
        for i in range(N):
            on=alive[i] or fade>0.5
            r=30
            dr.ellipse([xs[i]-r,y-r,xs[i]+r,y+r],fill=COLS[i] if on else (45,45,55),outline=(255,255,255) if (done is not None and i==winner and fade==0) else None,width=5)
            if not on:
                dr.line([xs[i]-22,y-22,xs[i]+22,y+22],fill=(230,60,60),width=7); dr.line([xs[i]-22,y+22,xs[i]+22,y-22],fill=(230,60,60),width=7)
        if done is not None and t-done>0.2 and fade<0.35:
            text(dr,1430,f"{NAMES[winner]} SURVIVES!",100,COLS[winner],bg=True)
        elif done is None or fade>0:
            text(dr,1430,"Pick your color in the comments!",50,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],
      "eaten_at",[round(eaten_t[i],2) for i in order],"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
