from pathlib import Path
from django.test import SimpleTestCase
from django.conf import settings
from .services import load_order
from .scenarios import SCENARIOS
class OrderTests(SimpleTestCase):
 def test_data_and_money(self):
  o=load_order(); items=o['items']; self.assertEqual(len(items),10); self.assertEqual(sum(x['status']=='matched' for x in items),9); self.assertEqual(sum(x['status']=='pending' for x in items),1); self.assertEqual(o['calculatedTotalKopecks'],13178600)
  for x in items:
   if x['unitPriceKopecks'] is None:self.assertIsNone(x['calculatedKopecks'])
   else:self.assertEqual(x['calculatedKopecks'],x['quantity']*x['unitPriceKopecks'])
 def test_pages(self):
  self.assertEqual(self.client.get('/').status_code,200); self.assertEqual(self.client.get('/health/').status_code,200)
  for key in SCENARIOS:self.assertEqual(self.client.get('/?scenario='+key).status_code,200)
  self.assertContains(self.client.get('/?scenario=bogus'),'Подбираем товары')
  self.assertContains(self.client.get('/products/'),'Тройник DN160/110 45°'); self.assertContains(self.client.get('/products/'),'Уточняется')
 def test_independent_statuses(self):
  self.assertEqual(SCENARIOS['approved'][4],SCENARIOS['paid'][4]); self.assertNotEqual(SCENARIOS['approved'][3],SCENARIOS['paid'][3])
 def test_pdf(self):
  r=self.client.get('/invoice/'); self.assertEqual(r.status_code,200); self.assertIn('attachment',r['Content-Disposition']); self.assertEqual(b''.join(r.streaming_content),(settings.BASE_DIR/'materials'/'invoice-demo.pdf').read_bytes())

class SectionTests(SimpleTestCase):
 def test_routes_and_scenario_links(self):
  for path in ('/','/products/','/documents/','/buyer/'):
   response=self.client.get(path+'?scenario=paid')
   self.assertEqual(response.status_code,200)
   self.assertContains(response,'href="/products/?scenario=paid"')
   self.assertContains(response,'href="/documents/?scenario=paid"')
   self.assertContains(response,'href="/buyer/?scenario=paid"')
   self.assertContains(response,'href="/?scenario=paid"')
   self.assertContains(response,'aria-current="page"')
 def test_overview_and_products(self):
  self.assertEqual(self.client.get('/').content.count(b'data-status='),10)
  self.assertEqual(self.client.get('/products/').content.count(b'data-status='),10)
  self.assertContains(self.client.get('/products/'),'product-search')
 def test_document_availability(self):
  self.assertContains(self.client.get('/documents/?scenario=matching'),'Просмотреть PDF')
  self.assertNotContains(self.client.get('/documents/?scenario=received'),'Просмотреть PDF')
  self.assertEqual(self.client.get('/invoice/view/?scenario=received').status_code,404)
  self.assertEqual(self.client.get('/invoice/view/?scenario=approved').status_code,200)
 def test_buyer_fields(self):
  response=self.client.get('/buyer/')
  self.assertContains(response,'0000000000')
  self.assertContains(response,'data-copy-all')

class ScenarioConsistencyTests(SimpleTestCase):
 def test_invoice_availability_for_every_scenario(self):
  available={'matching','offer_ready','approved','payment_pending','paid','completed'}
  for scenario in SCENARIOS:
   with self.subTest(scenario=scenario):
    expected=scenario in available
    for path in ('/','/documents/'):
     response=self.client.get(path+'?scenario='+scenario)
     self.assertEqual('href="/invoice/?scenario='+scenario+'"' in response.content.decode(),expected)
    self.assertEqual(self.client.get('/invoice/?scenario='+scenario).status_code,200 if expected else 404)
 def test_excluded_item_has_no_pending_values(self):
  for scenario in ('offer_ready','approved','payment_pending','paid','completed'):
   html=self.client.get('/products/?scenario='+scenario).content.decode()
   row=html.split('Тройник DN160/110 45°',1)[1].split('</tr>',1)[0]
   self.assertIn('Не включена в предложение',row)
   self.assertNotIn('Уточняется',row)
  self.assertContains(self.client.get('/products/?scenario=matching'),'Предложение уточняется')

class FinalAuditTests(SimpleTestCase):
 def test_csv_matches_json_positions(self):
  import csv
  from .services import SOURCE
  rows=list(csv.DictReader((SOURCE.parent/'positions.csv').open(encoding='utf-8-sig',newline='')))
  items=load_order()['items']
  self.assertEqual(len(rows),len(items))
  for row,item in zip(rows,items):
   for field,value in row.items():
    self.assertEqual(value,'' if item[field] is None else str(item[field]),field)
 def test_all_scenarios_on_all_sections(self):
  from .views import order_context
  for key in SCENARIOS:
   for section,path in (('detail','/'),('products','/products/'),('documents','/documents/'),('buyer','/buyer/')):
    with self.subTest(key=key,path=path):
     response=self.client.get(path+'?scenario='+key)
     self.assertEqual(response.status_code,200)
     self.assertEqual(response.context['key'],key)
     self.assertEqual(response.context['order']['calculatedTotalKopecks'],13178600)
     self.assertEqual(response.context['payment'],{'unpaid':'Не оплачено','pending':'Ожидает подтверждения','paid':'Оплачено'}[SCENARIOS[key][3]])
 def test_received_and_completed_consistency(self):
  received=self.client.get('/?scenario=received')
  self.assertEqual(received.context['matched_count'],0)
  self.assertEqual(received.context['pending_count'],10)
  self.assertContains(received,'Подбор не начат')
  self.assertContains(received,'Стоимость уточняется')
  completed=self.client.get('/?scenario=completed')
  self.assertContains(completed,'9 из 10 позиций включены в предложение')
 def test_pdf_view_is_original(self):
  original=(settings.BASE_DIR/'materials'/'invoice-demo.pdf').read_bytes()
  for key in ('matching','offer_ready','approved','payment_pending','paid','completed'):
   with self.subTest(key=key):
    response=self.client.get('/invoice/view/?scenario='+key)
    self.assertEqual(response.status_code,200)
    self.assertNotIn('attachment',response.get('Content-Disposition',''))
    self.assertEqual(b''.join(response.streaming_content),original)
 def test_bad_routes_and_scenario(self):
  self.assertEqual(self.client.get('/missing/').status_code,404)
  self.assertEqual(self.client.get('/invoice/view/?scenario=cancelled').status_code,404)
  self.assertEqual(self.client.get('/invoice/?scenario=received').status_code,404)
  self.assertEqual(self.client.get('/products/?scenario=invalid').context['key'],'matching')
