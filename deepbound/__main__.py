import sys

if sys.version_info < (3, 11):
    sys.exit("Deepbound needs Python 3.11 or newer (this is %d.%d)." % sys.version_info[:2])

from .main import main  # noqa: E402

main()
