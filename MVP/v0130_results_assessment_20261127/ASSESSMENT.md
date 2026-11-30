# v0.13.0 completed five-requirement assessment — 27 November 2026

Saved artifacts only. No inference, validation reruns, prompt/code changes or historical result changes.

Group: [GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01/REPORT.txt)

Operationally suitable for a larger frozen development comparison, with material correctness limitations. This run does not establish regulatory correctness, final-approver operation, or an optimal iteration cap.

## Packet and execution evidence

All 174 saved-artifact integrity comparisons passed. Initial candidate bytes, raw responses and initial requests match between Single-shot and shared NLTL for all five requirements. All 14 NLTL candidates have matching file hashes, parent chains and saved technical checks. Every actual provider request matches its local request text. All nine revisions carry exact valid reviewer feedback, full parent code, complete revision context (examples intentionally excluded), exact diagnostic projection, and unresolved-concern field. See [machine-readable audit](SAVED_PACKET_AUDIT.json) and [audit program](audit_saved.py).

Diagnostic projection is the eight fields defined by executed src/nltlv2/plain_feedback.py: category, message, location, diagnostic, expected, confirmed, assessment, blocking. Parser error strings remain exact; bookkeeping IDs and software suggestions are omitted by design. Reviewer context includes examples=[]; revision context removes examples. These intentional representations must not be mistaken for missing diagnostics/context.

All five dispatched, batch closed without outstanding work. Four early reviewer acceptances; I2-019 stopped at candidate 4 after repeated ACCEPT_WITH_TECHNICAL_BLOCKERS. Its responses had valid JSON and both required fields: REVIEWER_FORMAT_FAILURE is a broad protocol-stop label, not evidence of malformed JSON. Failed responses did not authorize revision or delivery. No requirement reached candidate 5; no final approver call, terminal approval correction, material-information-marker branch or context-limit stop was exercised.

## Per-requirement trajectories

Scores below include originals and corrected counterparts. They are ordinary verdict agreement, not proof of intended-defect detection. Initial parse failures yield no verdict, not observed wrong decisions. Initial I2-019 and I2-048 scope violations are separately material.

| Requirement | n=1 → n=2 → n=3 → n=4 | Last decision | Interpretation |
|---|---|---|---|
| I2-066 | no verdict (9 tests) → 6/9 → 9/9 | ACCEPT | Turtle repair, then unsupported conditional replaced with active SHACL branches. |
| I2-019 | 2/6 → 2/6 → 2/6 → 2/6 | No delivery | Scope/path improvements; three wrong QUDT IRIs persist. Reviewer repeatedly fails to address them. |
| I2-005 | no verdict (9 tests) → 5/9 → 5/9 | ACCEPT | Parse and scope repaired; numeric literal identity mismatch remains. |
| I2-048 | 154/165 → 153/165 | ACCEPT | Scope repaired by deleting a constraint component; six invalid cases become accepted. |
| TRF-010 | 9/10 → 10/10 | ACCEPT | Count constraints repair missing designation detection on saved cases. |

## Independent results and confusion counts

| Saved arm | Correct original cases | Compliant accepted / rejected / no verdict | Invalid rejected / accepted / no verdict | Counterparts accepted |
|---|---|---|---|---|
| Single-shot | 150/174 | 138 / 7 / 4 | 12 / 6 / 7 | 15/25 |
| Actual last candidate | 159/174 | 145 / 4 / 0 | 14 / 11 / 0 | 20/25 |
| Official NLTL delivery | 157/174 | 145 / 2 / 2 | 12 / 11 / 2 | 20/25 |

Positive class in this table means compliant/expected PASS; an invalid case accepted is a missed violation. No-verdict stays separate. All-tests agreement including counterparts: 165/199 initial, 179/199 last, 177/199 official. Last macro requirement agreement 84.41%, initial 46.18%, official 74.41%. I2-048 supplies 151 of 174 originals, so case totals are heavily concentrated. Two of five last candidates pass every saved case and counterpart.

