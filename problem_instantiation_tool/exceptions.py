class ProblemEngineError(Exception):
    pass


class ProblemNotFoundError(ProblemEngineError):
    def __init__(self, problem_id: str) -> None:
        super().__init__(problem_id)
        self.problem_id = problem_id


class InstantiationError(ProblemEngineError):
    def __init__(self, problem_id: str, cause: Exception) -> None:
        super().__init__(problem_id)
        self.problem_id = problem_id
        self.cause = cause


class ParamsIncompatibleError(ProblemEngineError):
    def __init__(
        self,
        problem_id: str,
        stored_params: dict,
        current_signature: set[str],
    ) -> None:
        super().__init__(problem_id)
        self.problem_id = problem_id
        self.stored_params = stored_params
        self.current_signature = current_signature


class AttemptValidationError(ProblemEngineError):
    def __init__(self, step_index: int, reason: str = "") -> None:
        super().__init__(step_index, reason)
        self.step_index = step_index
        self.reason = reason


class ScopeViolationError(ProblemEngineError):
    """A generated instance falls outside its declared in-scope predicate (F1): a
    mathematically valid but *pedagogically wrong* draw — non-integer params, roots
    out of the intended band, a discriminant that yields irrational/complex roots,
    etc. The memo would be correct for a problem the tutee should never have seen.

    Raised loudly so (a) a bad draw can never reach a tutee via the per-draw guard,
    and (b) the sweep fails in CI. The fix is in the *content*: tighten the
    generator's range or its predicate — never suppress it."""

    def __init__(
        self,
        problem_id: str,
        params: dict,
        reasons: list[str],
        seed: int | None = None,
    ) -> None:
        super().__init__(problem_id, reasons)
        self.problem_id = problem_id
        self.params = params
        self.reasons = reasons
        self.seed = seed


class PartFilterError(ProblemEngineError):
    """An instance was asked to grade only some parts of a compound, but its
    verifier steps can't be filtered to them: no parts were asked for, a part was
    asked for twice or tags no step, a step carries no ``"part"`` tag, or a step
    refers to others by index (``depends_on``, gap-fill ``blank_steps``), which a
    filter would break. The fix is in the request or the step tags; the filter
    never guesses which steps a part owns."""

    def __init__(self, problem_id: str, reason: str) -> None:
        super().__init__(f"{problem_id}: {reason}")
        self.problem_id = problem_id
        self.reason = reason


class CanonicalResolutionError(ProblemEngineError):
    """A verifier step could not determine its canonical answer from the params:
    no ``param_key``, no conventional answer key (``answer``/``correct``), and the
    params are ambiguous (more than one, so the answer cannot be guessed). The fix
    is in the *content* — name the answer param or give the verifier a ``param_key``
    — not to let the verifier silently pick an arbitrary field."""

    def __init__(self, kind: str, available_keys: list[str], reason: str = "") -> None:
        super().__init__(kind, available_keys, reason)
        self.kind = kind
        self.available_keys = available_keys
        self.reason = reason


class AnswerFormError(ProblemEngineError):
    """A verifier step names an ``answer_form`` that is not a known shape, or one
    its own canonical answer does not have.

    The second case is the dangerous one: a step asking for a product while its
    canonical is a sum would reject every correct answer, and silently, since the
    symbolic comparison would still pass. Both are authoring bugs in the *content*,
    raised at instantiation rather than mis-graded at marking time."""

    def __init__(self, form: str, reason: str = "") -> None:
        super().__init__(form, reason)
        self.form = form
        self.reason = reason


class SetPartialRuleError(ProblemEngineError):
    """A set_equality step names a ``set_partial`` rule the verifier does not know.

    An authoring bug in the content, raised when the step is built rather than
    falling back to the default rule and mis-grading at marking time."""

    def __init__(self, rule: str, reason: str = "") -> None:
        super().__init__(rule, reason)
        self.rule = rule
        self.reason = reason


class RoundingRuleError(ProblemEngineError):
    """A ``rounded_equality`` step names no accuracy, both kinds, or one that is
    not a count (``sf`` from 1, ``dp`` from 0); or another step kind names one, or
    the step's own canonical answer is not a finite real number.

    An authoring bug in the content, raised when the step is built rather than
    grading every answer against an accuracy nobody meant."""

    def __init__(self, rule: object, reason: str = "") -> None:
        super().__init__(rule, reason)
        self.rule = rule
        self.reason = reason


class OneOfSpecError(ProblemEngineError):
    """A ``one_of`` step's own right answers are not two or more different whole
    numbers. An authoring bug in the content, raised when the step is built."""

    def __init__(self, answers: object) -> None:
        super().__init__(f"{answers!r} is not two or more different whole numbers")
        self.answers = answers
