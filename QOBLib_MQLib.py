import subprocess # to run MQLib from python
from pathlib import Path
from my_code.qubo_reader.model import load_qs # loading raw .qs file from QOBLib
from my_code.qubo_reader.conventions import (
                                             interpret_qubo, # for reading labs006 as 'symmertric-minimize' after having established its real formulation
                                             convert_qubo # for converting the QUBO to symmetric-maximize' after having established MQLib conventions.
                                             )

from my_code.qubo_reader.adapters import to_mqlib_file # Adapter: from an interptreted qubo, to the solver-required input object.



raw = load_qs("extracted_qb/labs/labs006/labs006.qs") # loading the raw file (no interpretation yet!)

source = interpret_qubo(raw, source_convention="symmetric",
                        source_direction="minimize") # the format & direction as we have established in 'projection-test'

 # based on source-interpretation, we transform the qubo to the target convention (required by MQLib)  while preserving the energy landscape:
target = convert_qubo(source, target_convention="symmetric",
                      target_direction="maximize")

executable = Path.home() / "cloned_projects/MQLib/bin/MQLib" # Local executable path

with to_mqlib_file(target) as path: # Adapter: creating the CORRECT input qubo file and running MQLib's SimulatedAnnealing:
    result = subprocess.run(
        [str(executable), "-h", "ALKHAMIS1998",
         "-fQ", str(path), "-r", "1", "-s", "30", "-ps"],
        capture_output=True, text=True
    )
    print(result.stdout)
    print(result.stderr)
    print("Exit code:", result.returncode)
    print("Omitted offset:", target.offset)

"""

Output:

 python QOBLib_MQLib.py 
1,ALKHAMIS1998,"/tmp/mqlib_qubo_03t_zvj1/instance.qubo",48,1.000003,[0:1.8e-05;48:9.2e-05]

Solution:
1 1 1 0 1 0 1 1 0 1 0 1 0 1 0 0 1 0 0 0 0


Exit code: 0
Omitted offset: -55

Rolling back the energy:
best value : 48
max to min : -48
offset before flip: 55
original energy:
-48 + 55 =  7 =  original labs006 global optimum.

"""