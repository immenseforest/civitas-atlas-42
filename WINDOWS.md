# Run civitas-atlas-42 on Windows 11

**Status:** Windows instructions and launcher reviewed against the packaged source and locked dependencies. They have not yet been executed on Windows hardware. The Linux launcher has its own tests; those do not establish Windows compatibility. A [Windows x64 continuous-integration smoke test](https://github.com/immenseforest/civitas-atlas-42/actions/workflows/windows-smoke.yml) now runs the actual `run.cmd` from a clean checkout on a GitHub-hosted Windows Server runner, then checks the HTTP page, catalogue counts and both pinned GDP/Gini results. Follow the workflow results for the current evidence. A green Windows Server run is not a test of the Windows 11 desktop file association, security settings or your particular hardware.

## 1. Prepare the project

1. Install **64-bit x86-64 (AMD64) Python 3.12** from [python.org](https://www.python.org/downloads/). Select the option to install the Python launcher. For native ARM64 Windows, use a compatible x64 Python under emulation if available; native ARM64 has not been checked.
2. Optional: install [uv](https://docs.astral.sh/uv/getting-started/installation/). The launcher does not install uv or Python for you.
3. Right-click the **full source ZIP** and choose **Extract All**. Use a short writable local directory such as `C:\Users\YourName\Documents\civitas-atlas`. Do not launch files from inside the ZIP. Inside the extracted project, `run.cmd`, `uv.lock`, `requirements.txt`, `atlas`, `web` and `data` must be together. If the ZIP has another folder inside it, open that project folder.

No API key, R, Node.js, Tableau, admin rights or AI model installation is required.

## 2. Start the app

Double-click **run.cmd** in the project folder. The first successful run installs the locked packages and can take several minutes; it needs internet access for Python dependencies. The app's included datasets and charts run offline after this setup. A previously working virtual environment is reused on subsequent runs.

If Windows opens the .cmd file in an editor, or the window disappears immediately, open PowerShell in the project folder and run this exact line:

```powershell
cmd.exe /d /k .\run.cmd
```

The window stays open. Once the terminal reports that Uvicorn is running, open [http://127.0.0.1:8765/](http://127.0.0.1:8765/) in your browser **on the same PC**. Press Ctrl+C in the terminal to stop. It listens only on localhost; do not make it reachable from the network by changing the listener.

## Optional UK evidence

For the two UK historical source excerpts, run the following once in PowerShell from the project folder after dependency setup:

```powershell
.\.venv\Scripts\python.exe scripts/fetch_uk_evidence.py
```

The source repository does not track those XML files. Only the fixed reviewed source bytes are accepted. If they have changed, use the exact files from a trusted copy of the reviewed release; see [UK setup](docs/UK-RETRIEVAL.md#optional-setup-in-a-public-checkout). US legal search and the rest of the studio remain available without this step.

## 3. Troubleshooting

- **Python not found:** Run `py -0p` in PowerShell to list installed versions. Confirm Python 3.12 x64 is present. If it isn't, install it manually. The launcher does not download Python.
- **Import or dependency error:** Read the text above the final error. The launcher uses `uv sync --frozen` without Python downloads, or the checked-in hash-locked requirements with pip and binary distributions. It will not remove the lock or hashes. If a stale or incompatible environment is present, close the app and rename the **project's** `.venv` folder to `.venv-old`, then rerun.
- **Can't reach localhost:** Keep the terminal open and check that Uvicorn is running. If port 8765 is in use, stop the existing local instance. Or, after a successful dependency setup, run this in PowerShell from the project folder:
  ```powershell
  $env:PYTHONUTF8 = '1'
  $env:OPENBLAS_NUM_THREADS = '1'
  $env:OMP_NUM_THREADS = '1'
  .\.venv\Scripts\python.exe -m uvicorn atlas.app:app --host 127.0.0.1 --port 8766 --no-access-log --no-proxy-headers
  ```
  Open [http://127.0.0.1:8766/](http://127.0.0.1:8766/) instead.
- **Manual installation:** If Python 3.12 x64 is installed and you prefer to create the environment yourself, run these from the project directory:
  ```powershell
  py -3.12 -m venv .venv
  .\.venv\Scripts\python.exe -m pip install --disable-pip-version-check --require-hashes --only-binary=:all: -r requirements.txt
  cmd.exe /d /k .\run.cmd
  ```

Copy the exact error text if you need troubleshooting help. A missing wheel or package/network availability issue must be resolved without bypassing lock hashes.

## 4. Quick acceptance check

On the default pinned GDP-per-capita versus Gini view, Canada, Australia and the United States should give **57/75 paired country-years, Pearson r approximately +0.709**. Turn on common-year/strict pairing: the expected result is **27/75, r approximately +0.530**. If the browser shows these values, the native app and initial data are functioning. See [FIRST-FIVE-MINUTES.md](docs/FIRST-FIVE-MINUTES.md) for the rest of the guided walkthrough.
