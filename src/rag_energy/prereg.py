"""Which frozen preregistration a run belongs to, and the hash it records.

Before Phase 11 the repository had one frozen protocol for every run, so
``_prereg_sha256`` could hash a fixed pair of files. Phases 11-16 each get their
own preregistration, so the hash has to depend on the run's phase:

* P0/P1/P2 keep the original pair, byte for byte, so historical registry rows
  still verify.
* P11 and later hash their own ``prereg/prereg-<phase>-v1.md``.

A missing file is an error, never an empty hash: a run without a frozen
protocol must not be registrable.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

# The original protocol, still binding for P0, P1 and P2.
LEGACY_FILES: tuple[str, ...] = (
    "prereg/PREREGISTRATION.md",
    "prereg/analysis_plan.md",
)

LEGACY_PHASES: frozenset[str] = frozenset({"", "P0", "P1", "P2"})

# One preregistration per phase; tags and hashes are recorded in docs/DECISIONS.md.
PHASE_PREREGS: dict[str, tuple[str, ...]] = {
    "P11": ("prereg/prereg-p11-v1.md",),
    "P11B": ("prereg/prereg-p11b-v1.md",),
    "P12": ("prereg/prereg-p12-v1.md",),
    "P13": ("prereg/prereg-p13-v1.md",),
    "P14": ("prereg/prereg-p14-v1.md",),
    "P16": ("prereg/prereg-p16-v1.md",),
    "ENERGY": ("prereg/prereg-energy-v2b.md",),
    # The whole `_v2` rerun is governed by one frozen replacement-rerun prereg.
    "RERUN": ("prereg/prereg-rerun-v1.md",),
}

# Exact allowlist: a prefix glob would also match the aborted P11 runs.
P11B_RUN_IDS: frozenset[str] = frozenset(
    {
        "squad_qwen4b_p11b_n1",
        "squad_qwen4b_p11b_n2",
        "squad_qwen4b_p11b_n3",
    }
)


def assert_p11b_run_id(run_id: str) -> None:
    """Refuse a P11B analysis/checkpoint outside the three frozen run ids."""
    if run_id not in P11B_RUN_IDS:
        raise ValueError(
            f"{run_id}: not in the P11B allowlist {sorted(P11B_RUN_IDS)}; "
            "never glob the squad_qwen4b_p11 prefix"
        )


def normalise(phase: str) -> str:
    """Upper-case and strip a phase label; ``""`` means unlabelled."""
    return phase.strip().upper()


def is_legacy(phase: str) -> bool:
    """True when the phase falls under ``prereg-freeze-v1``."""
    return normalise(phase) in LEGACY_PHASES


def prereg_files(phase: str) -> tuple[str, ...]:
    """Repository-relative files that together form the phase's protocol."""
    key = normalise(phase)
    if key in LEGACY_PHASES:
        return LEGACY_FILES
    return PHASE_PREREGS.get(key, LEGACY_FILES)


def prereg_sha256(root: Path, phase: str) -> str:
    """SHA-256 over the phase's frozen preregistration text.

    Raises:
        FileNotFoundError: when a listed prereg file is missing. An absent
            protocol is not the same as an unfrozen one, and must not silently
            hash to ``""``.
    """
    digest = hashlib.sha256()
    for rel in prereg_files(phase):
        path = Path(root) / rel
        if not path.is_file():
            raise FileNotFoundError(f"{rel}: no frozen preregistration for phase {phase!r}")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sidecar_path(root: Path, phase: str) -> Path | None:
    """The ``.sha256`` witness committed next to a phase prereg, if any.

    The repository has both ``prereg-x.sha256`` and ``prereg-x.md.sha256``
    naming styles; prefer an existing witness, then fall back to the older
    name so the historical files keep verifying.
    """
    files = prereg_files(phase)
    if not files or is_legacy(phase):
        return None
    base = Path(root) / files[0]
    doubled = Path(f"{base}.sha256")
    if doubled.is_file():
        return doubled
    return base.with_suffix(".sha256")


def verify_sidecar(root: Path, phase: str) -> str:
    """Check the prereg text against its committed ``.sha256`` witness.

    Returns the computed hash. Raises FileNotFoundError if the sidecar is
    missing and ValueError if it disagrees with the text.
    """
    computed = prereg_sha256(root, phase)
    sidecar = sidecar_path(root, phase)
    if sidecar is None:
        return computed
    if not sidecar.is_file():
        raise FileNotFoundError(f"{sidecar.name}: no hash witness beside the prereg")
    recorded = sidecar.read_text(encoding="utf-8").strip().split()[0]
    if recorded != computed:
        raise ValueError(
            f"{sidecar.name} records {recorded[:16]}..., the prereg hashes to "
            f"{computed[:16]}...; the protocol changed after it was frozen"
        )
    return computed
