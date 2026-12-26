"""Every place the studio reads or writes."""
import os
from pathlib import Path

HOME = Path.home()
APP = Path(__file__).resolve().parent.parent
BUILTIN = APP / 'builtin'

DATA = Path(os.environ.get('XDG_DATA_HOME') or HOME / '.local/share')
CONFIG = Path(os.environ.get('XDG_CONFIG_HOME') or HOME / '.config')
CACHE = Path(os.environ.get('XDG_CACHE_HOME') or HOME / '.cache') / 'msb-studio'

LIBRARY = DATA / 'msb-studio-library'      # what the user added or made
TEXTS = LIBRARY / 'texts'
WALLPAPERS = HOME / 'Pictures/Wallpapers'
FONTS = DATA / 'fonts/msb-studio'
ICONS = DATA / 'icons'
PALETTES = DATA / 'org.gnome.Ptyxis/palettes'
PROMPT_FILE = CONFIG / 'msb-studio/prompt'
