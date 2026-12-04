import importlib.util
import sys
from pathlib import Path

api_dir = Path(__file__).resolve().parent / "api"
sys.path.insert(0, str(api_dir))
spec = importlib.util.spec_from_file_location("atrium_api", api_dir / "app.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
app = module.app
