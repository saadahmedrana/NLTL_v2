"""Evaluation-only, per-process raw validation cache. Never production feedback.
Parsed shapes are shared by exact bytes, preserving report blank-node identity.
"""
import copy,hashlib,json,platform,importlib.metadata

def environment_identity(root,extra=()):
 files=['evaluation/independent.py','evaluation/evaluate_iterative_shared_start.py','evaluation/exact_validation_cache.py','src/nltlv2/evidence.py','src/nltlv2/sparql_extensions.py','src/nltlv2/execution_policy.py','schema/Schema_for_NLTL.ttl']+list(extra)
 return dict(python=platform.python_version(),platform=platform.platform(),packages={n:importlib.metadata.version(n) for n in ['rdflib','pyshacl','owlrl']},files={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in files},options=dict(inference='rdfs',advanced=True,abort_on_first=False,allow_infos=False,allow_warnings=False,meta_shacl=False,inplace=False,literal_identity=True),scope='Same evaluation process only; no cross-run cache trust')

class ExactValidationCache:
 def __init__(self,environment):
  self.environment=environment;self.fingerprint=hashlib.sha256(json.dumps(environment,sort_keys=True).encode()).hexdigest();self.shapes={};self.values={};self.entries=[];self.hits=0;self.misses=0
 def parsed_shape(self,shape_hash,loader):
  if shape_hash not in self.shapes:self.shapes[shape_hash]=loader()
  return self.shapes[shape_hash]
 def load_shape(self,shape_hash,loader,source_base):
  from rdflib.compare import isomorphic
  current=loader();identity=hashlib.sha256(source_base.encode()).hexdigest()
  if shape_hash not in self.shapes:self.shapes[shape_hash]=(current,identity)
  previous,previous_identity=self.shapes[shape_hash]
  a,ae=previous;b,be=current
  same=(a is None and b is None and ae==be) or (a is not None and b is not None and isomorphic(a,b) and sorted((str(k),str(v)) for k,v in a.namespaces())==sorted((str(k),str(v)) for k,v in b.namespaces()))
  # Different base IRIs can change identical Turtle bytes. Share the original
  # parsed graph only after verifying the actual graph and namespace equality.
  return (*previous,previous_identity) if same else (*current,identity)
 def execute(self,shape_hash,input_hash,compute,member,*,parsing_context=None):
  key=hashlib.sha256(json.dumps([shape_hash,input_hash,self.fingerprint,parsing_context],sort_keys=True).encode()).hexdigest()
  hit=key in self.values
  if hit:self.hits+=1
  else:self.values[key]=compute();self.misses+=1
  behavior,report=self.values[key]
  self.entries.append(dict(key=key,shape_sha256=shape_hash,input_sha256=input_hash,environment_sha256=self.fingerprint,cache_hit=hit,parsing_context=parsing_context,member=member))
  # Reports are read/serialized only. Callers must not mutate them. Validation runs
  # on disposable graph copies; parsed shapes and cached reports remain immutable.
  return copy.deepcopy(behavior),report
 def summary(self):return dict(hits=self.hits,misses=self.misses,environment=self.environment,environment_sha256=self.fingerprint,entries=self.entries,policy='Raw execution only. Scope, selection, approval, oracle and attribution computed separately. Exact bytes; no literal/IRI canonicalization.')
