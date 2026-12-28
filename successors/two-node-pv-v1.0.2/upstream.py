"""Read-only source validation from the frozen isothermal predecessor."""
import importlib.util
from pathlib import Path

OWNER=Path(__file__).resolve().parents[2]
PARENT=OWNER/'successors/radiative-transient-pv-v1.0.1'
spec=importlib.util.spec_from_file_location('two_node_isothermal_source',PARENT/'pv_thermal.py')
source=importlib.util.module_from_spec(spec)
spec.loader.exec_module(source)



