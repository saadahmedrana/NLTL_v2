"""Generic source-index controls: no regulatory expected outputs or model calls."""
import unittest
from nltlv2.source_context import select_document,digest

class SourceResolutionSelectorControls(unittest.TestCase):
 def run_selection(self,text,excerpt,clause):
  docs,manifest=select_document(dict(text=text,file='data/requirements/generic.txt',sha256=digest(text)),dict(text=excerpt,clause=clause))
  for d in docs:
   sel=d['selection'];self.assertEqual(d['text'],text[sel['start']:sel['end']]);self.assertEqual(sel['sha256'],digest(d['text']))
  return ''.join(d['text'] for d in docs),manifest
 def test_case_and_final_semicolon_match_preserves_original_source(self):
  text='1.1 ships shall record the design declaration;\n1.2\nUnrelated content.\n';body,m=self.run_selection(text,'Ships shall record the design declaration.','1.1');self.assertIn('declaration;',body);self.assertNotIn('Unrelated content.',body);self.assertIn('PUNCTUATION',m['anchor_method'])
 def test_ambiguous_excerpt_retains_full_document(self):
  text='1.1 Same source wording.\n1.2 Same source wording.\n';body,m=self.run_selection(text,'Same source wording.','1.1');self.assertEqual(text,body);self.assertIsNotNone(m['fallback'])
 def test_complete_cited_subtree_includes_both_children(self):
  text='6.5.2\nParent material.\n6.5.2.1\nFirst child obligations.\n6.5.2.2\nSecond child obligations.\n6.5.3\nUnrelated material.\n';body,m=self.run_selection(text,'A paraphrased summary.','6.5.2.1-6.5.2.2');self.assertIn('First child obligations.',body);self.assertIn('Second child obligations.',body);self.assertNotIn('Unrelated material.',body);self.assertTrue(any(x['kind']=='SOURCE_WORDING_RECONCILIATION' for x in m['unresolved_references']))
 def test_hyphenated_chapter_identifier_is_not_a_range(self):
  text='CHAPTER 9-1\n9-1.1 Application\nScope material.\n9-1.3.2.2\nHeading means.\n9-1.3.3\nOther matter.\n';body,m=self.run_selection(text,'Summary not verbatim.','9-1.3.2.2.1');self.assertIn('Heading means.',body);self.assertNotIn('Other matter.',body)
 def test_hyphenated_table_id_does_not_select_another_table(self):
  text='3.1\nThe record shall use Table 4-6.\nTable 4-6: Design inputs\nComplete rows and footnotes.\nTable 4-7: Other inputs\nOther rows.\n';body,m=self.run_selection(text,'The record shall use Table 4-6.','3.1');self.assertIn('Complete rows and footnotes.',body);self.assertNotIn('Other rows.',body)
 def test_missing_note_keeps_whole_source(self):
  text='1.1 A source rule.\n1.2 Other source.\n';body,m=self.run_selection(text,'Missing footnote wording.','1.1 Note 6');self.assertEqual(body,text);self.assertIsNotNone(m['fallback'])
 def test_case_sensitive_exact_anchor_takes_priority(self):
  text='1.1 The recorded variable F is supplied.\n1.2 The recorded variable f is supplied.\n';body,m=self.run_selection(text,'The recorded variable F is supplied.','1.1');self.assertEqual(m['anchor_method'],'EXACT_COMPLETE_EXCERPT');self.assertNotIn('variable f',body)

 def test_qualified_local_reference_keeps_its_children(self):
  text='I2.1 A requirement refers to I2.2.\nI2.2 Referenced parent.\nI2.2.1 Referenced child obligation.\nI2.3 Other material.\n';body,m=self.run_selection(text,'A requirement refers to I2.2.','I2.1');self.assertIn('Referenced child obligation.',body);self.assertNotIn('Other material.',body)
 def test_explicit_other_ur_is_not_a_local_substitution(self):
  text='I2.1 A requirement refers to UR I1.1.6.\nI1.1.6 Unverified other-edition material.\n';body,m=self.run_selection(text,'A requirement refers to UR I1.1.6.','I2.1');self.assertNotIn('Unverified other-edition material.',body);self.assertTrue(any(r['kind']=='CROSS_DOCUMENT_REFERENCE' for r in m['unresolved_references']))

 def test_typography_anchor_does_not_match_a_longer_word_prefix(self):
  text='A rule mentions recordkeeping.\nOther retained material.\n';body,m=self.run_selection(text,'A rule mentions record.','UNKNOWN');self.assertEqual(body,text);self.assertIsNotNone(m['fallback'])
 def test_typography_anchor_does_not_drop_a_continuing_condition(self):
  text='ships shall record the declaration when the condition applies;\nOther retained material.\n';body,m=self.run_selection(text,'Ships shall record the declaration.','UNKNOWN');self.assertEqual(body,text);self.assertIsNotNone(m['fallback'])
