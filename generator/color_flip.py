"""Color flip: 10 RED vs 10 BLUE balls in a circle. When a red and a blue ball touch,
the ball that HIT (moving harder into the contact) turns the other one its color.
First color to own all 20 balls wins. Short 8-12 s, loop ending (fades back to 10 v 10).
Usage: python3 generator/color_flip.py OUT.mp4 SEED [--dry]   (seed search via --dry: duration + lead flips)"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; CX,CY,R=W/2,930,420; dt=1/FPS; SUB=8
SPEED=float(os.environ.get('SPEED','650')); RB=float(os.environ.get('RB','36')); N=20
COOL=float(os.environ.get('COOL','0.25')); MAXT=13
NAMES=["RED","BLUE"]; COLS=[(240,60,70),(60,130,255)]
rng=np.random.default_rng(SEED)
# start layout: red on the left half, blue on the right half
pts=[]
while len(pts)<N:
    p=np.array([CX,CY])+rng.uniform(-1,1,2)*(R-RB-10)
    if np.hypot(*(p-[CX,CY]))>R-RB-10: continue
    side=0 if len(pts)<N//2 else 1
    if (p[0]<CX-RB)!=(side==0): continue
    if all(np.hypot(*(p-q))>2*RB+8 for q in pts): pts.append(p)
START=np.array(pts); pos=START.copy()
a=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(a),np.sin(a)],1)*SPEED
team=np.array([0]*(N//2)+[1]*(N//2)); last=np.full(N,-9.0); flash=np.full(N,-9.0)
sr=44100; audio=np.zeros(sr*(MAXT+6))
def tone(t,f,L,amp,dec):
    st=int(t*sr); m=int(L*sr); tt=np.arange(m)/sr
    if st+m<len(audio): audio[st:st+m]+=np.sin(2*np.pi*f*tt)*np.exp(-tt*dec)*amp
lead=-1; flips=0; done=None; winner=None; fr=0; conv=0; last_tone=-1; mind=99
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
            for i in range(N):
                for j in range(i+1,N):
                    d=pos[j]-pos[i]; dist=np.hypot(*d)
                    if dist<2*RB and dist>1e-6:
                        n=d/dist; ov=2*RB-dist; pos[i]-=n*ov/2; pos[j]+=n*ov/2
                        vr=(vel[j]-vel[i])@n
                        if vr<0:
                            ai=vel[i]@n; aj=-(vel[j]@n)   # how hard each drives into the contact
                            vel[i]+=vr*n; vel[j]-=vr*n
                            if team[i]!=team[j] and done is None:
                                hit,vic=(i,j) if ai>aj else (j,i)
                                if t-last[vic]>COOL and t-last[hit]>COOL:
                                    team[vic]=team[hit]; last[vic]=t; flash[vic]=t; conv+=1
                                    if t-last_tone>0.03: last_tone=t; tone(t,660 if team[hit]==0 else 880,0.16,0.18,14)
            for i in range(N):
                d=pos[i]-[CX,CY]; dist=np.hypot(*d)
                if dist>R-RB:
                    n=d/dist; vn=vel[i]@n; pos[i]=[CX,CY]+n*(R-RB)
                    if vn>0: vel[i]-=2*vn*n
            sp=np.linalg.norm(vel,axis=1,keepdims=True)+1e-9; vel=vel/sp*SPEED
            c0=int((team==0).sum())
            if done is None and (c0==0 or c0==N):
                done=t; winner=0 if c0==N else 1
                for k,f in enumerate([523,659,784,1047]): tone(t+0.08*k,f,0.5,0.22,4)
                break
        c0=int((team==0).sum()); mind=min(mind,abs(2*c0-N)) if t>4 else mind
        L=0 if c0>N-c0 else (1 if c0<N-c0 else lead)
        if L!=lead and lead>=0: flips+=1
        lead=L
    if not DRY:
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        dr.ellipse([CX-R-7,CY-R-7,CX+R+7,CY+R+7],outline=(230,230,240),width=7)
        fade=0.0
        if done is not None and t>done+END_HOLD: fade=min(1,(t-done-END_HOLD)/FADE)
        for i in range(N):
            if fade>0:
                p=pos[i]*(1-fade)+START[i]*fade; col=COLS[team[i]] if fade<0.5 else COLS[0 if i<N//2 else 1]
            else: p=pos[i]; col=COLS[team[i]]
            age=t-flash[i]
            r=RB*(1+0.35*max(0,1-age/0.25)) if fade==0 else RB
            dr.ellipse([p[0]-r,p[1]-r,p[0]+r,p[1]+r],fill=col,outline=(255,255,255) if age<0.25 or (done is not None and fade==0) else None,width=6)
        text(dr,175,"Every hit flips a ball's color",62,(255,255,255))
        text(dr,255,"RED or BLUE – who takes all 20?",56,(255,210,60))
        c0=int((team==0).sum()) if fade<0.5 else N//2
        # score bar
        x0,x1,y=110,W-110,385; xm=x0+(x1-x0)*c0/N
        dr.rounded_rectangle([x0,y-38,x1,y+38],radius=20,fill=COLS[1])
        if c0>0: dr.rounded_rectangle([x0,y-38,max(xm,x0+40),y+38],radius=20,fill=COLS[0])
        text(dr,y,f"{c0}",48,(255,255,255),x=x0+60); text(dr,y,f"{N-c0}",48,(255,255,255),x=x1-60)
        if done is not None and t-done>0.2 and fade<0.35:
            text(dr,CY,f"{NAMES[winner]} TAKES ALL!",104,COLS[winner],bg=True)
        if done is None or fade>0: text(dr,1420,"Pick RED or BLUE in the comments!",50,(200,200,220))
        else: text(dr,1420,"Did your color win?",58,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
print("seed",SEED,"done",None if done is None else round(done,2),"winner",None if winner is None else NAMES[winner],"flips",flips,"conv",conv,"closest_after4s",mind,"dur",round(fr/FPS,2))
if not DRY:
    ff.stdin.close(); ff.wait()
    a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT])
    os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
