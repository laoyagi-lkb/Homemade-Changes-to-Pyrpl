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

