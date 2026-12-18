"""Nova Sl motoru (ISA + 12 havari)."""
import os

__version__ = "0.12.1"
# Nova Sl'nin ayar/model klasörü; SUPERZEKA_EV ile değiştirilebilir (tüm modüller bunu kullanır)
EV = os.path.expanduser(os.environ.get("SUPERZEKA_EV", "~/.superzeka"))