Do not read 14 final negative rejections as 14 correct intended detections: strict attribution records 9 unresolved and 5 unrelated/additional failures; 11 invalid originals pass. Technical recovery improves execution coverage, while missed invalid cases increase from 6 to 11. The ordinary agreement improvement is therefore not uniform regulatory improvement.

## Supported fixes, regressions and attribution

I2-066: confirmed generated Turtle syntax error, then unsupported conditional/activation logic. Reviewer feedback correctly reaches generator and both requested changes are implemented. Saved final 9/9 supports improvement within supplied cases.

I2-019: context.quantityEncoding declares http://qudt.org/schema/qudt/numericValue, /unit, /QuantityValue. Candidate instead uses http://qudt.org/schema/qudt#numericValue, #unit, #QuantityValue. These are distinct RDF identifiers without supplied equivalence. The checker rejection is supported. Feedback wrongly proposes declarations/schema edits instead of changing wrong IRIs; actual candidate adds declarations and restructures member constraints, leaving wrong namespace uses. This is model diagnosis/revision failure, not demonstrated software false-positive. Source/schema are not actually edited by the candidate changes.

I2-005: final candidate uses sh:hasValue "7"^^xsd:decimal; compliant fixture I2-005-G-P01 supplies qudt:numericValue 7.0. Saved HasValueConstraintComponent report rejects that compliant graph and three corrected counterparts. Source specifies 7 degrees; exact RDF literal membership is stricter than numeric equality. This generated representation mismatch survives the nonblocking numeric-term warning and reviewer acceptance.

I2-048: review instructs deletion of SteelGradeRequirementCaseShape rather than preservation through admitted ship-relative paths. Diff deletes the whole component. Six invalid cases regress (H-F002, F003, F005, F008, F009, F010), four compliant originals recover (H-T093, T107, T121, T123), and corrected F014 recovers. Final ship query compares actualGrade with supplied requiredGrade ranks; it does not independently determine Table 8 requirement from thickness/Polar Class/material class. Source I2.12.1 and approved scope do not assume selector/grade correctness. Persistent PZERO rejection additionally demands a nonempty case inventory despite admitted finite empty inventories. Bad reviewer advice and insufficient preservation in revision cause the regression; feedback delivery worked. Initial extra targets were themselves invalid scope, so the initial larger raw score is not scope-qualified correctness.

TRF-010: exact diff adds sh:minCount 1 and sh:maxCount 1. Missing designation case recovers, other saved cases stay correct. Saved cases support this repair within designation scope; they do not establish physical ice capability or all possible cardinality interpretations.

Across nine repairs: syntax fixes in 2 requirements; admission targeting repairs in 3 requirements; activation conditional fix in 1; cardinality fix in 1; persistent wrong identifiers in 1; literal equality mismatch in 1; harmful component deletion in 1. These overlap and count requirements rather than treating each affected case as a separate cause. No confirmed transport, handoff or candidate-preservation implementation defect found. Reviewer correctness and source interpretation remain model judgments.

## Calls, time, limits and caching

Actual provider calls: 30: 5 initial generations, 14 ordinary reviews, 9 revisions, 2 review-response corrections; 0 final approvals. Full physical usage including shared generation: 712,825 input + 37,714 output = 750,539 tokens. Output includes 25,411 reasoning tokens; input includes 57,648 cached tokens, not additional tokens. All returned gpt-oss-120b with matching model identity and completed status.

Dispatch wall time: 244.2 s (~4m04s). Summed provider elapsed: 230.6 s. Saved offline evaluation times sum to 2007.9 s (~33m28s), mostly I2-048 (1648.8 s). This evaluation is deterministic and made zero model calls.

Largest preflight input + reserved 16,000 output + 1,024 safety margin: 59,074 / 131,072. All material_context_truncated=false. Actual reported input was 74 tokens above local content count in every request. Provider framing remains preflight uncertainty; observed framing fits the reserve. No context exhaustion or truncated completion recorded.

Raw validation cache reports 199 hits and 428 misses. Initial shared shapes can reuse identical computations; distinct shape/input/environment hashes remain independent. Historical outputs and all candidate evidence remain untouched.

## Decision for expansion

