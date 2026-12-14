"""Rising lava: 6 country balls bounce inside a circle while lava rises from the bottom.
Touch the lava = pop. Last country above the lava wins. Short 8-12 s, loop ending
(lava drains back, balls fade back to start).
Usage: SPEED=380 V0=34 ACC=7 python3 generator/rising_lava.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','380')); RB=float(os.environ.get('RB','42'))
V0=float(os.environ.get('V0','34')); ACC=float(os.environ.get('ACC','7')); LY0=float(os.environ.get('LY0','1170')); MAXT=14
NAMES=["USA","BRA","TUR","GER","IND","JPN"]
COLS=[(50,100,230),(40,170,80),(230,40,50),(250,205,40),(255,150,40),(240,240,240)]
TXT=[(255,255,255),(255,230,60),(255,255,255),(20,20,20),(255,255,255),(220,30,50)]
N=6; rng=np.random.default_rng(SEED)
def lava_y(t): return LY0-(V0*t+0.5*ACC*t*t)
# start positions above the lava
START=[]
while len(START)<N:
    p=np.array([CX+rng.uniform(-R+RB,R-RB),rng.uniform(CY-R+RB,LY0-RB-60)])
    if np.hypot(*(p-[CX,CY]))<R-RB-5 and all(np.hypot(*(p-q))>2*RB+10 for q in START): START.append(p)
START=np.array(START); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
alive=np.ones(N,bool); popt=np.full(N,-1.0)
sr=44100; audio=np.zeros(sr*(MAXT+6)); last=np.full(N,-9.0)
def tone(t,f,L,amp,dec,f1=None):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    fr_=f if f1 is None else f+(f1-f)*tt/L
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*np.cumsum(fr_)/sr)*np.exp(-tt*dec)*amp
def sizzle(t,L,amp):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=rng.normal(0,1,m)*np.exp(-tt*8)*amp
done=None; winner=None; fr=0; HOLD=1.6; FADE=0.5; parts=[]
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(90,90,110),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    mask=Image.new("L",(W,H),0); ImageDraw.Draw(mask).ellipse([CX-R,CY-R,CX+R,CY+R],fill=255)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
lava_end=None
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    if done is None:
        h=dt/SUB
        for k in range(SUB):
            tt_=t+k*h; ly=lava_y(tt_)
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
                            if tt_-last[i]>0.08: last[i]=tt_; tone(tt_,300+35*i,0.06,0.05,45)
            for i in idx:
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0: vel[i]-=2*vn*n
                    if tt_-last[i]>0.08: last[i]=tt_; tone(tt_,440+55*i,0.06,0.07,40)
            # lava contact
            hit=[i for i in idx if pos[i][1]+RB>ly]
            if hit:
                if len(hit)==alive.sum():  # nobody left -> highest survives
                    hit.remove(min(hit,key=lambda i:pos[i][1]))
                for i in hit:
                    alive[i]=False; popt[i]=tt_
                    tone(tt_,520,0.35,0.25,6,f1=120); sizzle(tt_,0.4,0.08)
                    for _ in range(18):
                        an=rng.uniform(np.pi,2*np.pi); sp=rng.uniform(150,520)
                        parts.append([pos[i][0],pos[i][1],np.cos(an)*sp,np.sin(an)*sp,tt_,COLS[i]])
            if alive.sum()==1:
                done=tt_; winner=int(np.where(alive)[0][0]); lava_end=ly
                for kk,f in enumerate([523,659,784,1047]): tone(tt_+0.08*kk,f,0.5,0.22,4)
                break
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
    if done is not None and winner is not None and t>done:
        pos[winner]+=vel[winner]*dt*0.15
        d=pos[winner]-[CX,CY]; dist=np.hypot(*d)
        if dist>R-RB: pos[winner]=[CX,CY]+d/dist*(R-RB)
    if not DRY:
        img=Image.new("RGB",(W,H),(14,14,24)); dr=ImageDraw.Draw(img)
        fade=0.0
        if done is not None and t>done+HOLD: fade=min(1,(t-done-HOLD)/FADE)
        ly=(lava_end if done is not None else lava_y(t))
        ly=ly*(1-fade)+LY0*fade
        dr.ellipse([CX-R,CY-R,CX+R,CY+R],fill=(26,26,40))
        # lava layer
        lay=Image.new("RGB",(W,H),(0,0,0)); ld=ImageDraw.Draw(lay)
        xs=np.linspace(CX-R,CX+R,90)
        wy=ly+np.sin(xs/38+t*5)*7+np.sin(xs/17-t*7)*4
        ld.polygon([(x,y) for x,y in zip(xs,wy)]+[(CX+R,CY+R+5),(CX-R,CY+R+5)],fill=(235,70,20))
        ld.line([(x,y) for x,y in zip(xs,wy)],fill=(255,190,40),width=10)
        for b in range(10):
            bx=CX-R+((b*137+int(t*60)*(b%3+1))%int(2*R)); by=ly+40+((b*91+int(t*90))%300)
            ld.ellipse([bx-8,by-8,bx+8,by+8],fill=(255,140,30))
        lm=Image.new("L",(W,H),0); ImageDraw.Draw(lm).polygon([(x,y-5) for x,y in zip(xs,wy)]+[(CX+R,CY+R+5),(CX-R,CY+R+5)],fill=255)
        from PIL import ImageChops
        img.paste(lay,(0,0),ImageChops.multiply(mask,lm)); dr=ImageDraw.Draw(img)
        dr.ellipse([CX-R-8,CY-R-8,CX+R+8,CY+R+8],outline=(235,235,245),width=14)
        for p_ in parts:
            age=t-p_[4]
            if 0<=age<0.7:
                x=p_[0]+p_[2]*age; y=p_[1]+p_[3]*age+600*age*age; s=9*(1-age/0.7)+2
                dr.ellipse([x-s,y-s,x+s,y+s],fill=p_[5])
        for i in range(N):
            if not alive[i] and fade<=0: continue
            p=pos[i]*(1-fade)+START[i]*fade
            ol=(255,255,255) if (done is not None and i==winner and fade==0) else (30,30,40)
            dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=COLS[i],outline=ol,width=6 if ol[0]==255 else 3)
            if i==5: dr.ellipse([p[0]-14,p[1]-14,p[0]+14,p[1]+14],fill=(220,30,50))
            else: dr.text((p[0],p[1]),NAMES[i],font=font(26),anchor="mm",fill=TXT[i])
        text(dr,180,"The lava keeps RISING.",60,(255,120,60))
        text(dr,265,"Which country survives longest?",66,(255,210,60))
        nal=int(alive.sum()) if fade==0 else N
        if done is None: text(dr,1360,f"{nal} left",54,(230,230,240))
        if done is not None and t-done>0.15 and fade<0.35:
            text(dr,1440,f"{NAMES[winner]} SURVIVES!",96,COLS[winner] if winner!=5 else (255,255,255),bg=True)
        else:
            text(dr,1440,"Pick your country in the comments!",48,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
order=[NAMES[i] for i in np.argsort(popt) if popt[i]>=0]
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],
      "pops",[round(x,2) for x in sorted(popt[popt>=0])],"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
