"""
pyrpl_pid4.py
=============

Create a Pyrpl instance whose Red Pitaya has 4 PIDs (pid0..pid3) and no 'trig'
module, for use with the custom FPGA bitstream where slot 3 holds a 4th PID
(trigger module removed). Other Pyrpl instances in the same Python session keep
the standard 3-PID layout.

The installed PyRPL files are NOT modified.

Usage
-----
    from pyrpl import Pyrpl
    from pyrpl_pid4 import pyrpl_pid4, check_pid3

    p_1 = Pyrpl(hostname="...", config="config1.yml",
                reloadfpga=True, filename=r"C:\\...\\red_pitaya_v1.bin")

    p_2 = pyrpl_pid4(hostname="...", config="config2.yml",
                     reloadfpga=True, filename=r"C:\\...\\red_pitaya_pid4_iq.bin")

    check_pid3(p_2)     # sanity check: Python + FPGA both have pid3

Notes
-----
- pyrpl_pid4() takes exactly the same arguments as Pyrpl().
- Use a separate .yml config for pid4 boards.
- 'pid3' is added to PyRPL's global DSP_INPUTS table (so it appears in the
  input menus of every board). On standard boards slot 3 is still the trigger
  module: just don't select 'pid3' there.
- Written against the PyRPL GitHub source; check on PyRPL 0.9.6 that
  pyrpl/pyrpl.py does `from .redpitaya import RedPitaya` + `RedPitaya(config=...)`.
"""
import importlib

from pyrpl import Pyrpl
from pyrpl import hardware_modules as rp
from pyrpl.redpitaya import RedPitaya
from pyrpl.hardware_modules import dsp

PID3_SLOT = 3
PID_PSR = 12          # constant read back from a PID's register 0x200


def _register_pid3():
    """Add 'pid3' -> slot 3 to DSP_INPUTS, right after 'pid2' (GUI order).

    'trig' -> 3 is kept so that standard boards keep working. The dict is
    modified in place, because PyRPL reads it lazily (register addresses and
    input-selection menus).
    """
    if 'pid3' in dsp.DSP_INPUTS:
        return
    items = list(dsp.DSP_INPUTS.items())
    keys = [k for k, _ in items]
    pos = keys.index('pid2') + 1 if 'pid2' in keys else len(items)
    items.insert(pos, ('pid3', PID3_SLOT))
    dsp.DSP_INPUTS.clear()
    dsp.DSP_INPUTS.update(items)


def _pid4_module_list():
    """PyRPL's standard module list with Trig removed and one extra Pid."""
    base = [c for c in RedPitaya.cls_modules if c is not rp.Trig]
    pid_positions = [i for i, c in enumerate(base) if c is rp.Pid]
    if not pid_positions:
        raise RuntimeError("No Pid in RedPitaya.cls_modules - unexpected PyRPL version")
    last_pid = pid_positions[-1]
    return base[:last_pid + 1] + [rp.Pid] + base[last_pid + 1:]


class RedPitayaPid4(RedPitaya):
    """RedPitaya with pid0..pid3 and no trig.

    The module list is a class attribute (not a temporary patch) so that a
    client restart / reconnect, which calls makemodules() again, keeps the
    4-PID layout.
    """
    cls_modules = _pid4_module_list()


def pyrpl_pid4(*args, **kwargs):
    """Same arguments as Pyrpl(...). Returns a Pyrpl instance with pid3.

    Pyrpl creates its RedPitaya through the name imported into pyrpl/pyrpl.py,
    so that name is swapped for RedPitayaPid4 only while this instance is
    created, then restored.
    """
    _register_pid3()
    pyrpl_mod = importlib.import_module('pyrpl.pyrpl')
    if not hasattr(pyrpl_mod, 'RedPitaya'):
        raise RuntimeError("pyrpl.pyrpl has no 'RedPitaya' name - adapt pyrpl_pid4 "
                           "to your PyRPL version")
    original = pyrpl_mod.RedPitaya
    pyrpl_mod.RedPitaya = RedPitayaPid4
    try:
        p = Pyrpl(*args, **kwargs)
    finally:
        pyrpl_mod.RedPitaya = original      # other instances stay standard
    return p


def check_pid3(p, verbose=True):
    """Check that pid3 exists in Python AND that the FPGA really has a PID in
    slot 3. Returns True if everything is OK.

    A wrong value usually means the custom bitstream was not loaded (e.g. a
    wrong `filename` path: PyRPL then silently loads its default FPGA).
    """
    r = p.rp
    ok = True
    msgs = []

    has_pid3 = 'pid3' in r.modules
    has_trig = 'trig' in r.modules
    msgs.append("pid3 module in Python : %s" % has_pid3)
    msgs.append("trig module in Python : %s (expected False)" % has_trig)
    ok &= has_pid3 and not has_trig

    if has_pid3:
        addr = r.pid3.addr_base
        msgs.append("pid3 address          : %s (expected 0x40330000)" % hex(addr))
        ok &= (addr == 0x40300000 + PID3_SLOT * 0x10000)
        try:
            psr = r.pid3._read(0x200)
            msgs.append("pid3 PSR register     : %s (expected %d)" % (psr, PID_PSR))
            ok &= (psr == PID_PSR)
        except Exception as e:
            msgs.append("pid3 PSR register     : read failed (%s)" % e)
            ok = False

    if verbose:
        print("\n".join(msgs))
        print("=> pid3 OK" if ok else "=> pid3 NOT OK (check bitstream path / version)")
    return ok
