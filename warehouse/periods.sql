select ym, state, extract(year from day)::int*12+extract(month from day)::int idx,
count(*) n,sum(late) late,sum(gmv) gmv,sum(freight) freight,sum(paid) paid,
count(rating) reviewed,sum(rating) stars,count(transit_days) valid,sum(transit_days) transit,sum(dispatch_days) dispatch,sum(abs(delay)) err
from ob_mart.delivered group by 1,2,3 order by 1,2
