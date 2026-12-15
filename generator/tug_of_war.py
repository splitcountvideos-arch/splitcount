"""Tug of war: 40 RED balls (left) vs 40 BLUE balls (right) bounce against one sliding wall.
Every hit pushes the wall (harder the longer the run-up). The wall that reaches the far side
CRUSHES that team (balls pop). Short 8-12 s, loop ending (wall slides back to the middle).
Usage: python3 generator/tug_of_war.py OUT.mp4 SEED [--dry]   (seed search via --dry: duration + lead flips)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=4
X0,X1,Y0,Y1=90,990,470,1370; XM=(X0+X1)/2; WT=12
SPEED=float(os.environ.get('SPEED','520')); RB=float(os.environ.get('RB','19')); NS=40; N=2*NS
K=float(os.environ.get('K','0.010')); FB=float(os.environ.get('FB','1.5')); RAMP=float(os.environ.get('RAMP','0.35')); CAP=900; MAXT=14
NAMES=["RED","BLUE"]; COLS=[(240,60,70),(60,130,255)]
rng=np.random.default_rng(SEED)
team=np.array([0]*NS+[1]*NS)
pts=[]
while len(pts)<N:
    s=0 if len(pts)<NS else 1
    p=np.array([rng.uniform(X0+RB+4,XM-WT-RB-4) if s==0 else rng.uniform(XM+WT+RB+4,X1-RB-4),rng.uniform(Y0+RB+4,Y1-RB-4)])
    if all(np.hypot(*(p-q))>2*RB+3 for q in pts): pts.append(p)
START=np.array(pts); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
run=np.zeros(N); alive=np.ones(N,bool); popt=np.full(N,-1.0)
xw=XM; hist=[]
sr=44100; audio=np.zeros(sr*(MAXT+6)); lastt=[-9,-9]
def tone(t,f,L,amp,dec,f1=None):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    fr_=np.full(m,float(f)) if f1 is None else f+(f1-f)*tt/L
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*np.cumsum(fr_)/sr)*np.exp(-tt*dec)*amp
lead=-1; flips=0; done=None; loser=None; fr=0; crush0=None
END_HOLD=float(os.environ.get('HOLD','1.3')); FADE=0.6
iu=np.triu_indices(N,1)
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
    if done is not None and t>done+END_HOLD+FADE: break
    if t>MAXT: break
    h=dt/SUB
    for sub in range(SUB):
        tt_=t+sub*h
        if done is not None and tt_<done: continue
        al=np.where(alive)[0]
        pos[al]+=vel[al]*h; run[al]+=SPEED*h
        # ball-ball (same side only can meet; wall separates teams)
        P=pos[al]; d=P[None,:,:]-P[:,None,:]; dist=np.hypot(d[...,0],d[...,1])
        ii,jj=np.where(np.triu(dist<2*RB,1))
        for i_,j_ in zip(ii,jj):
            i,j=al[i_],al[j_]; dv=pos[j]-pos[i]; ds=np.hypot(*dv)
            if ds<1e-6: continue
            n=dv/ds; ov=2*RB-ds; pos[i]-=n*ov/2; pos[j]+=n*ov/2
            vr=(vel[j]-vel[i])@n
            if vr<0: vel[i]+=vr*n; vel[j]-=vr*n
        push=0.0; mult=K*(1+RAMP*tt_)
        for i in al:
            x,y=pos[i]
            if team[i]==0:
                lo,hi=X0+RB,xw-WT-RB
            else:
                lo,hi=xw+WT+RB,X1-RB
            if x<lo:
                pos[i,0]=lo
                if vel[i,0]<0:
                    vel[i,0]*=-1
                    if team[i]==1 and done is None:   # blue hits the wall from the right -> push left
                        push-=mult*min(run[i],CAP)*((X1-xw)/(XM-X0))**FB; run[i]=0
                        if tt_-lastt[1]>0.05: lastt[1]=tt_; tone(tt_,330,0.07,0.1,40)
            if x>hi:
                pos[i,0]=hi
                if vel[i,0]>0:
                    vel[i,0]*=-1
                    if team[i]==0 and done is None:
                        push+=mult*min(run[i],CAP)*((xw-X0)/(XM-X0))**FB; run[i]=0
                        if tt_-lastt[0]>0.05: lastt[0]=tt_; tone(tt_,262,0.07,0.1,40)
            if y<Y0+RB: pos[i,1]=Y0+RB; vel[i,1]=abs(vel[i,1])
            if y>Y1-RB: pos[i,1]=Y1-RB; vel[i,1]=-abs(vel[i,1])
        if done is None:
            xw+=push
            m0=(team==0)&alive; m1=(team==1)&alive
            pos[m0,0]=np.minimum(pos[m0,0],xw-WT-RB); pos[m1,0]=np.maximum(pos[m1,0],xw+WT+RB)
            # crushed balls: chamber too thin -> pop
            for i in al:
                if team[i]==0 and xw-WT-X0<2*RB+2 or team[i]==1 and X1-xw-WT<2*RB+2:
                    alive[i]=False; popt[i]=tt_
            if xw-WT-X0<2*RB+2 or X1-xw-WT<2*RB+2:
                loser=0 if xw<XM else 1; done=tt_
                xw=X0+WT if loser==0 else X1-WT
                tone(tt_,500,0.5,0.3,5,f1=90)
                for kk,f in enumerate([523,659,784,1047]): tone(tt_+0.25+0.08*kk,f,0.5,0.2,4)
                break
        sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
    if done is None:
        L=0 if xw>XM+3 else (1 if xw<XM-3 else lead)
        if L!=lead and lead>=0: flips+=1
        lead=L
    hist.append(xw)
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+END_HOLD: fade=min(1,(t-done-END_HOLD)/FADE)
        e=fade*fade*(3-2*fade)
        xd=xw*(1-e)+XM*e
        # territory tint
        dr.rectangle([X0,Y0,xd,Y1],fill=(40,18,24)); dr.rectangle([xd,Y0,X1,Y1],fill=(16,26,48))
        dr.rectangle([X0-7,Y0-7,X1+7,Y1+7],outline=(230,230,240),width=7)
        for i in range(N):
            if fade>0:
                p=pos[i]*(1-e)+START[i]*e; vis=alive[i] or e>0.5
            else: p=pos[i]; vis=alive[i]
            if vis:
                dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=COLS[team[i]])
            elif popt[i]>=0 and t-popt[i]<0.35 and fade==0:
                k=(t-popt[i])/0.35; rr=RB*(1+1.5*k); c=tuple(int(v*(1-k)+12*k) for v in COLS[team[i]])
                dr.ellipse([p[0]-rr,p[1]-rr,p[0]+rr,p[1]+rr],outline=c,width=4)
        dr.rectangle([xd-WT,Y0-20,xd+WT,Y1+20],fill=(255,210,60))
        text(dr,175,"40 RED vs 40 BLUE push the wall",60,(255,255,255))
        text(dr,255,"Which side gets CRUSHED?",62,(255,210,60))
        # territory bar
        share=(xd-X0)/(X1-X0); bx0,bx1,by=110,W-110,385; bm=bx0+(bx1-bx0)*share
        dr.rounded_rectangle([bx0,by-38,bx1,by+38],radius=20,fill=COLS[1])
        dr.rounded_rectangle([bx0,by-38,max(bm,bx0+40),by+38],radius=20,fill=COLS[0])
        dr.line([W/2,by-46,W/2,by+46],fill=(255,255,255),width=4)
        pr=round(100*share)
        text(dr,by,f"{pr}%",44,(255,255,255),x=bx0+75); text(dr,by,f"{100-pr}%",44,(255,255,255),x=bx1-75)
        if done is not None and t-done>0.15 and fade<0.35:
            text(dr,920,f"{NAMES[loser]} GOT CRUSHED!",96,COLS[loser],bg=True)
            text(dr,1060,f"{NAMES[1-loser]} WINS",80,COLS[1-loser],bg=True)
        if done is None or fade>0: text(dr,1460,"Pick RED or BLUE in the comments!",50,(200,200,220))
        else: text(dr,1460,"Did your side win?",58,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
hs=np.array(hist); mid=np.abs(hs[int(4*FPS):]-XM).min() if len(hs)>4*FPS else 0
print("seed",SEED,"done",None if done is None else round(done,2),"loser",None if loser is None else NAMES[loser],
      "flips",flips,"maxdev",round(np.abs(hs-XM).max()),"closest_mid_after4s",round(mid),"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
