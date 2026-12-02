# PyRPL – adding a 4th PID (`pid3`)

Custom modification of the PyRPL FPGA (PyRPL 0.9.6, Red Pitaya) that adds a fourth PID module, `pid3`, in **slot 3**. Slot 3 used to hold the `trig` DSP module, so this modification **removes the trigger module**.

> **The bitstream already generated with this modification also includes the TTL sample-and-hold:**
> - **All four PIDs** (`pid0`–`pid3`) freeze (integrator and output) when the TTL is low.
> - The **outputs of `iq0` and `iq1`** (the `output_direct` dither/modulation) are **set to 0 V** while the TTL is low. Their NCO and demodulation keep running, so the error signal stays coherent through the hold. `iq2` (network analyzer) is not affected.
>
> TTL on **extension pin 11 (DIO1_P)**: 3.3 V = run, 0 V = hold.
>
> Bitstream file: `red_pitaya_pid4_iq.bin` *(rename here if you used a different name)*

---

## 1. Why slot 3?

PyRPL addresses each DSP module with a 4-bit code (`sys_addr[19:16]`, window `0x4030_0000`–`0x403F_FFFF`), and all 16 codes are already used:

| Code | Module | Code | Module |
|---|---|---|---|
| 0–2 | pid0–pid2 | 8–9 | asg0, asg1 |
| 3 | **trig → pid3** | 10–11 | in1, in2 |
| 4 | iir | 12–13 | out1, out2 |
| 5–7 | iq0–iq2 | 14 | iq2_2 (2nd NA quadrature) |
| | | 15 | off |

Slot 3 was originally a PID: the Verilog still has `localparam PID3 = 'd3; //formerly PID22`, and the reset block still initialises `input_select[PID3]` / `output_select[PID3]`. Replacing `trig` with `pid3` restores that design.

