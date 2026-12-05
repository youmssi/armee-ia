import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# The lab's container modules import `topology` and `settings` as top-level modules.
sys.path.insert(0, str(ROOT / "lab" / "shared"))
# The attacker's container modules (kit, toolkit, ai_agent) import each other by name.
sys.path.insert(0, str(ROOT / "lab" / "attacker"))
# The generated contract stubs and the signing library that uses them.
sys.path.insert(0, str(ROOT / "gen" / "python"))
sys.path.insert(0, str(ROOT / "security" / "python"))
