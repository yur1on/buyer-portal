import json
from pathlib import Path
from django.conf import settings
SOURCE=settings.BASE_DIR/'materials'/'order.json'
def load_order():
    data=json.loads(SOURCE.read_text(encoding='utf-8'))
    for item in data['items']:
        price=item['unitPriceKopecks']
        item['calculatedKopecks']=item['quantity']*price if price is not None else None
        if price is not None and item['lineTotalKopecks']!=item['calculatedKopecks']:
            raise ValueError('Line total mismatch')
    data['calculatedTotalKopecks']=sum(x['calculatedKopecks'] or 0 for x in data['items'])
    if data['calculatedTotalKopecks']!=data['totalKopecks']: raise ValueError('Order total mismatch')
    return data
def money(kopecks):
    if kopecks is None:return 'Уточняется'
    rub, kop=divmod(kopecks,100)
    return f'{rub:,}'.replace(',', ' ')+(f',{kop:02d}' if kop else '')+' ₽'
