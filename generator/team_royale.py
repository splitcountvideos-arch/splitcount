"""Team battle royale: 4 teams x 6 balls in a circle. Teammates only bounce off each other; on contact with an enemy the ball
that wins the bite (probability ~ area share) takes a chunk of the other's area. Ball pops when too small. Last TEAM standing wins.
Usage: [Z0=.. ZR=.. RMIN=.. STEER=..] python3 team_royale.py OUT.mp4 SEED BITE TAKE0 [--long] [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); BITE=float(sys.argv[3]); TAKE0=float(sys.argv[4]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=4; MAXDUR=95
TEAMS=[("RED",(235,55,55)),("BLUE",(55,115,255)),("GREEN",(40,200,90)),("YELLOW",(255,210,30))]
NT=4; PER=6; N=NT*PER; team=np.repeat(np.arange(NT),PER)
rng=np.random.default_rng(SEED)
# each team starts clustered in its own quadrant
pos=np.zeros((N,2))
for k in range(NT):
    base=np.pi/4+k*np.pi/2+rng.uniform(-0.1,0.1)
    for m in range(PER):
        a=base+(m%3-1)*0.32; rr=150+ (m//3)*110
        pos[k*PER+m]=[CX+rr*np.cos(a),CY+rr*np.sin(a)]
rad=rng.uniform(21,27,N)
th=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(th),np.sin(th)],1)
alive=np.ones(N,bool); BASE=float(os.environ.get('BASE','330' if LONG else '520')); POP=9.0
STEER=float(os.environ.get('STEER','0.15')); EAT=float(os.environ.get('EAT','0.06'))
Z0=float(os.environ.get('Z0','15')); ZR=float(os.environ.get('ZR','4.5')); RMIN=float(os.environ.get('RMIN','180'))
def spd(r): return BASE*(24/r)**0.35*(1+0.035*(N-alive.sum()))
sr=44100; audio=np.zeros(sr*MAXDUR)
def tone(t,f,L,a,decay):
    st=int(t*sr); n=int(L*sr); tt=np.arange(n)/sr
    if st+n<len(audio): audio[st:st+n]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
def teams_alive(): return [k for k in range(NT) if alive[team==k].any()]
elim_t={}; team_out={}; done=None; winner=None; fr=0; cool={}; lead_flips=[]; leader=None
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    fT=ImageFont.truetype(F,62); fS=ImageFont.truetype(F,50); fW=ImageFont.truetype(F,96); fP=ImageFont.truetype(F,34); fC=ImageFont.truetype(F,44); FN={}
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","28","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
flash=[(0.0,"PICK A TEAM!",(255,210,60))]
zone_flashed=False
while True:
    t=fr/FPS
    if done is not None and t>done+4.0: break
    if t>MAXDUR-1: break
    if done is None:
        R=max(RMIN,400-max(0,t-Z0)*ZR)
        for _ in range(SUB):
            h=dt/SUB; pos[alive]+=vel[alive]*h
            for i in np.where(alive)[0]:
                d=pos[i]-[CX,CY]; dist=np.linalg.norm(d)
                if dist>R-rad[i]:
                    nrm=d/dist; pos[i]=[CX,CY]+nrm*(R-rad[i]); vn=vel[i]@nrm
                    if vn>0: vel[i]-=2*vn*nrm
            idx=np.where(alive)[0]
            for a in range(len(idx)):
                for b in range(a+1,len(idx)):
                    i,j=idx[a],idx[b]
                    if not (alive[i] and alive[j]): continue
                    d=pos[j]-pos[i]; dist=np.linalg.norm(d)+1e-9
                    if dist<rad[i]+rad[j]:
                        nrm=d/dist; ov=rad[i]+rad[j]-dist
                        mi,mj=rad[i]**2,rad[j]**2
                        pos[i]-=nrm*ov*mj/(mi+mj); pos[j]+=nrm*ov*mi/(mi+mj)
                        rv=(vel[j]-vel[i])@nrm
                        if rv<0:
                            imp=2*rv/(mi+mj); vel[i]+=imp*mj*nrm; vel[j]-=imp*mi*nrm
                        if team[i]==team[j] or done is not None: continue
                        key=(i,j)
                        if t-cool.get(key,-9)>0.25:
                            cool[key]=t
                            pw=mi/(mi+mj); eat,vic=(i,j) if rng.random()<pw else (j,i)
                            take=min(max(rad[vic]**2*BITE,TAKE0,EAT*rad[eat]**2),rad[vic]**2); rad[eat]=np.sqrt(rad[eat]**2+take); rad[vic]=np.sqrt(rad[vic]**2-take)
                            tone(t,300+rad[eat]*4,0.05,0.18,60)
                            if rad[vic]<POP or rad[vic]**2<1:
                                rad[eat]=np.sqrt(rad[eat]**2+rad[vic]**2); alive[vic]=False; elim_t[vic]=t
                                tone(t,180,0.25,0.35,14); tone(t,900,0.12,0.15,30)
                                tk=team[vic]
                                if not alive[team==tk].any():
                                    team_out[tk]=t; ta=teams_alive()
                                    flash.append((t,f"{TEAMS[tk][0]} IS OUT!",TEAMS[tk][1]))
                                    for f in (400,300,200): tone(t+0.12*(400-f)/100,f,0.2,0.3,10)
                                    if len(ta)==2: flash.append((t+1.5,"FINAL 2 TEAMS!",(255,90,90)))
                                    if len(ta)==1:
                                        done=t; winner=ta[0]
                                        for k,f in enumerate([523,659,784,1047]): tone(t+0.15*k,f,0.4,0.25,5)
                                elif alive[team==tk].sum()==1:
                                    flash.append((t,f"LAST {TEAMS[tk][0]} BALL!",TEAMS[tk][1]))
            ids=np.where(alive)[0]
            for i in ids:
                en=[j for j in ids if team[j]!=team[i]]
                if en:
                    dd=pos[en]-pos[i]; k=np.argmin(np.linalg.norm(dd,axis=1))
                    u=dd[k]/(np.linalg.norm(dd[k])+1e-9); vel[i]+=u*spd(rad[i])*STEER*(1+0.12*(N-len(ids)))*h
                vel[i]+=rng.normal(0,30,2)*h*10
                s=np.linalg.norm(vel[i])+1e-9; vel[i]*=spd(rad[i])/s
        mass=np.array([(rad[(team==k)&alive]**2).sum() for k in range(NT)])
        L=int(np.argmax(mass))
        if leader is not None and L!=leader: lead_flips.append(round(t,1))
        leader=L
    if done is None and not zone_flashed and t>=Z0: zone_flashed=True; flash.append((t,"ZONE CLOSING!",(255,90,90)))
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        if R<400: dr.ellipse([CX-406,CY-406,CX+406,CY+406],outline=(70,30,40),width=3)
        dr.ellipse([CX-R-6,CY-R-6,CX+R+6,CY+R+6],outline=(255,90,90) if R<400 else (240,240,255),width=6)
        for i in np.where(alive)[0]:
            x,y=pos[i]; r=rad[i]; c=TEAMS[team[i]][1]
            dr.ellipse([x-r,y-r,x+r,y+r],fill=c,outline=(255,255,255) if (done is not None and team[i]==winner) else None,width=4)
        dr.text((W/2,180),"TEAM BATTLE ROYALE",font=fT,anchor="mm",fill=(255,210,60))
        dr.text((W/2,250),"4 teams × 6 balls. Last team wins!",font=fS,anchor="mm",fill=(255,255,255))
        # team panel: name + balls alive
        for k in range(NT):
            x=W/2+(k-1.5)*250; nm,c=TEAMS[k]; na=int(alive[team==k].sum()); out=na==0
            col=(80,80,90) if out else c
            dr.rounded_rectangle([x-115,305,x+115,415],radius=18,outline=col,width=4,fill=(255,255,255) if (done is not None and k==winner) else None)
            dr.text((x,335),nm,font=fP,anchor="mm",fill=(20,20,30) if (done is not None and k==winner) else col)
            for m in range(PER):
                dx=x+(m-2.5)*34; on=m<na
                dr.ellipse([dx-12,383-12,dx+12,383+12],fill=c if on else (45,45,55))
            if out: dr.line([x-100,320,x+100,400],fill=(255,80,80),width=6); dr.line([x-100,400,x+100,320],fill=(255,80,80),width=6)
        # mass share bar
        tot=sum((rad[(team==k)&alive]**2).sum() for k in range(NT)); x0=90; bw=W-180; cur=x0
        for k in range(NT):
            w=bw*(rad[(team==k)&alive]**2).sum()/tot
            if w>0: dr.rectangle([cur,440,cur+w,462],fill=TEAMS[k][1]); cur+=w
        if done is not None:
            dr.text((W/2,1385),f"{TEAMS[winner][0]} TEAM WINS!",font=fW if len(TEAMS[winner][0])<5 else ImageFont.truetype(F,84),anchor="mm",fill=TEAMS[winner][1])
        else:
            act=[(ft,txt,col) for (ft,txt,col) in flash if 0<=t-ft<1.5]
            if act:
                ft,txt,col=act[-1]; dr.text((W/2,1385),txt,font=fW if dr.textlength(txt,font=fW)<980 else fC if False else ImageFont.truetype(F,72),anchor="mm",fill=col)
            else:
                dr.text((W/2,1385),"Which team wins?",font=fS,anchor="mm",fill=(200,200,220))
                dr.text((W/2,1445),"Pick yours in the comments!",font=fS,anchor="mm",fill=(200,200,220))
        m,s=divmod(int(min(t,done if done else t)),60); dr.text((W/2,1500),f"{m}:{s:02d}",font=fS,anchor="mm",fill=(120,220,140))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,1),"winner",None if winner is None else TEAMS[winner][0],"dur",round(fr/FPS,1),
      "teams_out",{TEAMS[k][0]:round(v,1) for k,v in sorted(team_out.items(),key=lambda x:x[1])},"flips",len(lead_flips),"last_flip",lead_flips[-1] if lead_flips else None,
      "balls_left",int(alive.sum()))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
