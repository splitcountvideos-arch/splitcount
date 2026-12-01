"""Wall paint war: 8 country balls bounce in a circle; every wall bounce paints an arc of the wall in
that country's color (over anyone else's paint). Who owns the most wall when the clock runs out?
Usage: python3 generator/wall_paint.py OUT.mp4 SEED GAME_SECONDS [--long] [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); T=float(sys.argv[3]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=6; CX,CY,R=W/2,900,400; BR=36.0; NB=720
SPEED=float(os.environ.get("SPEED","520")); P0=float(os.environ.get("P0","14")); P1=float(os.environ.get("P1","34"))
C=[("USA",(60,110,235)),("BRA",(0,175,80)),("GER",(255,200,0)),("TUR",(230,35,45)),
   ("IND",(255,135,20)),("ARG",(125,195,255)),("JPN",(245,245,245)),("AUS",(0,190,175))]
N=len(C); rng=np.random.default_rng(SEED); rv=np.random.default_rng(SEED+7)
ang=np.arange(N)*2*np.pi/N+rng.uniform(0,1); pos=np.stack([CX+np.cos(ang)*200,CY+np.sin(ang)*200],1)
th=rng.uniform(0,2*np.pi,N); vel=np.stack([np.cos(th),np.sin(th)],1)*SPEED
wall=-np.ones(NB,int); leader=-1; lead_changes=[]; flash=[]; parts=[]; fr=0; hits=np.zeros(N,int)
sr=44100; audio=np.zeros(int(sr*(T+8)))
def tone(t,f,L,a,dec):
    st=int(t*sr); x=np.arange(int(L*sr))/sr
    if st+len(x)<len(audio): audio[st:st+len(x)]+=np.sin(2*np.pi*f*x)*np.exp(-x*dec)*a
def shares(): return np.array([(wall==i).sum() for i in range(N)])/NB*100
END=T+(5.0 if LONG else 3.5)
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
MIL=[(15,"0:15"),(30,"HALF TIME"),(45,"0:45"),(T-10,"10 SECONDS LEFT!")] if LONG else [(T-5,"5 SECONDS LEFT!")]
mshown=set()
while True:
    t=fr/FPS
    if t>END: break
    live=t<T
    if live:
        pw=P0+(P1-P0)*min(1,t/T)   # paint width in degrees grows over time
        for _ in range(SUB):
            h=dt/SUB; pos+=vel*h
            for a in range(N):
                for b in range(a+1,N):
                    d=pos[a]-pos[b]; L=np.linalg.norm(d)
                    if L<2*BR:
                        nv=d/(L+1e-9); r=((vel[a]-vel[b])*nv).sum()
                        if r<0: vel[a]-=r*nv; vel[b]+=r*nv
                        ov=2*BR-L; pos[a]+=nv*ov/2; pos[b]-=nv*ov/2
            d=pos-[CX,CY]; dist=np.linalg.norm(d,axis=1)
            for i in np.where(dist>R-BR)[0]:
                nrm=d[i]/dist[i]; pos[i]=[CX,CY]+nrm*(R-BR); vn=(vel[i]*nrm).sum()
                if vn<=0: continue
                vel[i]-=2*vn*nrm; a=rng.normal(0,0.18); ca,sa=np.cos(a),np.sin(a)
                vel[i]=np.array([vel[i][0]*ca-vel[i][1]*sa,vel[i][0]*sa+vel[i][1]*ca])
                vel[i]*=SPEED/np.linalg.norm(vel[i])
                if (vel[i]*nrm).sum()>-50: vel[i]-=nrm*120; vel[i]*=SPEED/np.linalg.norm(vel[i])
                hang=np.degrees(np.arctan2(nrm[1],nrm[0]))%360; c=int(hang*2); hw=int(pw)
                wall[[(c+k)%NB for k in range(-hw,hw+1)]]=i; hits[i]+=1
                tone(t,330+40*i,0.08,0.12,40)
                for _ in range(8):
                    q=rng.uniform(0,2*np.pi); sp=rng.uniform(60,220)
                    parts.append([pos[i][0]+nrm[0]*BR,pos[i][1]+nrm[1]*BR,np.cos(q)*sp-nrm[0]*120,np.sin(q)*sp-nrm[1]*120,0.5,C[i][1]])
        s=shares(); top=int(np.argmax(s))
        if s[top]>0 and top!=leader and (leader<0 or s[top]>s[leader]+0.3):
            if leader>=0:
                lead_changes.append((round(t,2),C[top][0]))
                if not flash or t-flash[-1][0]>2.0: flash.append((t,f"NEW LEADER: {C[top][0]}!",C[top][1])); tone(t,880,0.25,0.15,8); tone(t,1175,0.25,0.1,8)
            leader=top
        for mt,ms in MIL:
            if t>=mt and mt not in mshown: mshown.add(mt); flash.append((t,ms,(255,255,255))); tone(t,660,0.3,0.15,6)
        if LONG and T-5<=t and int(T-t)+1 not in mshown and t<T: k=int(T-t)+1; mshown.add(k); tone(t,520,0.12,0.2,15)
    else:
        if fr==int(T*FPS)+1:
            s=shares(); top=int(np.argmax(s)); leader=top
            for k,f in enumerate([523,659,784,1047]): tone(t+k*0.12,f,0.6,0.22,4)
    for q in parts: q[0]+=q[2]*dt; q[1]+=q[3]*dt; q[4]-=dt
    parts=[q for q in parts if q[4]>0]
    if not DRY:
        s=shares(); order=list(np.argsort(-s))
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        if not live and t-T<0.15: img.paste((60,60,80),[0,0,W,H])
        dr.ellipse([CX-R-28,CY-R-28,CX+R+28,CY+R+28],fill=(40,40,55)); dr.ellipse([CX-R,CY-R,CX+R,CY+R],fill=(18,18,28))
        # painted ring
        k=0
        while k<NB:
            o=wall[k]; j=k
            while j<NB and wall[j]==o: j+=1
            if o>=0: dr.arc([CX-R-26,CY-R-26,CX+R+26,CY+R+26],k/2,j/2+0.3,fill=C[o][1],width=26)
            k=j
        for q in parts:
            r_=6*q[4]/0.5+1; dr.ellipse([q[0]-r_,q[1]-r_,q[0]+r_,q[1]+r_],fill=q[5])
        for i in range(N):
            x,y=pos[i]; col=C[i][1]
            dr.ellipse([x-BR,y-BR,x+BR,y+BR],fill=col,outline=(255,255,255) if i==leader else (20,20,30),width=4)
            dr.text((x,y),C[i][0],font=font(24),anchor="mm",fill=(15,15,20) if sum(col)>450 else (255,255,255))
        text(dr,170,"Every bounce paints the wall",62,(255,255,255))
        text(dr,245,"Who owns the most wall at 1:00?" if LONG else "Who owns the most wall?",52,(255,210,60))
        tt=min(t,T); rem=max(0,T-tt)
        if LONG: clock=f"{int(tt//60)}:{tt%60:05.2f}  /  1:00"
        else: clock=f"{rem:.1f} s left"
        text(dr,335,clock,64,(120,220,140) if rem>10 else ((255,210,60) if rem>5 else (255,110,90)))
        if leader>=0: text(dr,420,f"LEADER: {C[leader][0]}  {s[leader]:.0f}%",56,C[leader][1])
        # leaderboard 2 rows x 4
        for r_,i in enumerate(order):
            col_=r_%4; row=r_//4; x=W/2+(col_-1.5)*240; y=1370+row*72
            dr.rounded_rectangle([x-110,y-30,x+110,y+30],radius=14,fill=(28,28,40),outline=C[i][1],width=3)
            dr.text((x,y),f"{r_+1}. {C[i][0]} {s[i]:.0f}%",font=font(32),anchor="mm",fill=(240,240,250))
        if LONG and live and rem<=5: text(dr,CY,f"{int(rem)+1}",200,(255,255,255))
        fl=[(ft,m,c) for ft,m,c in flash if 0<=t-ft<1.3]
        if live and fl and not (LONG and rem<=5): text(dr,CY,fl[-1][1],64,fl[-1][2],maxw=700,bg=True)
        if not live and t-T>0.6:
            w=leader; text(dr,CY-70,f"{C[w][0]} WINS!",120,C[w][1],bg=True)
            text(dr,CY+60,f"{s[w]:.1f}% of the wall",56,(255,255,255),bg=True)
            text(dr,1495,"Which country should join next? Comment!",42,(200,200,220))
        else: text(dr,1495,"Guess the winner in the comments!",42,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
s=shares(); o=np.argsort(-s)
print("seed",SEED,"winner",C[o[0]][0],round(s[o[0]],1),"2nd",C[o[1]][0],round(s[o[1]],1),"changes",len(lead_changes),"last",lead_changes[-3:],"dur",round(fr/FPS,1))
if not DRY:
    ff.stdin.close(); ff.wait(); a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT]); os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
