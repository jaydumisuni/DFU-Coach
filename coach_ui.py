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
    # Layered deep navy glass with restrained cyan and violet edge light.
    # The native window is clipped and subtly transparent; no blur claim.
    im=Image.new("RGBA",(W,H)); px=im.load()
    for y in range(H):
        for x in range(W):
            u=x/W;v=y/H
            a=math.exp(-((u+.10)**2/.22+(v+.04)**2/.46))
            b=math.exp(-((u-1.08)**2/.24+(v-1.03)**2/.40))
            top=math.exp(-v*15)
            px[x,y]=(round(7+4*a+15*b+4*top),round(15+23*a+6*b+6*top),round(31+20*a+36*b+10*top),255)
    d=ImageDraw.Draw(im)
    for x in range(14,W-14):
        col=mix((50,170,194),(133,88,217),x/W)
        d.point((x,1),fill=col);d.point((x,H-2),fill=mix(col,(16,28,56),.13))
        d.point((x,3),fill=mix(col,(10,24,43),.68))
    d.arc((1,1,29,29),180,270,fill=(62,177,196),width=1)
    d.arc((1,H-30,29,H-2),90,180,fill=(47,139,169),width=1)
    d.arc((W-30,1,W-2,29),270,360,fill=(111,83,172),width=1)
    d.arc((W-30,H-30,W-2,H-2),0,90,fill=(137,89,215),width=1)
    d.line((1,14,1,H-14),fill=(43,145,168),width=1)
    d.line((W-2,14,W-2,H-14),fill=(120,84,185),width=1)
    # Thin inner glass rim, not an extra panel.
    d.rounded_rectangle((4,4,W-5,H-5),11,outline=(31,50,73),width=1)
    return im

@lru_cache(maxsize=64)
def glass_surface(w,h,primary=False,enabled=True,hover=False,radius=10):
    # Antialiased inset glass. The border and fill are independent gradients.
    def mask(width,height,rad):
        m=Image.new("L",(width*3,height*3))
        ImageDraw.Draw(m).rounded_rectangle((0,0,width*3-1,height*3-1),radius=max(1,rad*3),fill=255)
        return m.resize((width,height),Image.Resampling.LANCZOS)
    border=Image.new("RGBA",(w,h));inside=Image.new("RGBA",(w-2,h-2));pb=border.load();pi=inside.load()
    for yy in range(h):
        for xx in range(w):
            u=xx/max(1,w-1);v=yy/max(1,h-1)
            if primary and enabled:
                edge=mix((64,204,224),(155,106,237),u);edge=mix(edge,(22,42,67),.25*v)
            else:edge=mix((77,103,138),(29,45,68),v) if enabled else (39,51,73)
            pb[xx,yy]=(*edge,255)
    for yy in range(h-2):
        for xx in range(w-2):
            u=xx/max(1,w-3);v=yy/max(1,h-3)
            if enabled and primary:
                base=mix((20,60,83),(44,36,86),u)
                shine=.20*(1-v)**2+(.13 if hover else 0)
                color=mix(base,(143,191,228),shine)
            elif enabled:
                base=mix((27,41,65),(17,28,51),v)
                color=mix(base,(86,115,151),.15 if hover else .03)
            else:color=mix((19,30,47),(16,24,39),v)
            pi[xx,yy]=(*color,255)
    border.putalpha(mask(w,h,radius));inside.putalpha(mask(w-2,h-2,max(1,radius-1)))
    border.alpha_composite(inside,(1,1));return border
@lru_cache(maxsize=8)
def pic(name,height):
    with Image.open(ASSETS/name) as i:
        a=i.convert("RGBA")
        return a.resize((round(a.width*height/a.height),height),Image.Resampling.LANCZOS)
def ring(im,cx,cy,rx,ry,phase,animated=True):
    # Directional light around a thin elliptical 3D scan plane.
    glow=Image.new("RGBA",im.size);g=ImageDraw.Draw(glow)
    pts=[]
    for j in range(121):
        t=2*math.pi*j/120
        pts.append((cx+rx*math.cos(t),cy+ry*math.sin(t)))
    for j in range(120):
        t=2*math.pi*j/120; front=max(0,math.sin(t))
        col=mix(CYAN,VIOLET,(math.cos(t)+1)/2)
        power=(.22+.70*front+.20*max(0,math.cos(t-phase)))*(1 if animated else .67)
        g.line((pts[j],pts[j+1]),fill=(*col,min(255,int(250*power))),width=9)
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(2)))
    d=ImageDraw.Draw(im)
    for j in range(120):
        t=2*math.pi*j/120;front=max(0,math.sin(t)); col=mix(CYAN,VIOLET,(math.cos(t)+1)/2)
        power=(.25+.70*front+.15*max(0,math.cos(t-phase)))*(1 if animated else .76)
        d.line((pts[j],pts[j+1]),fill=(*mix((15,46,75),col,min(1,power)),255),width=3 if front>0 else 1)
    if animated:
        # A luminous moving sweep, not a tiny point; trailing arc fades naturally.
        sweep=phase*1.7
        trail=Image.new("RGBA",im.size); td=ImageDraw.Draw(trail)
        for j in range(32):
            t=sweep-1.08+(j/32)*1.08; tt=t+1.08/32
            a=(cx+rx*math.cos(t),cy+ry*math.sin(t))
            b=(cx+rx*math.cos(tt),cy+ry*math.sin(tt))
            energy=(j+1)/32
            td.line((a,b),fill=(*mix(CYAN,WHITE,energy),round(220*energy)),width=3+round(7*energy))
        im.alpha_composite(trail.filter(ImageFilter.GaussianBlur(5)))
        im.alpha_composite(trail);d=ImageDraw.Draw(im)
        x,y=cx+rx*math.cos(sweep),cy+ry*math.sin(sweep)
        d.ellipse((x-4,y-4,x+4,y+4),fill=(*WHITE,255))
    for j in range(26 if animated else 10):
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
    if len(lines)>maxlines:lines=lines[:maxlines];lines[-1]=lines[-1].rstrip()+"\u2026"
    for i,line in enumerate(lines):d.text((x,y+i*(size+5)),line,font=f,fill=fill)
    return len(lines)*(size+5)
