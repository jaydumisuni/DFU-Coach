"""Actual V5 view renderer + Tk host. Fixture frames use the same renderer."""
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageFilter
import math, os, sys, time, threading
from queue import Queue, Empty
from coach_state import Coach
import dfu_coach as core

W,H=596,413
ROOT=Path(getattr(sys,"_MEIPASS",Path(__file__).parent))
ASSETS=ROOT/"assets"
WHITE=(245,247,255); MUTED=(186,201,222); CYAN=(44,225,248); VIOLET=(164,104,255); MINT=(104,245,176)
def mix(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
@lru_cache(maxsize=32)
def font(size,bold=False):
    names=(Path(os.environ.get("SystemRoot","C:/Windows"))/"Fonts"/("segoeuib.ttf" if bold else "segoeui.ttf"),
           Path("/usr/share/fonts/truetype/dejavu")/("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"))
    for name in names:
        try:return ImageFont.truetype(str(name),size)
        except OSError:pass
    return ImageFont.load_default(size=size)
@lru_cache(maxsize=1)
def backdrop():
    im=Image.new("RGB",(W,H))
    px=im.load()
    for y in range(H):
        for x in range(W):
            a=max(0,1-math.hypot(x/420,(y-60)/490)); b=max(0,1-math.hypot((x-W)/470,(y-H)/430))
            px[x,y]=(int(9+3*a+15*b),int(19+24*a+2*b),int(35+10*a+30*b))
    d=ImageDraw.Draw(im)
    for x in range(14,W-14):
        col=mix((34,191,218),(148,104,242),x/W)
        d.line((x,1,x,2),fill=col);d.line((x,H-3,x,H-2),fill=col)
    d.arc((1,1,29,29),180,270,fill=(34,191,218),width=2)
    d.arc((1,H-30,29,H-2),90,180,fill=(34,191,218),width=2)
    d.arc((W-30,1,W-2,29),270,360,fill=(148,104,242),width=2)
    d.arc((W-30,H-30,W-2,H-2),0,90,fill=(148,104,242),width=2)
    d.line((1,14,1,H-14),fill=(34,191,218),width=2)
    d.line((W-2,14,W-2,H-14),fill=(148,104,242),width=2)
    return im.convert("RGBA")
@lru_cache(maxsize=8)
def pic(name,height):
    with Image.open(ASSETS/name) as i:
        a=i.convert("RGBA")
        return a.resize((round(a.width*height/a.height),height),Image.Resampling.LANCZOS)
def ring(im,cx,cy,rx,ry,phase):
    # Directional light around a thin elliptical 3D scan plane.
    glow=Image.new("RGBA",im.size);g=ImageDraw.Draw(glow)
    pts=[]
    for j in range(121):
        t=2*math.pi*j/120
        pts.append((cx+rx*math.cos(t),cy+ry*math.sin(t)))
    for j in range(120):
        t=2*math.pi*j/120; front=max(0,math.sin(t))
        col=mix(CYAN,VIOLET,(math.cos(t)+1)/2)
        power=.22+.70*front+.20*max(0,math.cos(t-phase))
        g.line((pts[j],pts[j+1]),fill=(*col,min(255,int(250*power))),width=9)
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2)))
    d=ImageDraw.Draw(im)
    for j in range(120):
        t=2*math.pi*j/120;front=max(0,math.sin(t)); col=mix(CYAN,VIOLET,(math.cos(t)+1)/2)
        power=.25+.70*front+.15*max(0,math.cos(t-phase))
        d.line((pts[j],pts[j+1]),fill=(*mix((15,46,75),col,min(1,power)),255),width=3 if front>0 else 1)
    x,y=cx+rx*math.cos(phase),cy+ry*math.sin(phase)
    d.ellipse((x-2,y-2,x+2,y+2),fill=(*WHITE,255))
    for j in range(26):
        t=j*2.39996; pulse=.5+.5*math.sin(phase+j*.67)
        x=cx+(rx+5+(j%5)*4)*math.cos(t);y=cy+(ry+3+(j%7)*3)*math.sin(t)-4
        col=mix((24,45,68),mix(CYAN,VIOLET,(math.cos(t)+1)/2),.28+pulse*.35)
        d.point((x,y),fill=col)