Proceeding to a larger frozen research comparison is reasonable: basic dispatch, reviewer routing, revision payloads, independent evaluation and preservation operated correctly. Do not describe the model judgments as validated approval. Preserve blocked and rejected outputs in last-candidate diagnostics. No accuracy-driven rewrite or rerun of these five is justified by this assessment. Candidate 5/final approver and material-uncertainty behavior remain unexercised live. This sample cannot identify ideal n: four early approvals and one protocol stop are not iteration-exhaustion trajectories. A larger n=5 study can measure that policy; it cannot identify behavior after candidate 5. No larger run was launched.

## Exact nine-repair evidence

### I2-066 1 → 2

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/feedback_for_candidate_02.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/candidate_01.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/candidate_02.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/evaluation/all_candidate_diagnostics.json)

Technical before: PARSE_ERROR.

Exact feedback delivered:

```text
The Turtle file fails to parse at line 28 because the boolean literal is written as `true^^xsd:boolean`, which is not valid Turtle syntax. Replace the line
```
        sh:hasValue true^^xsd:boolean ;
```
with a correct boolean literal, e.g. either
```
        sh:hasValue true ;
```
or, if an explicit datatype is required, use a quoted literal:
```
        sh:hasValue "true"^^xsd:boolean ;
```
Leave all other triples and prefixes unchanged. After this change the document parses and the SHACL shape can be evaluated.
```

Actual diff:

```diff
--- v1
+++ v2
@@ -25,7 +25,7 @@
     a sh:NodeShape ;
     sh:property [
         sh:path vocab:withinIceStrengthenedArea ;
-        sh:hasValue true^^xsd:boolean ;
+        sh:hasValue true ;
     ] .
 
 # Requirement that the weld type be “double continuous”.
```

Technical after: ACTIVATION_ERROR.

### I2-066 2 → 3

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/feedback_for_candidate_03.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/candidate_02.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/I2-066/NLTL/candidate_03.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_066/evaluation/all_candidate_diagnostics.json)

Technical before: ACTIVATION_ERROR.

Exact feedback delivered:

```text
Technical diagnostic reports a blocking ACTIVATION_ERROR: no active constraints reachable from the submitted target class. The current shape uses the SHACL‑2 conditional construct `sh:if … sh:then …` inside `_:WeldShape`. The validation engine treating the submission does not recognise conditional shapes as constraints, so the `_:ShipShape` ends up with a property that points to a node shape that contains only `sh:if/sh:then` and no direct constraint, leaving the activation path empty. To make the shape reachable you must replace the conditional construct with a construct that the engine treats as a constraint. One simple fix is to use `sh:or` (or `sh:and` with a discriminating property) on the weld node, e.g.: 
```
_:WeldShape a sh:NodeShape ;
    sh:or (
        [
            sh:property [
                sh:path vocab:withinIceStrengthenedArea ;
                sh:hasValue true ;
            ] ;
            sh:property [
                sh:path vocab:weldType ;
                sh:hasValue vocab:doubleContinuousWeld ;
            ]
        ]
        [
            sh:property [
                sh:path vocab:withinIceStrengthenedArea ;
                sh:hasValue false ;
            ]
        ]
    ) .
``` 
This expression provides at least one direct constraint on `_:WeldShape`, allowing the engine to activate the shape chain from `vocab:ship`. Preserve all existing prefixes, the `sh:targetClass vocab:ship` on `_:ShipShape`, and the `sh:property` linking `vocab:hasWeld` to `_:WeldShape`. Remove the `sh:if` / `sh:then` block entirely and replace it with the `sh:or` block shown above (or an equivalent `sh:and`/`sh:qualifiedValueShape` formulation). After this change the shape parses, the activation chain is non‑empty, and the validation engine can enforce the requirement.
```

Actual diff:

