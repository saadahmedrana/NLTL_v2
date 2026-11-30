from pathlib import Path
import shutil
here=Path(__file__).resolve().parent;root=here.parent.parent/'NLTLv2.0';stage=here/'staging';files=['src/nltlv2/token_budget.py','src/nltlv2/runner.py','scripts/checker_smoke.py','tests/test_checker_smoke_handoff.py']
for name in files:
 (stage/name).parent.mkdir(parents=True,exist_ok=True);(here/'before'/name).parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/name,stage/name);shutil.copyfile(root/name,here/'before'/name)
p=stage/'src/nltlv2/token_budget.py';s=p.read_text().replace(" context=min(known) if known else None;reserved=payload['max_output_tokens']", " context=min(known) if known else None;reserved=payload['max_output_tokens']\n margin=limits.get('local_safety_margin_tokens',0)\n if type(margin) is not int or margin<0:raise ValueError('INVALID_CONTEXT_SAFETY_MARGIN')\n if limits.get('require_verified_token_count') and (counter is None or context is None):raise RuntimeError('VERIFIED_CONTEXT_ACCOUNTING_REQUIRED_NO_DISPATCH')")
s=s.replace('count+reserved>context','count+reserved+margin>context')
s=s.replace("requested_output_tokens=reserved,input_plus_output_lower_bound=", "requested_output_tokens=reserved,local_safety_margin_tokens=margin,budgeted_total_with_safety_margin=None if count is None else count+reserved+margin,input_plus_output_lower_bound=")
p.write_text(s)
p=stage/'src/nltlv2/runner.py';s=p.read_text().replace("status='PROVIDER_CALL_LIMIT_EXHAUSTED' if text=='PROVIDER_CALL_LIMIT_EXHAUSTED'", "status='CAPACITY_STOP' if text in {'MODEL_CONTEXT_TOKEN_LIMIT_EXCEEDED_NO_TRUNCATION','VERIFIED_CONTEXT_ACCOUNTING_REQUIRED_NO_DISPATCH'} else 'PROVIDER_CALL_LIMIT_EXHAUSTED' if text=='PROVIDER_CALL_LIMIT_EXHAUSTED'");p.write_text(s)
p=stage/'scripts/checker_smoke.py';s=p.read_text().replace('import argparse,copy,datetime,hashlib,json,pathlib,subprocess,sys','import argparse,copy,datetime,hashlib,json,pathlib,subprocess,sys,os').replace('20261126_CHECKER_FIXES_SMOKE_V3','20261126_CHECKER_FIXES_SMOKE_V4').replace('V0115_GENERAL_CHECKER_FIXES_20261126_V3','V0115_GENERAL_CHECKER_FIXES_20261126_V4').replace("'src/nltlv2/runner.py','tests/test_general_pipeline.py'", "'src/nltlv2/runner.py','src/nltlv2/token_budget.py','tests/test_general_pipeline.py'")
s=s.replace("  m['selection_reason']=", "  m['token_limits'].update(local_safety_margin_tokens=8192,require_verified_token_count=True)\n  m['selection_reason']=")
s=s.replace("max_dispatch_seconds=1200,", "max_dispatch_seconds=1200,local_safety_margin_tokens=8192,capacity_policy='Before every HTTP call: counted text + 16000 output reservation + 8192 local safety tokens <= known model/provider context ceiling. Unknown deployed framing remains explicit. Local refusal preserves candidates; no truncation.',")
s=s.replace('def launch(group,allow):', '''def credential_path():
 value=os.environ.get('NLTL_ENV_FILE')
 if not value:raise ValueError('NLTL_ENV_FILE_REQUIRED_BEFORE_RUN_CREATION')
 p=pathlib.Path(value).expanduser().resolve()
 if not p.is_file() or p.is_relative_to(ROOT):raise ValueError('EXTERNAL_CREDENTIAL_CONFIGURATION_REQUIRED')
 return p # Validate the path only; never read or print its secret contents here.

def launch(group,allow):''')
s=s.replace(" plan=verify();out=path('outputs/experiments/'+group)"," plan=verify();credential_path();out=path('outputs/experiments/'+group)")
p.write_text(s)
p=stage/'tests/test_checker_smoke_handoff.py';s=p.read_text().replace("patch.object(m,'verify',return_value=plan),patch.object(m.subprocess", "patch.object(m,'verify',return_value=plan),patch.object(m,'credential_path',return_value=None),patch.object(m.subprocess");s+='''
 def test_missing_credential_path_stops_before_run_creation(self):
  m=module('checker_smoke_control','checker_smoke.py')
  with tempfile.TemporaryDirectory() as td:
   root=pathlib.Path(td).resolve()
   with patch.object(m,'ROOT',root),patch.object(m,'verify',return_value={}),patch.dict(m.os.environ,{},clear=True):
    with self.assertRaisesRegex(ValueError,'NLTL_ENV_FILE_REQUIRED_BEFORE_RUN_CREATION'):m.launch('SOFTWARE',True)
   self.assertFalse((root/'outputs').exists())
''';p.write_text(s)
