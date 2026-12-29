#!/bin/bash
# download finished chunk files from the VM (skips ones we have; the newest may still be written, so skip the last listed per group only if absent next time)
cd "${TFMD:-/tmp/tfmdated}"; mkdir -p vm_out
colab upload -s tfmd "$(dirname "$0")/ls_vm.py" /content/ls_vm.py >/dev/null 2>&1
for f in $(colab exec -s tfmd -f ls_vm.py --timeout 60 2>/dev/null | grep -v -i keyring | tail -1); do
  [ -f vm_out/$f ] || colab download -s tfmd /content/out/$f vm_out/$f >/dev/null 2>&1
done
ls vm_out | wc -l
