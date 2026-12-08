"""Grow race: 6 color balls in a circle, every WALL hit makes a ball bigger.
Squeezed balls POP; the last color keeps growing until it fills the circle. Short 8-12 s, loop ending.
Usage: GROW=9 python3 generator/grow_race.py OUT.mp4 SEED [--dry]   (seed search via --dry: margin + lead flips)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,930,420; dt=1/FPS; SUB=12
GROW=float(os.environ.get('GROW','10')); SPEED=float(os.environ.get('SPEED','720')); R0=24.0
GOAL=float(os.environ.get('GOAL','50'))  # % of circle area
RGOAL=R*np.sqrt(GOAL/100); MAXT=14
NAMES=["RED","BLUE","GREEN","YELLOW","PURPLE","ORANGE"]
COLS=[(240,60,70),(60,130,255),(60,210,100),(255,215,40),(170,90,255),(255,140,30)]
N=6; rng=np.random.default_rng(SEED)
ang=np.arange(N)*2*np.pi/N+rng.uniform(0,2*np.pi)
START=np.stack([CX+130*np.cos(ang),CY+130*np.sin(ang)],1)
pos=START.copy(); a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
rad=np.full(N,R0); hits=np.zeros(N,int); lastg=np.full(N,-9.0); COOL=float(os.environ.get('COOL','0.2')); alive=np.ones(N,bool); CRUSH=float(os.environ.get('CRUSH','0.3')); popped_at=np.full(N,-9.0); poppos=np.zeros((N,2))
sr=44100; audio=np.zeros(sr*(MAXT+6))
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
def pct(r): return (r/R)**2*100
lead=-1; flips=0; solo=None; done=None; winner=None; fr=0; pops=[]; last_tone=-1
END_HOLD=float(os.environ.get('HOLD','1.4')); FADE=0.5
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
while True:
    t=fr/FPS
    if done is not None and t>done+END_HOLD+FADE: break
    if t>MAXT: break
    if done is None:
        h=dt/SUB
        for _ in range(SUB):
            pos+=vel*h
            for it in range(2):
              for i in range(N):
                for j in range(i+1,N):
                    if not (alive[i] and alive[j]): continue
                    d=pos[j]-pos[i]; dist=np.hypot(*d); mn=rad[i]+rad[j]
                    if dist<mn and dist>1e-6:
                        n=d/dist; mi,mj=rad[i]**2,rad[j]**2; ov=mn-dist
                        pos[i]-=n*ov*mj/(mi+mj); pos[j]+=n*ov*mi/(mi+mj)
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            J=2*vr/(mi+mj); vel[i]+=J*mj*n; vel[j]-=J*mi*n
              for i in range(N):
                if not alive[i]: continue
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-rad[i]:
                    n=d/dist; vn=vel[i]@n
                    pos[i]=[CX,CY]+n*(R-rad[i])
                    if vn>0:
                        vel[i]-=2*vn*n
                        if it or t-lastg[i]<(COOL if solo is None else 0.05) or done is not None: continue
                        lastg[i]=t; rad[i]=rad[i]+GROW if solo is None else min(R,rad[i]+GROW*2.5); hits[i]+=1
                        if solo is not None and rad[i]>=R-0.5 and done is None:
                            done=t; winner=i
                            for k,f in enumerate([523,659,784,1047]): tone(t+0.08*k,f,0.5,0.22,4)
                        pos[i]=[CX,CY]+n*(R-rad[i])
                        if t-last_tone>0.03: last_tone=t; tone(t,900-1.6*rad[i],0.14,0.16,18)
            # crushed: a ball still squeezed into a bigger one after resolving -> POP
            for i in range(N):
                for j in range(N):
                    if i!=j and alive[i] and alive[j] and rad[i]<rad[j]:
                        ov=rad[i]+rad[j]-np.hypot(*(pos[j]-pos[i]))
                        if ov>CRUSH*rad[i]:
                            alive[i]=False; pops.append((t,pos[i].copy(),i)); popped_at[i]=t; poppos[i]=pos[i].copy()
                            tone(t,160,0.5,0.4,6); tone(t,90,0.6,0.3,4)
            if solo is None and alive.sum()==1:
                solo=t; winner=int(np.argmax(alive))
            if done is not None: break
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
        L=int(np.argmax(np.where(alive,rad,0)))
        if L!=lead and lead>=0 and rad[L]>rad[lead]+0.1: flips+=1; tone(t,1200,0.1,0.08,20)
        if L!=lead and (lead<0 or rad[L]>rad[lead]+0.1): lead=L
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        # goal ring (half the circle area) in faint dashes
        dr.ellipse([CX-R-7,CY-R-7,CX+R+7,CY+R+7],outline=(230,230,240),width=7)
        fade=0.0
        if done is not None and t>done+END_HOLD: fade=min(1,(t-done-END_HOLD)/FADE)
        order=np.argsort(rad)
        for i in order:
            ri=rad[i] if alive[i] else 0.0
            if fade>0:  # morph back to the start layout -> loop
                p=pos[i]*(1-fade)+START[i]*fade if alive[i] else START[i]; r=ri*(1-fade)+R0*fade
            else: p=pos[i]; r=ri
            if r<=0.5: continue
            col=COLS[i]
            dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=col,outline=(255,255,255) if (done is not None and fade==0) else None,width=8)
            if r>60 and fade==0: text(dr,p[1],f"{pct(r):.0f}%",int(min(130,r*0.5)),(255,255,255) if i!=3 else (30,30,30))
        for i in range(N):  # pop effect
            age=t-popped_at[i]
            if popped_at[i]>0 and 0<=age<0.6 and fade==0:
                rr=rad[i]*(1+age*0.7); c=tuple(int(v*(1-age/0.6)+12*age/0.6) for v in COLS[i])
                dr.ellipse([poppos[i][0]-rr,poppos[i][1]-rr,poppos[i][0]+rr,poppos[i][1]+rr],outline=c,width=10)
                text(dr,poppos[i][1],"POP!",int(70+40*age),(255,255,255),bg=True)
        # header
        text(dr,175,"Every wall hit = BIGGER",64,(255,255,255))
        text(dr,255,"Which color fills the circle?",58,(255,210,60))
        # leaderboard chips
        rk=np.argsort(-rad)
        for k in range(N):
            i=rk[k] if fade==0 else k
            x=W/2+(k-2.5)*165; y=395
            r_show=rad[i] if fade==0 else R0; dead=(not alive[i]) and fade==0
            dr.rounded_rectangle([x-72,y-36,x+72,y+36],radius=18,fill=(55,55,65) if dead else COLS[i],outline=COLS[i],width=5)
            text(dr,y,"POP" if dead else (f"{pct(r_show):.1f}%" if pct(r_show)<10 else f"{pct(r_show):.0f}%"),40,(150,150,160) if dead else ((25,25,25) if i==3 else (255,255,255)),maxw=130,x=x)
        if done is not None and t-done>0.25 and fade<0.35:
            text(dr,CY,f"{NAMES[winner]} WINS!",120,COLS[winner],bg=True)
        if done is None or fade>0:
            text(dr,1420,"Pick a color in the comments!",54,(200,200,220))
        else:
            text(dr,1420,"Did your color win?",58,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"alive",int(alive.sum()),"solo",solo,"pops",[round(x,1) for x in popped_at if x>0],"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],
      "flips",flips,"2nd%",round(sorted(pct(rad))[-2],1),"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
