# Spack package for Eilmer (lmr), the compressible-flow CFD solver from the
# Gas Dynamics Toolkit (GDTk).
#
# The build drives the existing makefile in src/lmr, which compiles the D
# sources with ldc2, builds a bundled copy of Lua, and copies everything
# into INSTALL_DIR. This package mostly translates Spack variants into the
# make variables that the makefile already understands.

from spack_repo.builtin.build_systems.makefile import MakefilePackage

from spack.package import *


class Eilmer(MakefilePackage):
    """Eilmer: a compressible-flow simulation program for transient and
    steady-state (Newton-Krylov) calculations, part of the Gas Dynamics Toolkit."""

    homepage = "https://gdtk.uqcloud.net/"
    git = "https://github.com/gdtk-uq/gdtk.git"

    license("GPL-3.0-or-later")

    # Upstream has no release tags, so only the development branch is offered.
    # To pin a known-good revision, add e.g.:
    #   version("2026.12.13", commit="<full 40-character commit hash>")
    # A git checkout (not a tarball) is needed because the makefile records
    # `git rev-parse HEAD` and the commit date in the build information.
    version("master", branch="master")

    # ------------------------------------------------------------------
    # Variants (build options a user can choose with `spack install`)
    # ------------------------------------------------------------------
    variant(
        "flavour",
        default="fast",
        values=("fast", "debug", "profile"),
        multi=False,
        description="Compiler optimisation profile (makefile FLAVOUR)",
    )
    variant("mpi", default=True, description="Build the MPI-parallel runners (lmr-mpi-run)")
    variant(
        "complex",
        default=True,
        description="Build the complex-number runners (lmrZ-run), needed by the "
        "Newton-Krylov steady-state solver",
    )
    variant(
        "build_tests",
        default=False,
        description="Build the Jacobian checker (lmr-check-jacobian) and install "
        "the lmr-verify verification tool",
    )

    # ------------------------------------------------------------------
    # Dependencies
    # ------------------------------------------------------------------
    # Needs a modern D compiler. The version bound also stops Spack from
    # falling back to builtin's ancient ldc@1.3.0.
    depends_on("ldc@1.30:", type="build")
    # The makefile calls git to record the source revision.
    depends_on("git", type="build")
    # The bundled Lua interpreter and lpeg library are written in C.
    depends_on("c", type="build")

    # D-language MPI bindings exist only for OpenMPI (generated at build time)
    # and Cray MPICH (pre-generated), so only those MPI libraries are allowed.
    depends_on("mpi", when="+mpi")
    requires(
        "^openmpi",
        "^cray-mpich",
        policy="one_of",
        when="+mpi",
        msg="Eilmer only has D MPI bindings for OpenMPI and Cray MPICH",
    )

    # lmr-verify is a Python script that uses click and PyYAML.
    depends_on("python@3.8:", type="run", when="+build_tests")
    depends_on("py-click", type="run", when="+build_tests")
    depends_on("py-pyyaml", type="run", when="+build_tests")

    # Each program is a large whole-program D compile, so running them in
    # parallel uses a lot of memory. The nested makefiles also aren't written
    # for parallel builds.
    parallel = False

    @property
    def build_directory(self):
        """The Eilmer makefile is in src/lmr, not in the repository root."""
        return join_path(self.stage.source_path, "src", "lmr")

    def make_arguments(self):
        """Translate the Spack spec into make variable assignments."""
        spec = self.spec
        make_arguments = [
            "DMD=ldc2",
            f"FLAVOUR={spec.variants['flavour'].value}",
            f"INSTALL_DIR={self.prefix}",
            # Spack installs the Python tool itself (see install below), so
            # the makefile's pip/virtual-environment route stays off.
            "WITH_PY_TOOLS=0",
            f"WITH_CHECK_JAC={1 if spec.satisfies('+build_tests') else 0}",
        ]

        if spec.satisfies("+mpi"):
            # Select the D bindings that match the chosen MPI library.
            if spec.satisfies("^cray-mpich"):
                make_arguments.append("WITH_MPICH=1")
            # Give the linker the MPI library directories from Spack directly.
            # The makefile would otherwise parse them out of the mpicc output.
            # ("-L-L<dir>" means: pass "-L<dir>" through ldc2 to the linker.)
            mpi_library_search_flags = " ".join(
                f"-L-L{directory}" for directory in spec["mpi"].libs.directories
            )
            make_arguments.append(f"MPI_LIB_DIRS_SEARCH={mpi_library_search_flags}")
        else:
            make_arguments.append("OPT_OUT_MPI=1")

        # The makefile always builds the complex-number runners. To leave them
        # out, override its list of runner programs on the command line.
        if spec.satisfies("~complex"):
            runner_programs = ["lmr-run"]
            if spec.satisfies("+mpi"):
                runner_programs.append("lmr-mpi-run")
            if spec.satisfies("+build_tests"):
                runner_programs.append("lmr-check-jacobian")
            make_arguments.append(f"SUB_PROGRAMS={' '.join(runner_programs)}")

        return make_arguments

    def build(self, spec, prefix):
        # Nothing to do here: the makefile's `install` target builds and
        # installs in one pass, because it copies from a shared build area.
        pass

    def install(self, spec, prefix):
        with working_dir(self.build_directory):
            make(*self.make_arguments(), "install")

        if spec.satisfies("+build_tests"):
            # Install lmr-verify as a plain script that runs on Spack's Python.
            verify_script_path = join_path(prefix.bin, "lmr-verify")
            install(
                join_path(self.build_directory, "python-programs", "lmr_verify.py"),
                verify_script_path,
            )
            filter_file(
                r"^#!.*$",
                f"#!{spec['python'].command.path}",
                verify_script_path,
                backup=False,
            )
            set_executable(verify_script_path)

    def setup_run_environment(self, env):
        # The same variables the hand-written gdtk environment module sets.
        # DGD is required: lmr reads its configuration from $DGD/etc/lmr.cfg.
        env.set("DGD", self.prefix)
        env.set("DGD_LUA_PATH", join_path(self.prefix.lib, "?.lua"))
        env.set("DGD_LUA_CPATH", join_path(self.prefix.lib, "?.so"))
        env.prepend_path("LD_LIBRARY_PATH", self.prefix.lib)
        # Python helper modules from the GDTk are installed into lib.
        env.prepend_path("PYTHONPATH", self.prefix.lib)
