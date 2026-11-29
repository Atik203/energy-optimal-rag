"""Blinded variance checkpoint: aggregates only, never a treatment effect.

The plan allows exactly one mid-study read, at the end of the second session,
and it is deliberately blind. The checkpoint may see how often the two depths
*disagree* (``b + c``) because that is symmetric, but it may not see which way
they disagree. From the discordance it reports a variance, a design effect and
the sample size that variance would imply. It never writes ``d``, ``b``, ``c``,
``p_b`` or ``p_c``, and nothing it produces can change ``n``.

Because no resize is permitted, ``n_for_80pct`` is diagnostic only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# One-sided alpha = 0.05 and power = 0.80, the frozen values.
Z_ALPHA = 1.6448536269514722
Z_POWER = 0.8416212335729143

ALLOWED_KEYS = frozenset(
    {
        "schema_version",
        "n_pairs",
        "discordant",
        "p_disc",
        "v_hat",
        "design_effect",
        "rho",
        "mean_cluster",
        "n_for_80pct",
        "n_for_80pct_clustered",
        "margin_pp",
        "assumed_d_pp",
        "resize_permitted",
    }
)


@dataclass(frozen=True)
class BlindedCheckpoint:
    """Aggregates from a discordance count; no per-question outcome."""

    n_pairs: int
    discordant: int
    p_disc: float
    design_effect: float
    n_for_80pct: int
    n_for_80pct_clustered: int
    rho: float
    mean_cluster: float
    margin_pp: float
    assumed_d_pp: float

    def as_dict(self) -> dict[str, object]:
        """The only payload the checkpoint is allowed to serialise."""
        payload = {
            "schema_version": 1,
            "n_pairs": self.n_pairs,
            "discordant": self.discordant,
            "p_disc": round(self.p_disc, 6),
            "v_hat": round(self.p_disc, 6),
            "design_effect": round(self.design_effect, 4),
            "rho": self.rho,
            "mean_cluster": self.mean_cluster,
            "n_for_80pct": self.n_for_80pct,
            "n_for_80pct_clustered": self.n_for_80pct_clustered,
            "margin_pp": self.margin_pp,
            "assumed_d_pp": self.assumed_d_pp,
            "resize_permitted": False,
        }
        unknown = set(payload) - ALLOWED_KEYS
        if unknown:
            raise ValueError(f"blinded checkpoint leaked keys: {sorted(unknown)}")
        return payload


def blinded_checkpoint(
    discordant: int,
    n_pairs: int,
    *,
    rho: float = 0.041,
    mean_cluster: float = 2.9,
    margin_pp: float = 5.0,
    assumed_d_pp: float = -4.30,
) -> BlindedCheckpoint:
    """Summarise ``discordant`` out of ``n_pairs`` without a direction.

    ``v_hat = p_disc`` is the conservative variance: the exact paired variance
    is ``p_disc - d^2``, so using ``p_disc`` overstates by ``d^2`` (about 1.4%
    of ``N`` at the published P1 estimate).

    ``n_for_80pct`` uses the *assumed* effect from the published P1 analysis and
    the distance to the margin, never the sample's own effect, because the
    sample's effect is exactly what must stay blinded.

    Args:
        discordant: pairs where exactly one depth is correct (``b + c``).
        n_pairs: pairs with a valid row at both depths.
        rho: pre-specified intra-cluster correlation, labelled an assumption.
        mean_cluster: mean questions per context.
        margin_pp: frozen non-inferiority margin in percentage points.
        assumed_d_pp: published P1 point estimate in percentage points.

    Returns:
        A :class:`BlindedCheckpoint` with aggregates only.

    Raises:
        ValueError: on impossible counts or a zero distance to the margin.
    """
    if n_pairs <= 0:
        raise ValueError("n_pairs must be positive")
    if not 0 <= discordant <= n_pairs:
        raise ValueError("discordant must lie in [0, n_pairs]")

    p_disc = discordant / n_pairs
    design_effect = 1.0 + mean_cluster * rho
    # The margin is a magnitude; the assumed effect is a signed difference.
    # What matters is how far the published estimate sits from the boundary.
    gap = abs(margin_pp - abs(assumed_d_pp))
    if gap <= 0:
        raise ValueError("the assumed effect sits on the margin; N is undefined")

    factor = (Z_ALPHA + Z_POWER) ** 2
    base = factor * p_disc / (gap / 100.0) ** 2
    return BlindedCheckpoint(
        n_pairs=n_pairs,
        discordant=discordant,
        p_disc=p_disc,
        design_effect=design_effect,
        n_for_80pct=int(math.ceil(base)),
        n_for_80pct_clustered=int(math.ceil(base * design_effect)),
        rho=rho,
        mean_cluster=mean_cluster,
        margin_pp=margin_pp,
        assumed_d_pp=assumed_d_pp,
    )
