import unreal
G="editor_toolset.toolsets.python_scripting.PythonScriptingTools."
o=[str(await call_tool(G+"search_symbols", pattern="(SceneCaptureToolset|InputToolset)\\.")).replace("}, {","},\n{")[:5000]]
o.append(str(await call_tool(G+"get_symbol", name="EditorToolset.EditorAppToolset.StartPIE"))[:2500])
"\n\n".join(o)
