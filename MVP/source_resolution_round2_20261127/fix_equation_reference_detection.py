from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;p=W/'project/src/nltlv2/source_context.py';t=p.read_text();before=hashlib.sha256(p.read_bytes()).hexdigest();needle="  if not prefix.strip() or re.fullmatch(r'\\s*(?:\\([^)]*\\)|[A-Za-z]+\\s+\\d{4}\\)|\\d{4}\\))\\s*',prefix):continue"
addition="""
  # PDF extraction can flatten exponents into tokens such as F0.56. On an
  # equation line followed by a multiplication/arithmetic operator, this is
  # not evidence for a bare document/section citation. Explicit UR references
  # were handled above; genuine citation cues still preserve the reference.
  if '=' in prefix and re.match(r'\\s*[·⋅ꞏ*/+−^]',text[m.end():]) and not re.search(r'(?i)\\b(?:UR|see|section|paragraph|clause|in)\\s*\\(?\\s*$',prefix):continue"""
assert needle in t;t=t.replace(needle,needle+addition);p.write_text(t)
source=(W/'project/data/requirements/IACS_I2_full.txt').read_text();pos=source.index('F0.56')
(W/'EQUATION_REFERENCE_FIX.json').write_text(json.dumps(dict(file='src/nltlv2/source_context.py',before_sha256=before,after_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),exact_retained_source=source[pos-18:pos+29],source_file='data/requirements/IACS_I2_full.txt',source_sha256=hashlib.sha256((W/'project/data/requirements/IACS_I2_full.txt').read_bytes()).hexdigest(),defect='A flattened exponent token was manufactured into a UR document dependency. The fix excludes uncued bare identifiers in an equation followed by an arithmetic operator, while retaining explicit UR and citation-cued references.',regulatory_source_or_equation_modified=False,model_calls=0),indent=2)+'\n')
