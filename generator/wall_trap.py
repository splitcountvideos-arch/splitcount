"""Wall trap: one ball bounces in a circle and its path becomes a solid wall on every bounce.
The ball bounces off its own walls, its free space shrinks... when is it trapped?
Usage: SPEED=300 python3 generator/wall_trap.py OUT.mp4 SEED [--dry]   (short, seed 1 -> trapped 14 s)
       LIFE=3.5 SPEED=300 python3 generator/wall_trap.py OUT.mp4 30 --long   (walls vanish after LIFE s; trapped 63.5 s)"""
import numpy as np, subprocess, wave, sys, os
from scipy import ndimage
OUT=sys.argv[1]; SEED=int(sys.argv[2]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=10; MAXDUR=100; BR=11.0; CR=BR+3
SPEED=float(os.environ.get('SPEED','650')); TRAP=float(os.environ.get('TRAP','0.25')); TARGET=60.0
SPREAD=float(os.environ.get('SPREAD','55')); MODE=os.environ.get("MODE","long"); MINR=float(os.environ.get("MINR","60")); SMART=int(os.environ.get('SMART','0')); SLOW=float(os.environ.get('SLOW','0'))  # optional: speed multiplier decay per bounce (long version pacing)
rng=np.random.default_rng(SEED)
a0=rng.uniform(0,2*np.pi); pos=np.array([CX+rng.uniform(-80,80),CY+rng.uniform(-80,80)]); vel=np.array([np.cos(a0),np.sin(a0)])*SPEED
G=200; CELL=2*R/G  # flood-fill grid
yy,xx=np.mgrid[0:G,0:G]; INSIDE=((xx+0.5-G/2)**2+(yy+0.5-G/2)**2)<(G/2-0.5)**2; TOTAL=INSIDE.sum()
feet=[]; fbuf=[]; cnt=0; lock=0; flash_lock=-9; EVERY=int(os.environ.get('EVERY','1')); pending=False; pend_n=0; contact=None
pts=[pos.copy()]; segA=np.zeros((0,2)); segB=np.zeros((0,2)); segT=np.zeros(0); LIFE=float(os.environ.get('LIFE','0')); reopened=0; low=100.0
sr=44100; audio=np.zeros(sr*(MAXDUR+6))
def tone(t,f,L,a,decay):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
def slam(t):
    st=int(t*sr); m=int(1.0*sr); tt=np.arange(m)/sr
    audio[st:st+m]+=rng.normal(0,1,m)*np.exp(-tt*7)*0.3+np.sin(2*np.pi*(90-40*tt)*tt)*np.exp(-tt*2.5)*0.5
from PIL import Image, ImageDraw
def raylen(p,ang):
    dv=np.array([np.cos(ang),np.sin(ang)]); o=p-[CX,CY]; b=o@dv; c=o@o-(R-BR)**2; best=-b+np.sqrt(max(0,b*b-c))
    if len(segA):
        e=segB-segA; den=dv[0]*e[:,1]-dv[1]*e[:,0]; w=segA-p
        with np.errstate(divide='ignore',invalid='ignore'):
            tr=(w[:,0]*e[:,1]-w[:,1]*e[:,0])/den; us=(w[:,0]*dv[1]-w[:,1]*dv[0])/den
        ok=(np.abs(den)>1e-9)&(tr>1)&(us>=0)&(us<=1)
        if ok.any(): best=min(best,tr[ok].min())
    return best
def region(ahead):
    m=Image.new("L",(G,G),0); d=ImageDraw.Draw(m)
    for A,B in list(zip(segA,segB))+[(f[0],f[1]) for f in feet]:
        d.line([((A[0]-CX+R)/CELL,(A[1]-CY+R)/CELL),((B[0]-CX+R)/CELL,(B[1]-CY+R)/CELL)],fill=255,width=2)
    free=INSIDE&(np.array(m)==0); lab,_=ndimage.label(free)
    gx=int(np.clip((ahead[0]-CX+R)/CELL,0,G-1)); gy=int(np.clip((ahead[1]-CY+R)/CELL,0,G-1))
    k=lab[gy,gx]
    if k==0:  # ahead point on a wall pixel: take nearest labelled cell
        ys,xs=np.nonzero(lab); j=np.argmin((xs-gx)**2+(ys-gy)**2); k=lab[ys[j],xs[j]]
    return lab==k
mask=INSIDE.copy(); space=100.0
parts=[]; flash=[]; done=None; fr=0; nb=0; last_b=-9; MS_SP=[(50,"HALF THE SPACE GONE!"),(20,"80% GONE!"),(5,"95% GONE!"),(1,"99% GONE!")]; shown=set()
if not DRY:
    from PIL import ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([W/2-w2,y-size*0.75,W/2+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(80,80,100),width=3)
        dr.text((W/2,y),s,font=font(size),anchor="mm",fill=col)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","24","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
def burst(t,x,y,col,k=90):
    for _ in range(k):
        a=rng.uniform(0,2*np.pi); sp=rng.uniform(80,420)
        parts.append([x,y,np.cos(a)*sp,np.sin(a)*sp,t,col,rng.uniform(4,10)])
MS=[15,30,45,60] if LONG else []
while True:
    t=fr/FPS
    if done is not None and t>done+(4.5 if LONG else 3.2): break
    if t>MAXDUR-1: break
    if done is None:
        if LIFE>0 and len(segT) and (t-segT).max()>LIFE:
            k_=(t-segT)<=LIFE; segA,segB,segT=segA[k_],segB[k_],segT[k_]; feet=[f for f in feet if t-f[2]<=LIFE]
            if not pending: pending=True; pend_n=0
        for ms in MS:
            if abs(t-ms)<dt/2: flash.append((t,f"{ms} SECONDS!" if ms<60 else "1:00 SURVIVED!",(255,210,60) if ms<60 else (120,255,150))); tone(t,880,0.4,0.2,5)
        for _ in range(SUB):
            h=dt/SUB; pos+=vel*h; bounced=False
            d=pos-[CX,CY]; dist=np.linalg.norm(d)
            if dist>R-BR:
                nrm=d/dist; pos[:]=[CX,CY]+nrm*(R-BR); vn=vel@nrm
                if vn>0: vel-=2*vn*nrm; bounced=True; contact=[CX,CY]+nrm*(R+2); hn=-nrm
            if len(segA):
                AB=segB-segA; l2=(AB*AB).sum(1)+1e-9; u=np.clip(((pos-segA)*AB).sum(1)/l2,0,1)
                Q=segA+AB*u[:,None]; dd=np.linalg.norm(pos-Q,axis=1)
                for j in np.nonzero(dd<CR)[0]:
                    nrm=(pos-Q[j])/(dd[j]+1e-9); vn=vel@nrm
                    if vn<0:
                        vel-=2*vn*nrm; pos[:]=Q[j]+nrm*CR; bounced=True; contact=Q[j].copy(); hn=nrm.copy()
            if pending and not bounced and np.linalg.norm(pos-pts[-1])>26 and (len(segA)==0 or np.min(np.linalg.norm(pos-(segA+(segB-segA)*np.clip(((pos-segA)*(segB-segA)).sum(1)/(((segB-segA)**2).sum(1)+1e-9),0,1)[:,None]),axis=1))>12):
                mask=region(pos); space=mask.sum()/TOTAL*100; pending=False
                if LIFE>0:
                    if space<low: low=space
                    if low<12 and space>low+30: flash.append((t,"ESCAPED!",(120,255,150))); tone(t,660,0.3,0.25,6); tone(t+0.1,990,0.3,0.2,6); reopened+=1; low=space
                if os.environ.get("DBG"): print(round(t,2),len(pts)-1,np.round(pos),round(space,2))
                for sp_,lab_ in MS_SP:
                    if space<sp_ and sp_ not in shown: shown.add(sp_); flash.append((t,lab_,(120,220,255)))
                if space<TRAP:
                    done=t; burst(t,pos[0],pos[1],(255,90,90),110); burst(t,pos[0],pos[1],(255,255,255),40)
                    slam(t); flash.append((t,"TRAPPED!",(255,90,90))); break
            if bounced:
                a=np.arctan2(hn[1],hn[0])+rng.uniform(-1,1)*np.radians(SPREAD)
                if SMART>0:
                    cands=np.arctan2(hn[1],hn[0])+rng.uniform(-1,1,SMART)*np.radians(SPREAD); rl=[raylen(pos,c) for c in cands]; a=cands[np.argmax(rl) if MODE=="long" else np.argmin(np.where(np.array(rl)>MINR,rl,1e9))]
                sp=SPEED*(1-SLOW)**nb; vel=np.array([np.cos(a),np.sin(a)])*sp
                chk=False
                if pending:
                    pend_n+=1
                    if pend_n>=4: mask=region(pos); space=mask.sum()/TOTAL*100; pending=False; chk=True
                if np.linalg.norm(pos-pts[-1])>2:
                    pts.append(pos.copy()); fbuf.append((pos.copy(),np.array(contact))); cnt+=1
                    if cnt%EVERY==0:
                        for k in range(lock,len(pts)-1): segA=np.vstack([segA,pts[k]]); segB=np.vstack([segB,pts[k+1]]); segT=np.append(segT,t)
                        feet.extend([(a_,b_,t) for a_,b_ in fbuf]); fbuf=[]; lock=len(pts)-1; flash_lock=t
                        if EVERY>1: tone(t,180,0.25,0.3,10)
                        if not pending: pending=True; pend_n=0
                nb+=1
                if t-last_b>0.05: last_b=t; tone(t,300+min(1500,20*nb)+(1-space/100)*600,0.12,0.15,22)
                for sp_,lab_ in MS_SP:
                    if space<sp_ and sp_ not in shown: shown.add(sp_); flash.append((t,lab_,(120,220,255)))
                if chk and space<TRAP:
                    done=t; burst(t,pos[0],pos[1],(255,90,90),110); burst(t,pos[0],pos[1],(255,255,255),40)
                    slam(t); flash.append((t,"TRAPPED!",(255,90,90))); break
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        # free region of the ball glows
        rc=(40,70,110) if done is None else (110,35,40)
        ov=Image.fromarray((mask*255).astype(np.uint8)).resize((2*R,2*R),Image.NEAREST)
        img.paste(Image.new("RGB",(2*R,2*R),rc),(int(CX-R),int(CY-R)),ov)
        dr.ellipse([CX-R-6,CY-R-6,CX+R+6,CY+R+6],outline=(230,230,240),width=6)
        P=[tuple(p) for p in pts]
        for A,B,T0 in zip(segA,segB,segT):
            f_=1.0 if LIFE<=0 else float(np.clip((LIFE-(t-T0))/2.0,0.15,1)) if done is None else 1.0
            dr.line([tuple(A),tuple(B)],fill=(int(12+243*f_),int(12+158*f_),int(20+40*f_)),width=7)
            dr.ellipse([A[0]-3,A[1]-3,A[0]+3,A[1]+3],fill=(int(12+243*f_),int(12+158*f_),int(20+40*f_)))
        if done is None: dr.line(P[lock:]+[tuple(pos)],fill=(110,110,140) if EVERY>1 else (255,230,150),width=3)
        for p in parts:
            age=t-p[4]
            if 0<=age<1.3:
                x,y=p[0]+p[2]*age,p[1]+p[3]*age+300*age*age; s=p[6]*(1-age/1.3)
                if 150<y<1480: dr.ellipse([x-s,y-s,x+s,y+s],fill=p[5])
        hx,hy=pos
        if done is None or (t-done)%0.4<0.2:
            dr.ellipse([hx-BR,hy-BR,hx+BR,hy+BR],fill=(255,255,255) if done is None else (255,90,90))
        text(dr,180,"Every bounce leaves a WALL" if EVERY==1 else f"Every {EVERY}{'rd' if EVERY==3 else 'th'} bounce, its trail becomes a WALL",60,(255,255,255))
        text(dr,255,(f"Walls vanish after {LIFE:g} s · Free until 1:00?" if LIFE>0 else "Can it stay free until 1:00?") if LONG else "When will it be trapped?",54,(255,210,60))
        tt=t if done is None else done
        if done is None: text(dr,370,f"FREE SPACE: {space:.1f}%" if space<10 else f"FREE SPACE: {space:.0f}%",84,(255,255,255))
        else: text(dr,370,f"TRAPPED AT {tt:.2f} s",92,(255,90,90) if not LONG or tt<TARGET else (120,255,150))
        if done is not None and t-done>0.8:
            if LONG: text(dr,CY,"IT MADE IT!" if tt>=TARGET else "SO CLOSE!",110,(120,255,150) if tt>=TARGET else (255,210,60),bg=True)
            else: text(dr,CY,"Was your guess right?",64,(255,210,60),bg=True)
        fl=[(ft,s,c) for ft,s,c in flash if 0<=t-ft<1.3]
        if fl: text(dr,1395,fl[-1][1],84,fl[-1][2])
        else:
            l1,l2=(("When will it be trapped?","Guess in the comments!") if done is None else ("Did you guess right?","Tell us in the comments!"))
            text(dr,1385,l1,50,(200,200,220)); text(dr,1445,l2,50,(200,200,220))
        m_,s_=divmod(tt,60)
        if LONG:
            col=(120,220,140) if tt<45 else ((255,210,60) if tt<TARGET else (120,255,150))
            text(dr,1505,f"{int(m_)}:{s_:05.2f}  /  1:00   ·   {len(segA)} walls",48,col)
        else: text(dr,1505,f"{int(m_)}:{s_:05.2f}   ·   {len(segA)} walls",48,(120,220,140))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"trapped",None if done is None else round(done,2),"dur",round(fr/FPS,1),"walls",len(pts)-1,"space",round(space,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