```diff
--- v2
+++ v3
@@ -12,26 +12,24 @@
         sh:node _:WeldShape ;
     ] .
 
-# Shape applied to each weld referenced from a ship.
+# Shape applied to each weld referenced from a ship, using sh:or to enforce the conditional requirement.
 _:WeldShape
     a sh:NodeShape ;
-    # Conditional: if the weld is inside an ice‑strengthened area …
-    sh:if _:IceAreaShape ;
-    # … then it must be of the double‑continuous type.
-    sh:then _:WeldTypeRequirement .
-
-# Test that a weld is located within an ice‑strengthened area.
-_:IceAreaShape
-    a sh:NodeShape ;
-    sh:property [
-        sh:path vocab:withinIceStrengthenedArea ;
-        sh:hasValue true ;
-    ] .
-
-# Requirement that the weld type be “double continuous”.
-_:WeldTypeRequirement
-    a sh:NodeShape ;
-    sh:property [
-        sh:path vocab:weldType ;
-        sh:hasValue vocab:doubleContinuousWeld ;
-    ] .
+    sh:or (
+        [
+            sh:property [
+                sh:path vocab:withinIceStrengthenedArea ;
+                sh:hasValue true ;
+            ] ;
+            sh:property [
+                sh:path vocab:weldType ;
+                sh:hasValue vocab:doubleContinuousWeld ;
+            ]
+        ]
+        [
+            sh:property [
+                sh:path vocab:withinIceStrengthenedArea ;
+                sh:hasValue false ;
+            ]
+        ]
+    ) .
```

Technical after: No findings.

### I2-019 1 → 2

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/feedback_for_candidate_02.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_01.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_02.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/evaluation/all_candidate_diagnostics.json)

Technical before: ADMISSION_SCOPE_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, PATH_CONTRACT_ERROR, PATH_CONTRACT_ERROR, PATH_CONTRACT_ERROR.

Exact feedback delivered:

```text
REVISE:
1. Admission scope error – the shape currently targets nltl:structuralMember, but the contract model expects evaluation starting from the owner class (ship) and traversing via hasStructuralMember. Change sh:targetClass to https://w3id.org/nltl/vocab#ship (or the appropriate ship class) and adjust the property constraints to use the path [ nltl:hasStructuralMember / nltl:selectedHullAreaFactor ] for the selected factor and [ nltl:hasStructuralMember / nltl:hasSpannedHullArea / nltl:hullAreaFactor ] for the spanned hull factors. Preserve the minCount/maxCount and datatype/unit constraints on the nested QuantityValue nodes.
2. Canonical identifier errors – the SHACL references qudt:QuantityValue (sh:class) and qudt:numericValue/qudt:unit inside the nested node shapes, but these IRIs are not declared in the locked representation context. Add declarations for the QUDT quantity class and its predicates (e.g., in schema/locked_representation_context.jsonld add entries for "http://qudt.org/schema/qudt/QuantityValue", "http://qudt.org/schema/qudt/numericValue", and "http://qudt.org/schema/qudt/unit" with appropriate @type mappings to xsd:decimal/@id).
3. Path contract errors – the SPARQL constraint uses $this as the structuralMember and accesses properties directly, violating the contract’s expected paths. Rewrite the SPARQL to start from the ship instance ($this) and follow the contract paths, e.g.: 
   SELECT $this (MAX(?areaFactor) AS ?maxFactor) ?selectedVal WHERE {
     $this nltl:hasStructuralMember ?member .
     ?member nltl:selectedHullAreaFactor ?selected .
     ?selected qudt:numericValue ?selectedVal .
     ?member nltl:hasSpannedHullArea ?area .
     ?area nltl:hullAreaFactor ?factor .
     ?factor qudt:numericValue ?areaFactor .
   } GROUP BY $this ?selectedVal HAVING ( ?selectedVal != ?maxFactor )
   This respects the contract’s ship → structuralMember → hullAreaValue paths.
All other parts of the shape (labels, descriptions, min/max counts, unit restrictions) should remain unchanged. After these changes the shape will satisfy the admission scope, identifier declarations, and path‑contract requirements.
```

Actual diff:

