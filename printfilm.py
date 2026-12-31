"""Streaming transport for the pixels and samples produced by the Blood package."""
from screen import *
from collections import deque
import wave

def emit_sound(first,last,fps,channels=2,hz=48000):
    count=hz//fps*(last-first)
    whole=hz//fps*last
    a=np.zeros(whole*channels,dtype=np.float32)
    result=call(sound,a,hz,0,channels)
    if result!=whole:raise ValueError("sample count")
    a=a[(whole-count)*channels:]
    if not np.isfinite(a).all() or abs(a).max()>=1:raise ValueError("audio range")
    with wave.open('tmp/track.wav','wb') as stream:
        stream.setnchannels(2)
        stream.setsampwidth(2)
        stream.setframerate(hz)
        stream.writeframes(np.rint(32767*a).astype('<i2').tobytes())
    print('audio',round(count/hz,2),'s. peak',abs(a).max(),flush=True)

def export(name,w,first,last,workers,preset,crf,mute,fps):
    h=9*w//16
    assert w%32==0 and first<last
    mem=threading.local()
    def frame(i):
        if not hasattr(mem,'buffer'): mem.buffer=frame_buffer(w,h,fps)
        buf=mem.buffer
        if call(draw,buf,w,h,i)!=w*h: raise ValueError(i)
        return buf[:w*h].tobytes()
    cmd=[io.get_ffmpeg_exe(),'-hide_banner','-loglevel','warning','-y','-f','rawvideo','-pix_fmt','bgr0','-s',f'{w}x{h}','-r',str(fps),'-i','-']
    if not mute:cmd+=['-i','tmp/track.wav','-c:a','aac','-b:a','256k']
    cmd+=['-vf','scale=in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-c:v','libx264','-threads','5','-crf',str(crf),'-preset',preset,'-movflags','+faststart',name]
    st=time.time()
    with sp.Popen(cmd,stdin=sp.PIPE) as encoder, ThreadPoolExecutor(max_workers=workers) as pool:
        q=deque()
        for j in range(first,last+workers+2):
            if j<last:q.append(pool.submit(frame,j))
            if j-first>=workers+2:
                encoder.stdin.write(q.popleft().result())
                if (j-first)%120==0:print('frames',j-first-workers-1,'in',round(time.time()-st,2),'s',flush=True)
        encoder.stdin.close()
        code=encoder.wait()
        if code:raise RuntimeError(code)
    print(name,Path(name).stat().st_size,'bytes',round(time.time()-st,2),'seconds to export',flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('name',nargs='?',default='out/One-Stop.mp4')
    p.add_argument('-w',type=int,default=1920)
    p.add_argument('-j',type=int,default=5)
    p.add_argument('--first',type=int,default=0)
    p.add_argument('--last',type=int)
    p.add_argument('--fps',type=int,choices=(24,60),default=24)
    p.add_argument('--reuse',action='store_true')
    p.add_argument('--fast',action='store_true')
    p.add_argument('--mute',action='store_true')
    p.add_argument('--audio-only',action='store_true')
    p.add_argument('--preset',default='medium')
    p.add_argument('--crf',type=float,default=16)
    args=p.parse_args()
    if args.last is None: args.last=args.fps*60
    if not 0 <= args.first < args.last <= args.fps*60:
        p.error('Frame range must be within the 60-second film at the selected frame rate')
    draw,sound=link(llvm.parse_bitcode(Path('tmp/film.bc').read_bytes()) if args.reuse else build(args.fast),args.fps)
    print('linked',flush=True)
    if not args.mute:emit_sound(args.first,args.last,args.fps)
    if not args.audio_only:export(args.name,args.w,args.first,args.last,args.j,args.preset,args.crf,args.mute,args.fps)
