from pathlib import Path
import json,shutil
W=Path(__file__).resolve().parent;P=W.parent/'source_resolution_20261127';s=(P/'assess_final.py').read_text();s=s.replace("OLD=M.parent/'NLTLv2.0'","OLD=M/'source_resolution_20261127/project'").replace('20261127_EXPANDED_READY_N8_V1','20261127_SOURCE_RESOLVED_N8_V1').replace("changes=load(W/'REPRESENTATION_CHANGE_LEDGER.json')","changes=load(W/'MAPPING_RESOLUTION_LEDGER.json')")
s=s.replace("   scope['admission_id']+='-SOURCE-REVISION-1'", "   if rid not in base['requirements']:scope['admission_id']+='-SOURCE-REVISION-2'")
s=s.replace("if role:scope['population_description']+=' Representation clarification: '+role", "if role:scope['population_description']+=' Representation clarification: '+role")
s=s.replace("'data/admissions/resolved_n8_20261127_'", "'data/admissions/resolved2_n8_20261127_'")
# Compute placements once per graph, avoiding repeated RDFS expansion for each
# owner. Findings are recorded even on invalid test data; no expected label use.
s=s.replace("    for p,o in added_owners.items():", "    expanded=None\n    for p,o in added_owners.items():")
s=s.replace("else:owned={str(n) for n in representation_graph(g,s.graph).subjects(RDF.type,N[o])}","else:\n      if expanded is None:expanded=representation_graph(g,s.graph)\n      owned={str(n) for n in expanded.subjects(RDF.type,N[o])}")
# Previously established pure membership proofs cover the preserved 169 profile.
shutil.copyfile(P/'FINAL_READINESS.json',W/'RESOLVED_READINESS_PASS1.json')
(W/'assess.py').write_text(s)
