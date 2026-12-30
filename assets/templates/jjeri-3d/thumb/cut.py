import subprocess,numpy as np
rd=lambda f:np.frombuffer(subprocess.run(['ffmpeg','-v','error','-i',f,'-f','rawvideo','-pix_fmt','rgb24','-'],capture_output=True,check=True).stdout,np.uint8).reshape(1920,1080,3).astype(float)
k,w=rd('jk.png'),rd('jw.png'); a=np.clip(1-(w-k).mean(2)/255,0,1); c=np.where(a[...,None]>.01,k/np.maximum(a,.01)[...,None],0)
ys,xs=np.where(a>.3); print(xs.min(),xs.max(),ys.min(),ys.max()); o=np.dstack([np.clip(c,0,255),a*255]).round().astype(np.uint8)
subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgba','-s','1080x1920','-i','-','jj.png'],input=o.tobytes(),check=True)
