"""World Cup Battle Royale: 16 country balls, 1v1 knockout bracket played in mini-arenas.
Round of 16 (8 arenas) -> quarter-finals (4) -> semi-finals (2) -> final (1 big arena).
In each match two balls chase each other; on contact the winner of the bite (probability ~ area share)
takes a chunk of the other's area. A ball pops when it gets too small -> its country is out.
Usage: python3 generator/world_cup.py OUT.mp4 SEED [--long] [--dry]
Env: BITES=r16,qf,sf,f (area fraction per bite) SPEEDS=r16,qf,sf,f (arena radii per second)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=4; MAXDUR=95
CT=[("USA",(60,110,235)),("BRA",(0,175,80)),("GER",(255,200,0)),("TUR",(230,35,45)),("ARG",(125,195,255)),("JPN",(245,245,245)),
("FRA",(35,55,170)),("ESP",(150,15,40)),("ITA",(0,115,55)),("MEX",(115,65,30)),("ENG",(170,170,185)),("NED",(225,85,0)),
("POR",(110,170,40)),("KOR",(240,60,130)),("MAR",(0,85,70)),("CRO",(205,165,105))]
NAMES=[c[0] for c in CT]; COLS=[c[1] for c in CT]; N=16
rng=np.random.default_rng(SEED)
DEF_B="0.08,0.09,0.08,0.045" if not LONG else "0.03,0.028,0.024,0.013"
DEF_S="2.2,2.0,1.9,1.5" if not LONG else "1.3,1.2,1.15,1.0"
BITES=[float(x) for x in os.environ.get('BITES',DEF_B).split(',')]
SPEEDS=[float(x) for x in os.environ.get('SPEEDS',DEF_S).split(',')]
R0=0.30; POPA=0.12; STEER=float(os.environ.get('STEER','15')); NOISE=float(os.environ.get('NOISE','0.8')); REST=float(os.environ.get('REST','1.0')); GAP=float(os.environ.get('GAP','1.3')); EXP=float(os.environ.get('EXP','2.5')); TAU=float(os.environ.get("TAU","3" if not LONG else "16"))
ROUNDS=["ROUND OF 16","QUARTER-FINALS","SEMI-FINALS","FINAL"]
# arena layouts per round: list of (cx,cy,R) in pixels; arena region y 390..1320
def layout(k):
    if k==0: return [(270+540*(i%2),505+235*(i//2),100) for i in range(8)]
    if k==1: return [(270+540*(i%2),620+460*(i//2),215) for i in range(4)]
    if k==2: return [(540,610,225),(540,1095,225)]
    return [(540,860,400)]
sr=44100; audio=np.zeros(sr*MAXDUR)
def tone(t,f,L,a,decay):
    st=int(t*sr); n=int(L*sr); tt=np.arange(n)/sr
    if 0<=st and st+n<len(audio): audio[st:st+n]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
order=list(rng.permutation(N))  # bracket order
alive=np.ones(N,bool); elim_t={}
class Match:
    def __init__(s,a,b,spd,bite):
        s.p=[a,b]; s.area=np.array([1.0,1.0]); s.spd=spd; s.bite=bite
        th=rng.uniform(0,2*np.pi); s.pos=np.array([[-.45*np.cos(th),-.45*np.sin(th)],[.45*np.cos(th),.45*np.sin(th)]])
        v=rng.uniform(0,2*np.pi,2); s.vel=np.stack([np.cos(v),np.sin(v)],1)*spd
        s.t0=T_NOW; s.cool=-9; s.winner=None; s.t_end=None; s.flips=0; s.lead=0
    def rad(s,i): return R0*np.sqrt(max(s.area[i],0))
    def step(s,t,h,aR):
        if s.winner is not None: return
        for i in range(2):
            s.pos[i]+=s.vel[i]*h; d=np.linalg.norm(s.pos[i]); r=s.rad(i)
            if d>1-r:
                n=s.pos[i]/d; s.pos[i]=n*(1-r); vn=s.vel[i]@n
                if vn>0: s.vel[i]-=2*vn*n
        d=s.pos[1]-s.pos[0]; dist=np.linalg.norm(d)+1e-9; r0,r1=s.rad(0),s.rad(1)
        if dist<r0+r1:
            n=d/dist; ov=r0+r1-dist; m0,m1=s.area
            s.pos[0]-=n*ov*m1/(m0+m1); s.pos[1]+=n*ov*m0/(m0+m1)
            rv=(s.vel[1]-s.vel[0])@n
            if rv<0: imp=(1+REST)*rv/(m0+m1); s.vel[0]+=imp*m1*n; s.vel[1]-=imp*m0*n
            if t-s.cool>0.22:
                s.cool=t; pw=m0**EXP/(m0**EXP+m1**EXP); e,v=(0,1) if rng.random()<pw else (1,0)
                take=min(s.bite*(1+(t-s.t0)/TAU),s.area[v]); s.area[e]+=take; s.area[v]-=take
                tone(t,260+s.area[e]*140,0.05,0.10 if aR<300 else 0.2,60)
                ld=np.sign(s.area[0]-s.area[1])
                if ld!=0 and s.lead!=0 and ld!=s.lead: s.flips+=1
                if ld!=0: s.lead=ld
                if s.area[v]<POPA:
                    s.area[e]+=s.area[v]; s.area[v]=0; s.winner=e; s.t_end=t
                    alive[s.p[v]]=False; elim_t[s.p[v]]=t
                    tone(t,180,0.25,0.3,14); tone(t,900,0.12,0.12,30)
        for i in range(2):
            o=s.pos[1-i]-s.pos[i]; u=o/(np.linalg.norm(o)+1e-9)
            s.vel[i]+=(u*s.spd-s.vel[i])*min(1,STEER*h)+rng.normal(0,1,2)*s.spd*NOISE*h
            sp=s.spd*(1/np.sqrt(max(s.area[i],.05)))**0.25; s.vel[i]*=sp/(np.linalg.norm(s.vel[i])+1e-9)
T_NOW=0.0; rk=0; matches=[Match(order[2*i],order[2*i+1],SPEEDS[0],BITES[0]) for i in range(8)]
round_start=[0.0]; round_end=[]; flash=[(0.0,"ROUND OF 16",(255,210,60))]
done=None; champ=None; fr=0; pause_until=None; final_match=None
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    fT=ImageFont.truetype(F,62); fS=ImageFont.truetype(F,46); fW=ImageFont.truetype(F,92); fR=ImageFont.truetype(F,15); fL=ImageFont.truetype(F,30); fC=ImageFont.truetype(F,76); FN={}
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","26","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
def tc(c): return (0,0,0) if sum(c)>400 else (255,255,255)
while True:
    t=fr/FPS
    if done is not None and t>done+3.5: break
    if t>MAXDUR-1: break
    L=layout(rk)
    if done is None and pause_until is None:
        for _ in range(SUB):
            for m,(cx,cy,aR) in zip(matches,L): m.step(t,dt/SUB,aR)
        if all(m.winner is not None for m in matches):
            round_end.append(t)
            if rk==3:
                done=t; champ=matches[0].p[matches[0].winner]; final_match=matches[0]
                for k,f in enumerate([523,659,784,1047]): tone(t+0.15*k,f,0.45,0.25,5)
            else: pause_until=t+GAP
    elif done is None and t>=pause_until:
        ws=[m.p[m.winner] for m in matches]; rk+=1; T_NOW=t; pause_until=None; round_start.append(t)
        matches=[Match(ws[2*i],ws[2*i+1],SPEEDS[rk],BITES[rk]) for i in range(len(ws)//2)]
        flash.append((t,ROUNDS[rk]+("!" if rk==3 else ""),(255,90,90) if rk==3 else (255,210,60)))
        for k,f in enumerate([440,660]): tone(t+0.1*k,f,0.25,0.18,8)
        L=layout(rk)
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        dr.text((W/2,185),"WORLD CUP BATTLE ROYALE",font=fT,anchor="mm",fill=(255,210,60))
        dr.text((W/2,245),"16 countries · 1v1 knockout",font=fS,anchor="mm",fill=(255,255,255))
        for k in range(N):
            c=order[k]; x=W/2+(k-7.5)*64; y=322; col=COLS[c] if alive[c] else (45,45,55)
            if k%2==0 and k>0: pass
            dr.ellipse([x-24,y-24,x+24,y+24],fill=col,outline=(255,210,60) if (done is not None and c==champ) else None,width=4)
            dr.text((x,y),NAMES[c],font=fR,anchor="mm",fill=tc(col) if alive[c] else (110,110,120))
            if not alive[c]: dr.line([x-17,y-17,x+17,y+17],fill=(255,80,80),width=4); dr.line([x-17,y+17,x+17,y-17],fill=(255,80,80),width=4)
        for m,(cx,cy,aR) in zip(matches,L):
            fin=m.winner is not None
            oc=COLS[m.p[m.winner]] if fin else ((255,90,90) if rk==3 else (240,240,255))
            dr.ellipse([cx-aR-5,cy-aR-5,cx+aR+5,cy+aR+5],outline=oc,width=5 if aR<300 else 7)
            for i in range(2):
                if fin and i!=m.winner: continue
                x,y=cx+m.pos[i][0]*aR,cy+m.pos[i][1]*aR; r=m.rad(i)*aR; c=COLS[m.p[i]]
                dr.ellipse([x-r,y-r,x+r,y+r],fill=c)
                fz=min(64,int(0.62*r))
                if fz>=12:
                    fnt=FN.get(fz) or FN.setdefault(fz,ImageFont.truetype(F,fz))
                    dr.text((x,y),NAMES[m.p[i]],font=fnt,anchor="mm",fill=tc(c))
            if rk==3:
                a=m.area; tot=a.sum(); x0,x1=140,940; y0=1290; xm=x0+(x1-x0)*a[0]/tot
                dr.rectangle([x0,y0,xm,y0+26],fill=COLS[m.p[0]]); dr.rectangle([xm,y0,x1,y0+26],fill=COLS[m.p[1]])
                dr.text((x0-10,y0+13),NAMES[m.p[0]],font=fL,anchor="rm",fill=(255,255,255)); dr.text((x1+10,y0+13),NAMES[m.p[1]],font=fL,anchor="lm",fill=(255,255,255))
        if done is not None:
            dr.text((W/2,1385),f"{NAMES[champ]} WINS THE CUP!",font=fC,anchor="mm",fill=(255,210,60))
            dr.text((W/2,1460),"Did you guess right? Comment!",font=fS,anchor="mm",fill=(200,200,220))
        else:
            fl=[(ft,txt,col) for ft,txt,col in flash if 0<=t-ft<1.6]
            if fl: dr.text((W/2,1385),fl[-1][1],font=fW,anchor="mm",fill=fl[-1][2])
            else: dr.text((W/2,1385),"Who lifts the cup? Comment!",font=fS,anchor="mm",fill=(200,200,220))
            m_,s_=divmod(int(t),60); dr.text((W/2,1460),f"{m_}:{s_:02d}",font=fS,anchor="mm",fill=(120,220,140))
        ff.stdin.write(img.tobytes())
    fr+=1
fm=final_match
print("seed",SEED,"rounds",[round(x,1) for x in round_end],"done",None if done is None else round(done,1),"champ",None if champ is None else NAMES[champ],
      "final",None if fm is None else f"{NAMES[fm.p[0]]}-{NAMES[fm.p[1]]} flips {fm.flips}","dur",round(fr/FPS,1))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
