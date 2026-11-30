from pathlib import Path
import sys,json,collections,hashlib
W=Path(__file__).resolve().parent;M=W.parent;sys.path.insert(0,str(W/'project/src'))
from nltlv2.schema import N
from nltlv2.evidence import literal_identity
from rdflib import Graph
load=lambda p:json.loads(p.read_text());a=load(M/'evaluation_audit/authoritative_run.json');rows=[r for r in load(Path(a['run_dir'])/'retained_rows.json') if r['condition']=='NO_SEMANTIC'];fields={'TRF-017':['maximumContinuousRatingPower','propulsionMachineryContinuousOutput','propulsionOutputRestrictionApplies','restrictedPropulsionOutput'],'TRF-058':['supportedStringerOutsideIceBelt','iceLoadForce','adjustedIceLoadForce','stringerOutsideIceBeltHeight','stringerSpan'],'TRF-130':['totalRelevantEnginePower','maximumContinuousRatingPower']};out={}
for rid,names in fields.items():
 cs=[r for r in rows if r['requirement_id']==rid];checks=[]
 for r in cs:
  p=Path(a['current_fixture_revision'])/r['rdf_path']
  with literal_identity():g=Graph().parse(p)
  checks.append(dict(case_id=r['case_id'],sha256=hashlib.sha256(p.read_bytes()).hexdigest(),properties_present={n:bool(list(g.triples((None,N[n],None)))) for n in names}))
 out[rid]=dict(cases=len(cs),present_counts={n:sum(c['properties_present'][n] for c in checks) for n in names},cases_without_expected_labels=checks)
(W/'REFERENCE_INPUT_PRESENCE.json').write_text(json.dumps(dict(requirements=out,expected_labels_or_conformance_used=False,candidates_or_model_calls=0),indent=2)+'\n');print(json.dumps({r:{k:v for k,v in x.items() if k!='cases_without_expected_labels'} for r,x in out.items()},indent=2))
