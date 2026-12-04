# RoboRougelike six-style library, series 2 - background JOB QUEUE of the Blender GUI session (experimental folder only).
# exec'd inside the running Blender GUI:  exec(open(r"<W7>\scr\s7queue.py").read())  ->  bpy.app.driver_namespace["q7"]
# Every job is a separate background process (blender -b --factory-startup --python <script> -- args, or plain python),
# started at below-normal priority without a console window; logs in <W7>\qa\logs\<job>.log.
# The waiting list is saved to <W7>\qa\q7_state.json after every change, so a restarted Blender resumes where it stopped
# (jobs that were running when Blender closed are put back at the front of the list).
import bpy, os, sys, json, time, subprocess

W7 = os.environ.get("R4_SIX2_ROOT", os.path.join(os.path.expanduser("~"), "C01-Blender-Automation", "R4_Six2"))   # experimental work folder
LOGD = os.path.join(W7, "qa", "logs"); os.makedirs(LOGD, exist_ok=True)
STATE = os.path.join(W7, "qa", "q7_state.json")
BLENDER = bpy.app.binary_path; PY = sys.executable
FLAGS = 0x08000000 | 0x00004000          # CREATE_NO_WINDOW | BELOW_NORMAL_PRIORITY_CLASS


class Q7:
    def __init__(self, par=10):
        self.par = par; self.jobs = []; self.run = {}; self.done = []; self.paused = False
        if os.path.exists(STATE):
            try:
                s = json.load(open(STATE, encoding="utf-8"))
                self.jobs = s.get("running", []) + s.get("waiting", []); self.done = s.get("done", [])
            except Exception as ex:
                print("[q7] state not read:", ex)

    def save(self):
        s = dict(waiting=self.jobs, running=[dict(name=n, cmd=r[3]) for n, r in self.run.items()], done=self.done[-3000:], t=time.strftime("%Y-%m-%d %H:%M:%S"))
        tmp = STATE + ".tmp"; json.dump(s, open(tmp, "w", encoding="utf-8")); os.replace(tmp, STATE)

    def add(self, name, cmd, front=False, after=None):
        self.jobs = [j for j in self.jobs if j["name"] != name]
        j = dict(name=name, cmd=[str(c) for c in cmd], after=list(after or []))
        self.done = [d for d in self.done if d[0] != name]
        if front: self.jobs.insert(0, j)
        else: self.jobs.append(j)
        self.save(); return name

    def drop(self, prefix=""):
        n0 = len(self.jobs); self.jobs = [j for j in self.jobs if not j["name"].startswith(prefix)]; self.save(); return n0 - len(self.jobs)

    def kill(self, name):
        r = self.run.get(name)
        if r: r[0].kill(); return True
        return False

    def tick(self):
        try:
            for n, (p, t0, lf, cmd) in list(self.run.items()):
                rc = p.poll()
                if rc is None: continue
                lf.close(); self.done.append([n, int(time.time() - t0), rc]); del self.run[n]
            fin = {d[0] for d in self.done}
            while self.jobs and not self.paused and len(self.run) < self.par:
                ready = [i for i, j in enumerate(self.jobs) if all(a in fin for a in j.get("after", []))]
                if not ready: break
                j = self.jobs.pop(ready[0])
                lf = open(os.path.join(LOGD, j["name"] + ".log"), "w", encoding="utf-8", errors="replace")
                try:
                    p = subprocess.Popen(j["cmd"], stdout=lf, stderr=subprocess.STDOUT, creationflags=FLAGS)
                except Exception as ex:
                    lf.write("START FAILED %r\n" % ex); lf.close(); self.done.append([j["name"], 0, -999]); continue
                self.run[j["name"]] = (p, time.time(), lf, j["cmd"])
            self.save()
        except Exception as ex:
            print("[q7] tick error:", ex)
        return 2.0

    def status(self):
        return dict(waiting=[j["name"] for j in self.jobs], running={n: int(time.time() - r[1]) for n, r in self.run.items()},
                    done=self.done, paused=self.paused, failed=[d for d in self.done if d[2] != 0])


def _q(): return bpy.app.driver_namespace["q7"]


def job(name, script, *args, front=False, after=None):
    """Blender background job (after = names of jobs that must have finished first)"""
    return _q().add(name, [BLENDER, "-b", "--factory-startup", "--python", script, "--"] + [str(a) for a in args], front, after)


def pyjob(name, script, *args, front=False, after=None):
    """plain Python job (Blender's own interpreter)"""
    return _q().add(name, [PY, script] + [str(a) for a in args], front, after)


def tail(name, n=20, pat=None):
    p = os.path.join(LOGD, name + ".log")
    if not os.path.exists(p): return ["(no log)"]
    t = open(p, encoding="utf-8", errors="replace").read().splitlines()
    if pat: t = [l for l in t if pat in l]
    return t[-n:]


def LIBSCR(lib, st, f): return os.path.join(W7, "lib", lib, "s" + str(st), "scripts", f)
def OUTD(st, lib): return os.path.join(W7, "out", "s" + str(st), lib)


_old = bpy.app.driver_namespace.get("q7")
if _old is not None:
    q7 = _old; q7.__class__ = Q7                                    # keep the live queue, rebind the (new) methods
    for _j in q7.jobs: _j.setdefault("after", [])
else:
    q7 = Q7()
bpy.app.driver_namespace["q7"] = q7
for _f in (job, pyjob, tail, LIBSCR, OUTD): bpy.app.driver_namespace[_f.__name__] = _f


def _q7_tick():
    q = bpy.app.driver_namespace.get("q7")
    return q.tick() if q is not None else None


_t = bpy.app.driver_namespace.get("q7_tick")
if _t is None or not bpy.app.timers.is_registered(_t):
    bpy.app.timers.register(_q7_tick, first_interval=1.0, persistent=True); bpy.app.driver_namespace["q7_tick"] = _q7_tick
print("[q7] ready:", len(q7.jobs), "waiting,", len(q7.run), "running")