def finger_pose(action,phase,remaining):
    if action=="hold":return 0.
    if action=="tap":return 14.*(.5+.5*math.cos(phase*3))
    if action=="release":
        # The released finger smoothly withdraws at the beginning of the
        # release step, then remains visibly separated from the button.
        elapsed=max(0,10-(remaining if remaining is not None else 0))
        return 10.+12.*min(1.,elapsed/.65)
    return 0.

@lru_cache(maxsize=16)
def fingertip_sprite(angle,length):
    with Image.open(ASSETS/"finger-sprite.png") as image:
        im=image.convert("RGBA")
    im=im.resize((length,max(1,round(im.height*length/im.width))),Image.Resampling.LANCZOS)
    # Asset is a left-facing index finger. Find its opaque left-most tip
    # at the center of the contact cross section; soft shadows don't count.
    alpha=im.getchannel("A");bbox=alpha.point(lambda a:255 if a>180 else 0).getbbox()
    if bbox is None:raise ValueError("Finger sprite has no opaque contact area")
    lx,ty,rx,by=bbox
    yy=[y for y in range(ty,by) if max(alpha.getpixel((x,y)) for x in range(lx,min(rx,lx+4)))>180]
    tip=(lx,min(yy)+(max(yy)-min(yy))/2) if yy else (lx,(ty+by)/2)
    turned=im.rotate(angle,resample=Image.Resampling.BICUBIC,expand=True)
    dx=tip[0]-im.width/2;dy=tip[1]-im.height/2;theta=math.radians(angle)
    anchor=(turned.width/2+dx*math.cos(theta)+dy*math.sin(theta),turned.height/2-dx*math.sin(theta)+dy*math.cos(theta))
    return turned,anchor

def draw_finger(im,mx,my,angle,action,phase,remaining,length=76):
    sprite,anchor=fingertip_sprite(angle,length)
    gap=finger_pose(action,phase,remaining);theta=math.radians(angle)
    tx=mx+gap*math.cos(theta);ty=my-gap*math.sin(theta)
    layer=Image.new("RGBA",im.size);d=ImageDraw.Draw(layer)
    col=CYAN if action=="hold" else (255,187,90) if action=="release" else (171,132,255)
    # A small circular contact halo remains attached to the actual button.
    pulse=.5+.5*math.sin(phase*2)
    radius=7+3*pulse if action=="hold" else 8
    alpha=175+round(70*pulse) if action=="hold" else 230
    d.ellipse((mx-radius,my-radius,mx+radius,my+radius),outline=(*col,alpha),width=2)
    if gap>5:d.line((mx,my,tx,ty),fill=(*col,175),width=2)
    layer.alpha_composite(sprite,(round(tx-anchor[0]),round(ty-anchor[1])))
    # Clip the gesture to the device presentation area, not the title/controls.
    im.alpha_composite(layer.crop((2,75,280,405)),(2,75))

# Coordinates measured on the three trimmed transparent tablet assets.
# Mini volume controls are on the top edge; the other modern iPads shown here have side volumes.
def tablet_button_geometry(asset,btn):
    table={
        "ipad-home.png":{"home":(.48,.84,-42,"HOME"),"power_top":(.82,.01,90,"TOP")},
        "ipad-modern.png":{"up":(.98,.15,0,"NEAR VOL"),"down":(.98,.21,0,"FAR VOL"),"power_top":(.82,.01,90,"TOP")},
        "ipad-mini-modern.png":{"up":(.23,.02,90,"NEAR VOL"),"down":(.14,.01,90,"FAR VOL"),"power_top":(.84,.06,90,"TOP")},
    }
    return table.get(asset,{}).get(btn)

def prep_countdown(v):
    return min(5,max(1,math.ceil(v.remaining))) if (v.phase=="preparing" or (v.goal=="Recovery" and v.active and v.step==0)) and v.remaining is not None else None

