"""Builds the 5.6 project. Stages come from PORT_STAGES, e.g. a_import,b_materials,c_hq,d_level,e_world"""
import unreal, ast, os, traceback, time
H = r"E:\\port_demo\\source\\ue56"; L = open(os.path.join(H, "run.log"), "a", buffering=1)
for n in os.environ.get("PORT_STAGES", "a_import,b_materials,c_hq,d_level,e_world").split(","):
    t = time.time(); L.write("START %s\n" % n)
    try:
        tree = ast.parse(open(os.path.join(H, n + ".py"), encoding="utf-8").read()); g = {"__name__": n, "unreal": unreal}; last = tree.body[-1]
        if isinstance(last, ast.Expr): tree.body[-1] = ast.copy_location(ast.Assign(targets=[ast.copy_location(ast.Name("_result", ast.Store()), last)], value=last.value), last)
        exec(compile(tree, n + ".py", "exec"), g); L.write("OK %s %.0fs %s\n" % (n, time.time() - t, str(g.get("_result"))[:6000]))
    except Exception: L.write("FAIL %s\n%s\n" % (n, traceback.format_exc()[-2500:])); break
L.write("FINISHED\n"); L.close()
