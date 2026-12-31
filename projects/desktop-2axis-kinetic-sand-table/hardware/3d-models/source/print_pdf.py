# Optional vector PDF edition. System libraries: librsvg 2, Cairo, GObject.
from pathlib import Path
import ctypes as c,ctypes.util
root=Path(__file__).resolve().parents[1];work=root.parent/'work';p=root/'templates';P=c.c_void_p;S=c.c_char_p;I=c.c_int;D=c.c_double
class Rect(c.Structure):_fields_=[(k,D) for k in ('x','y','w','h')]
def fn(lib,n,r,*a):
    f=getattr(c.CDLL(ctypes.util.find_library(lib)),n);f.restype=r;f.argtypes=a;return f
load=fn('rsvg-2','rsvg_handle_new_from_file',P,S,P);draw=fn('rsvg-2','rsvg_handle_render_document',I,P,P,c.POINTER(Rect),P);release=fn('gobject-2.0','g_object_unref',None,P);pdf=fn('cairo','cairo_pdf_surface_create',P,S,D,D);image=fn('cairo','cairo_image_surface_create',P,I,I,I);png=fn('cairo','cairo_surface_write_to_png',I,P,S);context=fn('cairo','cairo_create',P,P);close=fn('cairo','cairo_destroy',None,P);finish=fn('cairo','cairo_surface_finish',None,P);destroy=fn('cairo','cairo_surface_destroy',None,P)
for n,w,h in [('base',297,420),('rotor',210,297)]:
    svg=load(bytes(p/(n+'.svg')),None);assert svg
    for vector in [True,False]:
        s=72/25.4 if vector else 3;surface=pdf(bytes(p/(n+'.pdf')),w*s,h*s) if vector else image(0,w*s,h*s);ctx=context(surface);assert draw(svg,ctx,c.byref(Rect(0,0,w*s,h*s)),None);close(ctx)
        if not vector:assert png(surface,bytes(work/(n+'.png')))==0
        finish(surface);destroy(surface)
    release(svg)
