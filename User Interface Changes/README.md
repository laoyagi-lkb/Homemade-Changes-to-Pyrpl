
## Python / GUI changes

Python changes don't need a rebuild, but you must make sure PyRPL is imported **from your modified copy** and not from the original install in `site-packages`.

### Option A: editable install (recommended)

Clone the repo into any folder you like, then install it in editable mode:

```bash
cd C:\path\to\any\folder
git clone https://github.com/<user>/pyrpl.git
cd pyrpl
pip uninstall pyrpl     # remove the original install first
pip install -e .        # in your PyRPL conda environment
```

PyRPL now runs directly from that folder. Every edit there is used and tracked by git.

### Option B: no install, just a folder

If the code is simply saved in a folder (e.g. downloaded as a zip), point Python to it **before** importing PyRPL:

```python
import sys
sys.path.insert(0, r"C:\path\to\folder")   # the folder that CONTAINS the pyrpl\ package folder

import pyrpl
```

### Making your changes appear in the GUI

1. **Restart the Python kernel** (Jupyter: *Kernel → Restart*). Already-imported modules are not reloaded, so edits are ignored until you restart.
2. **Check which copy is loaded:**
   ```python
   import pyrpl
   print(pyrpl.__file__)   # must point to your folder, not site-packages
   ```
3. Start PyRPL as usual (`Pyrpl(...)`). The GUI is built when it starts, so your changes show up.

> ⚠️ If `pyrpl.__file__` points to `site-packages`, you are running the original code. Use Option A, or check that the `sys.path.insert` comes before any `import pyrpl`.

### Add-ons that are not in the default GUI (e.g. `scopeplus`)

Some tools are not part of PyRPL itself. They are separate add-ons that attach to a running PyRPL instance through an `install()` function. They only appear in the GUI once you call it:

```python
import sys
sys.path.insert(0, r"C:\path\to\repo\addons")   # folder containing scopeplus\ (not needed if it's importable already)

from pyrpl import Pyrpl
import scopeplus

p = Pyrpl(hostname="169.254.xxx.xxx", config="my_config.yml")
scopeplus.install(p)    # adds the scopeplus features to this PyRPL session/GUI
```

- Call `install(p)` **after** `Pyrpl(...)` and **every session**: it is not saved in the config.
- After editing an add-on, restart the kernel and run both lines again.
- Keep add-ons in their own folder in the repo (e.g. `addons/`) so they stay separate from the PyRPL source.

p = Pyrpl(hostname="169.254.xxx.xxx", config="my_config.yml")
scopeplus.install(p)    # adds the scopeplus features to this PyRPL session/GUI
Call install(p) after Pyrpl(...) and every session: it is not saved in the config.
After editing an add-on, restart the kernel and run both lines again.
Keep add-ons in their own folder in the repo (e.g. addons/) so they stay separate from the PyRPL source.
