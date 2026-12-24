"""Split PART 2 – country race: 8 country balls bounce in a circle; on a real bounce a ball may split
(chance P, cooldown COOL), and every clone keeps its country. Which country reaches TARGET first?
Usage: P=0.3 COOL=0.3 python3 generator/split_race.py OUT.mp4 SEED TARGET [--long] [--dry]"""
import numpy as np, subprocess, wave, sys, os
OUT=sys.argv[1]; SEED=int(sys.argv[2]); TARGET=int(sys.argv[3]); LONG="--long" in sys.argv; DRY="--dry" in sys.argv
W,H,FPS=1080,1920,30; dt=1/FPS; SUB=3; CX,CY,R=W/2,900,400; VMIN=120.0; MAXDUR=80
P=float(os.environ.get("P","0.3")); COOL=float(os.environ.get("COOL","0.3")); G=float(os.environ.get("G","500"))
C=[("USA",(60,110,235)),("BRA",(0,175,80)),("GER",(255,200,0)),("TUR",(230,35,45)),
   ("IND",(255,135,20)),("ARG",(125,195,255)),("JPN",(245,245,245)),("AUS",(0,190,175))]
N=len(C); rng=np.random.default_rng(SEED)
ang=np.arange(N)*2*np.pi/N+rng.uniform(0,1)
pos=np.stack([CX+np.cos(ang)*220,CY+np.sin(ang)*220],1); th=rng.uniform(0,2*np.pi,N)
vel=np.stack([np.cos(th),np.sin(th)],1)*rng.uniform(250,330,(N,1)); team=np.arange(N); last=np.full(N,-9.0)
sr=44100; audio=np.zeros(sr*(MAXDUR+8)); fr=0; done=None; winner=-1; leader=-1; lead_changes=[]; flash=[]
def tone(t,f,L,a,dec):
    st=int(t*sr); x=np.arange(int(L*sr))/sr
    if st+len(x)<len(audio): audio[st:st+len(x)]+=np.sin(2*np.pi*f*x)*np.exp(-x*dec)*a
def counts(): return np.bincount(team,minlength=N)
OUTRO=5.0 if LONG else 3.5
if not DRY:
    from PIL import Image, ImageDraw, ImageFont
    F="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"; FC={}
    def font(s): return FC.get(s) or FC.setdefault(s,ImageFont.truetype(F,s))
    def text(dr,y,s,size,col,maxw=960,bg=False,x=W/2):
        while size>20 and dr.textlength(s,font=font(size))>maxw: size-=2
        if bg:
            w2=dr.textlength(s,font=font(size))/2+30; dr.rounded_rectangle([x-w2,y-size*0.75,x+w2,y+size*0.75],radius=24,fill=(12,12,20),outline=(80,80,100),width=3)
        dr.text((x,y),s,font=font(size),anchor="mm",fill=col)
    ff=subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-","-c:v","libx264","-preset","veryfast","-crf","26","-pix_fmt","yuv420p",OUT+".v.mp4"],stdin=subprocess.PIPE)
