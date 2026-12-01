# Modifying the PyRPL FPGA

General workflow for changing the Red Pitaya FPGA logic used by PyRPL and loading the result.
Step-by-step examples of specific changes are in [`docs/`](docs/) (e.g. [sample & hold on extension pin 11](docs/sample-and-hold-pin11.md)).

## Two kinds of changes

| Type | What changes | Rebuild needed? |
|---|---|---|
| **User interface** | Python code only | No. Restart PyRPL. |
| **FPGA communication** | Verilog files in `fpga/rtl` (+ matching Python if registers change) | Yes. Rebuild the bitstream with Vivado. |

This guide covers the second type.

## Where the files are

Inside your PyRPL install:

```
<env>\Lib\site-packages\pyrpl\fpga\
├── red_pitaya_vivado.tcl   ← build script
└── rtl\                    ← Verilog sources
    ├── red_pitaya_top.v        physical pins, top-level routing
    ├── red_pitaya_dsp.v        connections between internal blocks (PIDs, IQ, scope…)
    └── red_pitaya_pid_block.v  PID maths
```

> ⚠️ `pip install`/updating PyRPL overwrites this folder. Keep your edited files in this repo and copy them in before building.

## Workflow

### 1. Edit the Verilog

Most changes follow the same path: **pin → top → dsp → block**.

- **`red_pitaya_top.v`**: read/write the physical pin (e.g. `exp_p_io[n]`) and pass it into the DSP instance as a new port.
- **`red_pitaya_dsp.v`**: declare the new input port, then route it to the module(s) that need it (for PIDs, inside the `generate` loop, using `j` to select which PID).
- **`red_pitaya_pid_block.v`** (or another block): declare the port and use it in the logic.

Rules of thumb:
- **Port names must match** across files. The name in `.name(signal)` in the parent must equal the `input` declared in the child.
- **Synchronize external signals** (two flip-flops on `clk_i`) before using them, to avoid metastability.
- Comment out original lines rather than deleting them, and mark your edits (e.g. `// MOD:`) so they're easy to find.
- Edit with any text editor (VS Code, Notepad++).

### 2. Build with Vivado

Open the **Vivado Tcl Shell** and run:

```tcl
cd C:/Users/<user>/anaconda3/envs/<env>/Lib/site-packages/pyrpl/fpga
source red_pitaya_vivado.tcl
```

Use forward slashes in the path. The build takes several minutes. Check the log for errors: a typo in a port name usually shows up here.

Note that Vivado is a VERY heavy software (hundreds of Gigas), it might already be installed on your lab PC.

### 3. Get the `.bin`

If the build doesn't output a `.bin` directly, the bitstream is inside `sdk/red_pitaya.xsa`:

1. Rename `red_pitaya.xsa` → `red_pitaya.zip` and extract it to get `red_pitaya.bit`.
2. In the Vivado Tcl Shell, from that folder:
   ```tcl
   write_cfgmem -format BIN -interface SMAPx8 -disablebitswap -loadbit "up 0 red_pitaya.bit" red_pitaya_new.bin
   ```

Give the `.bin` a descriptive name and commit it to the repo (under `bitstreams/`), noting the Vivado version used.

### 4. Load it in PyRPL

```python
from pyrpl import Pyrpl

p = Pyrpl(
    hostname="169.254.xxx.xxx",
    config="my_config.yml",
    reloadfpga=True,                              # force reflashing
    filename=r"C:\full\path\to\red_pitaya_new.bin",
)
```

> ⚠️ **If the path is wrong, PyRPL silently loads the default bitstream** with no error. It will look as if your modification "does nothing". Use a full absolute path and double-check it.

### 5. Verify

Test the new behaviour directly (e.g. toggle the input and watch the output on the scope) before using it in an experiment. If extension pins are used as inputs, set their direction first (housekeeping register `0x10`, e.g. `p.rp.hk._write(0x10, 0x00)` for all inputs on the P side).

## Troubleshooting

| Symptom | Likely cause |
|---|---|
| Change has no effect | Wrong `.bin` path → default bitstream loaded; or edits made in a different PyRPL environment than the one built |
| Build fails | Port name mismatch between parent/child, missing `;` or `,` in port lists |
| Vivado window closes before `.bin` appears | Normal for this script: extract it from the `.xsa` (step 3) |
| Pin reads nothing | Extension pin still set as output (step 5) |