def render(v,phase=0,hover=""):
    im=backdrop().copy(); d=ImageDraw.Draw(im); targets={}
    logo=pic("canonical-favicon.png",46)
    im.alpha_composite(logo,(22,15));d.text((76,19),"THETECHGUY TOOL",font=font(12,True),fill=MUTED)
    d.text((75,33),"DFU COACH",font=font(22,True),fill=WHITE)
    d.line((18,73,W-18,73),fill=(56,79,106),width=1)
    def button(key,box,label,enabled=True):
        x,y,X,Y=box;primary=key in ("dfu","recovery","next") and enabled
        if primary:
            glow=Image.new("RGBA",im.size);g=ImageDraw.Draw(glow)
            g.rounded_rectangle((x+2,y+2,X-2,Y-2),10,fill=(42,130,191,55))
            im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(7)))
        surf=glass_surface(X-x+1,Y-y+1,primary,enabled,hover==key,10)
        im.alpha_composite(surf,(x,y))
        d.text(((x+X)//2,(y+Y)//2),label,font=font(14 if key not in ("min","close") else 17,True),fill=WHITE if enabled else (110,128,152),anchor="mm")
        if enabled:targets[key]=box
    button("min",(505,15,536,46),"\u2212")
    button("close",(545,15,576,46),"\xd7")
    if v.phase in ("discovery","ambiguous"):
        ring(im,298,202,188,42,phase)
        d=ImageDraw.Draw(im)
        centered(d,v.title,267,24,True)
        centered(d,("Connect your iPhone or iPad using USB." if v.phase=="discovery" else v.instruction),302,15,fill=MUTED)
        im.alpha_composite(glass_surface(559,38,False,True,False,10),(19,358))
        d.arc((31,369,47,385),int(phase*57)%360,(int(phase*57)+260)%360,fill=CYAN,width=3)
        d.text((57,377),"USB discovery",font=font(14,True),fill=WHITE,anchor="lm")
        d.line((183,369,183,385),fill=(74,105,130))
        d.text((195,377),"Waiting for a connected Apple device..." if v.phase=="discovery" else "Disconnect extra devices.",font=font(13),fill=MUTED,anchor="lm")
        if v.instruction.startswith("USB") or "fresh" in v.instruction:
            centered(d,v.instruction,328,12,fill=(249,197,113))
        return im,targets
    # Phone illustration (generic visual, never identifies a model by itself).
    ring(im,144,333,122,28,phase,animated=True)
    if v.asset:
        is_tablet=v.asset.startswith("ipad-")
        a=pic(v.asset,260 if is_tablet else 280)
        if is_tablet:
            a=a.resize((max(174,a.width),a.height),Image.Resampling.LANCZOS)
        x=145-a.width//2;y=117 if is_tablet else 103
        im.alpha_composite(a,(x,y));d=ImageDraw.Draw(im)
        count=prep_countdown(v)
        if count is not None:
            # Put the only numerical preparation countdown directly on the screen.
            d.text((144,205),str(count),font=font(56,True),fill=(5,20,34),stroke_width=3,stroke_fill=(5,20,34),anchor="mm")
            d.text((144,203),str(count),font=font(56,True),fill=WHITE,anchor="mm")
        if v.highlight:
            # Anatomically recognizable fingertip overlay. Press/hold/lift is
            # shown by physical contact or separation, with minimal labels.
            for btn,action in v.highlight:
                tablet=tablet_button_geometry(v.asset,btn)
                if tablet:
                    fx,fy,angle,name=tablet;mx=x+round(a.width*fx);my=y+round(a.height*fy)
                    length=48 if angle==90 or angle==0 else 58
                    label_x=mx-52 if angle==90 else mx-68 if angle==0 else mx+12
                    label_y=my+22 if angle==90 else my-22
                elif btn in ("up","down"):
                    my=y+(75 if btn=="up" else 101);mx=x+11;angle=180;length=68
                    label_x=8;label_y=my-24;name="VOL +" if btn=="up" else "VOL \u2212"
                elif btn=="side":
                    mx=x+round(a.width*.82);my=y+92;angle=0;length=73
                    label_x=208;label_y=my-23;name="SIDE"
                elif btn=="home":
                    mx=x+round(a.width*.64);my=y+round(a.height*.712);angle=-32;length=78
                    label_x=205;label_y=my-19;name="HOME"
                elif btn=="power_top":
                    mx=x+round(a.width*.59);my=y+9;angle=22;length=75
                    label_x=200;label_y=my+30;name="POWER"
                else:continue
                draw_finger(im,mx,my,angle,action,phase,v.remaining,length)
                d=ImageDraw.Draw(im)
                col=CYAN if action=="hold" else (255,187,90) if action=="release" else (171,132,255)
                text2={"hold":"HOLD","release":"LIFT","tap":"TAP"}[action]
                label_x=max(7,min(205,label_x));label_y=max(77,min(370,label_y))
                label=f"{name} \xb7 {text2}"
                # Small text over the dark glass, no floating diagram boxes.
                d.text((label_x+1,label_y+1),label,font=font(9,True),fill=(5,13,25))
                d.text((label_x,label_y),label,font=font(9,True),fill=col)

    else:
        d=ImageDraw.Draw(im);centered(d,"USB",186,24,True,x=144,fill=CYAN)
        centered(d,"Reconnecting\u2026" if v.phase=="transition" else "Device connected",220,12,x=144,fill=MUTED)
    d.line((280,99,280,350),fill=(47,75,103),width=1)
    x=300
    title=v.title
    title_height=wrap(d,title,x,94,270,20,WHITE,True,2)
    y=96+title_height+8
    col=MINT if v.confirmed or v.exit_confirmed or (v.recovery_confirmed and not v.active) else CYAN
    im.alpha_composite(glass_surface(241,33,False,True,False,16),(x,y))
    pulse=.5+.5*math.sin(phase*1.6)
    glow=Image.new("RGBA",im.size);gd=ImageDraw.Draw(glow)
    rr=7+2*pulse;cx=x+17;cy=y+16
    gd.ellipse((cx-rr,cy-rr,cx+rr,cy+rr),fill=(*col,round(45+35*pulse)))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4)))
    d.ellipse((x+12,y+11,x+22,y+21),fill=mix(col,WHITE,.12*pulse))
    status=("Recovery confirmed" if v.phase=="auto-confirmed" else "Recovery requested" if v.phase=="auto-recovery" else "Recovery unavailable") if v.phase.startswith("auto-") else ("Normal confirmed" if v.exit_confirmed else "Normal detected" if v.mode=="Normal" else "Exiting "+v.mode) if v.goal=="Exit" else ("USB disconnected" if v.goal=="Recovery" else "USB transitioning") if v.phase=="transition" else "DFU confirmed" if v.confirmed else "DFU detected" if v.mode=="DFU" else "Recovery confirmed" if v.recovery_confirmed and not v.active else "USB detected \xb7 "+v.mode
    d.text((x+31,y+16),status,font=font(13,True),fill=WHITE,anchor="lm")
    version_text=("iOS "+v.ios_version+(" \xb7 last seen" if v.version_source=="last verified" else "")) if v.ios_version else ("USB transition \xb7 guide retained" if v.phase=="transition" else "iOS: not reported")
    d.text((x,y+38),version_text,font=font(11),fill=(162,186,215))
    if v.phase in ("detected","verifying","confirmed","waiting"):
        d.text((570,y+44),"Show more  \u203a",font=font(11,True),fill=CYAN,anchor="rm")
        targets["more"]=(478,y+34,572,y+59)
    iy=y+55
    if v.phase in ("auto-recovery","auto-confirmed","auto-failed"):
        color=MINT if v.phase=="auto-confirmed" else CYAN
        wrap(d,v.instruction,x,iy,267,16,color,False,5)
        if v.phase=="auto-recovery":
            d.text((x,310),"Watching USB mode",font=font(13,True),fill=CYAN)
        else:button("reset",(x,340,570,377),"Done" if v.phase=="auto-confirmed" else "Back to guide")
        return im,targets
    if v.active:
        preparing=v.phase=="preparing" or (v.goal=="Recovery" and v.step==0)
        d.text((x,iy),("EXIT \xb7 GET READY" if preparing else "EXIT \xb7 STEP %d / %d"%(v.step,v.total)) if v.goal=="Exit" else ("RECOVERY \xb7 GET READY" if preparing else "RECOVERY \xb7 STEP %d / %d"%(v.step,v.total)) if v.goal=="Recovery" else ("GET READY" if v.phase=="preparing" else "STEP %d / %d"%(v.step,v.total)),font=font(11,True),fill=CYAN)
        wrap(d,v.instruction,x,iy+17,267,14,WHITE,False,3)
        clock=("Waiting for Normal USB" if v.goal=="Exit" else ("Waiting for USB disconnect" if v.step==1 and not (v.family or "").startswith("iPad") else "Waiting for Recovery USB") if v.goal=="Recovery" else ("Waiting for DFU" if v.phase=="transition" else "Watching USB transition")) if v.remaining is None else "%0.1f sec remaining"%v.remaining
        if preparing:
            d.text((x,291),"Starting automatically",font=font(14,True),fill=CYAN)
        elif v.remaining is None:
            d.text((x,291),clock,font=font(16,True),fill=CYAN)
        else:
            d.text((x,282),f"{v.remaining:04.1f}",font=font(29,True),fill=CYAN)
            d.text((x+103,301),"SEC REMAINING",font=font(10,True),fill=MUTED)
        d.rounded_rectangle((x,319,570,325),3,fill=(35,53,75))
        if v.progress:d.rounded_rectangle((x,319,x+max(6,270*v.progress/100),325),3,fill=CYAN)
        if v.can_next:button("next",(x,340,x+126,377),"Next  \u203a")
        else:
            d.text((x,357),"Get in position" if preparing else ("Follow the instructions" if v.goal=="Recovery" and not v.highlight else "Follow the gesture"),font=font(12),fill=MUTED,anchor="lm")
        button("reset",(438,340,570,377),"Restart")
    elif v.confirmed or v.exit_confirmed:
        wrap(d,v.instruction,x,iy,260,16,MINT,False,5)
        if v.can_exit and v.mode=="DFU":
            button("exit",(x,340,430,379),"Exit DFU")
            button("reset",(438,340,570,379),"Close")
        else:button("reset",(x,340,570,377),"Close guide")
    else:
        wrap(d,v.instruction,x,iy,267,16,MUTED,False,5)
        if v.unknown:
            d.text((x,308),"Automatic identification",font=font(12,True),fill=CYAN)
        if v.phase=="exit-failed":
            button("reset",(x,340,570,377),"Close guide")
        elif v.phase in ("detected","waiting") and v.can_start:
            button("dfu",(x,340,430,379),"DFU",v.can_start)
            if v.can_exit and v.mode=="Recovery":button("exit",(438,340,570,379),"Exit Recovery")
            else:button("recovery",(438,340,570,379),"Recovery",v.can_start_recovery)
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

