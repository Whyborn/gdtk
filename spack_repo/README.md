# GDTk Spack repository

**Summary**
- A Spack package repository (namespace `gdtk`, Spack ≥ 1.0) that holds:
  - `eilmer`: the Eilmer (lmr) flow solver.
  - `ldc`: the prebuilt LDC D compiler, which also ships `dub`.
- Register it: `spack repo add <path-to-gdtk>/spack_repo/gdtk`
- Install: `spack install eilmer`. Then `spack load eilmer` sets `DGD`, `DGD_LUA_PATH`, `DGD_LUA_CPATH`, `PATH`, `LD_LIBRARY_PATH` and `PYTHONPATH`.
- `gdtk` must be listed **above** `builtin` in `spack repo list`, because its `ldc` replaces builtin's obsolete `ldc@1.3.0`. `spack repo add` puts new repositories at the top by default.

## Eilmer variants

| Variant | Default | Meaning |
|---|---|---|
| `flavour=fast\|debug\|profile` | `fast` | Optimisation profile (makefile `FLAVOUR`) |
| `+mpi` | on | Builds `lmr-mpi-run` (and `lmrZ-mpi-run` with `+complex`) |
| `+complex` | on | Builds the complex-number runners `lmrZ-run`, needed by the Newton–Krylov steady solver |
| `+build_tests` | off | Builds `lmr-check-jacobian` and installs the `lmr-verify` tool (needs Python with click and PyYAML) |

Examples:
```
spack install eilmer                          # fast, MPI, complex
spack install eilmer ~mpi flavour=debug       # serial debug build
spack install eilmer +build_tests ^openmpi
spack install eilmer ^cray-mpich              # Cray systems
```

## Details

- **MPI**: Eilmer only has D bindings for OpenMPI and Cray MPICH, so the package rejects other MPI providers.
  - OpenMPI: the bindings are generated at build time with `dub` and `mpicc`.
  - Cray MPICH: the build uses pre-generated bindings (`WITH_MPICH=1`).
- **Source**: the package clones `https://github.com/gdtk-uq/gdtk.git` (branch `master`). A git clone is needed because the makefile records the commit hash. To pin a revision, add a `version("<name>", commit="<hash>")` line to `packages/eilmer/package.py`.
- **Build**: the package runs `make install` in `src/lmr` with `INSTALL_DIR` set to the Spack prefix. Builds run serially, because every program is a large, memory-hungry D compile.
- **ldc**: downloads the official release tarball for this platform (linux-x86_64, linux-aarch64 or macOS universal). To add a release, put its sha256 values from `ldc2-<version>.sha256sums.txt` into `ldc_releases`. To use an existing compiler instead, run `spack external find ldc`.
