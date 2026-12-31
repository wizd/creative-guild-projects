"""cad run entry point. The single source of dimensions is griddock.py."""
from pathlib import Path
import runpy
source = runpy.run_path(str(Path(__file__).with_name('griddock.py')))
PARAMS, build = source['PARAMS'], source['build']
