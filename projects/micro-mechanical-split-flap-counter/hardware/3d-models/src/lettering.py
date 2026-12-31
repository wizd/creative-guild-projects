"""A4 cut paths for light vinyl. Cut only the layer called digits. Dimensions in mm."""
from pathlib import Path
import sys,runpy,json
src=Path(__file__).resolve().parent
model=runpy.run_path(str(src/'model.py'));p=json.loads((src/'params.json').read_text());half=p['letter_seam']
rows=['<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297">',
      '<title>Split 03 / light vinyl / scale 1 to 1 / 3 sets of 10 numerals</title>',
      '<g id="digits" fill="#172a30" fill-rule="evenodd">']
for r in range(6):
    for column in range(5):
        n=(r%2)*5+column
        glyph=model['number'](n).scale((p['numeral_scale'],p['numeral_scale']))
        for s,bottom,top in [('top',half,24),('bottom',-24,-half)]:
            ink=glyph^model['rect'](-15,15,bottom,top)
            paths=[]
            for poly in ink.to_polygons():
                paths.append('M'+' L'.join('%.4f %.4f'%(21+column*42+x,25+r*48-z) for x,z in poly)+'Z')
            rows.append('<path id="%s_%d_%s" d="%s"/>'%('HTU'[r//2],n,s,' '.join(paths)))
rows+=['</g>','<g id="calibration" fill="none" stroke="#bc4e27" stroke-width="0.20"><path d="M80 291v4 M80 293H130 M130 291v4"/></g>','</svg>']
Path(sys.argv[1]).write_text('\n'.join(rows))
