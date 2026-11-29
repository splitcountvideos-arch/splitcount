"""Sound barrier: one ball bounces in a circle and gets R% faster on every bounce.
When does it break the sound barrier (1,235 km/h)? Sonic boom at Mach 1.
Usage: V0=10 RATE=1.10 python3 generator/sound_barrier.py OUT.mp4 SEED [--long] [--dry]"""
import numpy as np, subprocess, wave, sys, os, colorsys
OUT=sys.argv[1]; SEED=int(sys.argv[2]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=8; MAXDUR=100; BR=22.0
V0=float(os.environ.get('V0','10')); RATE=float(os.environ.get('RATE','1.10')); MACH=1235.0
rng=np.random.default_rng(SEED)
PXA,PXB=float(os.environ.get('PXA','420')),float(os.environ.get('PXB','0'))
def px(k): return PXA+PXB*(k/MACH)**0.5 if PXB>0 else 420+2900*(1-np.exp(-k/420))          # screen speed (px/s) for a km/h value
a0=rng.uniform(0,2*np.pi); pos=np.array([CX,CY-120.0]); d0=np.array([np.cos(a0),np.sin(a0)])
kmh=V0; vel=d0*px(kmh)
sr=44100; audio=np.zeros(sr*(MAXDUR+6))
def tone(t,f,L,a,decay):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
def boom(t):
    st=int(t*sr); m=int(2.5*sr); tt=np.arange(m)/sr
    audio[st:st+m]+=rng.normal(0,1,m)*np.exp(-tt*3.5)*0.5+np.sin(2*np.pi*(70-30*tt)*tt)*np.exp(-tt*1.5)*0.7
MILES=[(20,"RUNNING SPEED",(150,230,255)),(30,"FASTER THAN A BIKE",(150,230,255)),(100,"CHEETAH SPEED",(150,230,255)),(130,"HIGHWAY SPEED",(150,230,255)),(350,"FASTER THAN AN F1 CAR",(255,200,80)),
       (600,"BULLET TRAIN SPEED",(255,170,60)),(900,"JET PLANE SPEED",(255,120,60))]
mi=0; parts=[]; flash=[]; done=None; fr=0; nb=0; trail=[]; rings=[]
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
def burst(t,x,y,col,k=90,sp1=420):
    for _ in range(k):
        a=rng.uniform(0,2*np.pi); sp=rng.uniform(80,sp1)
        parts.append([x,y,np.cos(a)*sp,np.sin(a)*sp,t,col,rng.uniform(4,11)])
def heat(k):  # blue -> yellow -> red -> white-hot
    f=min(1,k/MACH); c=colorsys.hsv_to_rgb(0.58-0.58*f,0.85-0.35*max(0,f-0.85)/0.15,1.0)
    return tuple(int(x*255) for x in c)
hum_ph=0.0
while True:
    t=fr/FPS
    if done is not None and t>done+(4.5 if LONG else 3.3): break
    if t>MAXDUR-1: break
    for _ in range(SUB):
        h=dt/SUB; pos+=vel*h
        d=pos-[CX,CY]; dist=np.linalg.norm(d)
        if dist>R-BR:
            nrm=d/dist; pos[:]=[CX,CY]+nrm*(R-BR); vn=vel@nrm
            if vn>0:
                vel-=2*vn*nrm
                ang=np.arctan2(vel[1],vel[0])+rng.normal(0,0.18);
                if done is None:
                    nb+=1; kmh=min(kmh*RATE,MACH*1.02)
                    tone(t,300*(1+kmh/MACH*3),0.12,0.15,20)
                    burst(t,pos[0],pos[1],heat(kmh),10,200)
                    while mi<len(MILES) and kmh>=MILES[mi][0]:
                        flash.append((t,MILES[mi][1],MILES[mi][2])); tone(t,880,0.35,0.18,5); mi+=1
                    if kmh>=MACH:
                        kmh=MACH; done=t; boom(t); rings.append((t,pos.copy())); burst(t,pos[0],pos[1],(255,255,255),140,700)
                        flash.append((t,"SONIC BOOM!",(255,255,255)))
                vel=np.array([np.cos(ang),np.sin(ang)])*px(kmh)
        if done is None or True: trail.append(pos.copy())
    trail=trail[-int(4+40*min(1,kmh/MACH))*SUB//2:]
    # rising hum
    if done is None:
        st=int(t*sr); m=int(dt*sr); f=60+340*(kmh/MACH)**0.7
        ph=hum_ph+2*np.pi*f*np.arange(m)/sr; audio[st:st+m]+=np.sin(ph)*0.06*(0.4+kmh/MACH); hum_ph=ph[-1]+2*np.pi*f/sr
    if not DRY:
        shake=0
        if done is not None and t-done<0.8: shake=int(22*(1-(t-done)/0.8))
        elif done is None and kmh>900: shake=int(4*(kmh-900)/335)
        ox,oy=(rng.integers(-shake,shake+1),rng.integers(-shake,shake+1)) if shake else (0,0)
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        if done is not None and t-done<0.25: img.paste((70,70,90),[0,0,W,H])
        dr.ellipse([CX-R-6+ox,CY-R-6+oy,CX+R+6+ox,CY+R+6+oy],outline=heat(kmh) if kmh>600 else (230,230,240),width=6)
        col=heat(kmh); k=len(trail)
        for j in range(0,k-1,2):
            f_=j/max(1,k-1); w_=int(4+(BR*2-6)*f_)
            c=tuple(int(12+(cc-12)*f_) for cc in col)
            dr.line([(trail[j][0]+ox,trail[j][1]+oy),(trail[min(k-1,j+2)][0]+ox,trail[min(k-1,j+2)][1]+oy)],fill=c,width=w_)
        for rt,rp in rings:
            age=t-rt; rr=60+500*age
            if age<1.6 and rr<R+40: dr.ellipse([rp[0]-rr,rp[1]-rr,rp[0]+rr,rp[1]+rr],outline=(255,255,255),width=max(2,int(14*(1-age/1.6))))
        for p in parts:
            age=t-p[4]
            if 0<=age<1.0:
                x,y=p[0]+p[2]*age,p[1]+p[3]*age; s=p[6]*(1-age)
                if 150<y<1480: dr.ellipse([x-s,y-s,x+s,y+s],fill=p[5])
        hx,hy=pos[0]+ox,pos[1]+oy
        dr.ellipse([hx-BR,hy-BR,hx+BR,hy+BR],fill=(255,255,255))
        text(dr,180,f"Every bounce = {round((RATE-1)*100,1):g}% faster",60,(255,255,255))
        text(dr,255,"Sound barrier before 1:00?" if LONG else "When does it break the sound barrier?",54,(255,210,60))
        text(dr,365,f"{kmh:,.0f} km/h",110,col if kmh>130 else (255,255,255))
        # progress bar to Mach 1
        bx0,bx1,by=140,940,452; fr_=min(1,kmh/MACH)
        dr.rounded_rectangle([bx0,by-9,bx1,by+9],radius=9,fill=(40,40,55))
        dr.rounded_rectangle([bx0,by-9,bx0+max(18,(bx1-bx0)*fr_),by+9],radius=9,fill=col)
        tt=t if done is None else done
        if done is not None and t-done>1.0:
            text(dr,CY-60,"MACH 1!",130,(255,255,255),bg=True)
            text(dr,CY+80,f"{nb} bounces · {int(tt//60)}:{tt%60:05.2f}",54,(255,210,60),bg=True)
            if LONG: text(dr,CY+200,"BEFORE 1:00!" if tt<60 else "MISSED 1:00!",64,(120,255,150) if tt<60 else (255,120,90),bg=True)
        fl=[(ft,s,c) for ft,s,c in flash if 0<=t-ft<1.3]
        if fl: text(dr,1395,fl[-1][1],84,fl[-1][2])
        else:
            l1,l2=(("When will it break Mach 1?","Guess the time in the comments!") if done is None else ("Did you guess right?","Tell us in the comments!"))
            text(dr,1385,l1,50,(200,200,220)); text(dr,1445,l2,50,(200,200,220))
        m_,s_=divmod(tt,60)
        if LONG:
            cl=(120,220,140) if tt<45 else ((255,210,60) if tt<60 else (255,120,90))
            text(dr,1505,f"{int(m_)}:{s_:05.2f}  /  1:00   ·   {nb} bounces",46,cl)
        else: text(dr,1505,f"{int(m_)}:{s_:05.2f}   ·   {nb} bounces",46,(120,220,140))
        ff.stdin.write(img.tobytes())
    if DRY and fr%(15*FPS)==0: print(' t',round(t),'kmh',round(kmh))
    fr+=1
print("seed",SEED,"mach",None if done is None else round(done,2),"dur",round(fr/FPS,1),"bounces",nb)
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
