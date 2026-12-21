from __future__ import annotations

import random
from collections.abc import Sequence
from typing import Any

import sympy

from .exceptions import (
    AttemptValidationError,
    InstantiationError,
    ParamsIncompatibleError,
    PartFilterError,
)
from .schemas import (
    ArtifactType,
    Difficulty,
    Problem,
    ProblemInstance,
    ProvidedStep,
    SolutionAttempt,
    SubmittedStep,
)

_DIFFICULTY_TIERS = [
    Difficulty.routine,
    Difficulty.standard,
    Difficulty.challenging,
    Difficulty.non_routine,
]


def _one_tier_below(difficulty: Difficulty) -> Difficulty:
    idx = _DIFFICULTY_TIERS.index(difficulty)
    return _DIFFICULTY_TIERS[max(0, idx - 1)]


def _dict_generator(spec_dict: dict, rng: random.Random) -> dict:
    params: dict = {}
    for k, v in spec_dict.items():
        if k == "kind":
            continue
        if k.endswith("_range"):
            base = k[: -len("_range")]
            if base == "root":
                params["root1"] = rng.randint(v[0], v[1])
                params["root2"] = rng.randint(v[0], v[1])
            else:
                params[base] = rng.randint(v[0], v[1])
        elif not isinstance(v, (dict, list)):
            params[k] = v
    return params


def select_part_steps(spec: Problem, parts: Sequence[str]) -> list[dict]:
    """The verifier steps that grade ``parts`` of a compound, grouped in the order
    the parts are given (each part's steps in their spec order).

    A step that carries forward (``depends_on``) keeps its references, renumbered
    to the kept steps, when every step it names is kept and comes before it.
    Raises ``PartFilterError`` rather than guess: for an empty or repeated request,
    a part that tags no step, an untagged step, or a ``depends_on`` reference to a
    step left out or moved after it."""
    if not parts:
        raise PartFilterError(spec.id, "no parts asked for")
    repeated = sorted({p for p in parts if list(parts).count(p) > 1})
    if repeated:
        raise PartFilterError(spec.id, f"parts {repeated} asked for more than once")
    steps = spec.verifier_spec
    steps = steps if isinstance(steps, list) else [steps]
    for i, step in enumerate(steps):
        if not step.get("part"):
            raise PartFilterError(spec.id, f"verifier step {i} has no part tag")
    tags = [s["part"] for s in steps]
    for p in parts:
        if p not in tags:
            raise PartFilterError(
                spec.id, f"part {p!r} tags no step (tags: {sorted(set(tags))})"
            )
    kept = [i for p in parts for i, s in enumerate(steps) if s["part"] == p]
    new_index = {old: new for new, old in enumerate(kept)}
    return [_renumbered(spec.id, steps[old], new_index[old], new_index) for old in kept]


def _renumbered(
    problem_id: str, step: dict, own: int, new_index: dict[int, int]
) -> dict:
    """``step`` with its ``depends_on`` references (and the ``stepN_result`` names
    in its ``symbolic_expr``) moved to the kept steps' new indices."""
    depends_on = step.get("depends_on")
    if depends_on is None:
        return step
    missing = [j for j in depends_on if j not in new_index or new_index[j] >= own]
    if missing:
        raise PartFilterError(
            problem_id,
            f"a kept step's depends_on names step(s) {missing}, "
            "left out or asked after it",
        )
    renamed = dict(step) | {"depends_on": [new_index[j] for j in depends_on]}
    if step.get("symbolic_expr") is not None:
        expr = sympy.sympify(step["symbolic_expr"])
        renamed["symbolic_expr"] = str(
            expr.xreplace(
                {
                    sympy.Symbol(f"step{j}_result"): sympy.Symbol(
                        f"step{new_index[j]}_result"
                    )
                    for j in depends_on
                }
            )
        )
    return renamed


class Engine:
    def __init__(self, registry) -> None:
        self._registry = registry

    def _run_generator(self, spec: Problem, rng: random.Random) -> dict:
        if callable(spec.problem_spec):
            return spec.problem_spec(rng)
        return _dict_generator(spec.problem_spec, rng)

    def _get_signature(self, spec: Problem) -> set[str]:
        if spec.param_names is not None:
            return set(spec.param_names)
        params = self._run_generator(spec, random.Random(0))
        return set(params.keys())

    def instantiate(
        self,
        spec_or_id: str | Problem,
        *,
        seed: int | None = None,
        params: dict[str, Any] | None = None,
        parts: Sequence[str] | None = None,
    ) -> ProblemInstance:
        """``parts`` grades only those parts of a compound: the verifier keeps just
        their tagged steps, in the order given (``select_part_steps``). It does not
        change the draw, so a seed gives the same params either way."""
        from .verifier import build_verifier_chain

        # 1. Resolve spec
        if isinstance(spec_or_id, str):
            spec = self._registry.get(spec_or_id)
        else:
            spec = spec_or_id

        # 1b. Part filter (a compound graded on a subset of its parts)
        if parts is not None:
            if spec.artifact_type == ArtifactType.gap_fill:
                raise PartFilterError(
                    spec.id, "gap-fill blank_steps index the full chain"
                )
            spec = spec.model_copy(
                update={"verifier_spec": select_part_steps(spec, parts)}
            )

        # 2. Mutual exclusion
        if seed is not None and params is not None:
            raise AttemptValidationError(0, "seed and params are mutually exclusive")

        # 3. Mode dispatch
        if params is not None:
            current_sig = self._get_signature(spec)
            if set(params.keys()) != current_sig:
                raise ParamsIncompatibleError(spec.id, params, current_sig)
            resolved_params = dict(params)
            resolved_seed = None
        else:
            if seed is None:
                seed = random.randint(0, 2**31 - 1)
            rng = random.Random(seed)
            try:
                resolved_params = self._run_generator(spec, rng)
            except Exception as e:
                raise InstantiationError(spec.id, e) from e
            resolved_seed = seed

        # 4. Gap-fill difficulty defaulting
        current_spec = spec
        if spec.artifact_type == ArtifactType.gap_fill and spec.difficulty is None:
            source = self._registry.get(spec.source_id)
            computed = _one_tier_below(source.difficulty)
            current_spec = spec.model_copy(update={"difficulty": computed})

        # 5. Build verifier
        verifier = build_verifier_chain(current_spec.verifier_spec, resolved_params)

        # 6. Build solution (all SubmittedStep, values = canonicals)
        n = len(verifier.canonicals)
        solution = SolutionAttempt(
            steps=[SubmittedStep(verifier.canonicals[i]) for i in range(n)]
        )

        # 7. Build presented_attempt for gap_fill only
        if current_spec.artifact_type == ArtifactType.gap_fill:
            blank_set = set(current_spec.blank_steps or [])
            pa_steps = [
                None if i in blank_set else ProvidedStep(verifier.canonicals[i])
                for i in range(n)
            ]
            presented_attempt: SolutionAttempt | None = SolutionAttempt(steps=pa_steps)
        else:
            presented_attempt = None

        return ProblemInstance(
            spec=current_spec,
            params=resolved_params,
            solution=solution,
            verifier=verifier,
            seed=resolved_seed,
            presented_attempt=presented_attempt,
        )
