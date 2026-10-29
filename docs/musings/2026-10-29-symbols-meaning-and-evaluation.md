# Symbolic fluency, meaning, and evaluation

2026-10-29. Musings following the AVis conversation and subsequent discussion.
Exploratory questions, not an implementation plan or scope commitment.

## What does success on PIT establish?

PIT can test operations within a mathematical representation without testing
correspondence to an application or meaning. A solver might manipulate y = ax + b
reliably while being unable to choose the quantities, interpret units, justify
linearity, or recognise a physically impossible answer.

Symbolic fluency remains valuable: cheap operations free attention for higher-level
thinking. The question is which conclusions success licenses. Distinguish execution,
representation construction, translation, interpretation, and model selection.
These can fail independently; one mastery score could hide the distinction.

## A situation with several representations

A tank with initial volume, constant inflow, capacity, and elapsed time could
support several tasks over one underlying model:

| Task | Ability probed |
|---|---|
| Solve the supplied volume equation | Symbolic execution |
| Construct the equation from the situation | Modelling |
| Match the situation to a graph or table | Representation correspondence |
| Explain slope and intercept, including units | Interpretation |
| Notice a prediction exceeding capacity | Model boundaries |
| Decide whether constant inflow is justified | Model selection |
| Identify missing information | Recognising underdetermination |

A story pasted onto an equation adds little if the solver can ignore it.
Tasks must require crossing between representations.

Useful contrasts vary surface and structure independently:

- Same mathematics, different setting: tank filling versus account balance.
- Similar wording, different mathematics: constant inflow versus inflow
  proportional to remaining capacity.
- Same equation, different admissible domain: negative elapsed time can solve
  the equation while being inadmissible in the situation.
- Incomplete or contradictory givens: producing a number should not always win.

A textual tank model still tests a supplied description and formal model; it does
not establish rich physical understanding. Diagrams, measurements, interactive
interventions, and actual observations could strengthen the correspondence, at
additional authoring and validation cost.

## Relation to lang-pages

Glyphs, referents, imagery, and graph relations make some correspondences explicit.
This is a useful analogy, not a solved grounding problem. Recognising a recurring
photo need not mean recognising the category; knowing a radical's pictured referent
need not mean understanding its role in a compound. Semantic composition also need
not equal a learning prerequisite.

Multiple representations help when tasks require moving between them. PIT already
has mathematical objects feeding questions, figures, and memos. Could interpretation
and representation-construction become explicit families over shared objects,
keeping presentation concerns out of the engine?

## AI evaluation and shortcut learning

New seeds from familiar generators mainly test fresh instances of familiar families.
They do not establish structural transfer. Training on many draws could learn narrow
algorithms or exploit accidental generator correlations.

A different valid method is not automatically gaming. The problem is reliance on a
property of the generator that the mathematical task does not guarantee. Agreement
with our memo cannot be the sole definition of correctness; independent checks and
altenate valid methods matter.

Possible evaluation axes:

- Consistency under changes in values, notation, orientation, and presentation.
- Transfer to held-out compositions, reversed question directions, and independently
  authored families.
- Model selection and interpretation using the contrasts above.
- Diagnosis of student errors, including correct follow-through after an earlier
  wrong value.
- Verification and confidence on sound, flawed, and underspecified work.
- Agent tool use: assembling suitable practice under constraints, scored separately
  from unaided mathematical ability.

Hold out structure, not just seeds. Report by family and intervention; correlated
variants are not independent capabilities. Hide private answers and generator
metadata from the solver. Paired cases where a change should preserve an answer,
or change it predictably, could reveal failures hidden by aggregate scores.

### A small candidate experiment

Independently check examples from a few families containing correct work, a
computation slip, a conceptual mistake, and correct downstream work conditional on
an earlier error. Ask an AI to locate the error, judge follow-through, state
confidence, and offer a bounded hint. Score objective diagnosis separately from
human judgement of teaching quality.

This uses the conditional-marking distinction and could improve tutor assistance
without becoming a broad reasoning benchmark.

