"""AirProbe mechanical datum extraction. Pass the package root as argument.
MIT 2026 Creative Guild Contributors. Mechanical drill references only, no circuitry.
"""
import json,sys
from pathlib import Path
from package_air import references
from model import cq

if __name__=='__main__':
    path=Path(sys.argv[1]); spec=json.loads((path/'src/params.json').read_text())
    board=next(item for name,item,_ in references(spec) if name=='PCB')
    cq.exporters.export(board,str(path/'artwork/pcb_reference.step'))
    face=board.faces('>Z').val()
    assert len(face.innerWires())==14
    dwg=cq.Workplane('XY').newObject([wire.translate((0,0,-spec['pcb_z']-spec['pcb_t'])) for wire in face.Wires()])
    cq.exporters.exportDXF(dwg,str(path/'artwork/pcb_datum.dxf'))
