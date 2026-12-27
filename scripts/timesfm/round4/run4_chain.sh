#!/bin/bash
export PATH=$HOME/workspace/venvs/colab-cli/bin:$PATH
cd ~/workspace/finance/timesfm-pilot/round4
timeout 300 colab new --gpu T4 -s timesfm4c >> session-log.txt 2>&1
timeout 120 colab upload -s timesfm4c run_round4_vm.py content/run_round4_vm.py >> session-log.txt 2>&1
timeout 3000 colab exec -s timesfm4c -f run_round4_vm.py --timeout 2800 > run-output5.txt 2>&1
echo exec_rc=$? >> run-output5.txt
for f in setups4.csv.gz forecasts4.csv.gz market_daily4.csv.gz early_pool.csv.gz groups4.csv.gz surprise4.csv.gz tonight4.csv meta4.json feature_defs4.json embeddings4.csv.gz probe4.json hourly_rows4.csv; do timeout 180 colab download -s timesfm4c content/$f $f >> session-log.txt 2>&1; echo download $f rc=$? >> session-log.txt; done
timeout 120 colab stop -s timesfm4c >> session-log.txt 2>&1; echo stop_rc=$? >> session-log.txt
timeout 60 colab ls >> session-log.txt 2>&1
ls -lh *.gz meta4.json probe4.json 2>/dev/null
tail -n 25 run-output5.txt
