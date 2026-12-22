-- The confusion matrix must account for every labelled conversation exactly once.
select sum(conversations) as total
from {{ ref('mart_nlu_confusion') }}
having sum(conversations) <> 3000
