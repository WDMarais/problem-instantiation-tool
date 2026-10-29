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
alternate valid methods matter.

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
