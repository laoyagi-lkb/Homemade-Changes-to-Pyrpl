# GeneralLockbox for PyRPL

A lockbox model for PyRPL where **inputs and outputs are added with "+" buttons**
instead of being fixed by the model's code. Each output chooses its own PID and
sweep ASG, and each lock stage can lock several outputs at once, each with its own
error signal, setpoint and gain. This makes multi-actuator locks (e.g. slow + fast
piezo, offloading) possible from the GUI.

It is a **user lockbox model**: a file dropped into PyRPL's user folder.
**No PyRPL file is modified**, and the existing models (`FabryPerot`, `Lockbox`, …)
work exactly as before. You can switch a lockbox to `GeneralLockbox` and back.

| | |
|---|---|
| Version | 0.1.2 |
| PyRPL | 0.9.6.0 (GitHub python3-only branch, 2021–2025 sources) |
| Python | 3.x, numpy 1.23 (as required by that PyRPL) |
| Cavity model | Fabry-Perot (finesse, round-trip length, linewidth units) |

---

## Contents

- [Why](#why)
- [Install](#install)
- [Quick start (GUI)](#quick-start-gui)
- [Input types](#input-types)
- [Outputs](#outputs)
- [Stages](#stages)
- [Example: slow + fast actuator with offloading](#example-slow--fast-actuator-with-offloading)
- [Scripting](#scripting)
- [Saving](#saving)
- [Notes and limitations](#notes-and-limitations)
- [Adding your own input type](#adding-your-own-input-type)
- [Status](#status)

---

## Why

PyRPL's built-in lockbox models have their inputs and outputs written in code:
adding an error signal or a second actuator means writing a new lockbox class.
`GeneralLockbox` keeps everything that works in PyRPL's Fabry-Perot model
(calibration by sweeping, setpoints in linewidths, `is_locked`, stage sequences)
and makes the signals configurable from the GUI:

- any number of inputs, of any supported type, added and removed at run time;
- up to three outputs (one per PID), each with its own PID, output channel and
  sweep ASG;
- per-output lock settings in each stage, so one stage can lock `fast` on the PDH
  signal while `slow` follows `fast`'s voltage;
- one cavity / one loop: all outputs act on the same resonance (e.g. two piezos
  or a piezo + laser current), so they share the cavity calibration.

## Install

1. Find PyRPL's user folder for lockbox models:
   ```python
   import pyrpl
   print(pyrpl.user_lockbox_dir)   # usually C:\Users\<you>\pyrpl_user_dir\lockbox
   ```
2. Copy **`general_lockbox.py`** and the folder **`general_lockbox_impl/`** into it:
   ```
   pyrpl_user_dir/
   └── lockbox/
       ├── general_lockbox.py
       └── general_lockbox_impl/
   ```
3. Restart PyRPL (restart the Jupyter kernel).
4. In the **lockbox** panel, set `classname` to **GeneralLockbox**.

> Tip: try it first with a **copy of your config file** (`Pyrpl(config="test_copy")`).
> Switching `classname` back to your previous model restores that model's settings.

To update, replace both items and restart the kernel. No pip install is needed:
PyRPL imports every `.py` file in that folder at startup.

## Quick start (GUI)

1. **Cavity.** In the top bar, set `finesse`, `round_trip_length` and the setpoint
   unit (`bandwidth` or `linewidth`), as in PyRPL's Fabry-Perot model.
2. **Inputs tab → "+ input".** Choose a type (see below), a name and the Red
   Pitaya signal (`in1`, `in2`, an IQ module, …).
3. **Outputs.** The **"+"** tab adds an output; ✕ on a tab removes it. For each
   output, set the PID, the output channel (`out1`, `out2`, `pwm0`, …), the analog
   **DC gain** (actuator response, e.g. MHz/V) and the PID gains.
4. **Sweep.** Tick *sweep this output* on the output that scans the cavity and
   choose its ASG. Press **Sweep** to check the signals.
5. **Calibrate.** Press **Calibrate** on each input (or **Calibrate all**).
6. **Stages.** For each stage and each output, choose `lock` on/off, the `input`,
   the `setpoint` and the `gain_factor`. Press **Lock**.

## Input types

| Type (in the "+ input" dialog) | Key | Expected signal |
|---|---|---|
| Cavity transmission (Lorentzian) | `transmission` | Lorentzian peak |
| Cavity reflection (Lorentzian dip) | `reflection` | Lorentzian dip |
| PDH, demodulated in the Red Pitaya (IQ) | `pdh_iq` | PDH curve; the IQ module does the demodulation (`mod_freq`, phase, …) |
| PDH, demodulated externally | `pdh_analog` | PDH curve, centred on 0 V |
| PDH, demodulated externally, with DC offset | `pdh_analog_offset` | `dc_offset` + PDH curve (see below) |
| Tilt locking error signal | `tilt` | derivative of the Lorentzian |
| Direct / linear signal | `direct` | the voltage itself (no cavity model) |
| Another output's voltage (offloading) | `from_output` | the voltage of another lockbox output |

Every input has **Calibrate**, **remove**, and `calibration_output`: `auto` uses
the first swept output, or you can pick the output whose sweep is used for the
calibration.

### PDH with DC offset

With external demodulation the error signal often has a DC offset (mixer offset,
residual amplitude modulation, …). With the plain `pdh_analog` type, PyRPL then
locks where the signal crosses **0 V**, which is off resonance. With
`pdh_analog_offset` the expected signal is `dc_offset + PDH curve`, so the PID
setpoint and the `is_locked` test sit **on resonance**.

- `offset_mode = from sweep` (default): `dc_offset` is measured at every
  calibration, as the **median of the sweep**. Away from resonance the PDH signal is
  ~0 V plus the offset, and its two lobes are antisymmetric.
- `offset_mode = manual`: `dc_offset` keeps the value you type (use this if your
  sweep is very narrow and mostly on one lobe).

The slope, and therefore the loop gains, are the same as for `pdh_analog`.
PyRPL's own "analog offset" (measured with no light) is still subtracted first if
you use it.

## Outputs

In addition to PyRPL's usual output settings (`output_channel`, `p`, `i`,
`dc_gain`, `unit`, limits, …), each output has:

- **`pid_name`**: `pid0`, `pid1` or `pid2`. Only PIDs not used by another output
  are offered. If a PID is reserved by another module, you get a clear error.
- **`sweep_on`** ("sweep this output") and **`asg_name`** (`asg0` or `asg1`).
  Several outputs can sweep at the same time on different ASGs, each with its own
  frequency, amplitude and offset.
- New outputs default to the unit **MHz/V**. Set the **DC gain** (actuator
  response): PyRPL needs it to turn your `p` / `i` values into loop gains.

While an output uses a PID or ASG, that module's own panel is greyed out, as with
the normal lockbox.

## Stages

Each stage has, **for every output**:

| Setting | Meaning |
|---|---|
| `lock_on` | on / off / grey = leave this output as it is |
| `input` | error signal used by this output |
| `setpoint` | in the lockbox setpoint unit (e.g. bandwidths) |
| `gain_factor` | multiplies the output's gains in this stage |
| `reset_offset` + `offset` | set the integrator to a given voltage when the stage starts |

`duration`, `function_call` and **Go to this stage** work as in PyRPL.

`is_locked_input` (top bar): `auto` judges the lock with the inputs used by the
locked outputs of the current stage; or pick one input (e.g. `transmission`).

## Example: slow + fast actuator with offloading

Fast actuator on `out2` (small range, high bandwidth), slow actuator on `out1`
(large range). The fast output does the lock; the slow output keeps the fast one
near the middle of its range.

1. Inputs: `pdh` (type `pdh_iq`, `pdh_analog` or `pdh_analog_offset`) and
   `fast_v` (type `from_output`, `input_signal = lockbox.outputs.fast`).
2. Outputs: `fast` on `out2`, `slow` on `out1`. Sweep with `slow`.
3. Stages:

   | Stage | `fast` | `slow` |
   |---|---|---|
   | 0 – acquire | lock on `pdh`, setpoint 0 | off (or leave) |
   | 1 – offload | lock on `pdh`, setpoint 0 | lock on `fast_v`, setpoint 0, **small** `gain_factor`, integrator only |

The slow loop must be much slower than the fast one (a few Hz to tens of Hz), with
the sign chosen so that it pulls `fast` back towards 0 V. If the slow output does
nothing once stage 1 starts, check that `fast_v` really reads `fast`'s voltage (the
`input_signal` must name this lockbox, e.g. `lockbox0.outputs.fast` if your
lockbox module is called `lockbox0`).

## Scripting

Everything in the GUI is also available from Python:

```python
from pyrpl import Pyrpl

p = Pyrpl(config="my_config")
p.lockbox.classname = "GeneralLockbox"
lb = p.lockbox                      # get it again after changing classname

lb.add_input("pdh", "pdh_analog_offset")
lb.add_input("fast_v", "from_output")
fast = lb.add_output("fast")        # picks a free PID, channel and ASG
slow = lb.add_output("slow")
fast.output_channel, slow.output_channel = "out2", "out1"
lb.inputs.fast_v.input_signal = "lockbox.outputs.fast"

lb.inputs.pdh.calibrate()

s0 = lb.sequence[0]
s0.outputs["fast"].lock_on = True
s0.outputs["fast"].input = "pdh"

lb.sequence.append({})              # stage 1
s1 = lb.sequence[1]
s1.outputs["fast"].lock_on = True
s1.outputs["fast"].input = "pdh"
s1.outputs["slow"].lock_on = True
s1.outputs["slow"].input = "fast_v"
s1.outputs["slow"].gain_factor = 0.1

lb.lock()
print(lb.is_locked())
```

Other methods: `lb.remove_input(name)`, `lb.remove_output(name)`, `lb.sweep()`,
`lb.unlock()`, `lb.input_kinds()`.

## Saving

Everything is stored in the PyRPL config file (`.yml`), including which inputs
and outputs exist (`signal_map`) and each input's type. Removing an input or
output also deletes its saved settings. Your Red Pitaya address is in the same
file: don't publish your config files.

## Notes and limitations

- **Calibration needs the scope.** If another panel holds the scope (e.g. Scope+
  from the `scopeplus` package), it lends the scope automatically and resumes
  afterwards. Otherwise the log shows "No free scope for calibrating …".
- **One cavity / one loop.** All outputs share the cavity calibration. For two
  independent cavities, use two lockbox modules.
- **At most three outputs** (one per PID).
- **Names** must start with a letter and contain only letters, digits and `_`.
- **If `general_lockbox_impl` fails to import**, PyRPL still starts and logs the
  error, and `GeneralLockbox` is missing from the list. A config whose lockbox
  `classname` is `GeneralLockbox` then cannot load its lockbox: fix the import, or
  edit `classname:` in the `.yml` file.
- Fixes compared with PyRPL's own classes: `from_output` inputs work when the
  lockbox module is not called `lockbox` (e.g. `lockbox0`), and input/output
  creation does not trigger the transient autosave errors.

## Adding your own input type

Put a file next to `general_lockbox.py` in the same folder:

```python
from pyrpl.software_modules.lockbox.models.fabryperot import FPTilt
from general_lockbox_impl import register_input_kind

class MyTilt(FPTilt):
    def expected_signal(self, setpoint):
        ...                                  # your model of the error signal

register_input_kind("mytilt", "My tilt signal", MyTilt, "tilt")
```

It then appears in the "+ input" dialog. The class only needs PyRPL's
`expected_signal(setpoint)` (and `calibrate()` if the default min/max/mean is
not enough).

Built on PyRPL (GPL-3.0); see the PyRPL project for the underlying lockbox
framework.
