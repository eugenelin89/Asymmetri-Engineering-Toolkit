"""Exercise Codex CLI discovery and request expansion offline. Requires Python 3.9+, Git, Codex and optionally zstd."""
import sys, http.server, json, os, pathlib, subprocess, tempfile, threading

def verify(root):
    home, project, copy = (root / x for x in ("home", "project", "checkout"))
    for directory in (home, project, copy):
        directory.mkdir()
    env = dict(PATH=os.environ["PATH"], HOME=str(home), CODEX_HOME=str(home),
               GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
    def run(*cmd, cwd=project):
        return subprocess.check_output(cmd, cwd=cwd, env=env, timeout=90, text=True)
    print(run("codex", "--version").strip())
    run("git", "init", "-q")
    from toolkit import ROOT, SKILLS, verify as validate_lock
    import shutil
    names = set(validate_lock(ROOT)["files"])
    shutil.copytree(ROOT/SKILLS, copy/SKILLS)
    run("git","init","-q",cwd=copy)
    sub = copy / "src"
    sub.mkdir()
    rpc = [dict(id=1,method="initialize",params=dict(clientInfo=dict(name="audit",version="1"))),
           dict(id=2,method="skills/list",params=dict(cwds=[str(project),str(sub)],forceReload=True))]
    proc = subprocess.Popen(["codex","app-server"],cwd=sub,env=env,text=True,
                            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    def query():
        for req in rpc:
            print(json.dumps(req), file=proc.stdin, flush=True)
            for line in proc.stdout:
                reply=json.loads(line)
                if reply.get("id")==req["id"]:
                    assert "result" in reply, reply.get("error")
                    break
            else:
                raise RuntimeError("App server disconnected")
        return reply["result"]["data"]
    timer=threading.Timer(30,proc.kill)
    timer.start()
    try:
        rows=query()
    finally:
        timer.cancel()
        proc.terminate()
        proc.wait(timeout=10)
    assert {pathlib.Path(r["cwd"]).resolve() for r in rows} == {project, sub}
    for row in rows:
        assert not row["errors"], row["errors"]
        skills=[x for x in row["skills"] if x["scope"]=="repo" and x["enabled"]]
        expected = names if pathlib.Path(row["cwd"]).resolve()==sub else set()
        assert sorted(x["name"] for x in skills)==sorted(expected)
        for x in skills:
            assert pathlib.Path(x["path"]).resolve()==copy/".agents/skills"/x["name"]/"SKILL.md"
        print("Enabled repository skills",len(skills))
    if "--list-only" in sys.argv:
        print("Discovery passed. No invocation attempted.")
        return
    bodies={n:(copy/".agents/skills"/n/"SKILL.md").read_text().split("---",2)[2].strip() for n in names}
    seen=[]
    class Capture(http.server.BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def do_POST(self):
            raw=self.rfile.read(int(self.headers["Content-Length"]))
            if self.headers.get("Content-Encoding")=="zstd":
                raw=subprocess.check_output(["zstd","-dc"],input=raw,env=env)
            texts=[c.get("text","") for m in json.loads(raw)["input"]
                   for c in m.get("content",[]) if isinstance(c,dict)]
            seen.append({n for n,b in bodies.items() if any(b in t for t in texts)})
            self.send_error(400,"Intentional end of local capture")
    with http.server.HTTPServer(("127.0.0.1",0),Capture) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        provider='model_providers.probe={name="probe",base_url="http://127.0.0.1:%d/v1",wire_api="responses",request_max_retries=0}'%server.server_port
        for name in [""]+sorted(names):
            seen.clear()
            result = subprocess.run(["codex","exec","--ephemeral","--sandbox","read-only","-c",
                            'model_provider="probe"',"-c",provider,"$"+name if name else "hello"],
                           cwd=copy,env=env,stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
            assert seen==[{name} if name else set()], (name,seen,result.stderr[-600:])
            print("PASS",name or "negative control")
        server.shutdown()
    print("Verified",len(names),"explicit skill bodies. No live model response tested.")

if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable verification")
    with tempfile.TemporaryDirectory(prefix="005a-") as tmp:
        verify(pathlib.Path(tmp).resolve())
