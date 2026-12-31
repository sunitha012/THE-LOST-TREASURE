// Client-side Python execution using Pyodide (WebAssembly) for PUBLIC hosting.
// Ensures untrusted player Python code runs strictly inside the player's browser
// sandbox and NEVER executes on the Flask / Render server.

let pyodidePromise = null;

async function loadPyodideRuntime() {
  if (!pyodidePromise) {
    pyodidePromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/pyodide.js";
      script.async = true;
      script.onload = async () => {
        try {
          const py = await window.loadPyodide({
            indexURL: "https://cdn.jsdelivr.net/pyodide/v0.27.2/full/",
          });
          resolve(py);
        } catch (err) {
          reject(err);
        }
      };
      script.onerror = () => reject(new Error("Could not load in-browser Python runtime."));
      document.head.appendChild(script);
    });
  }
  return pyodidePromise;
}

export async function runPythonInBrowser(code, testCases) {
  const pyodide = await loadPyodideRuntime();
  const payload = JSON.stringify({ code, test_cases: testCases });
  pyodide.globals.set("_tlt_payload", payload);

  const raw = await pyodide.runPythonAsync(`
import json
_data = json.loads(_tlt_payload)
_env = {}
_ok = True
_err = None
_details = []
try:
    exec(_data["code"], _env, _env)
    for _tc in _data["test_cases"]:
        _actual = eval(_tc["call"], _env, _env)
        _match = _actual == _tc["expected"]
        if not _match:
            _ok = False
        _details.append({"call": _tc["call"], "actual": repr(_actual), "expected": repr(_tc["expected"]), "passed": _match})
except Exception as _e:
    _ok = False
    _err = f"{type(_e).__name__}: {_e}"
json.dumps({"passed": _ok, "error": _err, "details": _details})
`);
  return JSON.parse(raw);
}
