"""Preselected nonlinear numerical requirement; unchanged iterative engine.
Default live candidate limit two. No forced defects, revisions or approval.
"""
import sys
import iterative_smoke as lifecycle
lifecycle.AUDIT='outputs/audits/20261127_ITERATIVE_DIAGNOSTIC_N2_PLAIN_FEEDBACK_V1'
lifecycle.REQUIREMENTS=['I2-041']
lifecycle.REASONS['I2-041']='Approved source/schema/scope and frozen evaluation available; a nonlinear numerical inequality involving multiple quantities, units and an owner-relative component path. Exposed development; no saved candidate, diagnosis or evaluation answer enters inference.'
if __name__=='__main__':
 if sys.argv[1:2]==['launch'] and not any(x=='--max-candidates' or x.startswith('--max-candidates=') for x in sys.argv):sys.argv+=['--max-candidates','2']
 lifecycle.main()
