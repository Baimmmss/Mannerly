"""Score CLIs with mannerly in a logged-out sandbox: score.py OUT_DIR JOBS tool..."""
import json, os, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

# Never run with no arguments: these can deploy, install, or open a paid session.
NO_BARE = {"vercel", "supabase", "netlify", "wrangler", "firebase", "claude", "codex", "gemini",
           "opencode", "cursor-agent", "copilot", "aider", "yarn", "npx", "bundle", "xcodebuild"}
REAL = os.path.expanduser("~")

def score(tool, out):
    if not shutil.which(tool):
        return tool, "not installed"
    with tempfile.TemporaryDirectory() as home:
        for d in ("Library/Caches", "Library/Preferences", "Library/Application Support", ".config", ".cache", ".local/share"):
            os.makedirs(os.path.join(home, d))  # every real Mac home has these
        env = {"HOME": home, "PATH": os.environ["PATH"], "LANG": "en_US.UTF-8", "TERM": "xterm-256color",
               "TMPDIR": tempfile.gettempdir(), "SHELL": "/bin/zsh",
               # version-manager shims look these up under HOME
               "PYENV_ROOT": f"{REAL}/.pyenv", "RUSTUP_HOME": f"{REAL}/.rustup"}
        cmd = ["mannerly", "--json"] + (["--no-bare"] if tool in NO_BARE else []) + [tool]
        try:
            p = subprocess.run(cmd, env=env, cwd=home, capture_output=True, text=True, timeout=240)
            d = json.loads(p.stdout)
        except subprocess.TimeoutExpired:
            return tool, "timed out"
        except ValueError:
            return tool, "error: " + p.stderr.strip()[:150]
    d["no_bare"] = tool in NO_BARE
    with open(os.path.join(out, tool + ".json"), "w") as f:
        json.dump(d, f, indent=1)
    return tool, d["score"]

out, jobs, tools = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
os.makedirs(out, exist_ok=True)
with ThreadPoolExecutor(jobs) as ex:
    for tool, result in ex.map(lambda t: score(t, out), tools):
        print(f"{tool}\t{result}", flush=True)
