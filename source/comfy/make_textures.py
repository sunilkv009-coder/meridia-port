"""Make generated textures tile, even out blotches, derive normal + roughness. usage: tex.py in_dir out_dir"""
import cv2, numpy as np, sys, os, glob
I,O=sys.argv[1:3]; os.makedirs(O,exist_ok=True)
S=dict(sand=2,grass=2.5,rock=5,gravel=4,asphalt=2,concrete=1.2,paint=.8); R=dict(sand=235,grass=240,rock=215,gravel=230,asphalt=210,concrete=195,paint=125)
for f in sorted(glob.glob(I+'/tex_*.png')):
    n=os.path.basename(f)[4:-4]; a=cv2.imread(f)[:1024,:1024]; h=a.shape[0]
    q=cv2.resize(a,(h//4,h//4),interpolation=cv2.INTER_AREA); lo=cv2.resize(cv2.GaussianBlur(q,(0,0),dict(asphalt=9,sand=14).get(n,28),borderType=cv2.BORDER_REFLECT),(h,h),interpolation=cv2.INTER_CUBIC)
    a=np.clip(a.astype(np.float32)-lo+lo.mean((0,1)),0,255)
    # overlap-blend 160 px strips so opposite edges match
    def wrap(x,k=160):
        w=np.linspace(0,1,k,dtype=np.float32)[None,:,None]; w=w*w*(3-2*w); y=x[:,:-k].copy(); d=np.sqrt(w*w+(1-w)**2)
        m=x.mean((0,1)); y[:,:k]=((x[:,:k]-m)*w+(x[:,-k:]-m)*(1-w))/d+m; return y
    a=wrap(a); a=wrap(a.transpose(1,0,2)).transpose(1,0,2)
    a=cv2.resize(np.clip(a,0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_CUBIC)
    g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY).astype(np.float32)/255; p=cv2.copyMakeBorder(g,8,8,8,8,cv2.BORDER_WRAP); p=cv2.GaussianBlur(p,(0,0),1.1)
    dx=cv2.Sobel(p,cv2.CV_32F,1,0)[8:-8,8:-8]*S[n]; dy=cv2.Sobel(p,cv2.CV_32F,0,1)[8:-8,8:-8]*S[n]
    l=np.sqrt(dx*dx+dy*dy+1); N=np.dstack([1/l,-dy/l,-dx/l])   # BGR = z,y,x ; DirectX green (Unreal)
    cv2.imwrite(f'{O}/T_{n}_N.png',((N*.5+.5)*255).astype(np.uint8))
    d=a.astype(np.float32); m=d.mean((0,1)); print(n,'mean rgb',m[::-1].round())
    lin=(a.astype(np.float32)/255)**2.2; Y=lin@np.float32([.07,.72,.21]); k=1.0 if n=='grass' else .8; lin=lin*(.25/lin.mean((0,1)))*(1-k)+(Y*(.25/Y.mean()))[...,None]*k; a=(np.clip(lin,0,1)**(1/2.2)*255).astype(np.uint8)
    cv2.imwrite(f'{O}/T_{n}_D.png',a)
    cv2.imwrite(f'{O}/T_{n}_R.png',np.clip(R[n]+(g.mean()-g)*140,0,255).astype(np.uint8))

# corrugated steel: 8 trapezoid ribs per tile (4 m)
x=np.arange(1024)/1024*8; h=np.clip(np.sin(2*np.pi*x)*1.8,-1,1); dx=np.gradient(np.pad(h,4,mode='wrap'))[4:-4]*14
l=np.sqrt(dx*dx+1); r=np.dstack([1/l,0*l,-dx/l]); cv2.imwrite(f'{O}/T_ribs_N.png',np.repeat(((r*.5+.5)*255).astype(np.uint8),1024,0))
