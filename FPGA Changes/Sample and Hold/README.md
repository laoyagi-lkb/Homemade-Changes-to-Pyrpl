# Sample & Hold on Extension Pin 11

This modification makes one or more PyRPL PIDs **freeze** (integrator + output) when an external TTL on **Extension Pin 11** (`exp_p_io[1]`, DIO1_P) is low, and run normally when it is high.

```
TTL high (3.3 V) → PID runs normally
TTL low  (0 V)   → PID integrator and output are frozen
```

## Quick start: use a prebuilt bitstream

If you don't need anything custom, skip to [Part D](#part-d-load-the-bitstream-in-pyrpl) and use one of the prebuilt files in [`bitstreams/`](../bitstreams/):

| File | PIDs on sample & hold |
|---|---|
| `bitstreams/red_pitaya_ttl_all_pids.bin` | all PIDs |
| `bitstreams/red_pitaya_ttl_pid2.bin` | pid2 only |
| `bitstreams/red_pitaya_ttl_pid1.bin` | pid1 only |
| `bitstreams/red_pitaya_ttl_iq.bin` | all pids + iq module |

For another combination, follow Parts A–C.

---

## Part A: Source files

The modified Verilog files are already in this repo:

```
pyrpl/fpga/
├── red_pitaya_vivado.tcl       build script
└── rtl/
    ├── red_pitaya_top.v        physical pin → DSP
    ├── red_pitaya_dsp.v        synchronizer + routing to the PIDs
    └── red_pitaya_pid_block.v  hold logic in the PID
```

**To change which PID is held, you only need to edit one line**, see [B2c](#2-red_pitaya_dspv). All modified lines are marked with `// MOD:` in the files.

The rest of Part B documents what was changed, for reference or to port the change to another PyRPL version.

## Part B: What was modified

### 1. `red_pitaya_top.v`

Read the physical pin and pass it to the DSP instance (`i_dsp`):

```verilog
red_pitaya_dsp i_dsp (
  ...
  .ttl_run_i (exp_p_io[1]),   // MOD: Pin 11 (DIO1_P) → DSP
  ...
);
```

> The port name (`ttl_run_i`) must match the `input` declared in `red_pitaya_dsp.v`, or the build fails.

### 2. `red_pitaya_dsp.v`

**a) Declare the input** in the module port list:

```verilog
module red_pitaya_dsp #( ... )(
  input                 clk_i,
  input                 rstn_i,
  input wire            ttl_run_i,   // MOD: external TTL
  ...
```

**b) Add a two flip-flop synchronizer**, right below `reg [MODULES-1:0] sync;`. It prevents the asynchronous external signal from causing metastability in the FPGA logic:

```verilog
// MOD: synchronizer
reg ttl_ff1, ttl_ff2;
always @(posedge clk_i) begin
  ttl_ff1 <= ttl_run_i;
  ttl_ff2 <= ttl_ff1;
end
wire ttl_run = ttl_ff2;   // 1 = run, 0 = hold
```

**c) Route it to the PIDs**, in the `generate` loop that instantiates `red_pitaya_pid_block`:

```verilog
red_pitaya_pid_block i_pid (
  .clk_i      ( clk_i ),
  .rstn_i     ( rstn_i ),
  .sync_i     ( sync[j] ),
  .hold_run_i ( (j==2) ? ttl_run : 1'b1 ),   // MOD: choose which PID(s) are held
  .dat_i      ( input_signal[j] ),
  ...
```

**This is the line to edit** to choose the PID:

| Held PID(s) | Line |
|---|---|
| pid0 only | `.hold_run_i ( (j==0) ? ttl_run : 1'b1 ),` |
| pid1 only | `.hold_run_i ( (j==1) ? ttl_run : 1'b1 ),` |
| pid2 only | `.hold_run_i ( (j==2) ? ttl_run : 1'b1 ),` |
| pid0 and pid1 | `.hold_run_i ( (j==0 \|\| j==1) ? ttl_run : 1'b1 ),` |
| all | `.hold_run_i ( ttl_run ),` |

