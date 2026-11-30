"""Source-reviewed serialization declarations and restoration of declared edges.
No expected labels, input fixtures, generated shapes or model results are read.
"""
from pathlib import Path
import json,sys,copy,hashlib,collections
W=Path(__file__).resolve().parent;R=W/'project';sys.path.insert(0,str(R/'src'))
from nltlv2.schema import Schema,N
from nltlv2.core import GenerationProject
from rdflib import RDF,RDFS,OWL,URIRef
load=lambda p:json.loads(p.read_text());s=Schema(GenerationProject(R));original=load(R/'schema/representation_bindings.json');new=copy.deepcopy(original);changes=[]
# Individually reviewed ship-level source subjects: dates/intended operations,
# operating-ice classification, whole-ship calculations, records/manuals,
# navigational capability/counts, aggregate provisions and discharge operations.
# This is an EXPLICIT NEW serialization choice, not a claim that a broad RDFS
# domain or an old default ownerClasses entry establishes exclusive ownership.
flat={}
def approve(ids,role):
 for rid in ids.split():flat[rid]=role
approve('I2-001 I2-006 I2-010 I2-011','Ship design/application record; the fields describe this vessel design and its declared operating configuration. No per-member inventory or lookup correctness is assumed.')
approve('IMO-001 IMO-002','Ship design-intent classification record. designIceCondition denotes intended design operation, not observed weather or independent proof of capability. Source category conditions remain to assess.')
approve('IMO-004 IMO-005 IMO-006 IMO-007 IMO-008 IMO-009','Ship operating-environment classification record. Recorded ice descriptors describe the represented operating area; the ship is not asserted to be ice. Source definition, boundaries and exceptions remain to assess.')
approve('IMO-010 IMO-012 IMO-013 IMO-014 IMO-018 IMO-019 IMO-021','Whole-ship design, rescue/temperature/certificate or operational-assessment record. Fields are supplied claims/references, not independent approval or completeness certificates.')
approve('IMO-022 IMO-023 IMO-024 IMO-025 IMO-026 IMO-027 IMO-028 IMO-029 IMO-030 IMO-035','Ship-specific PWOM/document record. Root-level fields describe this ship\'s manual or referenced procedures; document authenticity, procedure implementation and whole-source coverage are not certified by a boolean.')
approve('IMO-033 IMO-034 IMO-038','Ship design/stability/damage calculation record with supplied design references. Recorded quantities and selectors remain subject to the source; no numerical relationship, engineering result or applicability is assumed compliant.')
approve('IMO-068 IMO-074 IMO-075 IMO-079','Whole-ship evacuation or aggregate survival-provision record. Stored capacity, duration, approval and procedure assertions remain subject to the source and do not prove actual equipment performance.')
approve('IMO-081 IMO-082 IMO-085 IMO-088 IMO-091 IMO-092 IMO-094 IMO-095 IMO-096 IMO-100','Ship navigation/communication/voyage-plan record. Count, configuration, date and capability fields are ship-level supplied claims. No equipment identity, independence or approval is inferred from their absence.')
approve('IMO-105 IMO-106 IMO-107 IMO-108 IMO-109 IMO-110 IMO-111 IMO-112 IMO-113 IMO-114 IMO-115 IMO-116 IMO-118 IMO-119 IMO-120 IMO-121 IMO-122 IMO-124 IMO-125','Ship operation, pollution-prevention/document or design aggregate record. Source exceptions and applicability remain obligations of the candidate. External MARPOL/IBC evidence not supplied remains unresolved. Root-level claims do not replace a per-tank model where the supplied source and schema require one.')
# Exclude tank-by-tank and apparatus association concerns from the flat decision.
for rid in ['IMO-108','IMO-109','IMO-110','IMO-111']:flat.pop(rid,None)
approve('IMO26-001 IMO26-002 IMO26-005 IMO26-007 IMO26-008 IMO26-011 IMO26-014 IMO26-015 IMO26-016 IMO26-017 IMO26-018','Ship navigation or voyage-planning record for the retained 2026 supplement. Dates, ship type and eligibility inputs remain data to assess wherever the source requires them; no legal eligibility or exemption is inferred.')
approve('TRF-067 TRF-074 TRF-126 TRF-127 TRF-129 TRF-131 TRF-132','Ship propulsion/service-design or aggregate system record. Existing scalar/count/reference attributes describe the represented vessel configuration; the source remains authoritative for conditions, recommendations and required calculations.')
# New declarations are restricted to previously flat models. Existing qualified
# ownership/path models are NEVER flattened or overwritten by this decision.
for rid,role in flat.items():
 if rid not in new['requirements']:continue
 b=new['requirements'][rid];before=copy.deepcopy(b)
 if b['model_paths'] or set(b['owners'].values())-{'ship'}:continue
 props=[p for p in b['terms'] if 'Property' in s.terms.get(str(N[p]),{}).get('kind','')]
 additions={p:'ship' for p in props if p not in b['owners']}
 if not additions and b.get('target_owner')=='ship':continue
 for p in additions:
  domains=list(s.graph.objects(N[p],RDFS.domain));assert domains and all(d in [N.ship,N.benchmarkEntity] for d in domains),(rid,p,domains)
 b['owners'].update(additions);b['target_owner']='ship'
 changes.append(dict(requirement_id=rid,kind='NEW_SOURCE_REVIEWED_SERIALIZATION_DECLARATION',owners_added=additions,target_owner='ship',role=role,source=dict(document=s.requirements[rid]['source'],clause=s.requirements[rid]['clause'],requirement_text=s.requirements[rid]['text']),basis='New explicit research representation declaration after source review; broad ontology domains establish compatibility only, never exclusivity. Old default ownerClasses is not evidence.',before=before,after=copy.deepcopy(b)))
