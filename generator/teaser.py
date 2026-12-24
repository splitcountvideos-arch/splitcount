# Teaser: play source until T, freeze with "WHO WINS? Answer tomorrow" overlay. Usage: teaser.py SRC OUT T [FREEZE]
import sys, subprocess
from PIL import Image, ImageDraw, ImageFont
src,out,T=sys.argv[1],sys.argv[2],float(sys.argv[3]); FZ=float(sys.argv[4]) if len(sys.argv)>4 else 2.5
B='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
ov=Image.new('RGBA',(1080,1920),(0,0,0,0)); d=ImageDraw.Draw(ov)
d.rounded_rectangle([40,120,1040,int(__import__("os").environ.get("BOXB","345"))],radius=40,fill=(10,10,20,250),outline=(255,210,60,255),width=8)
def c(t,y,s,col):
    f=ImageFont.truetype(B,s); w=d.textlength(t,font=f); d.text(((1080-w)/2,y),t,font=f,fill=col)
c('STOP! Who wins?',140,88,(255,255,255,255)); c('Answer tomorrow 18:00',258,58,(255,210,60,255))
ov.save('/tmp/ov.png')
fc=(f"[0:v]trim=0:{T},setpts=PTS-STARTPTS[a];[0:v]trim={T-1/30}:{T},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={FZ}[f];"
    f"[f][1:v]overlay=0:0[fo];[a][fo]concat=n=2:v=1:a=0[v];[0:a]atrim=0:{T},asetpts=PTS-STARTPTS,apad=pad_dur={FZ},afade=t=out:st={T-0.2}:d=0.3[au]")
subprocess.run(['ffmpeg','-v','error','-y','-i',src,'-i','/tmp/ov.png','-filter_complex',fc,'-map','[v]','-map','[au]','-r','30','-c:v','libx264','-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-c:a','aac','-shortest',out],check=True)
