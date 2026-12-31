"""Plain CadQuery export, without the cad CLI. See README. MIT."""
import argparse
import json
import runpy
from pathlib import Path
import cadquery as cq


def main():
    app = argparse.ArgumentParser(description=__doc__)
    app.add_argument('destination', type=Path)
    app.add_argument('--params', type=Path, help='JSON object overriding the defaults')
    args = app.parse_args()
    source = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'cad_source.py'))
    p = dict(source['PARAMS'])
    if args.params:
        overrides = json.loads(args.params.read_text(encoding='utf-8'))
        bad = set(overrides) - set(p)
        if bad:
            app.error(f'unknown parameters {bad}')
        p.update(overrides)
    parts = source['build'](p)
    dst = args.destination / 'parts'
    dst.mkdir(exist_ok=True, parents=True)
    for key, spec in parts.items():
        part = spec['shape'].val()
        if not part.isValid() or len(part.Solids()) != 1:
            raise ValueError(f'Bad solid {key}')
        cq.exporters.export(part, str(dst / f'{key}.step'))
        for axis, angle in zip(((1,0,0), (0,1,0), (0,0,1)), spec.get('print_rotate', [])):
            if angle:
                part = part.rotate((0,0,0), axis, angle)
        bb = part.BoundingBox()
        part = part.translate((-(bb.xmin+bb.xmax)/2, -(bb.ymin+bb.ymax)/2, -bb.zmin))
        part.exportStl(str(dst / f'{key}.stl'), tolerance=.04, angularTolerance=.08, relative=False)
        print(key, round(part.Volume()/1000, 3), 'cm3')
    (args.destination / 'params.json').write_text(json.dumps(p, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
