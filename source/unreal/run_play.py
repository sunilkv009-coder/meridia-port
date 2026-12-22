import sys, subprocess, os
h = os.path.dirname(os.path.abspath(__file__)); shots = [tuple(map(int, a.split(","))) for a in sys.argv[2:]]
open(os.path.join(h, "_play.py"), "w").write("SHOTS = %r\nSETTLE = %s\n" % (shots, sys.argv[1]) + open(os.path.join(h, "ue_play.py")).read().split('"""', 2)[2])
sys.exit(subprocess.call([sys.executable, os.path.join(h, "mcp.py"), "py", os.path.join(h, "_play.py")]))