MIL=[100,250,500,750,900]; mshown=set()
while True:
    t=fr/FPS
    if done is not None and t>done+OUTRO: break
    if t>MAXDUR: break
    live=done is None
    if live:
        n=len(pos); br=max(3.0,10.0*(1-np.log10(max(n,1))/4.6)); hits=0
        for _ in range(SUB):
            h=dt/SUB
            vel[:,1]+=G*h; pos+=vel*h
            d=pos-[CX,CY]; dist=np.linalg.norm(d,axis=1); out=dist>R-br
            if out.any():
                nrm=d[out]/dist[out,None]; pos[out]=[CX,CY]+nrm*(R-br)
                vn=(vel[out]*nrm).sum(1); vel[out]=vel[out]-2*vn[:,None]*nrm
                idx=np.where(out)[0]; ok=(vn>VMIN)&(t-last[idx]>COOL)&(rng.random(len(idx))<P)
                idx=idx[ok]
                if len(idx):
                    a=rng.uniform(-0.6,0.6,len(idx)); c,s=np.cos(a),np.sin(a); v=vel[idx]
                    nv=np.stack([v[:,0]*c-v[:,1]*s,v[:,0]*s+v[:,1]*c],1)
                    last[idx]=t; pos=np.vstack([pos,pos[idx]]); vel=np.vstack([vel,nv])
                    team=np.concatenate([team,team[idx]]); last=np.concatenate([last,np.full(len(idx),t)]); hits+=len(idx)
        cnt=counts(); top=int(np.argmax(cnt))
        if hits: tone(t,300+min(1.0,cnt.max()/TARGET)*1000,0.03,min(0.2,0.05*np.sqrt(hits)),120)
        if top!=leader and (leader<0 or cnt[top]>cnt[leader]):
            if leader>=0 and t>1.0:
                lead_changes.append((round(t,2),C[top][0]))
                if not flash or t-flash[-1][0]>1.6: flash.append((t,f"NEW LEADER: {C[top][0]}!",C[top][1])); tone(t,880,0.2,0.12,8); tone(t,1175,0.2,0.08,8)
            leader=top
        for m in MIL:
            if cnt.max()>=m and m not in mshown and m<TARGET and (LONG or m>=500): mshown.add(m); flash.append((t,f"{C[top][0]} HITS {m:,}!" if m<900 else "ALMOST THERE...",(255,255,255))); tone(t,660,0.25,0.12,6)
        if cnt.max()>=TARGET:
            done=t; winner=top
            for k,f in enumerate([523,659,784,1047]): tone(t+k*0.12,f,0.6,0.22,4)
    if not DRY:
        cnt=counts(); order=list(np.argsort(-cnt,kind="stable"))
        img=Image.new("RGB",(W,H),(12,12,20)); dr=ImageDraw.Draw(img)
        if not live and t-done<0.15: img.paste((60,60,80),[0,0,W,H])
        dr.ellipse([CX-R-6,CY-R-6,CX+R+6,CY+R+6],outline=(240,240,255),width=6)
        for i in range(N):
            col=C[i][1]
            for p in pos[team==i]: dr.ellipse([p[0]-br,p[1]-br,p[0]+br,p[1]+br],fill=col)
        text(dr,165,os.environ.get("TITLE","SPLIT PART 2: 8 COUNTRIES"),62,(255,210,60))
        text(dr,235,"Every split keeps its country",46,(255,255,255))
        text(dr,295,f"Who hits {TARGET:,} first?",46,(200,200,220))
        tt=t if live else done
        text(dr,370,f"{int(tt//60)}:{tt%60:05.2f}" if LONG else f"{tt:4.1f} s",56,(120,220,140))
        if leader>=0: text(dr,445,f"LEADER: {C[leader][0]}  {min(cnt[leader],TARGET):,}",54,C[leader][1])
        for r_,i in enumerate(order):
            col_=r_%4; row=r_//4; x=W/2+(col_-1.5)*240; y=1370+row*72
            dr.rounded_rectangle([x-110,y-30,x+110,y+30],radius=14,fill=(28,28,40),outline=C[i][1],width=4 if i==winner else 3)
            dr.text((x,y),f"{r_+1}. {C[i][0]} {min(cnt[i],TARGET) if i==winner else cnt[i]:,}",font=font(30),anchor="mm",fill=(240,240,250))
        fl=[(ft,m,c) for ft,m,c in flash if 0<=t-ft<1.2]
        if live and fl: text(dr,CY,fl[-1][1],62,fl[-1][2],maxw=720,bg=True)
        if not live and t-done>0.5:
            w=winner; sec=order[1] if order[0]==w else order[0]
            text(dr,CY-70,f"{C[w][0]} WINS!",120,C[w][1],bg=True)
            text(dr,CY+60,f"{TARGET:,} in {done:.1f} s – {C[sec][0]} had {cnt[sec]:,}",46,(255,255,255),bg=True,maxw=800)
            text(dr,1500,"Which country should join next? Comment!",42,(200,200,220))
        else: text(dr,1500,"Pick your country in the comments!",42,(200,200,220))
        ff.stdin.write(img.tobytes())
    fr+=1
cnt=counts(); o=np.argsort(-cnt)
print("seed",SEED,"done",done,"winner",C[winner][0] if winner>=0 else None,"2nd",C[o[1]][0],int(cnt[o[1]]),"3rd",int(cnt[o[2]]),"changes",len(lead_changes),"last",lead_changes[-3:],"dur",round(fr/FPS,1),"total",len(pos))
if not DRY:
    ff.stdin.close(); ff.wait(); a=np.clip(audio[:int(fr/FPS*sr)],-1,1)
    with wave.open(OUT+".wav","wb") as w: w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((a*32000).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",OUT+".v.mp4","-i",OUT+".wav","-c:v","copy","-c:a","aac","-shortest",OUT]); os.remove(OUT+".v.mp4"); os.remove(OUT+".wav")
