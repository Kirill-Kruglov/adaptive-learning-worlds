# Owner review notes for Alpha modules 2, 7 and 8

The three modules are optional parts of Living Pond. Their interaction state lasts for the current page. The existing observation contract carries the same free-play actions and assistance values. No module event is added to the export. The proposed activity contract remains in [Issue #11](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/issues/11). Adaptive Lab PR #8 is blocked.

## Natural-history scope and sources

Module 2 shows a representative pond-breeding frog trajectory using common-frog natural history. The stages are jelly-coated eggs, a legless swimming tadpole, a four-legged young frog with a short tail remnant during late metamorphosis, and a grown frog. Froglet terminology varies. The illustrated intermediate pose is approximate, and growing from a froglet to an adult takes further time. [Natural History Museum, common-frog development](https://www.nhm.ac.uk/discover/frogspawn-tadpoles-and-froglets.html) · [Australian Museum, frog life stages](https://australian.museum/learn/teachers/learning/frog-life-cycle/)

The slider is ordinal model time. Each change skips to one selected snapshot. Spacing does not encode time elapsed. Actual timing varies with species and conditions, and some frogs have no free-living tadpole stage. The exhibit makes no universal timing, feeding, or habitat claims. [Natural History Museum, environmental variation](https://www.nhm.ac.uk/discover/frogspawn-tadpoles-and-froglets.html) · [Australian Museum, direct development](https://australian.museum/learn/teachers/learning/frog-life-cycle/)

Before owner-facing art becomes release material, request independent review from a herpetologist or amphibian natural-history educator. Have them check the stage terms, tail and limb silhouettes, size comparison, habitat cues, and separation of model and real time. Ask a caregiver or accessibility reviewer to check picture choices, reading-free operation, local-language labels and the off-screen activity. Owner review comes first. Sprint 1's expert, caregiver and ethics gates apply before any child work. [Sprint 1](../../docs/SPRINT_1.md)

## What an adult reviewer can observe

| Activity | Observable behavior | Other plausible explanations |
| --- | --- | --- |
| Life cycle | Move the model slider, choose two pictures for comparison, place stage pictures in order, choose a next picture before revealing the model. | Visual matching, copying the timeline, a familiar story, assistance, a guess, or remembering where a picture was. |
| Spatial route | Place and remove steps, change the game hop range, test paths around reeds, trace direction or try an alternative. | Trial and error, memorizing the board, preference for a symbol, following arrows or an adult cue. The toy board's turn and reach limits are fictional rules. |
| Water research | Select or skip a picture prediction, run a condition, repeat it, change one control, and compare two outcomes. | A guess, reading the previous result, a preference for one icon, an adult cue, or noticing a regularity specific to this model. Identical runs demonstrate repeatability of the simulation. |

A reviewer may describe what they saw in review notes without collecting learner information. A screen action alone cannot establish understanding, independent performance or transfer. There is no scoring or automated interpretation. The water model uses a fixed expansion rate and a selected range limit. It omits wave interaction, depth and fluid behavior.

## Art slots

| Presentation slot | Anchor and review note |
| --- | --- |
| `frog_eggs`, `tadpole`, `froglet`, `adult_frog` | Centered art box with a consistent orientation where feasible. Keep silhouettes distinguishable at 36 pixels and in larger comparison cards. Review tail and limb visibility before approving A/B packs. |
| `frog`, `lily_pad`, `stone`, reeds | The board centers each illustration within a cell. A frog rest frame is sufficient for the still route. An optional hop can reuse the same landing anchor. Reeds must remain distinct from stepping surfaces. |
| `leaf`, `water`, ring, contact cue | Preserve the pond's center anchor and ring geometry. Provide a still contact cue and shape-distinct prediction icons. |

The prototype uses original local placeholders. The new and shared slots are for [coordination with the Ubuntu art branch](https://github.com/Kirill-Kruglov/adaptive-learning-worlds/pull/19#issuecomment-7385823635). Production A/B integration and rights approval remain pending.