def centered(d,text,y,size,bold=False,fill=WHITE,x=W//2):
    d.text((x,y),text,font=font(size,bold),fill=fill,anchor="mt")
def wrap(d,text,x,y,width,size,fill=MUTED,bold=False,maxlines=4):
    f=font(size,bold);words=text.split(); lines=[];line=""
    for word in words:
        n=(line+" "+word).strip()
        if line and d.textlength(n,font=f)>width:
            lines.append(line);line=word
        else:line=n
    if line:lines.append(line)
    if len(lines)>maxlines:lines=lines[:maxlines];lines[-1]=lines[-1].rstrip()+"â€¦"
    for i,line in enumerate(lines):d.text((x,y+i*(size+5)),line,font=f,fill=fill)
    return len(lines)*(size+5)
def render(v,phase=0,hover=""):
    im=backdrop().copy(); d=ImageDraw.Draw(im); targets={}
    logo=pic("canonical-favicon.png",46)
    im.alpha_composite(logo,(22,15));d.text((76,19),"THETECHGUY TOOL",font=font(12,True),fill=MUTED)
    d.text((75,33),"DFU COACH",font=font(22,True),fill=WHITE)
    d.line((18,73,W-18,73),fill=(56,79,106),width=1)
    def button(key,box,label,enabled=True):
        x,y,X,Y=box;c=(24,54,80) if hover!=key else (34,70,106)
        d.rounded_rectangle(box,8,fill=c if enabled else (20,30,47),outline=(82,144,171) if enabled else (52,69,91),width=1)
        if key in ("start","next","reset") and enabled:
            for xx in range(x+9,X-8):
                tone=mix(CYAN,VIOLET,(xx-x)/(X-x))
                d.line((xx,y,xx,y+1),fill=tone);d.line((xx,Y-1,xx,Y),fill=tone)
        d.text(((x+X)//2,(y+Y)//2),label,font=font(14,True),fill=WHITE if enabled else (107,126,147),anchor="mm")
        if enabled:targets[key]=box
    button("min",(505,15,536,46),"âˆ’")
    button("close",(545,15,576,46),"Ã—")
    if v.phase in ("discovery","ambiguous"):
        ring(im,298,202,188,42,phase)
        d=ImageDraw.Draw(im)
        centered(d,v.title,267,24,True)
        centered(d,("Connect your iPhone or iPad using USB." if v.phase=="discovery" else v.instruction),302,15,fill=MUTED)
        d.rounded_rectangle((19,358,577,395),10,fill=(13,34,55),outline=(51,91,122),width=1)
        d.arc((31,369,47,385),int(phase*57)%360,(int(phase*57)+260)%360,fill=CYAN,width=3)
        d.text((57,377),"USB discovery",font=font(14,True),fill=WHITE,anchor="lm")
        d.line((183,369,183,385),fill=(74,105,130))
        d.text((195,377),"Waiting for a connected Apple device..." if v.phase=="discovery" else "Disconnect extra devices.",font=font(13),fill=MUTED,anchor="lm")
        if v.instruction.startswith("USB") or "fresh" in v.instruction:
            centered(d,v.instruction,328,12,fill=(249,197,113))
        return im,targets
    # Phone illustration (generic visual, never identifies a model by itself).
    ring(im,144,333,122,28,phase)
    if v.asset:
        a=pic(v.asset,304); x=145-a.width//2;y=84
        im.alpha_composite(a,(x,y));d=ImageDraw.Draw(im)
        if v.active and v.highlight:
            # The illustration is generic for the identified physical layout.
            # Labels explicitly distinguish hold vs release; never use color alone.
            for btn,action in v.highlight:
                col=CYAN if action=="hold" else (255,187,90) if action=="release" else (171,132,255)
                if btn in ("up","down"):
                    yy=y+(65 if btn=="up" else 91);mx=x+11;my=yy+10
                    label_x, label_y=11, yy-4; box=(mx-5,my-11,mx+5,my+11)
                    name="VOL +" if btn=="up" else "VOL âˆ’"
                elif btn=="side":
                    mx=x+round(a.width*.82);my=y+92
                    label_x,label_y=208,my-14;box=(mx-5,my-16,mx+5,my+16);name="SIDE"
                elif btn=="home":
                    mx=x+round(a.width*.64);my=y+round(a.height*.712)
                    label_x,label_y=208,my-16;box=(mx-10,my-11,mx+10,my+11);name="HOME"
                elif btn=="power_top":
                    mx=x+round(a.width*.59);my=y+9
                    label_x,label_y=208,my-3;box=(mx-12,my-4,mx+12,my+4);name="POWER"
                else:continue
                d.rounded_rectangle(box,4,outline=col,width=3)
                text1=name; text2={"hold":"HOLD","release":"RELEASE","tap":"TAP"}[action]
                bw=62;bh=35; label_x=min(211,max(6,label_x));label_y=max(78,min(357,label_y))
                anchor_x=label_x+bw if label_x<mx else label_x
                d.line((mx,my,anchor_x,label_y+17),fill=col,width=2)
                d.rounded_rectangle((label_x,label_y,label_x+bw,label_y+bh),6,fill=(12,26,43),outline=col,width=1)
                d.text((label_x+bw//2,label_y+5),text1,font=font(10,True),fill=WHITE,anchor="mt")
                d.text((label_x+bw//2,label_y+18),text2,font=font(10,True),fill=col,anchor="mt")

    else:
        d=ImageDraw.Draw(im);centered(d,"USB",186,24,True,x=144,fill=CYAN)
        centered(d,"Reconnectingâ€¦" if v.phase=="transition" else "Device connected",220,12,x=144,fill=MUTED)
    d.line((280,99,280,350),fill=(47,75,103),width=1)
    x=300
    title=v.title
    title_height=wrap(d,title,x,101,270,22,WHITE,True,2)
    y=105+title_height+10
    col=MINT if v.confirmed else CYAN
    d.rounded_rectangle((x,y,x+240,y+32),16,outline=(90,137,173),fill=(15,40,61),width=1)
    d.ellipse((x+12,y+11,x+22,y+21),fill=col)
    status="USB not present" if v.phase=="transition" else "DFU confirmed" if v.confirmed else "DFU detected" if v.mode=="DFU" else "USB detected Â· "+v.mode
    d.text((x+31,y+16),status,font=font(13,True),fill=WHITE,anchor="lm")
    iy=y+45
    if v.active:
        d.text((x,iy),"STEP %d / %d"%(v.step,v.total),font=font(11,True),fill=CYAN)
        wrap(d,v.instruction,x,iy+20,267,15,WHITE,False,4)
        clock="Next when ready" if v.remaining is None else "%0.1f sec remaining"%v.remaining
        d.text((x,289),clock,font=font(16 if v.remaining is None else 20,True),fill=CYAN)
        d.rounded_rectangle((x,319,570,325),3,fill=(35,53,75))
        if v.progress:d.rounded_rectangle((x,319,x+max(6,270*v.progress/100),325),3,fill=CYAN)
        button("next",(x,340,x+126,377),"Next",v.can_next)
        button("reset",(438,340,570,377),"Restart")
    elif v.confirmed:
        wrap(d,v.instruction,x,iy,260,16,MINT,False,5)
        button("reset",(x,340,570,377),"Close guide")
    else:
        wrap(d,v.instruction,x,iy,267,16,MUTED,False,5)
        if v.unknown:
            d.text((x,308),"Automatic identification",font=font(12,True),fill=CYAN)
        if v.phase in ("detected","waiting") and v.can_start:
            button("start",(x,340,570,379),"Start coaching" if v.phase=="detected" else "Restart guide",v.can_start)
    return im,targets

def centered_geometry(workarea,width=W,height=H):
    l,t,r,b=workarea
    x=l+max(0,(r-l-width)//2);y=t+max(0,(b-t-height)//2)
    return f"{width}x{height}{x:+d}{y:+d}"

def primary_workarea(root):
    if os.name=="nt":
        import ctypes
        from ctypes import wintypes as wt
        rect=wt.RECT();u=ctypes.WinDLL("user32",use_last_error=True)
        u.SystemParametersInfoW.argtypes=[wt.UINT,wt.UINT,ctypes.c_void_p,wt.UINT]
        u.SystemParametersInfoW.restype=wt.BOOL
        if u.SystemParametersInfoW(0x0030,0,ctypes.byref(rect),0):
            return (rect.left,rect.top,rect.right,rect.bottom)
    return (0,0,root.winfo_screenwidth(),root.winfo_screenheight())

def trim_native_corners(root):
    if os.name!="nt":return False
    import ctypes
    from ctypes import wintypes as wt
    u=ctypes.WinDLL("user32",use_last_error=True);g=ctypes.WinDLL("gdi32",use_last_error=True)
    u.GetAncestor.argtypes=[wt.HWND,wt.UINT];u.GetAncestor.restype=wt.HWND
    u.GetWindowRect.argtypes=[wt.HWND,ctypes.POINTER(wt.RECT)];u.GetWindowRect.restype=wt.BOOL
    g.CreateRoundRectRgn.argtypes=[ctypes.c_int]*6;g.CreateRoundRectRgn.restype=wt.HANDLE
    u.SetWindowRgn.argtypes=[wt.HWND,wt.HANDLE,wt.BOOL];u.SetWindowRgn.restype=ctypes.c_int
    g.DeleteObject.argtypes=[wt.HANDLE];g.DeleteObject.restype=wt.BOOL
    hwnd=u.GetAncestor(root.winfo_id(),2) or root.winfo_id();r=wt.RECT()
    if not u.GetWindowRect(hwnd,ctypes.byref(r)):return False
    w,h=r.right-r.left,r.bottom-r.top
    region=g.CreateRoundRectRgn(0,0,w+1,h+1,29,29)
    if not region:return False
    if not u.SetWindowRgn(hwnd,region,True):g.DeleteObject(region);return False
    return True

def gui():
    import tkinter as tk
    from PIL import ImageTk
    root=tk.Tk();root.title("THETECHGUY TOOL | DFU COACH")
    root.geometry(centered_geometry(primary_workarea(root)));root.resizable(False,False)
    root.configure(bg="#0b1829");root.overrideredirect(True)
    # Subtle transparency, not a claim of Windows compositor blur.
    try:root.attributes("-alpha",.97)
    except tk.TclError:pass
    try:root.iconphoto(True,ImageTk.PhotoImage(pic("dfu-icon.png",48)))
    except tk.TclError:pass
    def trim_corners():trim_native_corners(root)
    canvas=tk.Canvas(root,width=W,height=H,highlightthickness=0,bd=0,bg="#0b1829")
    canvas.pack(fill="both",expand=True)
    image_id=canvas.create_image(0,0,anchor="nw")
    q=Queue(maxsize=1);stop=threading.Event();s=Coach();ui={"targets":{},"hover":"","drag":None,"photo":None,"min":False}
    def worker():
        key=None;product=None;seq=0;last_try=0.
        while not stop.is_set():
            try:
                rows=core.scan_windows();ts=time.monotonic();new=(rows[0].identity,rows[0].mode) if len(rows)==1 else None
                if new!=key or (new is not None and product is None and ts-last_try>=3):
                    key=new;last_try=ts;product=core.model_for(rows[0]) if key else None
                    # Confirm model lookup still pertains to the currently selected endpoint.
                    if key and product:
                        check=core.scan_windows();ts=time.monotonic()
                        if len(check)!=1 or (check[0].identity,check[0].mode)!=key:rows=check;product=None;key=None
                        else:rows=check
                err=None
            except Exception:
                key=None;product=None;rows=[];ts=time.monotonic();err="USB detection unavailable; retrying"
            seq+=1
            # Don't replay a backlog of old scans after a suspended window.
            try:q.put_nowait((rows,product,seq,ts,err))
            except __import__("queue").Full:
                try:q.get_nowait()
                except Empty:pass
                try:q.put_nowait((rows,product,seq,ts,err))
                except __import__("queue").Full:pass
            stop.wait(1.5)
    def close():
        stop.set();root.destroy()
    def minimize():
        ui["min"]=True;root.overrideredirect(False);root.iconify()
    def restore(event):
        if ui["min"] and root.state()=="normal":
            ui["min"]=False;root.after_idle(lambda:(root.overrideredirect(True),root.after(100,trim_corners)))
    def hit(e):
        return next((k for k,(x,y,X,Y) in ui["targets"].items() if x<=e.x<=X and y<=e.y<=Y),"")
    def click(e):
        k=hit(e);now=time.monotonic()
        if k=="close":close()
        elif k=="min":minimize()
        elif k=="start":s.start(now)
        elif k=="next":s.next(now)
        elif k=="reset":
            if s.view(now).confirmed:close()
            else:s.reset()
        elif e.y<73:ui["drag"]=(e.x_root-root.winfo_x(),e.y_root-root.winfo_y())
    def move(e):
        ui["hover"]=hit(e);canvas.configure(cursor="hand2" if ui["hover"] else "")
    def drag(e):
        if ui["drag"]:
            x,y=ui["drag"];root.geometry(f"+{e.x_root-x}+{e.y_root-y}")
    def tick():
        try:
            while True:s.observe(*q.get_nowait())
        except Empty:pass
        now=time.monotonic();v=s.view(now);img,targets=render(v,(now*1.7)%(math.tau),ui["hover"])
        ui["targets"]=targets;ui["photo"]=ImageTk.PhotoImage(img);canvas.itemconfigure(image_id,image=ui["photo"])
        root.after(100,tick)
    canvas.bind("<Button-1>",click);canvas.bind("<Motion>",move);canvas.bind("<B1-Motion>",drag);canvas.bind("<ButtonRelease-1>",lambda e:ui.update(drag=None))
    root.bind("<Map>",restore);root.bind("<Escape>",lambda e:close());root.bind("<Return>",lambda e:s.next(time.monotonic()) if s.active else s.start(time.monotonic()))
    root.protocol("WM_DELETE_WINDOW",close);threading.Thread(target=worker,daemon=True).start();root.after(100,trim_corners);root.after(100,tick);root.mainloop()

def fixture_frames(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    def save(name,s,t):
        a,_=render(s.view(t),.8);a.save(out/(name+".png"))
    s=Coach();s.observe([],None,1,1);save("01-discovery",s,1)
    for code,n in [("iPhone10,3","02-face-id"),("iPhone12,8","03-home-8plus"),(None,"04-unknown")]:
        s=Coach();s.observe([core.Endpoint("A","Normal","Apple")],code,1,1);save(n,s,1)
    s=Coach();s.observe([core.Endpoint("A","Normal","Apple")],"iPhone10,3",1,1);s.start(1);s.next(1);save("05-coaching",s,1)
    s=Coach();s.observe([core.Endpoint("B","DFU","Apple")],"iPhone10,3",1,1);s.observe([core.Endpoint("B","DFU","Apple")],"iPhone10,3",2,3);save("06-confirmed-fixture",s,3)
    s=Coach();s.observe([core.Endpoint("C","Recovery","Apple")],"iPhone8,4",1,1);s.start(1);save("07-se-hold",s,1);s.observe([core.Endpoint("C","Recovery","Apple")],"iPhone8,4",2,11);save("08-se-release",s,11)


def native_shape_proof(out):
    import tkinter as tk
    import ctypes,json
    from ctypes import wintypes as wt
    root=tk.Tk();root.withdraw();root.overrideredirect(True)
    area=primary_workarea(root);requested=centered_geometry(area);root.geometry(requested);root.update_idletasks()
    try:
        if not trim_native_corners(root):raise RuntimeError("Native window region unavailable")
        u=ctypes.WinDLL("user32",use_last_error=True);g=ctypes.WinDLL("gdi32",use_last_error=True)
        u.GetAncestor.argtypes=[wt.HWND,wt.UINT];u.GetAncestor.restype=wt.HWND
        u.GetWindowRect.argtypes=[wt.HWND,ctypes.POINTER(wt.RECT)];u.GetWindowRect.restype=wt.BOOL
        u.GetWindowRgn.argtypes=[wt.HWND,wt.HANDLE];u.GetWindowRgn.restype=ctypes.c_int
        g.CreateRectRgn.argtypes=[ctypes.c_int]*4;g.CreateRectRgn.restype=wt.HANDLE
        g.PtInRegion.argtypes=[wt.HANDLE,ctypes.c_int,ctypes.c_int];g.PtInRegion.restype=wt.BOOL
        g.GetRgnBox.argtypes=[wt.HANDLE,ctypes.POINTER(wt.RECT)];g.GetRgnBox.restype=ctypes.c_int
        g.DeleteObject.argtypes=[wt.HANDLE];g.DeleteObject.restype=wt.BOOL
        hwnd=u.GetAncestor(root.winfo_id(),2) or root.winfo_id();rgn=g.CreateRectRgn(0,0,1,1)
        try:
            kind=u.GetWindowRgn(hwnd,rgn);r=wt.RECT();g.GetRgnBox(rgn,ctypes.byref(r))
            wr=wt.RECT();u.GetWindowRect(hwnd,ctypes.byref(wr))
            result={"workarea":area,"requested_geometry":requested,"window_rect":[wr.left,wr.top,wr.right,wr.bottom],"kind":kind,"bounds":[r.left,r.top,r.right,r.bottom],"center":bool(g.PtInRegion(rgn,(r.right-r.left)//2,(r.bottom-r.top)//2)),"corners":[bool(g.PtInRegion(rgn,x,y)) for x,y in [(0,0),(r.right-1,0),(0,r.bottom-1),(r.right-1,r.bottom-1)]]}
            Path(out).open("x",encoding="utf-8").write(json.dumps(result))
        finally:g.DeleteObject(rgn)
    finally:root.destroy()
