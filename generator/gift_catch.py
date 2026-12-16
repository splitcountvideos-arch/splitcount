"""Gift catch: 6 color balls bounce in a circle while Christmas gifts fall from the top.
Every gift a ball touches = +1. First color to 10 gifts wins. Short 8-12 s, loop ending.
Usage: RATE=7 python3 generator/gift_catch.py OUT.mp4 SEED [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,900,400; dt=1/FPS; SUB=6
SPEED=float(os.environ.get('SPEED','560')); RB=float(os.environ.get('RB','46')); GS=22
RATE=float(os.environ.get('RATE','7')); GV0=float(os.environ.get('GV0','260')); GACC=float(os.environ.get('GACC','220'))
GOAL=10; NAMES=["RED","BLUE","GREEN","YELLOW","PURPLE","ORANGE"]
COLS=[(230,45,55),(50,110,235),(40,175,85),(250,210,40),(140,75,215),(255,140,30)]
TXT=[(255,255,255),(255,255,255),(255,255,255),(20,20,20),(255,255,255),(20,20,20)]
GCOL=[(230,40,60),(40,170,90),(70,130,240),(245,245,245),(250,200,50)]
N=6; rng=np.random.default_rng(SEED)
ang0=2*np.pi*np.arange(N)/N+rng.uniform(-0.25,0.25,N); rr=rng.uniform(120,R-RB-40,N)
START=np.stack([CX+np.cos(ang0)*rr,CY+np.sin(ang0)*rr],1); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
score=np.zeros(N,int); gifts=[]  # [x,y,vy,colidx,rot]
def spawn(y=None):
    x=CX+rng.uniform(-R+60,R-60); yy=CY-np.sqrt(max(R*R-(x-CX)**2,0))+30 if y is None else y
    gifts.append([x,yy,GV0,int(rng.integers(len(GCOL))),rng.uniform(-0.3,0.3)])
# frame 1 already mid-action: gifts raining
for k in range(10):
    x=CX+rng.uniform(-R+60,R-60); top=CY-np.sqrt(R*R-(x-CX)**2)+30; bot=CY+np.sqrt(R*R-(x-CX)**2)-30
    gifts.append([x,rng.uniform(top,min(bot,CY+150)),GV0,int(rng.integers(len(GCOL))),rng.uniform(-0.3,0.3)])
sr=44100; MAXT=16; audio=np.zeros(sr*(MAXT+6)); lastsnd=np.full(N,-9.0)
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
done=None; winner=None; fr=0; HOLD=1.5; FADE=0.5; parts=[]; acc=0.0
leader=-1; flips=0; lastflip=0; history=[]
while True:
    t=fr/FPS
    if done is not None and t>done+HOLD+FADE: break
    if t>MAXT: break
    if done is None:
        acc+=RATE*dt
        while acc>=1: acc-=1; spawn()
        h=dt/SUB
        for _ in range(SUB):
            pos+=vel*h
            for i in range(N):
                for j in range(i+1,N):
                    d=pos[j]-pos[i]; dist=np.hypot(*d)
                    if dist<2*RB and dist>1e-6:
                        n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            vel[i]+=vr*n; vel[j]-=vr*n
                            if t-lastsnd[i]>0.08: lastsnd[i]=t; tone(t,260+25*i,0.06,0.05,45)
            for i in range(N):
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0: vel[i]-=2*vn*n
                    if t-lastsnd[i]>0.08: lastsnd[i]=t; tone(t,420+40*i,0.05,0.05,40)
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
            keep=[]
            for g in gifts:
                g[2]+=GACC*h; g[1]+=g[2]*h
                hit=-1
                for i in range(N):
                    if np.hypot(pos[i][0]-g[0],pos[i][1]-g[1])<RB+GS: hit=i; break
                if hit>=0 and done is None:
                    score[hit]+=1; tone(t,600+60*score[hit],0.14,0.16,16); tone(t+0.04,900+90*score[hit],0.1,0.1,20)
                    for k in range(14):
                        aa=rng.uniform(0,2*np.pi); s2=rng.uniform(150,500)
                        parts.append([g[0],g[1],np.cos(aa)*s2,np.sin(aa)*s2,t,GCOL[g[3]] if k%2 else (255,230,120)])
                    if score[hit]>=GOAL:
                        done=t; winner=hit
                        for k,f in enumerate([523,659,784,1047]): tone(t+0.15+0.08*k,f,0.5,0.22,4)
                    continue
                if np.hypot(g[0]-CX,g[1]-CY)>R-GS and g[1]>CY: continue
                keep.append(g)
            gifts=keep
            if done is not None: break
        m=score.max(); top=np.flatnonzero(score==m)
        if m>0 and len(top)==1 and top[0]!=leader:
            if leader>=0: flips+=1; lastflip=t
            leader=top[0]
    else:
        for i in range(N): pos[i]+=vel[i]*dt; vel[i]*=0.85
        for g in gifts: g[2]+=GACC*dt; g[1]+=g[2]*dt
        gifts=[g for g in gifts if not (np.hypot(g[0]-CX,g[1]-CY)>R-GS and g[1]>CY)]
    history.append(score.copy())
    if not DRY:
        if fr==0:
            from PIL import Image, ImageDraw, ImageFont
            F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
            def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
            def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
                while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
                if bg:
                    w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(90,90,110),width=3)
                dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
            ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
            snow=np.random.default_rng(1).uniform(0,1,(70,3))
        img=Image.new("RGB",(W,H),(12,16,30)); dr=ImageDraw.Draw(img)
        for sx,sy,ss in snow:
            y=(sy*H+t*60*(0.5+ss))%H; dr.ellipse([sx*W-2-2*ss,y-2-2*ss,sx*W+2+2*ss,y+2+2*ss],fill=(70,80,110))
        fade=0.0
        if done is not None and t>done+HOLD: fade=min(1,(t-done-HOLD)/FADE)
        dr.ellipse([CX-R-8,CY-R-8,CX+R+8,CY+R+8],outline=(235,235,245),width=14)
        for g in gifts:
            if fade>0.6: continue
            x,y=g[0],g[1]; c=GCOL[g[3]]
            dr.rectangle([x-GS,y-GS+4,x+GS,y+GS],fill=c,outline=(20,20,30),width=2)
            rc=(250,210,60) if g[3]!=4 else (220,40,60)
            dr.rectangle([x-4,y-GS+4,x+4,y+GS],fill=rc); dr.rectangle([x-GS,y-1,x+GS,y+7],fill=rc)
            dr.ellipse([x-13,y-GS-6,x-1,y-GS+6],outline=rc,width=4); dr.ellipse([x+1,y-GS-6,x+13,y-GS+6],outline=rc,width=4)
        for p in parts:
            age=t-p[4]
            if 0<=age<0.5 and fade==0:
                x=p[0]+p[2]*age; y=p[1]+p[3]*age; s=8*(1-age/0.5)+2
                dr.ellipse([x-s,y-s,x+s,y+s],fill=p[5])
        sc_show=score if fade<0.5 else np.zeros(N,int)
        for i in range(N):
            p=pos[i]*(1-fade)+START[i]*fade
            win=done is not None and i==winner and fade==0
            dr.ellipse([p[0]-RB,p[1]-RB,p[0]+RB,p[1]+RB],fill=COLS[i],outline=(255,255,255) if win else (30,30,40),width=7 if win else 3)
            dr.text((p[0],p[1]),str(sc_show[i]),font=font(40),anchor="mm",fill=TXT[i])
        text(dr,180,"First color to catch 10 gifts wins",56,(255,255,255))
        text(dr,262,"Which color wins?",72,(255,210,60))
        # scoreboard
        for i in range(N):
            x=W/2+(i-2.5)*160; y=1370
            dr.rounded_rectangle([x-68,y-34,x+68,y+34],radius=16,fill=COLS[i],outline=(255,255,255) if (done is not None and i==winner and fade==0) else (30,30,40),width=4)
            dr.text((x,y),f"{sc_show[i]}/10",font=font(36),anchor="mm",fill=TXT[i])
        if done is not None and t-done>0.25 and fade<0.35:
            text(dr,1470,f"{NAMES[winner]} WINS!",96,COLS[winner],bg=True)
        else:
            text(dr,1470,"Pick your color in the comments!",44,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
H_=np.array(history)
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],"flips",flips,"lastflip",round(lastflip,2),"final",list(score),"dur",round(fr/FPS,2),"first_catch",round(np.argmax(H_.sum(1)>0)/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as wv: wv.setnchannels(1);wv.setsampwidth(2);wv.setframerate(sr);wv.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
