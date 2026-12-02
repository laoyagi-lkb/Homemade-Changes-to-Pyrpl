<img width="1160" height="966" alt="image" src="https://github.com/user-attachments/assets/7386e275-e53f-40a3-bf0b-97e37253ff94" /><img width="1160" height="966" alt="image" src="https://github.com/user-attachments/assets/36d3af2a-c710-48e5-a3b8-18c2d9763d5f" /># Scope+, Spectrum+ and NA+ — new panels for PyRPL

Three panels added to the PyRPL window, **next to** the original ones:

| Panel | What for |
|---|---|
| **scope+** | Oscilloscope: mouse zoom per channel, roll mode, cursors, measurements, file saving |
| **spectrum+** | Noise spectrum of a lock from ~0.01 Hz to 100 kHz, cumulative RMS, calibrated in Hz or linewidths |
| **na+** | Network analyzer for lock loops: open-loop gain, unity-gain frequency, phase and gain margins, plant measurement, resonance fit |

<img width="1160" height="966" alt="image" src="https://github.com/user-attachments/assets/ade13028-3589-4c7e-a053-692f16b56013" />

<img width="1280" height="686" alt="image" src="https://github.com/user-attachments/assets/51b7c7d7-6a12-4580-805b-fa6ff2d765c6" />

PyRPL's own files are not modified. The original `scope`, `spectrumanalyzer` and
`networkanalyzer` stay in the Modules menu and work as before.

| | |
|---|---|
| Package | `scopeplus` v0.3.2 (file `scopeplus-v0.3.2.zip`) |
| PyRPL | 0.9.6.0 (GitHub python3-only branch) |
| Needs | only what PyRPL already uses: `numpy`, `pyqtgraph`, `qtpy` (`h5py` optional, for HDF5) |
| Tested | Windows + Jupyter |

<!-- screenshots: put them in docs/images/ and uncomment
![Scope+](docs/images/scopeplus.png)
![Spectrum+](docs/images/spectrumplus.png)
![NA+](docs/images/naplus.png)
-->

---

## Install

### 1. Download and unzip

Download `scopeplus-v0.3.2.zip` from this folder (click the file, then **Download
raw file**) and unzip it in a folder **you won't rename or move later**, for example:

```
C:\Users\<you>\Documents\pyrpl_plus\
└── scopeplus_project\
    ├── pyproject.toml
    ├── README.md
    ├── scopeplus\        ← the package
    └── tests\
```

### 2. Install it into the Python that runs PyRPL

In a Jupyter cell, using the path to `scopeplus_project` (the folder that contains
`pyproject.toml`):

```python
%pip install -e "C:\Users\<you>\Documents\pyrpl_plus\scopeplus_project" --no-deps
```

- `-e` (editable) links to the folder instead of copying it, so later updates
  only need the folder replaced.
- **`--no-deps` is important:** it stops pip from upgrading numpy or pyqtgraph,
  which would break PyRPL.

Then **restart the kernel**.

### 3. Check

```python
import scopeplus
print(scopeplus.__version__, scopeplus.__file__)
```

This should print `0.3.2` and a path inside your `scopeplus_project\scopeplus\` folder.

### Without pip

If you'd rather not install anything, add the folder to the path at the top of
your notebook. You need these lines in every notebook:

```python
import sys
sys.path.insert(0, r"C:\Users\<you>\Documents\pyrpl_plus\scopeplus_project")
import scopeplus
```

### Updating

Replace the `scopeplus_project` folder with the one from the new zip (same
place, same name) and restart the kernel. You don't need pip again.

If you **rename or move** the folder, run the `%pip install -e ...` line again with the
new path.

### Uninstall

```python
%pip uninstall -y scopeplus
```

---

## Use

```python
from pyrpl import Pyrpl
import scopeplus

