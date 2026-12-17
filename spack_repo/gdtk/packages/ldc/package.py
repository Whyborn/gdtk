# Spack package for LDC, the LLVM-based D compiler, installed from the
# official prebuilt release tarballs.
#
# This deliberately shadows the builtin `ldc` package (which only offers
# ldc@1.3.0 from 2017). It works because the gdtk repository is listed
# above `builtin` in `spack repo list`, so Spack finds this definition first.
#
# The prebuilt tarball also ships `dub`, the D package manager, which Eilmer
# needs to generate its OpenMPI bindings.

import platform
import re

from spack_repo.builtin.build_systems.generic import Package

from spack.package import *


def release_platform_name_for_this_machine():
    """Return the platform part of the LDC release file name for this machine,
    e.g. "linux-x86_64". macOS uses one "universal" tarball for Intel and Apple Silicon."""
    operating_system = platform.system().lower()
    machine_architecture = platform.machine().lower()
    if operating_system == "darwin":
        return "osx-universal"
    architecture_aliases = {"amd64": "x86_64", "arm64": "aarch64"}
    return f"{operating_system}-{architecture_aliases.get(machine_architecture, machine_architecture)}"


class Ldc(Package):
    """LDC: the LLVM-based D compiler (prebuilt binary release, includes dub)."""

    homepage = "https://github.com/ldc-developers/ldc"
    url = "https://github.com/ldc-developers/ldc/releases/download/v1.43.0/ldc2-1.43.0-linux-x86_64.tar.xz"

    license("BSD-3-Clause")

    # Allow an existing system install to be registered with
    # `spack external find ldc`.
    executables = ["^ldc2$"]

    # sha256 checksums of the release tarballs, keyed by version, then by the
    # platform name used in the LDC release file names.
    # Values copied from the GitHub release assets (ldc2-<ver>.sha256sums.txt).
    ldc_releases = {
        "1.43.0": {
            "linux-x86_64": "35805db60f47fd1a162b2035da84d96beec37e6d1e7b1edf60498a90acfaedce",
            "linux-aarch64": "f2b24edc254d4b9944234f641de3c4b3a36d5752639ec30cb2bbe122931b2283",
            "osx-universal": "2ad786f17e0a31b985c362980762a17ef143101488cacf4a253612bff40a72d2",
        },
        "1.42.0": {
            "linux-x86_64": "a7bc9c956138f558cadf9c962352f59d41c80df6eb3ae3f8039f25be14a69303",
            "linux-aarch64": "687707c3e20ff910528eb2d92f27a98cb0960284de3b026e6bf20284ac1c8511",
            "osx-universal": "e7575a3acf87c9c9da32dd531bee24e4499bdb9aea68b09c070c31411a618bae",
        },
    }

    release_platform_name = release_platform_name_for_this_machine()

    # Only declare versions for which a tarball exists on this platform.
    for release_version, checksums_by_platform in ldc_releases.items():
        if release_platform_name in checksums_by_platform:
            version(release_version, sha256=checksums_by_platform[release_platform_name])

    def url_for_version(self, version):
        """Build the download URL for the current platform's tarball."""
        return (
            "https://github.com/ldc-developers/ldc/releases/download/"
            f"v{version}/ldc2-{version}-{self.release_platform_name}.tar.xz"
        )

    @classmethod
    def determine_version(cls, exe):
        """Read the version of an external ldc2 (used by `spack external find`)."""
        output = Executable(exe)("--version", output=str, error=str)
        match = re.search(r"LDC - the LLVM D compiler \((\S+)\)", output)
        return match.group(1) if match else None

    def install(self, spec, prefix):
        # The tarball is self-contained and relocatable (its ldc2.conf uses
        # paths relative to the binary), so a plain copy is a full install.
        install_tree(".", prefix)
