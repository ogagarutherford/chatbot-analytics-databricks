select
    bot_version,
    release_date,
    markets,
    release_notes
from {{ source('silver', 'bot_releases') }}