def taskbar_exstyle(style):
    return (style | 0x40000) & ~0x80  # WS_EX_APPWINDOW, not WS_EX_TOOLWINDOW

def native_taskbar(root,refresh=True):
    if os.name!="nt":return None
    import ctypes as C
    from ctypes import wintypes as W
    u=C.WinDLL("user32",use_last_error=True)
    u.GetAncestor.argtypes=[W.HWND,W.UINT];u.GetAncestor.restype=W.HWND
    u.GetWindow.argtypes=[W.HWND,W.UINT];u.GetWindow.restype=W.HWND
    u.GetWindowLongPtrW.argtypes=[W.HWND,C.c_int];u.GetWindowLongPtrW.restype=C.c_ssize_t
    u.SetWindowLongPtrW.argtypes=[W.HWND,C.c_int,C.c_ssize_t];u.SetWindowLongPtrW.restype=C.c_ssize_t
    u.IsWindowVisible.argtypes=[W.HWND];u.IsWindowVisible.restype=W.BOOL
    u.ShowWindow.argtypes=[W.HWND,C.c_int];u.ShowWindow.restype=W.BOOL
    u.SetWindowPos.argtypes=[W.HWND,W.HWND,C.c_int,C.c_int,C.c_int,C.c_int,W.UINT];u.SetWindowPos.restype=W.BOOL
    root.update_idletasks();hwnd=u.GetAncestor(root.winfo_id(),2) or root.winfo_id()
    before=u.GetWindowLongPtrW(hwnd,-20);wanted=taskbar_exstyle(before);was_visible=bool(u.IsWindowVisible(hwnd))
    if before!=wanted:
        if refresh and was_visible:u.ShowWindow(hwnd,0)
        try:
            C.set_last_error(0)
            prior=u.SetWindowLongPtrW(hwnd,-20,wanted)
            if not prior and C.get_last_error():raise C.WinError(C.get_last_error())
            if not u.SetWindowPos(hwnd,None,0,0,0,0,0x37):raise C.WinError(C.get_last_error())
        finally:
            if refresh and was_visible:u.ShowWindow(hwnd,4)  # no activation
    after=u.GetWindowLongPtrW(hwnd,-20)
    return {"before":before,"after":after,"appwindow":bool(after&0x40000),"toolwindow":bool(after&0x80),"owned":bool(u.GetWindow(hwnd,4))}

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

