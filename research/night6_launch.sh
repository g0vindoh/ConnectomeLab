#!/bin/bash
# H6 state repair (pre-registered 3 Oct): waits for the mirror replication to finish, then 39 fly-runs.
cd "$(dirname "$0")"
until grep -q "NIGHT5 DONE" results/night5.log 2>/dev/null; do sleep 60; done
python -c "import ctypes, time; ctypes.windll.kernel32.SetThreadExecutionState(0x80000001); time.sleep(10**7)" &
AWAKE=$!
python run_parallel.py --workers 9 --script state_repair.py --outdir state_repair s_00_FlyWire:block s_00_male:block s_02_BANC:block s_02_FlyWire:block s_02_male:block s_03_FlyWire:block s_03_male:block s_06_FlyWire:block s_07_male:block s_08_FlyWire:block s_10_FlyWire:block s_12_FlyWire:block s_14_male:block s_15_BANC:block s_15_FlyWire:block s_15_male:block s_16_FlyWire:block s_17_BANC:block s_17_FlyWire:block s_18_FlyWire:block s_20_BANC:block s_20_male:block s_21_FlyWire:block s_21_male:block s_22_male:block s_24_BANC:block s_24_male:block s_25_FlyWire:block s_25_male:block s_26_FlyWire:block s_26_male:block s_27_FlyWire:block s_28_male:block s_30_FlyWire:block s_30_male:block s_31_FlyWire:block s_32_male:block s_34_FlyWire:block s_34_male:block
kill $AWAKE
echo "NIGHT6 DONE"
