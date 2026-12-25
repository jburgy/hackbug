import sys

# source/IOKit.py loads macOS frameworks at import time, so skip doctest collection elsewhere
collect_ignore = [] if sys.platform == "darwin" else ["source"]
