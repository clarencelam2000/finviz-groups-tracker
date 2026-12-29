import subprocess
subprocess.Popen("nohup python3 /content/run_vm.py all > /content/run.log 2>&1 &", shell=True)
print("launched")
