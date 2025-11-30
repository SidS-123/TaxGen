"""Centralized probability configuration for generator sparsity controls.

Adjust values here to tune how often generators produce non-zero records.
"""

PROBS = {
    'form_8938': {
        'trigger_with_foreign': 0.40,
        'trigger_base': 0.08,
        'small_placeholder_prob': 0.25,
    },
    'form_8621': {
        'scan_threshold': 10000.0,
        'fabricate_candidate_prob': 0.12,
    },
    'fbar_114': {
        'fabricate_small_account_prob': 0.10,
    },
    'form_8891_8901': {
        'trust_dist_prob': 0.60,
        'retirement_contrib_prob': 0.35,
        'fabricate_small_dist_prob': 0.15,
    },
    'form_982': {
        'fabricate_cancelled_prob': 0.12,
    },
    'form_2106': {
        'non_employee_skip_prob': 0.60,
        'unreimbursed_prob': 0.6,
        'mileage_prob': 0.5,
        'other_prob': 0.4,
    },
    'form_8885': {
        'retiree_prob': 0.5,
        'non_retiree_prob': 0.12,
    },
    'form_4852': {
        'fabricate_wages_prob': 0.15,
    },
    'form_4868': {
        'fabricate_extension_prob': 0.10,
    },
    'form_9465': {
        'fabricate_installment_prob': 0.12,
    },
    'form_8379': {
        'fabricate_refund_prob': 0.10,
    },
    'form_4506t': {
        'fabricate_request_prob': 0.12,
    },
    'form_843': {
        'fabricate_tax_paid_prob': 0.10,
    },
}