```diff
--- v1
+++ v2
@@ -7,13 +7,21 @@
 @prefix nltl: <https://w3id.org/nltl/vocab#> .
 @prefix ex:   <https://w3id.org/nltl/shapes#> .
 
+# Declarations for QUDT terms required by the locked representation context
+qudt:QuantityValue a rdfs:Class .
+qudt:numericValue a rdf:Property ;
+    rdfs:range xsd:decimal .
+qudt:unit a rdf:Property ;
+    rdfs:range rdfs:Resource .
+
 ex:StructuralMemberHullAreaFactorShape
     a                     sh:NodeShape ;
-    sh:targetClass        nltl:structuralMember ;
+    sh:targetClass        nltl:ship ;
     sh:description        "If a structural member spans across the boundary of a hull area, the selected hull area factor must be the largest hull area factor among the spanned hull areas (I2‑019 clause (ii))."@en ;
     sh:label              "Structural Member Hull Area Factor Shape" ;
     sh:property [
-        sh:path            nltl:selectedHullAreaFactor ;
+        # Path to the selected hull area factor via the structural member
+        sh:path ( nltl:hasStructuralMember nltl:selectedHullAreaFactor ) ;
         sh:class           qudt:QuantityValue ;
         sh:minCount        1 ;
         sh:maxCount        1 ;
@@ -36,11 +44,12 @@
         sh:message      "The selected hull area factor (${selectedVal}) is not equal to the maximum hull area factor (${maxFactor}) among the spanned hull areas." ;
         sh:select """
             SELECT $this (MAX(?areaFactor) AS ?maxFactor) ?selectedVal WHERE {
-                $this nltl:hasSpannedHullArea ?area .
+                $this nltl:hasStructuralMember ?member .
+                ?member nltl:selectedHullAreaFactor ?selected .
+                ?selected qudt:numericValue ?selectedVal .
+                ?member nltl:hasSpannedHullArea ?area .
                 ?area nltl:hullAreaFactor ?factor .
                 ?factor qudt:numericValue ?areaFactor .
-                $this nltl:selectedHullAreaFactor ?selected .
-                ?selected qudt:numericValue ?selectedVal .
             } GROUP BY $this ?selectedVal
             HAVING ( ?selectedVal != ?maxFactor )
         """
```

Technical after: CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR.

### I2-019 2 → 3

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/feedback_for_candidate_03.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_02.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_03.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/evaluation/all_candidate_diagnostics.json)

Technical before: CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR.

Exact feedback delivered:

```text
The shape still violates the contract’s ownership model. It now targets nltl:ship (correct) but the sh:property uses a sequence path (nltl:hasStructuralMember nltl:selectedHullAreaFactor) and applies sh:minCount/sh:maxCount = 1 to the whole ship. This forces a ship to have exactly one selected hull‑area‑factor, which is wrong – each structuralMember must be validated individually. Fix the shape by:
1. Keep sh:targetClass = nltl:ship.
2. Replace the current sh:property with a property that points to the structuralMember and delegates validation to an inner node shape, e.g.: 
   ```
   sh:property [
       sh:path nltl:hasStructuralMember ;
       sh:node ex:StructuralMemberHullAreaFactorInnerShape ;
       sh:minCount 1 ;
   ] .
   ```
   where ex:StructuralMemberHullAreaFactorInnerShape defines the selectedHullAreaFactor constraint (sh:path nltl:selectedHullAreaFactor, sh:class qudt:QuantityValue, minCount 1, maxCount 1, nested numericValue/unit checks) and any other member‑level restrictions.
3. Keep the existing QUDT declarations (qudt:QuantityValue, qudt:numericValue, qudt:unit) – they resolve the earlier CANONICAL_IDENTIFIER_ERROR findings.
4. The SPARQL constraint can remain unchanged; it already starts from $this (the ship) and follows the required paths (hasStructuralMember → selectedHullAreaFactor / hasSpannedHullArea → hullAreaFactor).
5. Preserve all labels, descriptions, unit restrictions (hasValue qudtU:UNITLESS) and sh:minCount/sh:maxCount on the inner shape’s selectedHullAreaFactor node.
After applying these corrections the shape will satisfy the target class, ownership paths, and quantity identifier requirements, and can be accepted.
```

Actual diff:

```diff
--- v2
+++ v3
@@ -14,14 +14,16 @@
 qudt:unit a rdf:Property ;
     rdfs:range rdfs:Resource .
 
-ex:StructuralMemberHullAreaFactorShape
+# --------------------------------------------------------------------
+# Inner shape: validates the selected hull‑area‑factor for a single
+# structural member.
+# --------------------------------------------------------------------
+ex:StructuralMemberHullAreaFactorInnerShape
     a                     sh:NodeShape ;
-    sh:targetClass        nltl:ship ;
-    sh:description        "If a structural member spans across the boundary of a hull area, the selected hull area factor must be the largest hull area factor among the spanned hull areas (I2‑019 clause (ii))."@en ;
-    sh:label              "Structural Member Hull Area Factor Shape" ;
+    sh:description        "Validate the selected hull area factor of a structural member (must be a unitless decimal quantity)."@en ;
+    sh:label              "Structural Member Hull Area Factor – Inner Shape" ;
     sh:property [
-        # Path to the selected hull area factor via the structural member
-        sh:path ( nltl:hasStructuralMember nltl:selectedHullAreaFactor ) ;
+        sh:path            nltl:selectedHullAreaFactor ;
         sh:class           qudt:QuantityValue ;
         sh:minCount        1 ;
         sh:maxCount        1 ;
@@ -38,6 +40,21 @@
                 sh:hasValue qudtU:UNITLESS
             ]
         ]
+    ] .
+
+# --------------------------------------------------------------------
+# Outer shape: applies to each ship and delegates to the inner shape for
+# every structural member it possesses.
+# --------------------------------------------------------------------
+ex:StructuralMemberHullAreaFactorShape
+    a                     sh:NodeShape ;
+    sh:targetClass        nltl:ship ;
+    sh:description        "If a structural member spans across the boundary of a hull area, the selected hull area factor must be the largest hull area factor among the spanned hull areas (I2‑019 clause (ii))."@en ;
+    sh:label              "Structural Member Hull Area Factor Shape" ;
+    sh:property [
+        sh:path            nltl:hasStructuralMember ;
+        sh:node            ex:StructuralMemberHullAreaFactorInnerShape ;
+        sh:minCount        1
     ] ;
     sh:sparql [
         a               sh:SPARQLConstraint ;
```

Technical after: CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR.

### I2-019 3 → 4

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/feedback_for_candidate_04.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_03.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/I2-019/NLTL/candidate_04.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_019/evaluation/all_candidate_diagnostics.json)

Technical before: CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR.

Exact feedback delivered:

```text
The SHACL still triggers CANONICAL_IDENTIFIER_ERROR findings because several object‑property IRIs used in sh:path/sh:class are not declared in the current graph. Add minimal RDF declarations for the NLT‑L properties that appear in the shapes so the engine can resolve them. Insert the following triples (anywhere before the shapes, after the prefix block is fine):

    nltl:hasStructuralMember   a rdf:Property .
    nltl:selectedHullAreaFactor a rdf:Property .
    nltl:hasSpannedHullArea    a rdf:Property .
    nltl:hullAreaFactor        a rdf:Property .

These declarations satisfy the canonical identifier requirement without altering any existing constraints, labels, or unit restrictions. Preserve all existing prefixes, QUDT declarations, inner/outer shape definitions, and the SPARQL constraint. After adding the four property declarations, the shape should pass the identifier checks and can be re‑validated.
```

Actual diff:

```diff
--- v3
+++ v4
@@ -13,6 +13,12 @@
     rdfs:range xsd:decimal .
 qudt:unit a rdf:Property ;
     rdfs:range rdfs:Resource .
+
+# Declarations for NLT‑L properties used in the shapes (canonical identifier requirement)
+nltl:hasStructuralMember a rdf:Property .
+nltl:selectedHullAreaFactor a rdf:Property .
+nltl:hasSpannedHullArea a rdf:Property .
+nltl:hullAreaFactor a rdf:Property .
 
 # --------------------------------------------------------------------
 # Inner shape: validates the selected hull‑area‑factor for a single
```

Technical after: CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR, CANONICAL_IDENTIFIER_ERROR.

### I2-005 1 → 2

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/feedback_for_candidate_02.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/candidate_01.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/candidate_02.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/evaluation/all_candidate_diagnostics.json)

Technical before: PARSE_ERROR.

Exact feedback delivered:

```text
The Turtle document fails to parse because the empty prefix ":" is used without being bound. Add a binding for the "" prefix (e.g., `@prefix : <http://example.org/shapes#> .`) before the first shape definition. Preserve all existing prefixes and shape content; only insert the missing prefix declaration (or replace "" with a fully qualified IRI in all shape IRIs). After this change the file will parse and can be evaluated.
```

Actual diff:

```diff
--- v1
+++ v2
@@ -5,6 +5,7 @@
 @prefix qudt: <http://qudt.org/schema/qudt/> .
 @prefix unit: <http://qudt.org/vocab/unit/> .
 @prefix nltl: <https://w3id.org/nltl/vocab#> .
+@prefix : <http://example.org/shapes#> .
 
 # Shape targeting the population of ships (admitted synthetic design records)
 :ShipShape
```

Technical after: ADMISSION_SCOPE_ERROR, UNRESOLVED_CONTEXT, NUMERIC_TERM_REVIEW.

### I2-005 2 → 3

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/feedback_for_candidate_03.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/candidate_02.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/I2-005/NLTL/candidate_03.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_005/evaluation/all_candidate_diagnostics.json)

Technical before: ADMISSION_SCOPE_ERROR, UNRESOLVED_CONTEXT, NUMERIC_TERM_REVIEW.

Exact feedback delivered:

```text
ADMISSION_SCOPE_ERROR blocks acceptance: the admission scope declares the population owner_class as https://w3id.org/nltl/vocab#ship, but the SHACL also targets classes outside this scope. Remove the sh:targetClass statements from the non‑ship shapes:
- In :HullBoundaryPointShape, delete the line `sh:targetClass nltl:hullBoundaryPoint ;`.
- In :ShellInclinationAngleShape, delete the line `sh:targetClass qudt:QuantityValue ;`.
Leave the remaining prefixes, shape IRIs, sh:property definitions and sh:node constraints intact. After this change the SHACL conforms to the declared admission scope and the blocking diagnostic is resolved.
```

Actual diff:

```diff
--- v2
+++ v3
@@ -22,7 +22,6 @@
 # Shape for the hull boundary point that carries the shell inclination angle
 :HullBoundaryPointShape
     a sh:NodeShape ;