# This subregion angle has the same explicit calculation-record role as the
# neighboring subregion coordinates/angles, supported by I2.3.2.1's definitions.
b=new['requirements']['I2-015'];before=copy.deepcopy(b);b['owners']['betaIPrime']='bowSubregionCalculationCase';changes.append(dict(requirement_id='I2-015',kind='SOURCE_VARIABLE_OWNER_RESOLVED',owners_added={'betaIPrime':'bowSubregionCalculationCase'},source_clause='I2.3.2.1',basis='PDF subregion-specific angle beta-prime_i, alongside already declared per-subregion positions/angles. No numerical formula or angle conversion inserted into metadata.',before=before,after=copy.deepcopy(b)))
# Restore paths from positive existing owner assertions + declared object ranges.
# These are RDF relationship declarations, not domain exclusivity or obligations.
for rid,b in new['requirements'].items():
 before=copy.deepcopy(b);added=[]
 for prop,owner in list(b['owners'].items()):
  if (N[prop],RDF.type,OWL.ObjectProperty) not in s.graph:continue
  ranges=[x for x in s.graph.objects(N[prop],RDFS.range) if isinstance(x,URIRef) and str(x).startswith(str(N)) and ((x,RDF.type,OWL.Class) in s.graph or (x,RDF.type,RDFS.Class) in s.graph)]
  if len(ranges)!=1:continue
  target=str(ranges[0]).removeprefix(str(N));edge=dict(fromOwner=owner,toOwner=target,via=prop)
  if edge in b['model_paths']:continue
  # Only restore paths to a class with actually declared attributes or needed
  # intermediates. Avoid irrelevant enum/list expansion and invented existence.
  if target not in set(b['owners'].values()) and not any(e['fromOwner']==target for e in b['model_paths']):continue
  b['model_paths'].append(edge);added.append(edge)
 if added:changes.append(dict(requirement_id=rid,kind='EXISTING_RELATIONSHIP_PATH_RESTORED',edges_added=added,basis='Property owner is already explicitly declared for this requirement; the locked ontology declares its unique class range. No source obligation, inverse link, node identity or cardinality is added.',source_clause=s.requirements[rid]['clause'],before=before,after=copy.deepcopy(b)))
# Source meanings that can be resolved without assuming any recorded value.
roles={r:flat[r] for r in flat if any(c['requirement_id']==r and c['kind']=='NEW_SOURCE_REVIEWED_SERIALIZATION_DECLARATION' for c in changes)}
roles['IMO-001']=flat['IMO-001']
# Preserve remaining material source concerns; do not relabel them as repaired.
unresolved={'TRF-017':'PDF page 7 confirms additional propulsion sources must be included. Current fields do not explicitly distinguish main-engine-only from all-source output. Need an approved aggregate-reference meaning or a source-linked power-source inventory; do not assume a missing contribution is zero.', 'TRF-058':'PDF pages 22-23 confirm the outside-ice-belt condition. The existing boolean field can represent it; old cases lacking that selector do not establish applicability. No inference from absence or unsigned distance is approved.', 'TRF-130':'PDF page 62 uses guidance/approximate volume language and total relevant output. No tolerance or MCR-to-aggregate equivalence is invented; withdrawn counterpart validity remains withdrawn.'}
(R/'schema/representation_bindings.json').write_text(json.dumps(new,indent=2)+'\n')
(W/'REPRESENTATION_CHANGE_LEDGER.json').write_text(json.dumps(dict(changes=changes,roles=roles,unresolved=unresolved,regulatory_answers_added=False,ontology_triples_changed=False,evaluation_inputs_or_labels_used_in_mapping_decisions=False,original_project_modified=False),indent=2)+'\n')
print('Explicit declaration/edge changes:',len(changes),'requirements',len({c['requirement_id'] for c in changes}),'new flat declarations',sum(c['kind']=='NEW_SOURCE_REVIEWED_SERIALIZATION_DECLARATION' for c in changes),'restored edge requirements',sum(c['kind']=='EXISTING_RELATIONSHIP_PATH_RESTORED' for c in changes))