**What you lose:** the `trig` DSP module (`rp.trig`) and the scope trigger source that depends on it (the scope's "dsp" trigger input is tied to 0). Nothing else.

---

## 2. Verilog changes

Only **`red_pitaya_dsp.v`** changes. `red_pitaya_pid_block.v` is a generic module, so the 4th PID is simply a 4th copy of it, and the sample-and-hold modification (`hold_run_i`) applies to it automatically. `red_pitaya_top.v` is unchanged: the `trig_o` port still exists, it's just tied to 0.

Start from the "all PIDs + IQ held by TTL" version of `red_pitaya_dsp.v`. All edits are marked `// CHANGE HERE FOR PID3`.

**Step 1: resize the differential-input arrays.** Search for `diff_input_signal [3-1:0]`:

```verilog
wire [14-1:0] diff_input_signal [4-1:0];    // CHANGE HERE FOR PID3
wire [14-1:0] diff_output_signal [4-1:0];   // CHANGE HERE FOR PID3
...
assign diff_input_signal[2] = {14{1'b0}};      // difference input of PID2 is zero
assign diff_input_signal[3] = {14{1'b0}};   // CHANGE HERE FOR PID3
```

**Step 2: extend the PID loop.**

```verilog
generate for (j = 0; j < 4; j = j+1) begin   // CHANGE HERE FOR PID3
```

Keep `.hold_run_i ( ttl_run )` if pid3 should also freeze on the TTL. To hold only some PIDs, use e.g. `(j==2 || j==3) ? ttl_run : 1'b1`.

**Step 3: remove the trigger module.** Comment out the whole `//TRIG` generate block, from `generate for (j = 3; j < 4; ...)` through its `endgenerate`, with `/* ... */`. Then tie off the output:

```verilog
assign trig_o = 1'b0;   // CHANGE HERE FOR PID3 (no trigger module)
```

> ⚠️ This step is mandatory. If the trigger block stays in, pid3 and the trigger both drive `output_direct[3]`, `output_signal[3]`, `module_ack[3]` and `module_rdata[3]`, which gives a multi-driven net error or a broken slot 3.

`wire trig_signal;` can stay; it is just unused. Optionally, comment out `localparam TRIG = 'd3;`.

**Expected Vivado warnings (harmless):** `trig_signal` undriven/unused, `asg1phase_i` unused.

**Check in the build reports:** timing met (WNS ≥ 0) and no DSP48 or LUT overflow. If resources or timing fail, the usual way to make room is reducing the number of IIR stages.

### Compiling

As for the sample-and-hold guide:

1. In the **Vivado Tcl Shell** (not a Windows `cmd`): `cd .../pyrpl/fpga`, then `source red_pitaya_vivado.tcl`.
2. Get `red_pitaya.bit` (from `sdk/red_pitaya.xsa`: rename it to `.zip` and extract).
3. Still in the **Vivado Tcl Shell**, convert it:
   ```tcl
   write_cfgmem -format BIN -interface SMAPx8 -disablebitswap -loadbit "up 0 red_pitaya.bit" red_pitaya_pid4_iq.bin
   ```

---

## 3. Python side

The bitstream alone is not enough. PyRPL decides in Python which modules exist and where:

- `pyrpl/redpitaya.py` → `RedPitaya.cls_modules` lists the modules created (`[rp.Pid] * 3` + `[rp.Trig]`). Without a change, PyRPL creates no `pid3`, and it still creates a `trig` module that writes its settings into slot 3, which is now pid3's registers.
- `pyrpl/hardware_modules/dsp.py` → `DSP_INPUTS` maps module names to slot numbers. This mapping gives both the register address (`0x40300000 + 3 × 0x10000`) and the input-selection menus.

There are two ways to handle this.

### Option A (recommended): wrapper per PyRPL instance, no changes to the installed PyRPL

Use this when some Red Pitayas run the standard (3-PID) bitstream and others the pid3 bitstream, possibly in the same notebook.

Save this as **`pyrpl_pid4.py`** next to your notebooks:

```python
"""
pyrpl_pid4.py
Create a Pyrpl instance whose Red Pitaya has 4 PIDs (pid0..pid3) and no 'trig'
module, for use with the custom pid3 bitstream. Other Pyrpl instances in the
same session are left untouched (standard 3-PID layout).

Usage:
    from pyrpl import Pyrpl
    from pyrpl_pid4 import pyrpl_pid4

    p_1 = Pyrpl(hostname=..., config="config1.yml",
                reloadfpga=True, filename=r"C:\\...\\red_pitaya_v1.bin")
    p_2 = pyrpl_pid4(hostname=..., config="config2.yml",
                     reloadfpga=True, filename=r"C:\\...\\red_pitaya_pid4_iq.bin")
"""
import importlib
from pyrpl import Pyrpl
from pyrpl import hardware_modules as rp
from pyrpl.redpitaya import RedPitaya
from pyrpl.hardware_modules import dsp


def _register_pid3():
    """Add 'pid3' -> slot 3 to DSP_INPUTS, right after 'pid2' (GUI order).
    'trig' -> 3 is kept so standard boards still work. The dict is modified
    in place because PyRPL reads it lazily (addresses + input menus)."""
    if 'pid3' in dsp.DSP_INPUTS:
        return
    items = list(dsp.DSP_INPUTS.items())
    pos = [k for k, _ in items].index('pid2') + 1
    items.insert(pos, ('pid3', 3))
    dsp.DSP_INPUTS.clear()
    dsp.DSP_INPUTS.update(items)


def _pid4_module_list():
    """Standard module list, with Trig removed and one extra Pid."""
    base = [c for c in RedPitaya.cls_modules if c is not rp.Trig]
    last_pid = max(i for i, c in enumerate(base) if c is rp.Pid)
    return base[:last_pid + 1] + [rp.Pid] + base[last_pid + 1:]


class RedPitayaPid4(RedPitaya):
    # Class-level (not a temporary patch), so a client restart / reconnect
    # (which calls makemodules() again) keeps the 4-PID layout.
    cls_modules = _pid4_module_list()


def pyrpl_pid4(*args, **kwargs):
    """Same arguments as Pyrpl(...). Returns a Pyrpl instance with pid3."""
    _register_pid3()
    pyrpl_mod = importlib.import_module('pyrpl.pyrpl')  # where Pyrpl creates RedPitaya
    original = pyrpl_mod.RedPitaya
    pyrpl_mod.RedPitaya = RedPitayaPid4
    try:
        p = Pyrpl(*args, **kwargs)
    finally:
        pyrpl_mod.RedPitaya = original  # other instances stay standard
    return p
```

How it works:

1. `pid3` is added to `DSP_INPUTS` globally. `trig` is kept, so standard boards are unaffected; on those boards, just don't select `pid3` as an input.
2. Only the instance created by `pyrpl_pid4(...)` uses the 4-PID module list.
3. `pid3` exists before the GUI and the module managers are built, so it shows up in the GUI and in the lockbox PID choices.

> ⚠️ To check against the installed PyRPL 0.9.6 before first use:
> - `pyrpl/pyrpl.py` contains `from .redpitaya import RedPitaya` and creates it with `RedPitaya(config=...)`.
> - `pyrpl/redpitaya.py` has a class attribute `cls_modules` containing `rp.Trig` and `rp.Pid`.
>
> If either differs, the wrapper must be adapted.

### Option B: edit the installed PyRPL, in a separate conda env

Use this if every Red Pitaya on that PC/env runs the pid3 bitstream.

```bat
conda create --name pyrpl_pid4 --clone <your_pyrpl_env>
```

Then, **in the clone only**:

1. **`pyrpl\hardware_modules\dsp.py`**: in `DSP_INPUTS`, replace `'trig': 3` with `'pid3': 3`.
2. **`pyrpl\redpitaya.py`**: in `cls_modules`, replace `+ [rp.Pid] * 3` with `+ [rp.Pid] * 4`, and delete the `+ [rp.Trig]` line.
3. **Leftovers:** search the `pyrpl` folder for `.trig` / `'trig'` and remove anything that still uses it.

> ⚠️ Don't mix: a standard bitstream with modified Python (or the reverse) gives a module pointing at the wrong hardware in slot 3.

### Config files

Use a **separate `.yml` config** for each pid3 board. That way an old `trig:` section isn't reapplied, and pid3 settings don't end up in another board's config.

---

## 4. Testing after loading the bitstream

```python
p_2 = pyrpl_pid4(hostname=..., config="config2.yml",
                 reloadfpga=True, filename=r"C:\...\red_pitaya_pid4_iq.bin")
rp_ = p_2.rp

# 1) Python side: pid3 exists, trig does not
print(list(rp_.modules))                # expect pid0..pid3, no 'trig'
print(hex(rp_.pid3.addr_base))          # expect 0x40330000

# 2) FPGA side: slot 3 really is a PID (reads the PID's constant PSR register)
print(rp_.pid3._read(0x200))            # expect 12 (PSR). Anything else -> wrong bitstream loaded

# 3) TTL visible on pin 11
import time
for _ in range(20):
    print(rp_.hk.expansion_P1); time.sleep(0.05)
```

Then, with the scope (RTB2004):

1. **pid3 output:** set `pid3` to input `in1`, `output_direct='out2'`, a small `p`, `i=0`. The output should follow the input.
2. **pid3 hold:** with `i ≠ 0`, the output should freeze while the TTL is low and resume when it's high.
3. **IQ zeroing:** set `iq0` with `amplitude > 0`, `gain = 0`, `output_direct='out1'`. The sine should drop to 0 V while the TTL is low.
4. **Standard board check:** if a standard board runs in the same session, check that it still has `trig` and 3 PIDs.

If the PyRPL loads silently with the default FPGA (wrong `filename` path), test 2 fails. Always give the full path to the `.bin`.

---

## 5. Summary of files

| File | Change |
|---|---|
| `fpga/rtl/red_pitaya_dsp.v` | TTL input + synchronizer, PID hold (all PIDs), IQ0/IQ1 output zeroed on TTL, **pid3 in slot 3, trigger removed** |
| `fpga/rtl/red_pitaya_pid_block.v` | TTL hold (`hold_run_i`), unchanged for pid3 |
| `fpga/rtl/red_pitaya_top.v` | TTL routing from pin 11 (`exp_p_io[1]`), unchanged for pid3 |
| `pyrpl_pid4.py` (new) | Option A: per-instance 4-PID wrapper |
| `pyrpl/hardware_modules/dsp.py`, `pyrpl/redpitaya.py` | Option B only (separate conda env) |