p = Pyrpl(config="my_config")
scopeplus.install(p)      # adds scope+, spectrum+ and na+ to the Modules menu
```

Options:

```python
scopeplus.install(p, show=False)                 # don't bring scope+ to the front
scopeplus.install(p, spectrum=False, na=False)   # scope+ only
```

Without the PyRPL GUI (`Pyrpl(..., gui=False)`), open them as separate windows:

```python
w = scopeplus.open_window(p)            # Scope+
s = scopeplus.open_spectrum_window(p)   # Spectrum+
n = scopeplus.open_na_window(p)         # NA+
```

To try everything **without a Red Pitaya** (simulated signals):

```bash
python -m scopeplus.demo            # Scope+
python -m scopeplus.spectrum_demo   # Spectrum+
python -m scopeplus.na_demo         # NA+ on a simulated cavity lock
```

---

## The panels in short

### Scope+

| Mouse | Effect |
|---|---|
| Wheel / drag in the plot | zoom / pan in time |
| Wheel on the left (right) axis | zoom ch1 (ch2) only |
| Drag on the left (right) axis | move ch1 (ch2) vertically |
| Drag the red dashed line | trigger level |

- **Timebase.** Time/div picks the hardware decimation automatically. You can type
  any value; the arrows step 1-2-5.
- **Trigger.** *Auto*, *Normal*, *Roll* (untriggered strip chart for slow signals), or
  *free run*.
- **Resolution shown honestly.** The footer gives dt, sample rate and Nyquist.
  Individual samples are drawn as dots when zoomed in. A badge shows whether
  averaging is on (anti-alias) or off. ADC levels appear when zoomed far in vertically.
- **Cursors** (two time and two voltage) and **measurements** (mean, RMS, pk-pk,
  min, max) over the visible window.
- **Save as…** opens a file dialog (CSV, NPZ, HDF5). **Quick save** writes
  numbered files to a chosen folder. Both include a metadata header.

### Spectrum+

- **Range.** Lowest frequency (down to ~0.01 Hz) and highest frequency (up to
  100 kHz).
- **Averages.** **Run** keeps a running average; **Single** stops after N averages.
- **Resolution (points / decade)** is the true frequency resolution. Finer resolution
  takes longer at low frequency; the panel shows the time per average.
- **Units.**
  - V/√Hz.
  - Hz/√Hz or linewidth/√Hz, using a lockbox input's calibration or values you type.
  - dBm/Hz (into 50 Ω) and dBV/√Hz.
- **Cumulative RMS** (lower plot), with the total RMS and % of the linewidth at the top.
- **Keep narrow lines.** Shows the maximum in each band, so lines like 50 Hz stay
  visible.
- **Cursors.** As many as you want: double-click to add, drag to move,
  right-click to remove. Each shows its value on the plot, and the side panel gives
  the RMS between neighbouring cursors.
- **Stored curves** (named, kept between sessions), **Save image** (PNG/JPG),
  **Save data** (CSV/NPZ) and **Load curves**.

### NA+

- **Modes.**
  - **Generic:** response of any signal to an output, like PyRPL's NA.
  - **Loop:** with the lock running, gives the open-loop gain, unity-gain frequency
    and phase/gain margins.
  - **Plant + loop:** also measures the error signal, giving the plant, controller and
    loop together.
- **From lockbox.** Fills the excitation output, PID and error signal from a
  lockbox output.
- **Sweep.** Start/stop, points, RBW, averaging, settling and excitation
  amplitude. If the output is calibrated, the excitation is also shown in % of the
  linewidth. *AC coupling* removes DC offsets.
- **Quality.** Points with low signal-to-noise are drawn faint and ignored by the
  margins and the fit. Optional adaptive averaging.
- **Safety (optional).** Stops the sweep and switches the excitation off if the
  lockbox reports unlocked or a signal (e.g. transmission) drops.
- **Cursors** (same as Spectrum+, showing gain and phase), **Fit resonance**
  between cursors c1 and c2, and **Set sweep range** to c1…c2.
- **Stored curves**, image and data export, load.
- **With IIR+** (separate `iirplus` package, optional):
  - **Add to IIR+ design:** adds the fitted resonance.
  - **Send a curve to IIR+ overlay:** sends any curve to IIR+.
  - **Preview with the IIR+ filter:** shows the loop and its margins with the
    current filter.

---

## Sharing the hardware

- The Red Pitaya has **one scope**, shared by Scope+, Spectrum+ and PyRPL (lockbox
  calibration, …). Whoever starts last gets it. The panel that was running shows
  **PAUSED** and resumes by itself when the scope is free again.
- NA+ uses an **IQ module** only while a sweep runs. If none is free, it borrows the
  one held by PyRPL's network analyzer, as long as that analyzer is idle.
- Panel settings are kept in the Windows registry (`HKCU\Software\LKB\...`),
  separately for each PyRPL config. Nothing is written to PyRPL's config file.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `No module named 'scopeplus'` | Restart the kernel. If it still fails, run `%pip show -f scopeplus`: if the location is an old folder, run `%pip uninstall -y scopeplus` and install again. |
| `module 'scopeplus' has no attribute 'install'` | Python found the outer `scopeplus_project` folder instead of the package. Don't start the notebook from inside `scopeplus_project`, and install with the path that contains `pyproject.toml`. |
| Stopped working after renaming the folder | Run the `%pip install -e ...` line again with the new path, then restart the kernel. |
| numpy was upgraded and PyRPL fails | You installed without `--no-deps`. Reinstall the numpy version PyRPL needs (e.g. `%pip install "numpy==1.23.5"`). |
| Lockbox calibration says "No free scope" | Another program holds the scope. Scope+/Spectrum+ lend it automatically; stop the other user if it isn't a scopeplus panel. |
| Spectrum+ shows "X % of data lost" | The PC can't read fast enough. Lower the highest frequency (e.g. 20 kHz) or show one channel only. |

---


Built on [PyRPL](https://github.com/lneuhaus/pyrpl) (GPL-3.0).