### 3. `red_pitaya_pid_block.v`

**a) Declare the input:**

```verilog
module red_pitaya_pid_block ( ... )(
   input  clk_i,
   input  rstn_i,
   input  hold_run_i,   // MOD: 1 = run, 0 = hold
   ...
```

**b) Gate the integrator** (search for `int_reg`). Keep the original reset and the original integrator line, and just wrap the update in `if (hold_run_i)`:

```verilog
always @(posedge clk_i) begin
   if (/* original reset condition */) begin
      int_reg <= 'h0;
   end
   else if (hold_run_i) begin                 // MOD
      // original PyRPL integrator line(s), unchanged
   end
   // hold_run_i == 0 → int_reg keeps its value
end
```

**c) Gate the output** (search for `pid_out`). Wrap the saturation logic and the output buffer:

```verilog
always @(posedge clk_i) begin
   if (rstn_i == 1'b0) begin
      pid_out    <= 14'h0;
      out_buffer <= 14'h0;
   end
   else if (hold_run_i) begin                 // MOD
      if (pid_sum[OBW+1-1:OBW+1-2] == 2'b01)       // positive saturation
         pid_out <= {1'b0,{14-1{1'b1}}};
      else if (pid_sum[OBW+1-1:OBW+1-2] == 2'b10)  // negative saturation
         pid_out <= {1'b1,{14-1{1'b0}}};
      else
         pid_out <= pid_sum[OBW-1:0];
      out_buffer <= pid_out;
   end
   // hold_run_i == 0 → output frozen
end
```

## Part C: Build the bitstream

1. Open the **Vivado Tcl Shell** (Windows Start menu).
2. Go to the FPGA folder **of this repo** (forward slashes):
   ```tcl
   cd C:/path/to/repo/pyrpl/fpga
   source red_pitaya_vivado.tcl
   ```
3. A Vivado window briefly opens during the build, then closes automatically. This is normal.

If no `.bin` was produced, extract it from the `.xsa`:

1. In `pyrpl/fpga/sdk/`, rename `red_pitaya.xsa` → `red_pitaya.zip` and extract it to get `red_pitaya.bit`.
2. In the Vivado Tcl Shell, from the extracted folder:
   ```tcl
   write_cfgmem -format BIN -interface SMAPx8 -disablebitswap -loadbit "up 0 red_pitaya.bit" red_pitaya_new.bin
   ```
3. Rename it descriptively (e.g. `red_pitaya_sh_pid0.bin`) and add it to `bitstreams/` with the Vivado version used.

## Part D: Load the bitstream in PyRPL

```python
from pyrpl import Pyrpl

p = Pyrpl(
    hostname="169.254.134.60",
    config="my_config.yml",
    reloadfpga=True,                                              # force reflashing
    filename=r"C:\path\to\repo\bitstreams\red_pitaya_sh_pid2.bin",
)

# Make sure the extension pins are inputs (may not be necessary)
p.rp.hk._write(0x10, 0x00)
```

> ⚠️ **If the path is wrong, the Red Pitaya silently loads the default bitstream**, with no error. The modification then seems to "do nothing". Use a full absolute path and double-check it.

## Part E: Wiring and check

**Wiring** (extension connector):
- Signal → **Pin 11** (DIO1_P)
- Ground → any **GND** pin on the same header

> ⚠️ **3.3 V logic only.** The Red Pitaya digital pins are not 5 V tolerant. Many TTL sources (including 5 V Arduinos) output 5 V: use a level shifter or voltage divider.

**Check that the TTL is seen:**

```python
import time
for i in range(20):
    print(p.rp.hk.expansion_P1)
    time.sleep(0.05)
```

It should alternate between `True` and `False`. If it doesn't, make sure the pin is set as an input:

```python
p.rp.hk.expansion_P1_output = False
```
