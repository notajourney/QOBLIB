#! /bin/bash

for dir in \
    01-marketsplit/models/binary_unconstrained/qs_files \
    02-labs/models/quadratic_unconstrained/qs_files \
    06-portfolio/models/unconstrained_quadratic_optimization/qs_files \
    07-independentset/models/binary_unconstrained/qs_files

do
    echo
    echo "===$dir==="
    echo "QUBO files:"

    find "$dir" -maxdepth 1 -type f \
     \( -name '*.qs' -o -name '*.qs.xz' \) |  wc -l

    echo "First 8 filenames: "
    find "$dir" -maxdepth 1 -type f -printf '%f\n' | sort | head -n 8
done



