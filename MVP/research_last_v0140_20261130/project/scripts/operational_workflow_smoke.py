"""One bounded live routing test, no automatic regulatory evaluation or rerun."""
import sys
import iterative_smoke as lifecycle
lifecycle.AUDIT='outputs/audits/20261127_REVIEWER_INTERFACE_OPERATIONAL_PLAIN_FEEDBACK_V1'
lifecycle.REQUIREMENTS=['I2-041']
lifecycle.REASONS['I2-041']='Approved existing source/schema/scope/evaluation readiness; nonlinear numerical inequality and quantity-owner paths. Operational routing smoke only, no benchmark evaluation requested. No old candidate, diagnostics or expected answers enter model requests.'
if __name__=='__main__':
 if sys.argv[1:2]==['launch'] and not any(x=='--max-candidates' or x.startswith('--max-candidates=') for x in sys.argv):sys.argv+=['--max-candidates','3']
 lifecycle.main()
