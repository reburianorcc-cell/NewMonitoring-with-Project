import base64
from io import BytesIO
from html import escape
from reportlab.platypus import Image,Paragraph,Spacer
from reportlab.lib.styles import ParagraphStyle


def heading_flowables(meta,width):
    result=[]
    if meta.get('logo'):
        stream=BytesIO(base64.b64decode(meta['logo']))
        from PIL import Image as PILImage
        im=PILImage.open(stream);w,h=im.size;stream.seek(0)
        limit=width if meta.get('full_letterhead') else 65
        scale=min(limit/w,100/h)
        image=Image(stream,width=w*scale,height=h*scale);image.hAlign='CENTER'
        result.extend([image,Spacer(1,6)])
    for key,size,bold in [('upper_heading',9,False),('organization',14,True),('address',8,False)]:
        if meta.get(key):result.append(Paragraph(escape(meta[key]),ParagraphStyle('heading',fontName='SitRepBold' if bold else 'SitRep',fontSize=size,leading=size*1.3,alignment=1)))
    return result
