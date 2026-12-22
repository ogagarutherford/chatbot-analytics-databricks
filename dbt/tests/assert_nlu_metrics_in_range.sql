-- Precision, recall and F1 must be between 0 and 1, and the interval must contain the recall estimate.
select intent
from {{ ref('mart_nlu_intent_metrics') }}
where precision not between 0 and 1
   or recall not between 0 and 1
   or f1 not between 0 and 1
   or recall < recall_ci_low - 0.001
   or recall > recall_ci_high + 0.001
