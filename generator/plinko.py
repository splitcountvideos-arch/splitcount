"""Plinko race: N balls fall through a peg board into 7 colored cups - which cup wins?
A dropper sweeps left-right, so the race stays close and the lead keeps changing.
Usage: python3 generator/plinko.py OUT.mp4 SEED [--long] [--dry]
       short: N=700 RATE=60   long: N=3000 RATE=51 (spawning stops ~59 s, winner at ~1:01)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=6; h=dt/SUB
N=int(os.environ.get('N','3000' if LONG else '700')); RATE=float(os.environ.get('RATE','51' if LONG else '60'))
EDGE=float(os.environ.get("EDGE","90")); GRAV=1800.; BR=7.; PR=6.; X0,X1=120,960; NC=7; CW=(X1-X0)/NC
PY0,PDY,NR,PDX=540,50,13,60; CUPY=1205; CUPB=1380; DROPY=470
NAMES=["RED","ORANGE","YELLOW","GREEN","BLUE","PURPLE","PINK"]
COLS=[(255,80,80),(255,150,50),(255,220,60),(90,220,110),(70,150,255),(170,100,255),(255,110,200)]
rng=np.random.default_rng(SEED)
pegs=[]
for r in range(NR):
    off=0 if r%2==0 else PDX/2
    for x in np.arange(X0+PDX/2+off-PDX/2, X1+1, PDX):
        if X0+8<x<X1-8: pegs.append((x,PY0+r*PDY))
pegs=np.array(pegs)
P=np.zeros((0,2)); V=np.zeros((0,2)); C=np.zeros(0,int)
counts=np.zeros(NC,int); spawned=0; landed=0; leader=-1; flips=[]; done=None; fr=0
sr=44100; audio=np.zeros(sr*100); last_tick=-1; last_land=-1
def tone(t,f,L,a,decay):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*decay)*a
PENT=[392,440,523,587,659,784,880]
flash=[]; acc=0.
MS=[15,30,45] if LONG else []
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,x,y,s,size,col,maxw=960,bg=False):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.8,x+w2,y+size*0.8],radius=24,fill=(12,12,20),outline=(80,80,100),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    base=Image.new("RGB",(W,H),(12,12,20)); bd=ImageDraw.Draw(base)
    for x,y in pegs: bd.ellipse([x-PR,y-PR,x+PR,y+PR],fill=(200,200,215))
    bd.line([(X0,500),(X0,CUPB)],fill=(230,230,240),width=5); bd.line([(X1,500),(X1,CUPB)],fill=(230,230,240),width=5)
    bd.line([(X0,CUPB),(X1,CUPB)],fill=(230,230,240),width=5)
    for k in range(1,NC): x=X0+k*CW; bd.line([(x,CUPY),(x,CUPB)],fill=(230,230,240),width=4)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
while True:
    t=fr/FPS
    if done is not None and t>done+(4.5 if LONG else 3.5): break
    if t>95: break
    if done is None:
        for ms in MS:
            if abs(t-ms)<dt/2: flash.append((t,f"{ms} SECONDS!",(255,210,60))); tone(t,880,0.4,0.2,5)
        if LONG and abs(t-50)<dt/2: flash.append((t,"LAST 10 SECONDS!",(255,120,90))); tone(t,990,0.5,0.25,4)
        acc+=RATE*dt; k=min(int(acc),N-spawned); acc-=int(acc)
        if k>0:
            ph=(t/2.37+0.3)%1; tri=1-abs(2*ph-1)  # triangle sweep -> near-uniform drop x
            dx=X0+EDGE+tri*(X1-X0-2*EDGE)+rng.normal(0,12,k)
            P=np.vstack([P,np.c_[dx,np.full(k,DROPY)+rng.uniform(-6,6,k)]]); V=np.vstack([V,np.c_[rng.normal(0,30,k),rng.uniform(0,60,k)]])
            C=np.r_[C,(rng.integers(0,NC,k))]; spawned+=k
        for _ in range(SUB):
            if not len(P): break
            V[:,1]+=GRAV*h; P+=V*h
            r=np.clip(np.round((P[:,1]-PY0)/PDY).astype(int),0,NR-1); off=np.where(r%2==0,0,PDX/2)
            cx=np.round((P[:,0]-X0-off)/PDX)*PDX+X0+off; cy=PY0+r*PDY
            d=P-np.c_[cx,cy]; dist=np.linalg.norm(d,axis=1)+1e-9
            hit=(dist<BR+PR)&(cx>X0+8)&(cx<X1-8)
            if hit.any():
                n=d[hit]/dist[hit,None]; vn=(V[hit]*n).sum(1); m=vn<0
                Vh=V[hit]; Vh[m]-=(1.45*vn[m])[:,None]*n[m]; Vh[:,0]+=rng.normal(0,25,len(Vh)); V[hit]=Vh*0.92
                P[hit]=np.c_[cx[hit],cy[hit]]+n*(BR+PR+0.5)
                if m.any() and t-last_tick>0.04: last_tick=t; tone(t,1400+rng.uniform(-200,200),0.04,0.03,60)
            lw=P[:,0]<X0+BR+3; P[lw,0]=X0+BR+3; V[lw,0]=np.abs(V[lw,0])*0.5
            rw=P[:,0]>X1-BR-3; P[rw,0]=X1-BR-3; V[rw,0]=-np.abs(V[rw,0])*0.5
            inn=P[:,1]>CUPY
            if inn.any():
                cups=np.clip(((P[inn,0]-X0)//CW).astype(int),0,NC-1)
                for c in cups:
                    counts[c]+=1; landed+=1
                    if t-last_land>0.05: last_land=t; tone(t,PENT[c],0.15,0.12,18)
                P=P[~inn]; V=V[~inn]; C=C[~inn]
                top=int(np.argmax(counts)); srt=np.sort(counts)
                if srt[-1]>srt[-2] and top!=leader:
                    if leader>=0: flips.append(t); flash.append((t,"LEAD CHANGE!",(120,220,255))); tone(t,660,0.25,0.18,8)
                    leader=top
        if spawned>=N and not len(P):
            done=t; srt=np.sort(counts); flash.append((t,f"{NAMES[leader]} WINS!",COLS[leader]))
            tone(t,523,0.6,0.25,3); tone(t+0.12,659,0.6,0.25,3); tone(t+0.24,784,0.9,0.3,2)
    if not DRY:
        img=base.copy(); dr=ImageDraw.Draw(img)
        mx=max(counts.max(),1)
        for c in range(NC):
            hgt=counts[c]/max(mx,N/NC*1.05*min(1,landed/N+0.05))*118
            x=X0+c*CW
            dr.rectangle([x+5,CUPB-3-hgt,x+CW-5,CUPB-3],fill=COLS[c])
            text(dr,x+CW/2,CUPY+18,str(counts[c]),34,(255,255,255),maxw=CW-8)
            if done is not None and c==leader and (t-done)%0.5<0.3: dr.rectangle([x+2,CUPY-4,x+CW-2,CUPB+2],outline=(255,255,255),width=5)
        for (x,y),c in zip(P,C): dr.ellipse([x-BR,y-BR,x+BR,y+BR],fill=(255,255,255))
        if spawned<N:
            ph=(t/2.37+0.3)%1; tri=1-abs(2*ph-1); dxp=X0+EDGE+tri*(X1-X0-2*EDGE)
            dr.polygon([(dxp-22,DROPY-26),(dxp+22,DROPY-26),(dxp,DROPY-4)],fill=(255,230,150))
        text(dr,W/2,180,f"{N:,} balls · 7 cups",64,(255,255,255))
        text(dr,W/2,255,"Which cup wins?" if not LONG else "Which cup has the most at the end?",54,(255,210,60))
        if leader>=0:
            if done is None: text(dr,W/2,370,f"LEADER: {NAMES[leader]}",80,COLS[leader])
            else: text(dr,W/2,370,f"{NAMES[leader]} WINS!",92,COLS[leader])
        else: text(dr,W/2,370,"GUESS NOW!",80,(255,255,255))
        if done is not None and t-done>0.8:
            srt=np.sort(counts); text(dr,W/2,880,f"won by {srt[-1]-srt[-2]} ball{'s' if srt[-1]-srt[-2]!=1 else ''}!",80,(255,210,60),bg=True)
            text(dr,W/2,1010,"Was your guess right?",56,(255,255,255),bg=True)
        fl=[(ft,s,c) for ft,s,c in flash if 0<=t-ft<1.2]
        if fl: text(dr,W/2,1435,fl[-1][1],76,fl[-1][2])
        else: text(dr,W/2,1435,"Guess the winner in the comments!" if done is None else "Tell us in the comments!",46,(200,200,220))
        tt=t if done is None else done; m_,s_=divmod(tt,60)
        if LONG:
            col=(120,220,140) if tt<45 else (255,210,60)
            text(dr,W/2,1500,f"{int(m_)}:{s_:05.2f}  ·  {landed:,} / {N:,} balls",46,col)
        else: text(dr,W/2,1500,f"{int(m_)}:{s_:05.2f}  ·  {landed:,} / {N:,} balls",46,(120,220,140))
        ff.stdin.write(img.tobytes())
    fr+=1
srt=np.sort(counts)
print("seed",SEED,"done",None if done is None else round(done,2),"dur",round(fr/FPS,1),"winner",NAMES[leader],"margin",srt[-1]-srt[-2],"flips",len(flips),"lastflip",round(flips[-1],2) if flips else None,"counts",counts.tolist())
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
