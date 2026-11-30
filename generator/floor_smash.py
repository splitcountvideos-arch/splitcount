"""Floor smash: a ball bounces on a floor; every bounce cracks it. When the floor breaks the ball
falls to the next (stronger) floor. Can it smash through all 10 floors (before 1:00)?
Usage: G=4500 HOP=260 HPS=1,1,1,2,2,2,2,3,3,3 CRIT=0.12 python3 generator/floor_smash.py OUT.mp4 SEED [--long] [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=8; MAXDUR=100; BR=30.0
G=float(os.environ.get('G','4500')); HOP=float(os.environ.get('HOP','260')); CRIT=float(os.environ.get('CRIT','0.12'))
HPS=[int(x) for x in os.environ.get('HPS','1,1,1,2,2,2,2,3,3,3').split(',')]; NF=len(HPS)
MATS=[("GLASS",(170,220,240)),("WOOD",(170,115,65)),("ICE",(150,200,255)),("BRICK",(190,80,60)),("STONE",(150,150,140)),
      ("CONCRETE",(185,185,175)),("IRON",(120,110,105)),("STEEL",(175,190,205)),("TITANIUM",(200,205,215)),("DIAMOND",(140,255,250))]
MATS=(MATS*3)[:NF]
FS=560; ST=64; X0,X1=150,930            # floor spacing, slab thickness, shaft walls
VB=np.sqrt(2*G*HOP)                      # bounce speed
rng=np.random.default_rng(SEED); rv=np.random.default_rng(SEED+999)
pos=np.array([rng.uniform(380,700),-HOP]); vel=np.array([rng.choice([-1,1])*rng.uniform(180,300),0.0])
hp=list(HPS); cur=0; hits=0; cracks=[[] for _ in range(NF)]; debris=[]; parts=[]; flash=[]; done=None; fr=0
cam=0.0; shake_t=-9
sr=44100; audio=np.zeros(sr*(MAXDUR+6))
def tone(t,f,L,a,decay):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
def noise(t,L,a,decay,low=0):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio):
        audio[st:st+m]+=rng.normal(0,1,m)*np.exp(-tt*decay)*a
        if low: audio[st:st+m]+=np.sin(2*np.pi*(low-low*0.5*tt/L)*tt)*np.exp(-tt*decay*0.5)*a*1.4
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(80,80,100),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
def BW(n): return "bounce" if n==1 else "bounces"
def add_crack(k,x,strength):
    y0=k*FS
    for _ in range(2+strength):
        pts=[(x,y0)]; cx,cy=x,y0; dx=rng.choice([-1,1])
        for _ in range(rng.integers(4,8)):
            cx+=dx*rng.uniform(15,55); cy=min(y0+ST-4,max(y0+2,cy+rng.uniform(-6,22)))
            pts.append((min(X1-4,max(X0+4,cx)),cy))
        cracks[k].append(pts)
def smash(t,k):
    y0=k*FS; n=14
    for i in range(n):
        xa=X0+(X1-X0)*i/n; w=(X1-X0)/n
        debris.append([xa+w/2,y0+ST/2,rng.uniform(-260,260),rng.uniform(-200,250),t,w*rng.uniform(0.6,1),ST*rng.uniform(0.5,1),MATS[k][1],rng.uniform(-6,6)])
    for _ in range(60):
        a=rng.uniform(0,2*np.pi); sp=rng.uniform(100,600)
        parts.append([pos[0],y0,np.cos(a)*sp,np.sin(a)*sp,t,MATS[k][1],rng.uniform(4,10)])
while True:
    t=fr/FPS
    if done is not None and t>done+(4.5 if LONG else 3.3): break
    if t>MAXDUR-1: break
    for _ in range(SUB):
        h=dt/SUB; vel[1]+=G*h; pos+=vel*h
        if pos[0]<X0+BR: pos[0]=X0+BR; vel[0]=abs(vel[0])
        if pos[0]>X1-BR: pos[0]=X1-BR; vel[0]=-abs(vel[0])
        if cur<NF and vel[1]>0 and pos[1]+BR>=cur*FS:
            pos[1]=cur*FS-BR; vel[1]=-VB; vel[0]=np.clip(vel[0]+rng.normal(0,90),-380,380)
            if abs(vel[0])<120: vel[0]=120*np.sign(vel[0] or 1)
            dmg=2 if rng.random()<CRIT else 1; hits+=1; hp[cur]-=dmg
            add_crack(cur,pos[0],dmg); shake_t=t
            tone(t,140+25*cur,0.18,0.35,18); noise(t,0.15,0.12*dmg,30)
            if dmg==2: flash.append((t,"CRITICAL HIT!",(255,200,80))); tone(t,660,0.3,0.15,8)
            if hp[cur]<=0:
                smash(t,cur); noise(t,1.0,0.45,5,low=90); vel[1]=VB*0.35
                flash.append((t,f"{MATS[cur][0]} SMASHED!",MATS[cur][1])); cur+=1
                if cur==NF:
                    done=t; flash.append((t,"ALL FLOORS DOWN!",(255,255,255))); noise(t,2.2,0.5,2.5,low=60)
        if cur==NF and pos[1]>(NF-1)*FS+700: vel[1]=min(vel[1],0); pos[1]=(NF-1)*FS+700; vel[:]=0
    tgt=min(cur,NF-1)*FS if done is None else (NF-1)*FS+250
    cam+=(tgt-cam)*min(1,dt*8)
    if not DRY:
        shk=int(14*max(0,1-(t-shake_t)/0.25)) if done is None else int(24*max(0,1-(t-done)/0.8))
        ox,oy=(int(rv.integers(-shk,shk+1)),int(rv.integers(-shk,shk+1))) if shk else (0,0)
        sy=lambda wy: wy-cam+1180+oy
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        if done is not None and t-done<0.2: img.paste((70,70,90),[0,0,W,H])
        dr.rectangle([X0-14+ox,480,X0+ox,1360],fill=(55,55,75)); dr.rectangle([X1+ox,480,X1+14+ox,1360],fill=(55,55,75))
        for k in range(NF):
            y=sy(k*FS)
            if y<470-ST or y>1360: continue
            col=MATS[k][1]
            if k<cur:   # broken stubs at the walls
                dr.rectangle([X0+ox,y,X0+40+ox,y+ST],fill=tuple(c//2 for c in col)); dr.rectangle([X1-40+ox,y,X1+ox,y+ST],fill=tuple(c//2 for c in col))
                continue
            f=hp[k]/HPS[k]; c2=tuple(int(c*(0.55+0.45*f)) for c in col)
            dr.rectangle([X0+ox,y,X1+ox,y+ST],fill=c2,outline=tuple(min(255,c+40) for c in col),width=3)
            for pts in cracks[k]: dr.line([(px+ox,sy(py)) for px,py in pts],fill=(20,20,28),width=5)
            lab=f"{MATS[k][0]}  {max(0,hp[k])}/{HPS[k]}"
            text(dr,y+ST/2,lab,30,(240,240,250),maxw=600,bg=True)
            dr.text((X1+26+ox,y+ST/2),f"{NF-k}",font=font(34),anchor="lm",fill=(130,130,160))
        for d in debris:
            age=t-d[4]
            if age<2.5:
                x=d[0]+d[2]*age; y=d[1]+d[3]*age+0.5*G*0.5*age*age; w,hh=d[5]/2,d[6]/2
                ys=sy(y)
                if 470<ys<1370: dr.rectangle([x-w+ox,ys-hh,x+w+ox,ys+hh],fill=d[7])
        for p in parts:
            age=t-p[4]
            if 0<=age<1.0:
                x,y=p[0]+p[2]*age,p[1]+p[3]*age+400*age*age; s=p[6]*(1-age); ys=sy(y)
                if 480<ys<1360: dr.ellipse([x-s+ox,ys-s,x+s+ox,ys+s],fill=p[5])
        bx,by=pos[0]+ox,sy(pos[1])
        if 470<by<1380: dr.ellipse([bx-BR,by-BR,bx+BR,by+BR],fill=(255,255,255))
        text(dr,180,"Every bounce cracks the floor",62,(255,255,255))
        text(dr,255,f"{NF} floors before 1:00?" if LONG else f"Can it smash all {NF} floors?",54,(255,210,60))
        text(dr,355,f"{cur} / {NF} floors",96,(255,255,255) if done is None else (120,255,150))
        bx0,bx1,byy=140,940,435; seg=(bx1-bx0)/NF
        for k in range(NF):
            dr.rounded_rectangle([bx0+k*seg+3,byy-9,bx0+(k+1)*seg-3,byy+9],radius=6,fill=MATS[k][1] if k<cur else (40,40,55))
        tt=t if done is None else done
        if done is not None and t-done>1.0:
            text(dr,800,f"ALL {NF} FLOORS!",110,(255,255,255),bg=True)
            text(dr,940,f"{hits} bounces · {int(tt//60)}:{tt%60:05.2f}",54,(255,210,60),bg=True)
            if LONG: text(dr,1060,"BEFORE 1:00!" if tt<60 else "MISSED 1:00!",64,(120,255,150) if tt<60 else (255,120,90),bg=True)
        fl=[(ft,s,c) for ft,s,c in flash if 0<=t-ft<1.2]
        if fl: text(dr,1405,fl[-1][1],80,fl[-1][2])
        else:
            l1,l2=(("How many bounces will it take?","Guess in the comments!") if done is None else ("Did you guess right?","Tell us in the comments!"))
            text(dr,1385,l1,50,(200,200,220)); text(dr,1445,l2,50,(200,200,220))
        m_,s_=divmod(tt,60)
        if LONG:
            cl=(120,220,140) if tt<45 else ((255,210,60) if tt<60 else (255,120,90))
            text(dr,1505,f"{int(m_)}:{s_:05.2f}  /  1:00   ·   {hits} {BW(hits)}",46,cl)
        else: text(dr,1505,f"{int(m_)}:{s_:05.2f}   ·   {hits} {BW(hits)}",46,(120,220,140))
        ff.stdin.write(img.tobytes())
    if DRY and fr%(15*FPS)==0: print(' t',round(t),'floor',cur)
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,2),"dur",round(fr/FPS,1),"hits",hits)
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
