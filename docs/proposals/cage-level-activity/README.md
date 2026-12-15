# Proposed: cage-level activity without inferred interactions

Status: draft for co-author review, for v0.5.0. See [ADR-0006, open point 2](../../decisions/ADR-0006-MULTI-ANIMAL-BEHAVIOR.md) and [#45](https://github.com/dhuzard/HCMO/issues/45). This proposal does not revise the release or the accepted decision about observed social events.

## Decision to review

When a sensor measures an aggregate for a monitored enclosure and cannot attribute activity to individual subjects, model the enclosure as the feature of interest of an observation separate from `BehaviorObservation`. Its living occupants are not an `InteractingGroup` unless an interaction was actually observed. An `ExperimentalGroup` describes allocation, which may be different from both the measurement referent and the physical cage. Do not copy the numeric result onto each occupant.

Retain the metric and unit, observation interval, coverage and source evidence. A measured zero is a value; an outage or unobserved interval is a coverage record without a measured value. The proposal does not change the study's experimental unit or derive cage membership, tracking identity, or synchronisation.

## Regression and implementation gate

The experiment uses only synthetic data and temporary example identifiers. The count-specific SHACL candidate is isolated in the runnable regression, not part of the released shapes. It demonstrates the constraint, not a normative term or a restriction of all cage metrics to integer counts. Before introducing a term, review the candidate against the existing modules, select how to reuse interval and provenance patterns, then add the agreed axioms, shapes and example and run the release gates. Suggested changelog once validated: “Distinguish enclosure-level activity records from individual and social behaviour observations.”

From the repository root, with an HCMO v0.4.1 checkout and `rdflib==7.1.4`, `pyshacl==0.30.1` installed in an isolated environment:

```sh
python docs/proposals/cage-level-activity/check_cage_activity.py /path/to/HCMO-v0.4.1
```

The check verifies the released query and shape blobs from commit `9503ae4827525d3c82cb0a2cc56a1ce52da39159`. Expected outcomes: readings of 12 and genuine zero plus a separate outage; no partner rows for the aggregate; two directed partner rows for a known A-to-B observation; and rejection of the counterexample where the aggregate is mislabelled as an interaction (the unmodified query would otherwise return two participant rows).

Python syntax and released source bytes checked. Native SHACL/SPARQL execution is pending; dependency installation failed before the test could run. Full build, validation and reasoner checks are not claimed.
