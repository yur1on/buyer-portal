from django.http import FileResponse, Http404
from django.shortcuts import render
from django.conf import settings
from .services import load_order,money
from .scenarios import SCENARIOS,STEPS,PAYMENTS

INVOICE_PATH=settings.BASE_DIR/'materials'/'invoice-demo.pdf'

def order_context(request,section):
    key=request.GET.get('scenario','matching')
    if key not in SCENARIOS:key='matching'
    order=load_order()
    title,description,action,payment,step=SCENARIOS[key]
    for item in order['items']:
        item['display_status']='Подбор не начат' if key=='received' else ('Исключена' if item['status']=='pending' and step>=2 else ('Ожидает подбора' if item['status']=='pending' else 'Подобрана'))
        item['filter_status']='pending' if key=='received' or item['status']=='pending' else 'matched'
        item['price']='—' if item['status']=='pending' and step>=2 else money(item['unitPriceKopecks'])
        item['total']='—' if item['status']=='pending' and step>=2 else money(item['calculatedKopecks'])
        item['eta']=item['shippingEta'].replace('2-3','2–3').replace('5-7','5–7') if item['shippingEta'] else ('—' if step>=2 else 'Уточняется')
    order['rows']=order['items']
    matched_count=0 if key=='received' else sum(item['status']=='matched' for item in order['items'])
    total_count=len(order['items'])
    pending_count=total_count-matched_count
    progress_percent=round(matched_count*100/total_count) if total_count else 0
    next_step=STEPS[step+1] if 0 <= step < len(STEPS)-1 else None
    breadcrumb={'detail':f'Заявка №{order["number"]}','products':'Товарные позиции','documents':'Документы','buyer':'Реквизиты покупателя'}[section]
    return {'order':order,'key':key,'title':title,'description':description,'action':action,'payment':PAYMENTS[payment],'step':step,'steps':list(enumerate(STEPS)),'scenarios':[(k,v[0] if k not in ('payment_pending','paid') else ('Оплата ожидает подтверждения' if k=='payment_pending' else 'Счёт оплачен')) for k,v in SCENARIOS.items()],'total':'Уточняется' if key=='received' else money(order['calculatedTotalKopecks']),'invoice_size':round(INVOICE_PATH.stat().st_size/1024),'matched_count':matched_count,'pending_count':pending_count,'total_count':total_count,'progress_percent':progress_percent,'next_step':next_step,'show_offer':key!='received','show_invoice':key not in ('received','cancelled'),'section':section,'breadcrumb':breadcrumb,'request_path':request.path}

def detail(request):return render(request,'orders/detail.html',order_context(request,'detail'))
def products(request):return render(request,'orders/products.html',order_context(request,'products'))
def documents(request):return render(request,'orders/documents.html',order_context(request,'documents'))
def buyer(request):return render(request,'orders/buyer.html',order_context(request,'buyer'))
def invoice(request):
    if not order_context(request,'documents')['show_invoice']:raise Http404
    return FileResponse(open(INVOICE_PATH,'rb'),as_attachment=True,filename='invoice-demo.pdf',content_type='application/pdf')
def invoice_view(request):
    if not order_context(request,'documents')['show_invoice']:raise Http404
    return FileResponse(open(INVOICE_PATH,'rb'),content_type='application/pdf')