Research pointers, not a literature review:
[GSM-Symbolic](https://github.com/apple/ml-gsm-symbolic) uses generated symbolic
variants. A [later re-evaluation](https://arxiv.org/abs/2605.28700) cautions against
broad reasoning claims without separating statistical and failure mechanisms.

## Other threads from AVis worth preserving

### Approving a distribution of future practice

Schema control could begin with representative examples, what varies, required
knowledge, and exclusions. A learner or tutor could request more of this, exclude
that, or point out examples that actually test different skills.

The object approved is a distribution of future exercises, not one card. How should
previews expose boundary cases and rare draws? How can restrictions show their
consequences for coverage without requiring the user to write generator code?

### Repair after teaching an error

Reproducibility supports debugging. Versioned encounter provenance could also
support identifying affected encounters, correcting material, and reassessing the
understanding. This applies to human-authored errors too. It requires learner
history machinery; it is an extension, not an existing guarantee.

### Knowing that you know

The scoping exchange showed a correct answer accompanied by uncertainty.
Occasional confidence-before-feedback could distinguish confident misconceptions
from competence the learner unnecessarily distrusts. Does that improve decisions
enough to justify the interaction cost?

### Variants as a reason for people to talk

Class sets could use controlled differences for shared inquiry: different quadratics
followed by comparing what determines the number of real roots; similar-looking
problems needing different methods, with pairs explaining the distinguishing cue.

The generator controls contrasts; participants explain, disagree, and compare.
This joins distinction learning to tutor/group interaction surfaces.

## Connections and open questions

- [Generalisation checkpoint](../generalisation-checkpoint.md): similarly named
  axes did not always transfer across paper shapes. New seeds are not structural
  generalisation.
- [Composable compounds](../composable-compounds-design.md): shared objects and
  selected subparts may support several questions over one model.
- [API audit brief](../api-brief.md): reproducibility, independent solving, and
  population-level auditing support parts of evaluation already.
- Sibling srs-tool/design.md: recognition versus execution, fluency, conditional
  marking.
- Sibling lang-pages/docs/deck-design.md: useful contrast versus answer leakage.
- Sibling cq: captured material becoming structured study candidates.

What is the smallest existing family where crossing representations reveals
something symbolic accuracy misses? Can it support both a classroom activity and
an AI evaluation without distorting the human learning objective?

## Playable mathematics and mathematical agency

The shader-art discussion adds a kind of meaning beyond physical correspondence.
A learner can want to make a pattern rotate, breathe, ripple, or synchronise.
Mathematics supplies a capability they have a reason to acquire. 'When will I use
this?' can ask what an abstraction lets someone do, without asking for a financial
payoff. The objection may be abstraction with no interesting or useful application.

A prepared interactive surface could absorb graphics and programming complexity
while exposing mathematical relationships. Teaching GPU programming to students
already struggling with mathematics adds substantial incidental difficulty; giving
them legible controls over a visible effect need not. The interface makes something
otherwise difficult to visualise concrete and playable.

### From illustration to deliberate control

Watching a sine wave illustrates a relationship. Making a pattern breathe or two
motions synchronise gives the learner intentions that mathematics can fulfil.
Amplitude, frequency, and phase become distinctions worth understanding because
they provide different capabilities.

An expression, a graph or diagnostic slice, and the rendered effect could remain
visible together. Selecting a pixel could show its coordinates and intermediate
values; selecting a slice could expose the waveform underlying the image. Isolating
stages could make a complex-looking composition inspectable as simpler operations.

A useful small starting expression is:

    I(x, y, t) = 1/2 + 1/2 sin(k_x x + k_y y + omega t + phi)

Challenges might ask the learner to rotate the stripes, change their spacing,
reverse their movement, or change spatial repetition while preserving movement
speed. These are related but distinct interventions. Constraints can admit many
valid constructions without prescribing a single finished artwork.

### Play, prediction, and transfer

Sliders can support blind search as well as understanding. Occasional tasks could
follow predict, change, explain, and reproduce in another representation. This is
an option for diagnosis, not a requirement to turn every playful action into a test.
Free exploration should remain available.

PIT might generate interesting starting conditions and attainable challenges inside
a playground. The learner need not edit code. The design challenge is to make each
control's mathematical effect legible before combining many interacting controls.

For shared activity, one person could describe an intended change while another
controls the mathematics, then swap roles: make the rings move outward more slowly
without changing their spacing. This creates a reason to distinguish spatial and
temporal frequency and communicate the distinction.

### Connection to evaluation and meaning

An AI could be asked to achieve a visual transformation, predict its consequences,
and explain preserved relationships. Held-out control arrangements or expressions
could help distinguish transfer from memorised knob settings. A pleasing image
alone would not demonstrate understanding.

Alongside modelling situations, purposeful mathematical construction deserves its
own place: producing, predicting, and repairing an effect can give an operation
meaning. A small trig instrument could explore this without requiring the learner
or tutor to learn a graphics API.

Reference discussed: kishimisu's [An introduction to Shader Art Coding](https://www.youtube.com/watch?v=f4s1h2YETNY).
The video itself was not accessible through the browsing tool. Discussion of its
operations used a [published shader port](https://godotshaders.com/shader/port-of-an-introduction-to-shader-art-coding-by-kishimisu/),
rather than a claimed viewing of the video.

## Open authoring, dependable defaults, and responsibility for coverage

Further discussion clarified the disagreement with AVis. These are exploratory
reconstructions of the positions, not claims that AVis endorsed every implication.

### The project's openness is already intentional

PIT is intended to provide a core API that users, LLMs, and agents can build on.
Personal knowledge graphs, interests, and consumer workflows are expected or
desired. A fixed skeleton does not imply a closed curriculum or an attempt to
anticipate every user's learning journey.

The bounded starting point is deliberate: NSC exams have defined targets, recurring
structures, published marking schemes, and an external measure of success. Their
relative gameability makes targeted improvements unusually tractable. This is an
opportunity to establish useful, reliable capabilities without first solving the
formalisation and assessment of arbitrary learning intentions.

The useful distinction is between reliable primitives others can orchestrate and
a product that also creates those primitives from whatever material a learner
brings. The latter inherits substantial additional authoring and validation work.

### The strongest case for AVis

His existing alternative is an improvised document-and-prompt workflow, potentially
for modules where no suitable curated programme exists. Making that workflow
persistent, editable, and easier to schedule could help without outperforming an
expert curriculum. Stable targets and reserved assessment probes could coexist
with variable practice; deterministic generation everywhere is not the only route
to meaningful measurement.

Learners can also hold useful local knowledge without being curriculum experts:
an example gives away the intended distinction, the lecturer expects another
method, the notation is unfamiliar, or a question tests something already known.
Authoring control can make that information actionable. A driven student can still
benefit substantially from better tools; their existing resourcefulness does not
make tool quality irrelevant.

Allowing others to propose exercises could discover teaching needs and useful
contrasts a central author would miss. AVis could be a demanding API consumer:
which real requests can existing capabilities express, and where do they fail?
Selecting parts or composing supported competencies suggests an API extension;
inventing and validating an entirely new family is a different problem.

### Why the general product remains much more ambitious

A request such as give me situations where I must recognise this distinction
requires identifying the distinction, constructing diagnostic cases, removing
accidental cues, checking answers, and testing transfer. A schema interface does
not remove those costs. Supporting arbitrary evolving interests while retaining
measurable coverage is an open-ended undertaking.

Success with highly self-directed users would not establish usefulness for a
broader student population. Such users may already have flexible workflows and
may be especially likely to encounter a dedicated product's limits. That is a
product hypothesis to investigate, not a settled claim about all students.

### Direction is part of the product

The user's experience of Wanikani and Pandanese highlights a distinct benefit:
open the app, do today's cards, and carry on, without deciding which revision to
choose or continually reconstructing a plan. Reliable coverage and bounded daily
work reduce the need to be driven on each occasion.

The concern is that open-ended choice can instead create decision paralysis or
make it easy to avoid difficult work. Even AI suggests, user approves can return
consequential curriculum decisions to someone lacking the expertise, energy, or
inclination to make them. These are concerns motivating a design, not universal
empirical findings about learners.

A tool supporting self-directed study and a tool supplying direction are different
product promises. Optional editing does not settle who decides what enters the
stack, whether it is sufficient, how it is sequenced, or when it should change.
Personalisation can be desirable while fully open-ended self-management remains
a doubtful default for a commercial student product.

### Who owns the responsibility?

The central unresolved question for AVis's proposal is: who takes responsibility
for a sufficient, appropriately sequenced programme when the learner does not want
to manage it?

- The learner: a potentially useful workbench for self-directed study, with weaker
  platform guarantees about coverage.
- The platform: much of the curriculum and validation problem returns, across all
  supported subjects and intentions.
- Teachers, tutors, publishers, or shared-programme authors: authoring and studying
  become separate roles; most learners can follow a bounded queue while authors
  refine the programme.

The third possibility could connect well to PIT's infrastructure, but the default
programme and its maintenance still need to come from somewhere. Variant generation
alone does not supply them.

### A working stance, not a closed conclusion

Build the reliable skeleton and let concrete consumer requests reveal where it
needs joints. Preserve explicit targets, constrained generators, verifiers, and
interpretable progress while allowing supported extensions and personal graphs.
Unsupported intentions can remain unsupported rather than acquiring implicit
promises of correctness or coverage.

An early consumer experiment could measure whether a tutor can express a real need
using existing families and a preview/edit/approve surface, with less preparation
and fewer unusable outputs than their current workflow. Independently measure
learning and coverage; pleasing authoring and engagement are not sufficient proof.
The important disagreement concerns where the next unit of effort belongs: broader
expression of intentions, or reliable execution of a smaller set of intentions.