def detail_fields(v,product,extra=None):
    fields={"Device":v.title,"Mode":v.mode,"Product":product or "Not reported",
            "iOS version":v.ios_version or "Not reported in "+v.mode,
            "Version source":v.version_source or "Unavailable",
            "Hardware / board":"Reading\u2026","Build":"Reading\u2026"}
    fields.update(extra or {})
    return fields

def render_details(base,v,product,extra=None):
    # Render inside the native coach window. No independent OS popup to hide.
    im=base.copy();im.alpha_composite(Image.new("RGBA",im.size,(3,8,18,175)))
    d=ImageDraw.Draw(im);x,y=68,45;w,h=460,335
    im.alpha_composite(glass_surface(w,h,False,True,False,17),(x,y));d=ImageDraw.Draw(im)
    d.text((x+22,y+18),"Device information",font=font(20,True),fill=WHITE)
    d.line((x+21,y+52,x+w-21,y+52),fill=(65,94,124))
    targets={"close_details":(x+w-47,y+12,x+w-14,y+44),"done_details":(x+w-126,y+h-49,x+w-18,y+h-12)}
    for key,label in (("close_details","\xd7"),("done_details","Done")):
        a,b,c,e=targets[key];im.alpha_composite(glass_surface(c-a+1,e-b+1,key=="done_details",True,False,9),(a,b))
        d=ImageDraw.Draw(im);d.text(((a+c)//2,(b+e)//2),label,font=font(14,True),fill=WHITE,anchor="mm")
    fields=detail_fields(v,product,extra)
    for i,(name,value) in enumerate(fields.items()):
        ry=y+65+i*30
        d.text((x+22,ry),name,font=font(12,True),fill=MUTED)
        wrap(d,str(value),x+178,ry,w-198,13,WHITE,False,1)
    return im,targets

def gui():
    import tkinter as tk
    from PIL import ImageTk
    root=tk.Tk();root.title("DFU Coach")
    root.geometry(centered_geometry(primary_workarea(root)));root.resizable(False,False)
    root.configure(bg="#0b1829");root.overrideredirect(True)
    # Subtle transparency, not a claim of Windows compositor blur.
    try:root.attributes("-alpha",.97)
    except tk.TclError:pass
    try:root.iconphoto(True,ImageTk.PhotoImage(pic("dfu-icon.png",48)))
    except tk.TclError:pass
    def trim_corners():
        native_taskbar(root);trim_native_corners(root)
    canvas=tk.Canvas(root,width=W,height=H,highlightthickness=0,bd=0,bg="#0b1829")
    canvas.pack(fill="both",expand=True)
    image_id=canvas.create_image(0,0,anchor="nw")
    q=Queue(maxsize=1);stop=threading.Event();more_event=threading.Event();details_queue=Queue();s=Coach();ui={"targets":{},"hover":"","drag":None,"photo":None,"min":False,"last_phase":None,"last_image":None,"fade_from":None,"fade_start":0.}
    jobs=Queue(maxsize=1);results=Queue();recovery_results=Queue()
    def offer_latest(queue,value):
        try:queue.put_nowait(value)
        except __import__("queue").Full:
            try:queue.get_nowait()
            except Empty:pass
            try:queue.put_nowait(value)
            except __import__("queue").Full:pass
    def metadata_worker():
        while not stop.is_set():
            try:generation,key,row,more=jobs.get(timeout=.2)
            except Empty:continue
            evidence=None
            try:
                before=core.scan_windows()
                if len(before)==1 and (before[0].identity,before[0].mode)==key:
                    evidence=core.model_details_for(row,more=more)
                    after=core.scan_windows()
                    if len(after)!=1 or (after[0].identity,after[0].mode)!=key:evidence=None
            except Exception:pass
            results.put((generation,key,more,evidence))
    def worker():
        key=None;generation=0;product=None;seq=0;version=None;continuity=None;last_try=0.;identity_status=None
        while not stop.is_set():
            ts=time.monotonic()
            try:rows=core.scan_windows();ts=time.monotonic();err=None
            except Exception:rows=[];ts=time.monotonic();err="USB detection unavailable; retrying"
            new=(rows[0].identity,rows[0].mode) if len(rows)==1 else None
            changed=new!=key
            if changed:
                key=new;generation+=1;product=None;version=None;continuity=None;last_try=0.;identity_status=None
            try:
                while True:
                    g,k,more,evidence=results.get_nowait()
                    if g!=generation or k!=key:continue
                    if evidence and evidence.product:
                        product=evidence.product;version=evidence.version;continuity=evidence.continuity
                        identity_status=None
                    elif product is None:
                        identity_status=evidence.status if evidence else "identity_unavailable"
                    if more:
                        details_queue.put((key,product,version,evidence.hardware if evidence else None,evidence.build if evidence else None))
            except Empty:pass
            seq+=1;offer_latest(q,(rows,product,seq,ts,err,version,continuity,identity_status))
            want_more=more_event.is_set()
            if want_more:more_event.clear()
            if key and (changed or want_more or (product is None and ts-last_try>=3)):
                last_try=ts;offer_latest(jobs,(generation,key,rows[0],want_more))
            stop.wait(.25)
    def close():
        stop.set();root.destroy()
    def minimize():
        ui["min"]=True;root.overrideredirect(False);root.iconify()
    def restore(event):
        if ui["min"] and root.state()=="normal":
            ui["min"]=False;root.after_idle(lambda:(root.overrideredirect(True),root.after(100,trim_corners)))
    def close_details():
        ui["details_open"]=False;ui["details_extra"]={};ui["detail_identity"]=None
    def show_more():
        v=s.view(time.monotonic())
        if v.active or len(s.rows)!=1:return
        ui["details_open"]=True;ui["details_extra"]={};ui["detail_identity"]=(s.rows[0].identity,s.rows[0].mode);more_event.set()
    def choose_recovery(now):
        from tkinter import messagebox
        if len(s.rows)!=1 or s.rows[0].mode!="Normal" or not s.view(now).can_start_recovery:return
        chosen=(s.rows[0],s.product,s.current_continuity)
        answer=messagebox.askyesnocancel("Enter Recovery","Restart the connected device into Recovery? No restore or erase is performed.\n\nYes: automatic (already trusted USB device).\nNo: physical-button guide.\nCancel: do nothing.",parent=root)
        now=time.monotonic()
        if answer is None or len(s.rows)!=1 or (s.rows[0],s.product,s.current_continuity)!=chosen:return
        if answer is False:s.start(now,"Recovery");return
        g=s.start_auto_recovery(now)
        if g is None:return
        def work():
            status=core.request_recovery_for(g.endpoint,g.product,True,lambda:not stop.is_set() and s.recovery_request is g and not g.failed and not g.confirmed)
            recovery_results.put((g,status))
        threading.Thread(target=work,daemon=True).start()
    def hit(e):
        return next((k for k,(x,y,X,Y) in ui["targets"].items() if x<=e.x<=X and y<=e.y<=Y),"")
    def click(e):
        k=hit(e);now=time.monotonic()
        if k=="close":close()
        elif k=="min":minimize()
        elif k=="dfu":s.start(now,"DFU")
        elif k=="recovery":choose_recovery(now)
        elif k=="exit":s.start(now,"Exit")
        elif k=="next":s.next(now)
        elif k=="more":show_more()
        elif k in ("close_details","done_details"):close_details()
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
        try:
            while True:
                g,status=recovery_results.get_nowait()
                if s.recovery_request is g:g.result(status)
        except Empty:pass
        try:
            while True:
                key,product,version,hardware,build=details_queue.get_nowait()
                if ui.get("details_open") and key==ui.get("detail_identity") and len(s.rows)==1 and (s.rows[0].identity,s.rows[0].mode)==key:
                    ui["details_extra"]={"Hardware / board":hardware or "Not reported","Build":build or "Not reported"}
                    if version:ui["details_extra"].update({"iOS version":version,"Version source":"Device reported"})
        except Empty:pass
        if ui.get("details_open") and (len(s.rows)!=1 or (s.rows[0].identity,s.rows[0].mode)!=ui.get("detail_identity")):close_details()
        now=time.monotonic();v=s.view(now);img,targets=render(v,now*1.7,ui["hover"])
        if ui["last_phase"]=="discovery" and v.phase=="detected" and ui["last_image"] is not None:
            ui["fade_from"]=ui["last_image"];ui["fade_start"]=now
        if v.active or v.phase in ("transition","verifying","confirmed"):ui["fade_from"]=None
        ui["last_phase"]=v.phase;ui["last_image"]=img
        if ui["fade_from"] is not None:
            ratio=min(1.,max(0.,(now-ui["fade_start"])/.18))
            if ratio<1:img=Image.blend(ui["fade_from"],img,ratio*ratio*(3-2*ratio));targets={}
            else:ui["fade_from"]=None
        if ui.get("details_open"):
            img,targets=render_details(img,v,s.product,ui.get("details_extra"))
        ui["targets"]=targets;ui["photo"]=ImageTk.PhotoImage(img);canvas.itemconfigure(image_id,image=ui["photo"])
        root.after(55,tick)
    canvas.bind("<Button-1>",click);canvas.bind("<Motion>",move);canvas.bind("<B1-Motion>",drag);canvas.bind("<ButtonRelease-1>",lambda e:ui.update(drag=None))
    root.bind("<Map>",restore);root.bind("<Escape>",lambda e:close_details() if ui.get("details_open") else close());root.bind("<Return>",lambda e:close_details() if ui.get("details_open") else (s.next(time.monotonic()) if s.active else None))
    root.protocol("WM_DELETE_WINDOW",close);threading.Thread(target=metadata_worker,daemon=True).start();threading.Thread(target=worker,daemon=True).start();root.after(100,trim_corners);root.after(100,tick);root.mainloop()

def fixture_frames(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    def save(name,s,t):
        a,_=render(s.view(t),.8);a.save(out/(name+".png"))
    s=Coach();s.observe([],None,1,1);save("01-discovery",s,1)
    for code,n in [("iPhone10,3","02-face-id"),("iPhone12,8","03-home-8plus"),(None,"04-unknown")]:
        s=Coach();s.observe([core.Endpoint("A","Normal","Apple")],code,1,1);save(n,s,1)
    s=Coach();s.observe([core.Endpoint("A","Normal","Apple")],"iPhone10,3",1,1);s.start(1);save("05-coaching",s,6)
    s=Coach();s.observe([core.Endpoint("B","DFU","Apple")],"iPhone10,3",1,1);s.observe([core.Endpoint("B","DFU","Apple")],"iPhone10,3",2,3);save("06-confirmed-fixture",s,3)
    s=Coach();s.observe([core.Endpoint("C","Recovery","Apple")],"iPhone8,4",1,1);s.start(1);save("07-se-hold",s,6);s.observe([core.Endpoint("C","Recovery","Apple")],"iPhone8,4",2,16);save("08-se-release",s,16);s.observe([],None,3,17);save("09-se-usb-transition",s,17);s.observe([core.Endpoint("D","DFU","Apple")],None,4,18);save("10-se-verifying",s,18)
    s=Coach();s.observe([core.Endpoint("E","Recovery","Apple")],"iPhone14,4",1,1);s.start(1);save("11-modern-prepare",s,1);save("12-modern-tap-up",s,6);save("13-modern-tap-down",s,7.5);save("14-modern-hold-side",s,9)
    s.observe([],None,2,10);save("15-modern-hold-both",s,10)
    s.observe([],None,3,15);save("16-modern-release",s,15)
    s=Coach();s.observe([core.Endpoint("F","Recovery","Apple")],"iPhone9,1",1,1);s.start(1);save("17-iphone7-prepare",s,1);save("18-iphone7-hold",s,6);s.observe([core.Endpoint("F","Recovery","Apple")],"iPhone9,1",2,14);save("19-iphone7-release",s,14)
    s=Coach();s.observe([core.Endpoint("G","Recovery","Apple")],"iPhone8,4",1,1);v=s.view(1)
    render(v,0)[0].save(out/"20-ring-first.png");render(v,2)[0].save(out/"21-ring-next.png")
    modal,_=render_details(render(v,0)[0],v,s.product,{"Hardware / board":"n69ap","Build":"Not reported"});modal.save(out/"22-show-more.png")
    s=Coach();s.observe([core.Endpoint("H","Recovery","Apple")],"iPhone14,4",1,1);s.start(1)
    for i in range(5):save("23-phone-count-"+str(5-i),s,1+i)
    s=Coach();s.observe([core.Endpoint("I","Normal","Apple")],"iPhone14,4",1,1);save("24-guide-choices",s,1)
    s.start(1,"Recovery");save("25-recovery-prepare",s,1);save("26-recovery-unplug",s,6)
    s.observe([],None,2,7);save("27-recovery-side",s,7);s.observe([],None,3,28);save("28-recovery-wait-disconnected",s,28)
    s.observe([core.Endpoint("J","Recovery","Apple")],"iPhone14,4",4,29);save("29-recovery-detected",s,29)
    s.observe([core.Endpoint("J","Recovery","Apple")],"iPhone14,4",5,30);save("30-recovery-confirmed",s,30)
    for code,n in [("iPhone9,1","31-recovery-7"),("iPhone8,4","32-recovery-se"),("iPhone8,1","33-recovery-6s")]:
        s=Coach();s.observe([core.Endpoint("K","Normal","Apple")],code,1,1);s.start(1,"Recovery");s.view(6);s.observe([],None,2,7);save(n,s,7)
    s=Coach();s.observe([core.Endpoint("L","Normal","Apple")],"iPhone14,4",1,1);s.start(1,"Recovery");s.observe([],None,2,2);save("34-recovery-early-detach",s,2);s.observe([],None,3,6);save("35-recovery-ready-reconnect",s,6)
    for product,stem in [("iPad12,1","36-ipad-home"),("iPad13,18","37-ipad-modern"),("iPad14,1","38-ipad-mini")]:
        s=Coach();s.observe([core.Endpoint("tablet","Normal","Apple")],product,1,1);save(stem+"-detected",s,1)
        s.start(1,"Recovery");save(stem+"-prepare",s,1);save(stem+"-recovery-step1",s,6)
        if product!="iPad12,1":
            save(stem+"-recovery-step2",s,7.5);save(stem+"-recovery-step3",s,9)
        s=Coach();s.observe([core.Endpoint("tablet","Recovery","Apple")],product,1,1);s.start(1,"DFU");save(stem+"-dfu-step1",s,6)


    for mode in ("Recovery","DFU"):
        s=Coach();s.observe([core.Endpoint("exit",mode,"Apple")],"iPhone14,4",1,1);s.observe([core.Endpoint("exit",mode,"Apple")],"iPhone14,4",2,2)
        save("39-exit-"+mode+"-ready",s,2);s.start(2,"Exit");save("39-exit-"+mode+"-prep",s,2);save("39-exit-"+mode+"-first",s,7)
        s.observe([core.Endpoint("normal","Normal","Apple")],"iPhone14,4",3,8);s.observe([core.Endpoint("normal","Normal","Apple")],"iPhone14,4",4,9);save("39-exit-"+mode+"-normal",s,9)
    s=Coach();s.observe([core.Endpoint("a","Normal","Apple")],"iPhone14,4",1,1);g=s.start_auto_recovery(1);save("40-auto-request",s,1);g.result("requested")
    s.observe([core.Endpoint("r","Recovery","Apple")],"iPhone14,4",2,2);s.observe([core.Endpoint("r","Recovery","Apple")],"iPhone14,4",3,3);save("40-auto-confirmed",s,3)
    s=Coach();s.observe([core.Endpoint("a","Normal","Apple")],"iPhone14,4",1,1);g=s.start_auto_recovery(1);g.result("manual");save("40-auto-fallback",s,1)





def native_shape_proof(out):
    import tkinter as tk
    import ctypes,json
    from ctypes import wintypes as wt
    root=tk.Tk();root.withdraw();root.overrideredirect(True)
    area=primary_workarea(root);requested=centered_geometry(area);root.geometry(requested);root.update_idletasks()
    try:
        bar=native_taskbar(root,refresh=False)
        assert bar and bar["appwindow"] and not bar["toolwindow"],bar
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
            result={"taskbar":bar,"workarea":area,"requested_geometry":requested,"window_rect":[wr.left,wr.top,wr.right,wr.bottom],"kind":kind,"bounds":[r.left,r.top,r.right,r.bottom],"center":bool(g.PtInRegion(rgn,(r.right-r.left)//2,(r.bottom-r.top)//2)),"corners":[bool(g.PtInRegion(rgn,x,y)) for x,y in [(0,0),(r.right-1,0),(0,r.bottom-1),(r.right-1,r.bottom-1)]]}
            Path(out).open("x",encoding="utf-8").write(json.dumps(result))
        finally:g.DeleteObject(rgn)
    finally:root.destroy()


def native_details_proof(out):
    import tkinter as tk,json
    root=tk.Tk();root.withdraw();root.geometry(centered_geometry(primary_workarea(root)));root.update_idletasks()
    try:
        s=Coach();s.observe([core.Endpoint("fixture","Recovery","Apple")],"iPhone8,4",1,1)
        from PIL import ImageTk
        v=s.view(1);base,_=render(v,0)
        extra={"Hardware / board":"n69ap","Build":"Not reported"}
        modal,targets=render_details(base,v,s.product,extra)
        assert set(targets)=={"close_details","done_details"}
        assert modal.tobytes()!=base.tobytes()
        canvas=tk.Canvas(root,width=W,height=H);canvas.pack()
        photo=ImageTk.PhotoImage(modal);canvas.create_image(0,0,anchor="nw",image=photo);root.update_idletasks()
        info=detail_fields(v,s.product,extra)
        assert info["Product"]=="iPhone8,4" and info["Mode"]=="Recovery"
        assert "Not reported" in info["iOS version"]
        assert len(info)==7
        Path(out).open("x",encoding="utf-8").write(json.dumps(info))
        modal.save(Path(out).with_suffix(".png"))
    finally:root.destroy()