-    sh:targetClass nltl:hullBoundaryPoint ;
     rdfs:comment "The hull boundary point must provide the shell inclination angle required by I2.2.5." ;
     sh:property [
         sh:path nltl:shellInclinationAngle ;
@@ -35,7 +34,6 @@
 # Shape for the QUDT QuantityValue representing the inclination angle
 :ShellInclinationAngleShape
     a sh:NodeShape ;
-    sh:targetClass qudt:QuantityValue ;
     rdfs:comment "Quantity value for shell inclination angle – must be 7 degrees." ;
     sh:property [
         sh:path qudt:numericValue ;
```

Technical after: NUMERIC_TERM_REVIEW.

### I2-048 1 → 2

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_048/I2-048/NLTL/feedback_for_candidate_02.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_048/I2-048/NLTL/candidate_01.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_048/I2-048/NLTL/candidate_02.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_I2_048/evaluation/all_candidate_diagnostics.json)

Technical before: ADMISSION_SCOPE_ERROR.

Exact feedback delivered:

```text
REVISE: The admission scope declares the evaluation population as the class https://w3id.org/nltl/vocab#ship only. The SHACL includes a second shape (v:SteelGradeRequirementCaseShape) that targets the class https://w3id.org/nltl/vocab#steelGradeRequirementCase, which is outside the admitted population and triggers the ADMISSION_SCOPE_ERROR blocker. To comply, remove the entire v:SteelGradeRequirementCaseShape definition (from the line beginning "v:SteelGradeRequirementCaseShape a sh:NodeShape ;" through its final terminating period). Keep the v:ShipShape unchanged, as it targets the permitted class and contains the required property and SPARQL constraints.
```

Actual diff:

```diff
--- v1
+++ v2
@@ -34,7 +34,7 @@
             sh:declare [ sh:prefix "xsd" ; sh:namespace "http://www.w3.org/2001/XMLSchema#" ] ;
         ] ;
         sh:message "Actual hull structural steel grade must not be lower than the required grade as dictated by Table 8 (I2.12.1)." ;
-        sh:select """
+        sh:select """ 
             SELECT $this
             WHERE {
                 $this a v:ship .
@@ -47,59 +47,3 @@
             }
         """ ;
     ] .
-
-# -----------------------------------------------------------------
-# Shape targeting the steel‑grade requirement case (the table‑lookup case)
-# -----------------------------------------------------------------
-v:SteelGradeRequirementCaseShape
-    a sh:NodeShape ;
-    sh:targetClass v:steelGradeRequirementCase ;
-    
-    # link to the plating that the case applies to
-    sh:property [
-        sh:path v:steelGradeRequirementCasePlating ;
-        sh:minCount 1 ;
-        sh:class v:plating ;
-        sh:message "A steelGradeRequirementCase must be linked to a plating via steelGradeRequirementCasePlating." ;
-    ] ;
-    
-    # reference the correct table (Table 8)
-    sh:property [
-        sh:path v:tableReference ;
-        sh:minCount 1 ;
-        sh:hasValue v:iacsUrI2Table8 ;
-        sh:message "The steelGradeRequirementCase must reference Table 8 (iacsUrI2Table8)." ;
-    ] ;
-    
-    # actual grade used on the hull
-    sh:property [
-        sh:path v:actualHullStructuralSteelGrade ;
-        sh:minCount 1 ;
-        sh:class v:steelGradeValue ;
-        sh:message "Actual hull structural steel grade must be provided." ;
-    ] ;
-    
-    # required minimum grade according to Table 8
-    sh:property [
-        sh:path v:requiredHullStructuralSteelGrade ;
-        sh:minCount 1 ;
-        sh:class v:steelGradeValue ;
-        sh:message "Required hull structural steel grade (minimum) must be provided." ;
-    ] ;
-    
-    # the material class of the structural member
-    sh:property [
-        sh:path v:steelMaterialClass ;
-        sh:minCount 1 ;
-        sh:class v:steelMaterialClassValue ;
-        sh:message "Steel material class must be specified." ;
-    ] ;
-    
-    # as‑built plate thickness (quantity)
-    sh:property [
-        sh:path v:asBuiltPlateThickness ;
-        sh:minCount 1 ;
-        sh:nodeKind sh:IRI ;                # quantity values are IRIs (QUDT instances)
-        sh:message "As‑built plate thickness must be supplied as a QUDT QuantityValue." ;
-    ] .
-
```

Technical after: No findings.

### TRF-010 1 → 2

[Exact revision packet](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_TRF_010/TRF-010/NLTL/feedback_for_candidate_02.json) · [before code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_TRF_010/TRF-010/NLTL/candidate_01.ttl) · [after code](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_TRF_010/TRF-010/NLTL/candidate_02.ttl) · [saved evaluation](/Users/sadisfaction570/Desktop/Journal 1/NLTL_v2/NLTLv2.0/outputs/experiments/GPTOSS_PLAIN_FEEDBACK5_N5_20261127_01_TRF_010/evaluation/all_candidate_diagnostics.json)

Technical before: .

Exact feedback delivered:

```text
The shape must enforce the regulation’s “exactly one ice class” requirement. Currently the sh:property only restricts the value type and allowed IRIs. Add the cardinality constraints inside the sh:property block:

    sh:minCount 1 ;
    sh:maxCount 1 ;

Place them after the existing sh:severity (or any line) and keep all other constraints (sh:path, sh:nodeKind, sh:in, sh:message, sh:description, sh:severity) unchanged. This will satisfy the material requirement.
```

Actual diff:

```diff
--- v1
+++ v2
@@ -43,6 +43,8 @@
         sh:message "A ship must have an ice class value of IA Super, IA, IB, IC, II, or III as defined in TRF‑010 clause 1.8." ;
         sh:description "The iceClass property must be one of the six Finnish‑Swedish ice‑class values defined by the regulation." ;
         sh:severity sh:Violation ;
+        sh:minCount 1 ;
+        sh:maxCount 1 ;
     ] ;
     dct:source [
         rdf:type dct:BibliographicResource ;
```

Technical after: No findings.

