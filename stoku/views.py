# from asyncio.windows_events import NULL
# from email.policy import default


import traceback
from xml.dom.expatbuilder import makeBuilder
from django.shortcuts import render

import json
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User, auth
from business import settings
from management.models import HudumaNyingine, Notifications,ainaBibi,ainaMama,Kata,Mitaa,Wilaya,Zones,Mikoa,wateja_active,productionList,now_categ,now_group,bidhaaA_edit,stokAdjustment,bidhaa_edit,stockAdjst_confirm, UserExtend,Kanda,bei_za_bidhaa,user_Interprise,ColorChange,SizeChange,staff_akaunt_permissions,wateja,customer_Interprise,receive,receiveList,transferList,received_confirm,transfered_size,received_size,transfered_color,received_color,transfer,sizes,mauzoList,Interprise,bidhaa_sifa,key_sifa,picha_yenyewe,productChangeRecord,InterprisePermissions,PaymentAkaunts,toaCash,wekaCash,mahitaji,bidhaa_aina,makampuni,bidhaa,wasambazaji,manunuzi,manunuziList,matumizi,rekodiMatumizi,bidhaa_stoku,color_produ,produ_colored,picha_bidhaa,produ_size,grouped_item,grouped_item_member,grouped_item_reconciliation,stock_side,stock_row,stock_column,stock_item_place
from stoku.customer_branch_utils import customers_for_branch_list, sync_customer_branches
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse
from django.db.models import F,FloatField
from django.db import transaction
from django.core import paginator, serializers
from django.db.models import Q
from storages.backends.gcloud import GoogleCloudStorage
from django.core.files.storage import default_storage 
# from datetime import datetime
from django.utils import timezone
timezone.now()

from datetime import date,timedelta,timezone

import random
import time  
import pytz
import datetime
import re
import unicodedata
from decimal import Decimal, InvalidOperation
from django.db.models import Sum, Max
from django.forms.models import model_to_dict
import os

from django.core.paginator import Paginator,EmptyPage
from django.core.cache import cache
# Create your views here.


from accaunts.notification_hub import apply_record_admin_flag, exclude_pending_receive_info, is_shop_admin
from stoku.stock_consume import add_bidhaa_qty, consume_bidhaa_qty, stock_out_error, stock_short_messages
from accaunts.todos import Todos,updateOrder,shift_operation_block_payload
from .item_excel import (
    bulk_import_items,
    bulk_import_groups,
    build_ai_items_format_prompt,
    build_items_xlsx_bytes,
    extract_import_bundle,
    fetch_export_rows,
    group_import_rows,
    parse_uploaded_xlsx,
)
from .merge_taxonomy import _id_list, merge_categories, merge_groups
from .item_classify import (
    apply_classify_rows,
    build_ai_classify_prompt,
    build_classify_xlsx_bytes,
    fetch_classify_rows,
    parse_classify_xlsx,
    workbook_is_classify,
)
from .grouped_items_utils import (
    should_reduce_stock_for_mauzolist,
    get_grouped_items_for_duka,
    create_reconciliation_from_sales,
    approve_grouped_item_reconciliation,
    get_grouped_item_members,
    build_grouped_member_bidhaa_map,
)
# Create your views here.

def todoFunct(request):
  usr = Todos(request)
  return usr.todoF()

def _qty_unit_display(base_qty, bidhaa):
    try:
        qty = float(base_qty or 0)
    except (TypeError, ValueError):
        qty = 0.0
    units = [(getattr(bidhaa, 'vipimo', None) or '', 1.0)]
    jum = float(getattr(bidhaa, 'idadi_jum', None) or 1)
    if jum > 1:
        units.append((getattr(bidhaa, 'vipimo_jum', None) or '', jum))
    chosen = units[0]
    for name, uq in units:
        if uq > 0 and abs((qty / uq) - round(qty / uq)) < 1e-6 and uq >= chosen[1]:
            chosen = (name, uq)
    shown = qty / chosen[1] if chosen[1] else qty
    return f"{shown:.2f}", chosen[0]


def transfer_receive_item_rows(receives):
    stocks = bidhaa_stoku.objects.filter(
        uhamisho__receive__in=receives
    ).select_related('bidhaa', 'uhamisho', 'uhamisho__receive')
    colors = produ_colored.objects.filter(
        bidhaa__uhamisho__receive__in=receives
    ).select_related('color', 'received', 'bidhaa')
    sizes = produ_size.objects.filter(
        bidhaa__uhamisho__receive__in=receives
    ).select_related('sized', 'received', 'bidhaa', 'sized__color')

    colors_by_itm = {}
    for c in colors:
        colors_by_itm.setdefault(c.bidhaa_id, []).append(c)
    sizes_by_color = {}
    for s in sizes:
        color_id = s.sized.color_id if s.sized else None
        sizes_by_color.setdefault((s.bidhaa_id, color_id), []).append(s)

    items_by_rcv = {}
    for li in stocks:
        rcv_id = li.uhamisho.receive_id if li.uhamisho else None
        if not rcv_id:
            continue
        name = li.bidhaa.bidhaa_jina if li.bidhaa else ''
        cols = colors_by_itm.get(li.id, [])
        rows = []
        if not cols:
            base = li.uhamisho.qty if li.uhamisho else li.idadi
            qty_s, unit = _qty_unit_display(base, li.bidhaa)
            rows.append({'name': name, 'unit': unit, 'qty': qty_s, 'color': '', 'size': ''})
        else:
            for col in cols:
                szs = sizes_by_color.get((li.id, col.color_id), [])
                color_name = col.color.color_name if col.color else ''
                if not szs:
                    base = col.received.qty if col.received else col.idadi
                    qty_s, unit = _qty_unit_display(base, li.bidhaa)
                    rows.append({'name': name, 'unit': unit, 'qty': qty_s, 'color': color_name, 'size': ''})
                else:
                    for sz in szs:
                        base = sz.received.qty if sz.received else sz.idadi
                        qty_s, unit = _qty_unit_display(base, li.bidhaa)
                        size_name = sz.sized.size if sz.sized else ''
                        rows.append({'name': name, 'unit': unit, 'qty': qty_s, 'color': color_name, 'size': size_name})
        items_by_rcv.setdefault(rcv_id, []).extend(rows)
    return items_by_rcv

@login_required(login_url='login')
def getItems(request):
    try:
        todo = todoFunct(request)
        intpn = todo['cheo']
        intp = intpn.Interprise
        itmI= bidhaa_stoku.objects.filter(Q(idadi__gt=0)|Q(inapacha=False)|Q(produced__notsure=True),Interprise__owner=intp.owner.id).annotate(
                complete=F('produced__production__production__complete'),
                notsure=F('produced__notsure'),
                pr=F('produced__production__production__id'),
                st=F('Interprise'),stName=F('Interprise__name'),
                group_name=F('bidhaa__bidhaa_aina__mahi__mahitaji'),
                group=F('bidhaa__bidhaa_aina__mahi__id'),
                kampuni=F('bidhaa__kampuni__id'),
                aina=F('bidhaa__bidhaa_aina__id'),
                namba=F('bidhaa__namba'),
                material=F('bidhaa__material'),
                curenci=F('Interprise__currencii'),
                vat=F('Interprise__vatper'),
                vat_allow=F('Interprise__vat_allow'),
                user_sup=F('msambaji__where'),

                group_aina = F('bidhaa__bidhaa_aina__mahi__aina'),

                puCode=F('manunuzi__manunuzi__code'),
                TransCode=F('uhamisho__receive__transfer__code'),
                RCFrom=F('uhamisho__receive__transfer__Interprise__name'),
                ProdCode=F('produced__production__code'),
                addCode=F('ongezwa__code'),
            
                brand=F('bidhaa__kampuni_id__kampuni_jina'),
                ainaN=F('bidhaa__bidhaa_aina__aina'),
                vendor=F('msambaji_id__jina'),
                bidhaaN=F('bidhaa__bidhaa_jina'),
                maelezo=F('bidhaa__maelezo'),
                brandId=F('bidhaa__kampuni'),
            
                taxInclusive=F('bidhaa__saletaxInluded'),
                putaxInclusive=F('bidhaa__purchtaxInluded'),
                itmChangeDate=F('bidhaa__change_date'),
                vipimo=F('bidhaa__vipimo'),
                uwiano=F('bidhaa__idadi_jum'),
                vipimoJum=F('bidhaa__vipimo_jum'),
                colorAttr=F('bidhaa__colorAttr'),
                )


        itms = itmI.values().order_by("-pk")    

        products = list(itms.filter(st=intp.id))
        grouped_members_map = build_grouped_member_bidhaa_map(intp.id)

        produced = itmI.filter(produced__production__production__Interprise=intp.id)
        custom = customers_for_branch_list(intpn, branch_id=intp.id)

        produced_cost = []
        if produced.exists():
            for li in produced:
                        itm_cost = 0
                    
                        pdcd = bidhaa_stoku.objects.filter(produced__production__production=li.produced.production.production.id)
                        
                        # prices sum for all produced on this produced
                        prices_sum = pdcd.annotate(idd=F('produced__qty')).aggregate(sum=Sum(F('Bei_kuuza')*F('idd')))['sum']

                        # cost of items used for production.....
                        mat_cost = productChangeRecord.objects.filter(adjst__production=li.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                        
                        #Other expenses .........................//
                        exp = toaCash.objects.filter(produxn__produxn=li.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                        
                        prod_sumu = float(mat_cost)

                        if exp:
                            prod_sumu += float(exp)  

                        if prices_sum > 0:
                            prc = li.Bei_kuuza * li.produced.qty
                            pr_ratio = prc/prices_sum
                            prQty = float(li.produced.qty)
                            if prQty == 0 :
                                itm_cost = 0
                            else:    
                                itm_cost = (float(pr_ratio) * float(prod_sumu)  ) / float(li.produced.qty)
                            
                        else:
                            qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                            if qtysm == 0:
                                qtysm = len(pdcd)
                            itm_cost = float(prod_sumu)/float(qtysm)


                        
                        produced_cost.append({
                            'id':li.id,
                            'cost':itm_cost,
                            'idadi':li.idadi,
                            'qty':li.produced.qty,
                            'pr':li.produced.production.production.id,
                            'code':li.produced.production.production.code,
                            'sales':li.Bei_kuuza,
                            'material':li.bidhaa.material,
                            'bidhaa':li.bidhaa.id,
                            'Aina': li.bidhaa.bidhaa_aina_id,
                            'kundi': li.bidhaa.bidhaa_aina.mahi_id if li.bidhaa.bidhaa_aina else None,
                            'brand':li.bidhaa.kampuni.id
                        })
        bidhaaRangi = list(produ_colored.objects.select_related('color_produ,bidhaa_stoku').filter(Interprise=intp,color__colored=True).exclude(bidhaa__inapacha=True,idadi=0).values('id','bidhaa','color','idadi','color__nick_name','color__color_code','color__color_name','color__colored','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__colorAttr'))  
        sized=list(produ_size.objects.select_related('sizes').filter(Interprise=intp).exclude(bidhaa__inapacha=True,idadi=0).values('id','sized__color','sized__size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))
        itemImg=[]
    
        pics = picha_bidhaa.objects.filter(picha__owner= intp.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
        if pics.exists():
            for im in pics:
                itemImg.append({
                    'picha__picha':im.picha.picha.url,
                    'picha':im.picha.id,
                    'id':im.id,
                    'color_produ':im.rangi,
                    'bidhaa':im.bidhaa.id

                }) 


        ImgSiZe = picha_yenyewe.objects.filter(owner= intpn.admin).aggregate(Sum('pic_size'))
        data = dict()
    
    
        data['wateja']=custom
        data['prdxnCost']=produced_cost
        data["products"]=products
        data['grouped_members_map'] = grouped_members_map
        data['bidhaa_Rangi']=bidhaaRangi
        data['sized']=sized  
        data['img']=itemImg
        # data['Imgsize']=ImgSiZe
            
        return JsonResponse(data)
    except Exception as e:
        traceback.print_exc()
        return JsonResponse({'error': 'An error occurred while fetching items.'}, status=500)


@login_required(login_url='login')
def posBarcodeLookup(request):
    """Lookup POS item row(s) by barcode (sirio) for scanner workflows."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'items': []})
    try:
        from .pos_utils import lookup_pos_items_by_barcode

        todo = todoFunct(request)
        intp = todo['cheo'].Interprise
        code = (request.POST.get('code') or '').strip()
        if not code:
            return JsonResponse({
                'success': False,
                'items': [],
                'message_swa': 'Barcode haipo',
                'message_eng': 'Missing barcode',
            })

        items = lookup_pos_items_by_barcode(intp, code)
        return JsonResponse({
            'success': bool(items),
            'items': items,
            'message_swa': 'Imepatikana' if items else 'Barcode haijapatikana',
            'message_eng': 'Found' if items else 'Barcode not found',
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False, 'items': []}, status=500)


@login_required(login_url='login')
def getPosCatalog(request):
    """Lightweight POS item list (no full getItems dump)."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'items': []})
    try:
        from .pos_utils import fetch_pos_catalog

        todo = todoFunct(request)
        intp = todo['cheo'].Interprise
        is_service = bool(int(request.POST.get('s') or 0))
        try:
            offset = max(0, int(request.POST.get('offset') or 0))
        except (TypeError, ValueError):
            offset = 0
        try:
            limit = int(request.POST.get('limit') or 20)
        except (TypeError, ValueError):
            limit = 20
        limit = max(1, min(limit, 100))
        data = fetch_pos_catalog(intp, is_service=is_service, offset=offset, limit=limit)
        data['success'] = True
        return JsonResponse(data)
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False, 'items': []}, status=500)


@login_required(login_url='login')
def OutStock(request):
    todo = todoFunct(request)
    intpn = todo['cheo']
    intp = intpn.Interprise    
    itmI= bidhaa_stoku.objects.filter(Q(idadi__gt=0)|Q(inapacha=False)|Q(produced__notsure=True),Interprise__owner=intp.owner.id).annotate(
        complete=F('produced__production__production__complete'),
        notsure=F('produced__notsure'),pr=F('produced__production__production__id'),
        st=F('Interprise'),stName=F('Interprise__name'),
        group_name=F('bidhaa__bidhaa_aina__mahi__mahitaji'),
        group=F('bidhaa__bidhaa_aina__mahi__id'),
        kampuni=F('bidhaa__kampuni__id'),
        aina=F('bidhaa__bidhaa_aina__id'),
        namba=F('bidhaa__namba'),
        material=F('bidhaa__material'),
        curenci=F('Interprise__currencii'),
        vat=F('Interprise__vatper'),
        vat_allow=F('Interprise__vat_allow'),
        user_sup=F('msambaji__where'),
        brand=F('bidhaa__kampuni_id__kampuni_jina'),

        ainaN=F('bidhaa__bidhaa_aina__aina'),
        vendor=F('msambaji_id__jina'),
        bidhaaN=F('bidhaa__bidhaa_jina'),
        maelezo=F('bidhaa__maelezo'),
        brandId=F('bidhaa__kampuni'),

        puCode=F('manunuzi__manunuzi__code'),
        TransCode=F('uhamisho__receive__transfer__code'),
        ProdCode=F('produced__production__code'),
        addCode=F('ongezwa__code'),

        RCFrom=F('uhamisho__receive__transfer__Interprise__name'),    
        taxInclusive=F('bidhaa__saletaxInluded'),
        putaxInclusive=F('bidhaa__purchtaxInluded'),
        itmChangeDate=F('bidhaa__change_date'),
        vipimo=F('bidhaa__vipimo'),
        uwiano=F('bidhaa__idadi_jum'),
        vipimoJum=F('bidhaa__vipimo_jum')
        )
    itms = itmI.values().order_by("-pk")
        
    stokuyanje =  list(itms.exclude(st=intp.id))
    StokubidhaaRangi =list(color_produ.objects.filter(bidhaa__owner=intp.owner.user,colored=True).annotate(prod=F('bidhaa')).values('id','prod','bidhaa','color_code','color_name','nick_name','colored','bidhaa__colorAttr').order_by("pk"))  
   
    itemImg=[]
   
    pics = picha_bidhaa.objects.filter(picha__owner= intp.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
    if pics.exists():
        for im in pics:
            itemImg.append({
                'picha__picha':im.picha.picha.url,
                'picha':im.picha.id,
                'id':im.id,
                'color_produ':im.rangi,
                'bidhaa':im.bidhaa.id

            })   
        
          
    Stokusized=list(sizes.objects.filter(color__bidhaa__owner=intp.owner.user).annotate(colr=F('color')).values('size','colr','id').order_by("pk"))

    data = dict()
    data['stoku_nje']=stokuyanje
    data['stokuRangi']=StokubidhaaRangi
    data['img']=itemImg
    data['stokuSize']=Stokusized
    data['Imgsize'] = []
    return JsonResponse(data)

@login_required(login_url='login')
def getItemsAll(request):
    todo = todoFunct(request)
    intpn = todo['cheo']
    intp = intpn.Interprise
    itmI= bidhaa_stoku.objects.filter(Q(idadi__gt=0)|Q(inapacha=False)|Q(produced__notsure=True),Interprise__owner=intp.owner.id).annotate(
        complete=F('produced__production__production__complete'),
        notsure=F('produced__notsure'),
        pr=F('produced__production__production__id'),
        st=F('Interprise'),stName=F('Interprise__name'),
        group_name=F('bidhaa__bidhaa_aina__mahi__mahitaji'),
        group=F('bidhaa__bidhaa_aina__mahi__id'),
        kampuni=F('bidhaa__kampuni__id'),
        aina=F('bidhaa__bidhaa_aina__id'),
        namba=F('bidhaa__namba'),
        material=F('bidhaa__material'),
        curenci=F('Interprise__currencii'),
        vat=F('Interprise__vatper'),
        vat_allow=F('Interprise__vat_allow'),
        user_sup=F('msambaji__where'),

        group_aina = F('bidhaa__bidhaa_aina__mahi__aina'),

        brand=F('bidhaa__kampuni_id__kampuni_jina'),
        ainaN=F('bidhaa__bidhaa_aina__aina'),
        vendor=F('msambaji_id__jina'),
        bidhaaN=F('bidhaa__bidhaa_jina'),
        maelezo=F('bidhaa__maelezo'),
        brandId=F('bidhaa__kampuni'),

        puCode=F('manunuzi__manunuzi__code'),
        TransCode=F('uhamisho__receive__transfer__code'),
        ProdCode=F('produced__production__code'),
        addCode=F('ongezwa__code'),
        RCFrom=F('uhamisho__receive__transfer__Interprise__name'),
    
        taxInclusive=F('bidhaa__saletaxInluded'),
        putaxInclusive=F('bidhaa__purchtaxInluded'),
        itmChangeDate=F('bidhaa__change_date'),
        vipimo=F('bidhaa__vipimo'),
        uwiano=F('bidhaa__idadi_jum'),
        vipimoJum=F('bidhaa__vipimo_jum'),
        colorAttr=F('bidhaa__colorAttr'),


        
        )

    itms = itmI.values().order_by("-pk")    

    products = list(itms.filter(st=intp.id))
    grouped_members_map = build_grouped_member_bidhaa_map(intp.id)

    produced = itmI.filter(produced__production__production__Interprise=intp.id)
    
    produced_cost = []
    if produced.exists():
        for li in produced:
                    itm_cost = 0
                
                    pdcd = bidhaa_stoku.objects.filter(produced__production__production=li.produced.production.production.id)
                    
                    # prices sum for all produced on this produced
                    prices_sum = pdcd.annotate(idd=F('produced__qty')).aggregate(sum=Sum(F('Bei_kuuza')*F('idd')))['sum']
                    

                   
                    
                    # cost of items used for production.....
                    mat_cost = productChangeRecord.objects.filter(adjst__production=li.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    
                    #Other expenses .........................//
                    exp = toaCash.objects.filter(produxn__produxn=li.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    
                    prod_sumu = float(mat_cost)

                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prc = li.Bei_kuuza * li.produced.qty
                        pr_ratio = prc/prices_sum
                        prQty = float(li.produced.qty)
                        if prQty == 0 :
                            itm_cost = 0
                        else:    
                            itm_cost = (float(pr_ratio) * float(prod_sumu)  ) / float(li.produced.qty)
                          
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        if qtysm == 0:
                            qtysm = len(pdcd)
                        itm_cost = float(prod_sumu)/float(qtysm)


                    
                    produced_cost.append({
                        'id':li.id,
                        'cost':itm_cost,
                        'idadi':li.idadi,
                        'qty':li.produced.qty,
                        'pr':li.produced.production.production.id,
                        'code':li.produced.production.production.code,
                        'sales':li.Bei_kuuza,
                        'material':li.bidhaa.material,
                        'bidhaa':li.bidhaa.id,
                        'Aina': li.bidhaa.bidhaa_aina_id,
                        'kundi': li.bidhaa.bidhaa_aina.mahi_id if li.bidhaa.bidhaa_aina else None,
                        'brand':li.bidhaa.kampuni.id
                    })
    bidhaaRangi = list(produ_colored.objects.select_related('color_produ,bidhaa_stoku').filter(Interprise=intp,color__colored=True).exclude(bidhaa__inapacha=True,idadi=0).values('id','bidhaa','color','idadi','color__nick_name','color__color_code','color__color_name','color__colored','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__colorAttr'))  
    sized=list(produ_size.objects.select_related('sizes').filter(Interprise=intp).exclude(bidhaa__inapacha=True,idadi=0).values('id','sized__color','sized__size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))
    itemImg=[]
   
    pics = picha_bidhaa.objects.filter(picha__owner= intp.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
    if pics.exists():
        for im in pics:
            itemImg.append({
                'picha__picha':im.picha.picha.url,
                'picha':im.picha.id,
                'id':im.id,
                'color_produ':im.rangi,
                'bidhaa':im.bidhaa.id

            })    
   
    ImgSiZe = picha_yenyewe.objects.filter(owner= intpn.admin).aggregate(Sum('pic_size'))
 
  
    aina = list(bidhaa_aina.objects.filter(Interprise__owner=intp.owner.id).annotate(mahitaji=F('mahi__mahitaji')).values().order_by("-pk"))
    mahi = list(mahitaji.objects.filter(Interprise=intp).values().order_by("-pk"))
    kampuni = list(makampuni.objects.filter(Interprise__owner=intp.owner.id).values().order_by("-pk"))
    sambazaji = list(wasambazaji.objects.filter(owner=intp.owner.user.id).values().order_by("-pk"))  
    ainaMam = list(ainaMama.objects.all().annotate(aina_swa=F('aina__jina'),aina_eng=F('aina__name')).values())
    
    data = dict()
    data['prdxnCost']=produced_cost
    data["products"]=products
    data['grouped_members_map'] = grouped_members_map
    data['bidhaa_Rangi']=bidhaaRangi
    data['sized']=sized  
    data['img']=itemImg
    data['Imgsize']=ImgSiZe
    data["aina"]=aina
    data["mahi"]=mahi
    data["kampuni"]=kampuni
    data["sambaza"]=sambazaji   
    data['ainaMama'] = ainaMam    
    return JsonResponse(data)

@login_required(login_url='login')
def getItemsAssociate(request):
    todo = todoFunct(request)
    intpn = todo['cheo']
    if not intpn:
        return JsonResponse({'aina': [], 'mahi': [], 'kampuni': [], 'sambaza': [], 'tumizi': [], 'ainaMama': []})
    intp = intpn.Interprise 
    aina = list(bidhaa_aina.objects.filter(Interprise__owner=intp.owner.id).annotate(mahitaji=F('mahi__mahitaji')).values().order_by("-pk"))
    mahi = list(mahitaji.objects.filter(Interprise=intp).values().order_by("-pk"))
    kampuni = list(makampuni.objects.filter(Interprise=intp).values().order_by("-pk"))
    sambazaji = list(wasambazaji.objects.filter(owner=intp.owner.user.id).values().order_by("-pk"))
    matumiz = list(matumizi.objects.filter(owner=todoFunct(request)['cheo'].admin).values().order_by("-pk"))
    ainaMam = list(ainaMama.objects.all().annotate(aina_swa=F('aina__jina'),aina_eng=F('aina__name')).values())
    
    data = dict()
    data["aina"]=aina
    data["mahi"]=mahi
    data["kampuni"]=kampuni
    data["sambaza"]=sambazaji
    data['tumizi']=matumiz
    data['ainaMama']=ainaMam
    return JsonResponse(data)

@login_required(login_url='login')
def getStokuData(request):
    todo = todoFunct(request)
    
    intpn=todoFunct(request)['cheo']
    intp = intpn.Interprise
    stok = list(InterprisePermissions.objects.select_related('Interprise').filter(user__user=request.user,Allow=True,Interprise__owner=intp.owner).exclude(Interprise=intp.id).values('Interprise','Interprise__name','Interprise__mtaa','Interprise__wilaya','Interprise__mkoa').order_by("-pk"))
    other_stock = list(Interprise.objects.filter(owner=intp.owner.id,Interprise=True).exclude(pk=intp.id).values())
    custom = customers_for_branch_list(intpn, branch_id=intp.id)
    data = dict()
    data['wateja']=custom
    data["stoku"]=stok
    data["other_stock"]=other_stock
    return JsonResponse(data)


@login_required(login_url='login')
def OngezaMahitaji(request):
     if request.method == "POST":
         entp=todoFunct(request)['cheo']
         try:
              if entp.owner or (entp.addproduct and not entp.viewi):  
                name=request.POST.get('mahitaji')
                group=int(request.POST.get('group'))
                edit = int(request.POST.get('edit'))
                val = int(request.POST.get('val'))
                merge_ids = _id_list(request.POST.get('merge_ids'))

                ainamam = ainaMama.objects.get(pk=group)
                
                mahi=mahitaji()
                other_qs = mahitaji.objects.filter(mahitaji__iexact=name,Interprise=entp.Interprise.id).exclude(pk=val)
                if merge_ids:
                    other_qs = other_qs.exclude(pk__in=merge_ids)
                other = other_qs.exists()
                if edit:  
                    mahi = mahitaji.objects.get(pk=val,Interprise=entp.Interprise)    

                mahi.Interprise = entp.Interprise
                mahi.mahitaji = name
                mahi.aina = ainamam

                if other and not edit:
                    data={
                        'success':False,
                        'message_swa':'Tayari kuna kundi la Bidhaa lenye jina kama hili',
                        'message_eng':'The same Parent Category name  exists'
                    }

                elif other and edit:
                    data={
                        'success':False,
                        'message_swa':'Tayari kuna kundi lingine lenye jina kama hili',
                        'message_eng':'Another group with this name already exists'
                    }
                else:
                    mahi.save()    
                    merged = 0
                    if edit and merge_ids:
                        merged = merge_groups(mahi, merge_ids)
                    if merged:
                        data={
                            'success':True,
                            'message_swa': f'Kundi limesasishwa na kundi {merged} limeunganishwa',
                            'message_eng': f'Group updated and {merged} group(s) merged'
                        }
                    else:
                        data={
                            'success':True,
                            'message_swa':'Kundi la bidhaa limeongezwa',
                            'message_eng':'Parent category added successfully'
                        }
                return JsonResponse(data) 

              else:
                 data={

                     'success':False,
                     'message_swa':'Hauna ruhusa ya kuongeza Kundi la bidhaa kwa sasa. Tafadhari wasiliana na uongozi wako',
                     'message_eng':'You have no permission to add parent category please contact the admin'

                 }   
         except:
             data={
                 'success':False,
                    'message_swa':'Kundi la bidhaa halijaongezwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
                    'message_eng':'Parent category was not added please try again '                    

             } 

             return JsonResponse(data)     

     else:

       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def OngezaKampuni(request):
     if request.method == "POST":
         name=request.POST.get('kampuni')
         edit=int(request.POST.get('edit',0))
         val=request.POST.get('val',0)
         entp=todoFunct(request)['cheo']
         try:
             if entp.owner or (entp.addproduct and not entp.viewi):
                kamp=makampuni()
               
                if edit and int(val)>0:
                   findB = makampuni.objects.filter(pk=val,Interprise=entp.Interprise.id)

                   if findB.exists():
                       kamp = findB.last()

                kamp.Interprise = entp.Interprise
                kamp.kampuni_jina = name
                if makampuni.objects.filter(kampuni_jina=name,Interprise=entp.Interprise).exists():
                    data={
                        'success':False,
                        'message_swa':'Tayari kuna chapa yenye jina kama hili',
                        'message_eng':'The same  Brand name  exists'
                    }

                else:
                    kamp.save()    
                    data={
                        'success':True,
                        'message_swa':'Chapa ya bidhaa Imeongezwa',
                        'message_eng':'new Items Brand added successfully'                        
                    }
                return JsonResponse(data)
             else: 
                 data={
                     'success':False,
                     'message_swa':'Hauna ruhusa ya kuongeza Chapa ya bidhaa kwa sasa. Tafadhari wasiliana na uongozi wako',
                     'message_eng':'You have no parmission to add items Brand. Please contact your admin'
                 }  

                 return JsonResponse(data)   

         except:
              data={
                  'success':False,
              } 
              return JsonResponse(data)  
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def futaBrand(request):
     if request.method == "POST":
         
         val=request.POST.get('val',0)
         entp=todoFunct(request)['cheo']
         try:
             if entp.owner or (entp.addproduct and not entp.viewi):
                   data={
                            'success':True,
                            'message_swa':'Chapa ya bidhaa Imeondolewa kikamilifu',
                            'message_eng':'Items Brand removed successfully'                        
                        }               
                   findB = makampuni.objects.filter(pk=val,Interprise=entp.Interprise.id)
                   if findB.exists():
                        itms=bidhaa.objects.filter(kampuni=findB.last().id)
                        
                        if not itms.exists():
                            findB.delete()
                        else:
                            data={
                                'success':False,
                                'message_swa':'Chapa ya bidhaa haikufanikiwa kuondolewa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                                'message_eng':'The oparation was not successfully please try again'
                            }    
                   else:
                       data={
                           'success':False,

                       }  
               

                   return JsonResponse(data)
             else: 
                 data={
                     'success':False,
                     'message_swa':'Hauna ruhusa ya kuongeza kampuni ya bidhaa kwa sasa. Tafadhari wasiliana na uongozi wako',
                     'message_eng':'You have no parmission to add item Company. Please contact your admin'
                 }  

                 return JsonResponse(data)   

         except:
              data={
                  'success':False,
              } 
              return JsonResponse(data)  
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def AddStoku(request):
    todo = todoFunct(request)
    wilaya = Wilaya.objects.all()
    mikoa = Mikoa.objects.all()
    kanda=Zones.objects.all() 
    edit = int(request.GET.get('edit',0))

    duka = todo['duka']
    useri = todo['useri']

    if useri.id is not duka.owner.id:
        edit = 0
    else:
        if edit:
            kata = Kata.objects.filter(wilaya=duka.mtaa.kata.wilaya.id)  
            mitaa = Mitaa.objects.filter(kata=duka.mtaa.kata.id)  
            todo.update({
                'kata':kata,
                'mitaa':mitaa
            })

    todo.update({
        'edit':edit,
        'kanda':kanda,
        'mikoa':mikoa,
        'wilaya':wilaya,
        
    })
    return render(request,'addEnterprise.html',todo)


@login_required(login_url='login')
def usagePlan(request):
    todo = todoFunct(request)
    duka = todo['duka']

    deni = duka.usage + duka.marketing

    todo.update({
        'deni':deni
    })
    return render(request,'usageplan.html',todo)

@login_required(login_url='login')
def lipiaMatumiziNyuma(request):  
  if request.method == "POST":
    try:
      malipo = int(request.POST.get('lipwa'))
      masoko = int(request.POST.get('masoko'))
      todo = todoFunct(request)
      duka = todo['duka'] 
      deni = duka.usage +  duka.marketing
      data = {
        'success':True,
        'msg_swa':'Namna ya Malipo baada ya matumizi imewezeshwa kikamilifu',
        'msg_eng':'Post Payment usage plan has been enabled successfully'
      }
      if (float(duka.Balance) >= float(deni)) and (duka.bill_tobePaid < date.today() or deni == 0 ) and (malipo == 0 or malipo == 5000) and (masoko == 2000 or masoko == 5000 or masoko == 10000):
        duka.usage =   malipo
        duka.marketing =   masoko
        duka.bill_tobePaid = date.today() + timedelta(days=30)
        duka.Balance = float(float(duka.Balance) - float(deni))
        duka.save()
      else:
        data = {
            'success':False,
            'msg_swa':'Kitendo hakikufanikiwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
            'msg_eng':'The  Action was not successfully please try again correctly'
        }   
      return JsonResponse(data)    

    except:
      data = {
        'success':False,
         'msg_swa':'Kitendo hakikufanikiwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
        'msg_eng':'The  Action was not successfully please try again correctly'       
      }  

      return JsonResponse(data)
  else:
    return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def OngezaStoku(request):
     if request.method == "POST":
       try:

                dukajina=request.POST.get('name')
                mtaa = int(request.POST.get('mtaa'))
                makazi = request.POST.get('makazi')
                malipo = int(request.POST.get('malipo'))
                masoko = int(request.POST.get('masoko'))
                slogan = request.POST.get('slogan')
                edit = int(request.POST.get('edit',0))


                kitaa = Mitaa.objects.get(pk=mtaa)

                todo = todoFunct(request)
                duka = todo['duka']



                data={
                            'success':True,
                            'msg_swa':'Umefanikiwa kubadilisha taarifa za Karakana',
                            'msg_eng':'Enterprise Info Changed successfully'
                        }  

                           
                if not bool(edit):
                    if (malipo == 0 or malipo == 5000) and (masoko == 0 or masoko == 2000 or masoko == 5000 or masoko == 10000):
                        uniq_name=dukajina.partition(' ')[0]
                        def uniqName(n):
                            name = ''
                            if n < 10: 
                                name=uniq_name.lower()+'0'+str(n)
                            else:
                                name=uniq_name.lower()+str(n)          
                            if Interprise.objects.filter(Intp_code=name).exists():
                                return uniqName(n+10)
                            else:
                                return name  

                        data={
                                'success':True,
                                'msg_eng':'Umefanikiwa kuongeza tawi jipya la biashasra',
                                'msg_eng':'New branch added successfully'
                            }

                        if not Interprise.objects.filter(name=dukajina).exists():

                            ent = Interprise.objects.create(
                            name = dukajina,
                            slogan = slogan,

                            mtaa = kitaa,
                            owner = duka.owner,
                            Interprise = 1,
                            created = date.today(),
                            countryCode=kitaa.kata.wilaya.mkoa.kanda.nchi.code,
                            jengo = makazi,
                            currencii=kitaa.kata.wilaya.mkoa.kanda.nchi.currencii,
                            Intp_code = uniqName(random.randint(1,10)),
                            bill_tobePaid = date.today() + timedelta(days=60),
                            usage = int(malipo),
                            marketing = int(masoko)

                            )

                            userEntp = Interprise.objects.get(owner__user=request.user,Interprise=False)

                            usrent=user_Interprise()
                            usrent.Interprise = userEntp
                            usrent.save()
                    

                            entp = InterprisePermissions()
                            entp.user = UserExtend.objects.get(user=request.user) 
                            entp.user_entp=usrent
                            entp.owner = True
                            entp.Allow = True
                            entp.discount = True
                            entp.profile = True
                            entp.picDescription = True
                            entp.codeChange = True
                            entp.ProfitView = True
                            entp.Interprise = ent
                            entp.default = False
                            entp.cheo = "Admin"
                            entp.addsupplier = True
                            entp.addproduct = True
                            # entp.addparentCat = True
                            # entp.addaina = True
                            # entp.addKampuni = True           
                            entp.admin = request.user.id

                            payA = PaymentAkaunts()
                            payA.Interprise=ent
                            payA.Akaunt_name = dukajina + ' cash'
                            payA.Amount = 0
                            payA.owner = request.user
                            payA.onesha = True
                            payA.aina = "Cash"
                            payA.addedDate = datetime.datetime.now(tz=timezone.utc)


                            payAp = staff_akaunt_permissions()
                            payAp.Akaunt = payA
                            payAp.user = request.user
                            payAp.Allow = True
                            payAp.owner = True


                        

                            entp.save()
                            payA.save()
                            payAp.save()   
                    else:
                        data = {
                            'success':False
                        }    
                else:
                    if duka.owner.id == todo['useri'].id:
                        duka.name = dukajina    
                        duka.mtaa = kitaa    
                        duka.slogan = slogan    
                        duka.makazi = makazi    
                        duka.save()
                    else:
                        data ={
                            'success':False,
                            'msg_swa':'Hauna ruhusa ya kubadili vielelezo vya biashara/karakana',
                            'msg_eng':'You have no permission to change enterprise details',
                        }
                return JsonResponse (data)  
       except:   


            data={
                    'success':False,
                    'message_swa':'Operation haikufanikiwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
                    'message_eng':'The oparation was not succefully please try again'
                }
           

            return JsonResponse (data)

     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def OngezaAina(request):
     if request.method == "POST":
         name=request.POST.get('aina')
         mahi=request.POST.get('mahi')
         edit=int(request.POST.get('edit'))
         val=int(request.POST.get('value'))
         newP = int(request.POST.get('newP'))
         selPPc = int(request.POST.get('selPPc'))
         newPc=request.POST.get('newPc')

         try:
             todo = todoFunct(request)
             duka = todo['duka']

             ent=todoFunct(request)['cheo']
             if ent.owner or ( ent.addproduct and not ent.viewi) :
                aina=bidhaa_aina()

                Pcateg = mahitaji()
                if not newP:
                     Pcateg = mahitaji.objects.get(pk=mahi)
                else:
                    ainamam = ainaMama.objects.get(pk=selPPc)
                
                    
                    otherPc = mahitaji.objects.filter(mahitaji__icontains=newPc,Interprise=duka.id)
                    if otherPc.exists():
                        Pcateg = otherPc.last()
                    else:  

                        Pcateg.Interprise = duka
                        Pcateg.mahitaji = newPc
                        Pcateg.aina = ainamam
                        Pcateg.save()



                if edit and val>0:
                    aina = bidhaa_aina.objects.get(pk=val,Interprise__owner=duka.owner.id)
                    jina = aina.aina
                    group = aina.mahi
                    
                    
                    if str(jina) != str(name) or str(group.id) != str(mahi):
                        ItmEdit = bidhaaA_edit()
                        ItmEdit.aina = aina
                        
                        ItmEdit.nameEdit = not (str(name)==str(jina))
                        ItmEdit.categEdit = not (str(mahi)==str(group.id))

                        ItmEdit.former_name = jina
                        ItmEdit.current_name = name
                        ItmEdit.former_group = group   

                        if str(aina.id) != str(mahi): 
                            newAina = now_group()   
                            newAina.new_group = Pcateg   
                            newAina.save() 
                            ItmEdit.new_group = newAina   


                        ItmEdit.save()  

                        # Record Notiications for cange initem name and category ......................................//
                        notice = Notifications()
                        notice.Interprise = duka
                        notice.date= datetime.datetime.now(tz=timezone.utc)
                        notice.ItemCatEdit= True
                        notice.ItemCat_map= ItmEdit
                        if duka.owner.user.id == request.user.id:
                            notice.admin_read = True
                        else:
                            notice.Incharge_reade = True
                            
                        notice.Incharge = todoFunct(request)['useri']    
                        notice.save()




                merge_ids = _id_list(request.POST.get('merge_ids'))
                shop = todoFunct(request)['cheo'].Interprise
                name_clash = bidhaa_aina.objects.filter(aina=name, Interprise=shop)
                if edit and val > 0:
                    name_clash = name_clash.exclude(pk=val)
                if merge_ids:
                    name_clash = name_clash.exclude(pk__in=merge_ids)

                aina.Interprise = shop
                aina.aina = name
                aina.mahi = Pcateg
              
                if name_clash.exists():
                    data={
                        'success':False,
                        'swa':'Tayari kuna aina ya bidhaa yenye jina kama hili',
                        'eng':'The same product Category name  exists'
                    }

                else:
                    aina.save()    
                    merged = 0
                    if edit and val > 0 and merge_ids:
                        merged = merge_categories(aina, merge_ids)
                    if merged:
                        data={
                            'success':True,
                            'swa': f'Aina imesasishwa na aina {merged} zimeunganishwa',
                            'eng': f'Category updated and {merged} categor{"y" if merged == 1 else "ies"} merged'
                        }
                    else:
                        data={
                            'success':True,
                            'swa':'Aina ya  bidhaa imeongezwa kikamilifu',
                            'eng':'new Product category added successfully'
                        }
                return JsonResponse(data) 
             else:
                data={
                    'success':False,
                    'swa':'Hauna ruhusa ya kuongeza aina ya bidhaa tafadhari wasiliana na uongozi wako',
                    'eng':'You have no permission to add product category please contact your admin'
                }  

                return JsonResponse(data)
         except:
             data={
                 'success':False,
                 'swa':'Aina ya bidhaa haikufanikiwa kuongezwa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                 'eng':'The oparation was not successfully please try again'
             } 
             return JsonResponse(data)    
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def futaAina(request):
     if request.method == "POST":

         try:
             todo = todoFunct(request)
             duka = todo['duka']
             val=request.POST.get('val',0)
             data={
                        'success':True,
                        'message_swa':'Aina ya  bidhaa imeongezwa kikamilifu',
                        'message_eng':'new Product category added successfully'                    
                    }
             ent=todoFunct(request)['cheo']
             if ent.owner or ( ent.addproduct and not ent.viewi) :
                  ain = bidhaa_aina.objects.filter(pk=val,Interprise=duka.id) 
                  if  ain.exists():
                      itms=bidhaa.objects.filter(bidhaa_aina=ain.last().id)
                      
                      if not itms.exists(): 
                        ain.delete()
                      else:
                          data={
                               'success':False,
                                'message_swa':'Aina ya bidhaa haikufanikiwa kuondolewa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                                'message_eng':'The oparation was not successfully please try again'
                      
                          }  
                  else:
                      data={
                          'success':False,
                          'message_swa':'Aina ya bidhaa haikufanikiwa kuondolewa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                          'message_eng':'The oparation was not successfully please try again'
                      }    
                
 
             else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya kuongeza/kupunguza aina ya bidhaa tafadhari wasiliana na uongozi wako',
                    'message_eng':'You have no permission to add/remove product category please contact your admin'
                }  

             return JsonResponse(data)
         except:
             data={
                 'success':False,
                 'message_swa':'Aina ya bidhaa haikufanikiwa kuongezwa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                 'message_eng':'The oparation was not successfully please try again'
             } 
             return JsonResponse(data)    
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def futaSup(request):
     if request.method == "POST":

         try:
             todo = todoFunct(request)
             duka = todo['duka']
             val=request.POST.get('val',0)
             data={
                        'success':True,
                        'message_swa':'Taarifa za msambazaji zimeongezwa kikamilifu',
                        'message_eng':'Supplier info was added successfully'                    
                    }
             ent=todoFunct(request)['cheo']
             if ent.owner or ( ent.addproduct and not ent.viewi) :
                  sup = wasambazaji.objects.filter(pk=val,owner=duka.owner.user.id) 
                  if  sup.exists():
                      itms=bidhaa_stoku.objects.filter(msambaji=sup.last().id)
                      
                      if not itms.exists(): 
                        sup.delete()
                      else:
                          data={
                               'success':False,
                                'message_swa':'msambazaji hakufanikiwa kuondolewa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                                'message_eng':'The oparation was not successfully please try again'
                      
                          }  
                  else:
                      data={
                          'success':False,
                          'message_swa':'msambazaji hakufanikiwa kuondolewa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                          'message_eng':'The oparation was not successfully please try again'
                      }    
                
 
             else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya kuongeza/kuondoa vielelezo vya bidhaa tafadhari wasiliana na uongozi wako',
                    'message_eng':'You have no permission to add/remove items attributes please contact your admin'
                }  

             return JsonResponse(data)
         except:
             data={
                 'success':False,
                 'message_swa':'Msambazaji hakufanikiwa kuongezwa kutokana na hitilafu. Tafadhari jaribu tena kwa ukamilifu',
                 'message_eng':'The oparation was not successfully please try again'
             } 
             return JsonResponse(data)    
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def sambazaji(request):

     if request.method == "POST":
        try: 
             todo = todoFunct(request)
             duka = todo['duka']
             intp = todo['cheo']

             if (intp.addsupplier and not intp.viewi) or intp.owner :  

                name=request.POST.get('jina')
                address=request.POST.get('adress')
                code=request.POST.get('code')
                simu1=request.POST.get('simu1')
                simu2=request.POST.get('simu2')
                mail=request.POST.get('mail')
                isActive=request.POST.get('isactive')
                value=request.POST.get('value')
                valn=request.POST.get('valn')
                edit=int(request.POST.get('edit',0))

                

                sambaza=wasambazaji()

                todo = todoFunct(request)
                duka = todo['duka']
 
                saji = wasambazaji.objects.filter(pk=valn,owner=duka.owner.user)
      
                if bool(int(isActive)) and not saji.exists:
                    V_intp= Interprise.objects.get(pk=value)
                    name=V_intp.name
                    simu1=User.objects.get(pk=V_intp.owner.user.id).username
                    sambaza.owner = User.objects.get(pk=intp.admin)
                    sambaza.jina = V_intp.name
                    sambaza.address = address
                    sambaza.code = V_intp.countryCode
                    sambaza.simu1 = simu1
                    sambaza.simu2 = simu2
                    sambaza.email = mail
                    sambaza.active = True
                    sambaza.where = V_intp

                else:
                    if saji.exists() and edit:
                        sambaza = saji.last()
                    sambaza.owner = duka.owner.user
                    sambaza.jina = name
                    sambaza.address = address
                    sambaza.code = code
                    sambaza.simu1 = simu1
                    sambaza.simu2 = simu2
                    sambaza.email = mail
                    
                if wasambazaji.objects.filter(jina=name,owner=intp.admin,simu1=simu1).exists() and not edit:
                    data={
                        'success':False,
                        'message_swa':'Tayari kuna Msambazaji mwingine mwenye jina kama hili kama ni mwinginae unaweza kubadili jina au ondoa taarifa za msambazaji zilizowekwa awali',
                        'message_eng':'The same  Vendor name  exists you can change the name or remove the previos saved vendor details'
                    
                    }

                else:
                    sambaza.save()    
                    data={
                        'success':True,
                        'message_swa':'Taarifa za msambazaji zimehifadhiwa kikamilifu',
                        'message_eng':'new Vendor added successfully'
                        
                    }
                return JsonResponse(data)  
             else:
                 data={
                     'success':False,
                     'message_swa':'Hauna ruhusa ya kuongeza bidhaa kwa sasa tafadhari wasiliana na uongozi wako kupata ruhusa',
                     'message_eng':'You have no permission to add vendor please contact your administrator',
                 } 
                 return JsonResponse(data)    
        except:
             data={
                 'success':False,
                 'message_swa':'Taarifa za msambazaji hazijahifadhiwa kutokana na hitilafu. tafadhari jaribu tena kuweka data kwa usahihi',
                 'message_eng':'vendor info was not successfully saved. Please try again to fill correct vendor informations'
             }
             return JsonResponse(data)          
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def mteja(request):
     if request.method == "POST":
        try: 
             intp= todoFunct(request)['cheo']

             if (intp.addsupplier and not intp.viewi) or intp.owner :  

                name=request.POST.get('jina')
                address=request.POST.get('adress')
                code=request.POST.get('code')
                simu1=request.POST.get('simu1')
                simu2=request.POST.get('simu2')
                mail=request.POST.get('mail')
                isActive=request.POST.get('isactive')
                value=request.POST.get('value')
                edit=int(request.POST.get('edit',0))
                valued=int(request.POST.get('valued',0))
                branch_raw = request.POST.getlist('branches[]') or request.POST.getlist('branches')
                if not branch_raw and request.POST.get('branches'):
                    branch_raw = [x for x in request.POST.get('branches').split(',') if x]
                branch_ids = []
                for b in branch_raw:
                    try:
                        branch_ids.append(int(b))
                    except (TypeError, ValueError):
                        pass

                if edit and not intp.owner:
                    return JsonResponse({
                        'success': False,
                        'message_swa': 'Ni admin pekee anaweza kuhariri taarifa za mteja',
                        'message_eng': 'Only the business owner can edit customer details',
                    })

                

                teja=wateja()
                wtj = wateja.objects.filter(pk=valued,Interprise__owner=intp.Interprise.owner.id)
                if edit and wtj.exists():
                    teja = wtj.last()
                else:
                    teja.Interprise = intp.Interprise 
               
                if bool(int(isActive)):
                    V_intp= Interprise.objects.get(pk=value)
                    name=V_intp.name

                    actv = wateja_active()
                    actv.user = V_intp
                    actv.save()

                    teja.jina = V_intp.name
                    teja.active = True
                    teja.mteja = actv

                else:
                    
                    teja.jina = name
                    
                teja.address = address
                teja.code = code
                teja.simu1 = simu1
                teja.simu2 = simu2
                teja.email = mail
                    
                if wateja.objects.filter(jina=name,Interprise=intp.Interprise.id,simu1=simu1).exists() and not edit:
                    data={
                        'success':False,
                        'message_swa':'Tayari kuna Mteja mwingine mwenye jina kama hili kama ni mwinginae unaweza kubadili jina au ondoa taarifa za mteja zilizowekwa awali',
                        'message_eng':'The same  Customer name  exists you can change the name or remove the previos saved Customer details'
                    
                    }

                else:
                    teja.save()
                    sync_customer_branches(teja, branch_ids, intp)
                    data={
                        'success':True,
                        'message_swa':'Taarifa za mteja zimehifadhiwa kikamilifu',
                        'message_eng':'new Customer added successfully'
                        
                    }
                return JsonResponse(data)  
             else:
                 data={
                     'success':False,
                     'message_swa':'Hauna ruhusa ya kuongeza mteja kwa sasa tafadhari wasiliana na uongozi wako kupata ruhusa',
                     'message_eng':'You have no permission to add Customer please contact your administrator',
                 } 
                 return JsonResponse(data)    
        except:
             data={
                 'success':False,
                 'message_swa':'Taarifa za mteja hazijahifadhiwa kutokana na hitilafu. tafadhari jaribu tena kuweka data kwa usahihi',
                 'message_eng':'Customer info was not successfully saved. Please try again to fill correct Customer informations'
             }
             return JsonResponse(data)          
     else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

# supplier & Customer autocomplete fill up
@login_required(login_url='login')
def autocomplete(request):
    if  request.method=="GET":
        intp=todoFunct(request)['cheo']
        sup=Interprise.objects.filter(Intp_code__istartswith=request.GET.get('term')).exclude(owner__user=intp.admin)
        cod=list()
        # data=dict()
        # data['list']=cod
        for cd in sup:
            cod.append(cd.Intp_code)
        return JsonResponse(cod,safe=False) 

#get vender after selecting autocomplete
def getVendor(request):
    if request.method=="POST":
        ven = list(Interprise.objects.filter(Intp_code = request.POST.get('value')).annotate(phone=F('owner__simu1'),mkoa=F('mtaa__kata__wilaya__mkoa__mkoa'),wilaya=F('mtaa__kata__wilaya__wilaya'),mtaaN=F('mtaa__mtaa')).values('id','phone','name','mkoa','wilaya','mtaaN','countryCode'))
        data=dict()
        data['vendor']=ven
        return JsonResponse(data)
    else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def allowFractions(request):
    if request.method == "POST": 
        try:
            idk=request.POST.get('value') 
            todo = todoFunct(request)
            duka = todo['duka']
            cheo = todo['cheo']
            allow = int(request.POST.get('prop')) 

            if cheo.product_edit or duka.owner == todo['useri']:
                biz=bidhaa.objects.filter(pk=idk,owner=duka.owner.user.id)
                if biz.exists():
                    biz.update(fractions=allow)
                    data = {
                        'success':True,
                        'msg_swa':'Idadi kwa sehemu imewezeshwa kwa '+  biz.last().bidhaa_jina,
                        'msg_eng':'Quantity by fraction was enabled successfull for  '+  biz.last().bidhaa_jina
                    }                    
                    if not allow:
                        data ={
                              'success':True,
                            'msg_swa':'Idadi kwa sehemu Imeondolewa kwa '+  biz.last().bidhaa_jina,
                            'msg_eng':'Quantity by fraction was disabled successfull for  '+  biz.last().bidhaa_jina
                    
                        }


                    return JsonResponse(data)

        except:
            data={
                'success':False,
                'msg_swa':'Oparesheni haikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
                'msg_eng':'Operation was not successfully please try again',
            }
            return JsonResponse()    
    else:
       return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def EditBidhaa(request):
    if request.method == "POST": 

        try:
            idk=request.POST.get('value')
            name=request.POST.get('Jina')
            produaina=request.POST.get('Aina')
            Chapa=request.POST.get('Chapa')
            sambazaji=request.POST.get('Msambazaji')
            Bei=request.POST.get('Bei')
            # zibaki=request.POST.get('zibaki')
            # punguzo=request.POST.get('punguzo')
            maelezo=request.POST.get('maelezo')
            vipimo_jum=request.POST.get('vipimo_jum')
            Bei_reja=request.POST.get('Bei_reja')
            uwiano=int(request.POST.get('uwiano'))
            vipimo_reja=request.POST.get('vipimo_reja')
            sirio=request.POST.get('sirio')
            namba=request.POST.get('namba')
            material=int(request.POST.get('material',0))

            todo=todoFunct(request)
            duka = todo['duka']
            entp=todo['cheo']
            if uwiano == 1:
                Bei_reja=Bei

            if entp.owner or ( entp.product_edit and not entp.viewi ):

                produ = bidhaa_stoku.objects.get(pk=idk,Interprise=duka.id)
                # produi=bidhaa(pk=produ.bidhaa) 
                item = bidhaa.objects.filter(pk=produ.bidhaa.id)

                jina = produ.bidhaa.bidhaa_jina
                aina = produ.bidhaa.bidhaa_aina

                # Notifications.objects.filter(Interprise=duka.id,ItemEdit=True).delete()
                if str(jina) != str(name) or str(aina.id) != str(produaina):
                    ItmEdit = bidhaa_edit()
                    ItmEdit.prod = produ.bidhaa
                    
                    ItmEdit.nameEdit = not (str(name)==str(jina))
                    ItmEdit.categEdit = not (str(produaina)==str(aina.id))

                    ItmEdit.former_name = jina
                    ItmEdit.current_name = name
                    ItmEdit.former_Categ = aina   

                    if str(aina.id) != str(produaina): 
                        newAina = now_categ()   
                        newAina.new_Categ = bidhaa_aina.objects.get(pk=produaina)   
                        newAina.save() 
                        ItmEdit.new_Categ = newAina   


                    ItmEdit.save()  

                     # Record Notiications for cange initem name and category ......................................//
                    notice = Notifications()
                    notice.Interprise = duka
                    notice.date= datetime.datetime.now(tz=timezone.utc)
                    notice.ItemEdit= True
                    notice.Item_map= ItmEdit
                    if duka.owner.user.id == request.user.id:
                        notice.admin_read = True
                    else:
                        notice.Incharge_reade = True
                        
                    notice.Incharge = todoFunct(request)['useri']    
                    notice.save()

                item_brand  = makampuni.objects.filter(pk=Chapa)
                brand_itm = None
                if item_brand.exists():
                    brand_itm = item_brand.last()
                else:
                     brand_itm = item.last().kampuni   


                item.update(bidhaa_jina = name,bidhaa_aina = bidhaa_aina.objects.get(pk=produaina),
                    kampuni  =brand_itm if brand_itm else None,vipimo_jum  =vipimo_jum,vipimo  =vipimo_reja,
                    maelezo =maelezo,namba=namba,material = material
                    )


                
                produ.Bei_kuuza_jum  =Bei
                produ.sirio  = sirio
                produ.Bei_kuuza  =Bei_reja
                produ.save()

                bidhaa_stoku.objects.filter(bidhaa=item.last().id,idadi__gt=0).update(Bei_kuuza=Bei_reja,sirio=sirio,Bei_kuuza_jum=Bei)

                from stoku.stock_place import upsert_item_place
                upsert_item_place(
                    duka,
                    item.last(),
                    request.POST.get('place_side'),
                    request.POST.get('place_row'),
                    request.POST.get('place_col'),
                )


                    


                
                
                data={
                    'success':True,
                    'message_swa':'Vielelezo vya bidhaa vimebadirishwa kikamilifu',
                    'message_eng':'Item details updated successfully',
                     'edt':True
                }
                return JsonResponse(data)
            else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya Kubadili taarifa za bidhaa kwa sasa. Tafadhari wasiliana na Uongozi wako',
                    'message_eng':'You have no permission to edit item. Please contact the admin'
                } 
                return JsonResponse(data)       
        except: 
            traceback.print_exc()
            data={
                'success':False,
                'message_swa':'Vielelezo vya bidhaa havijabadirishwa kutokana na hitilafu Tafadhari jaribu tena kwa usahihi',
                'message_eng':'Error Item details was not  updated please try again correctly'
            }
            return JsonResponse(data) 
    else:
       return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def punguzaBidhaa(request):
    try:
        if request.method == "POST": 
            idk=request.POST.get('value')
            entp=todoFunct(request)['cheo']
            duka = entp.Interprise

            if entp.owner or ( entp.product_edit and not entp.viewi ):
                
                 
                produ=bidhaa_stoku.objects.get(pk=idk,Interprise = duka )
                produi=produ.bidhaa
                
                # check wether item is accompanied with sales transactions ..........................//
                if mauzoList.objects.filter(produ=produ.id).exists() or productChangeRecord.objects.filter(prod=produ.id).exists() or transferList.objects.filter(toka=produ.id).exists():
                    produ.inapacha =True
                    print('here')
                    produ.save()
                    
                   
                else:    
                    if bidhaa_stoku.objects.filter(bidhaa=produi.id).count()>1:
                        produ.delete() 
                    else:    
                        produi.delete()

                # anyother = bidhaa_stoku.objects.filter(Interprise=duka,bidhaa=produi.id,idadi__gt=0).exclude(pk=produ.id)     
                # if anyother.exists():



                data={
                        'success':True,
                        'message_swa':'Bidhaa Imeondolewa',
                        'message_eng':'Item Data removed successfully'
                    }        
                return JsonResponse(data)
            else:

                    data={
                        'success':False,
                        'message_swa':'Hauna ruhusa ya Kuondoa bidhaa kwa sasa. Tafadhari wasiliana na Uongozi wako',
                        'message_eng':'You have no permission to remove item. Please contact the admin'
                    }
                    return JsonResponse(data)   
        else:
          return render(request,'pagenotFound.html',todoFunct(request))     
    
    except:
        traceback.print_exc()
        data = {
            'success':False,
             'message_swa':'Bidhaa haikuondolewa kutokana na hitilafu',
            'message_eng':'Item was not removed please try again'
                   

        }
        return JsonResponse(data)   

@login_required(login_url='login')
def galamaManunuzi(request):
    
        if request.method == "POST":
            name=request.POST.get('gharama')
            
            try:
                if matumizi.objects.filter(matumizi=name,owner=todoFunct(request)['cheo'].user.user.id).exists():
                    swa='Jina la ghalama tayari lipo'
                    eng = 'Expese exists'

                    data={
                        'success':False,
                        'message_swa':swa,
                        'message_eng':eng
                    }
                else:
                    matum = matumizi()
                    matum.owner = User.objects.get(pk=todoFunct(request)['cheo'].admin)  
                    matum.matumizi=name
                    matum.save()
            
                data={
                            'success':True,
                            'message_swa':'Ghalama  imeongezwa',
                            'message_eng':'new Expense  added succeffuly'
                        }


                return JsonResponse(data)

            except:

                data={
                    'success':False,
                    'message_swa':'Ghalama mpya haikufanikiwa kuongezwa kutokana na hitilafu',
                    'message_eng':'new Expense was not  added please try again'
                    }

                return JsonResponse(data)
        
        else:
           return render(request,'pagenotFound.html',todoFunct(request))  

# USAJIRI WA BIDHAA..................................................................//
@login_required(login_url='login')
def registeredItemsRegister(request):
     if request.method == "POST":
       data ={
                        'success':True,
                        'message_swa':"Bidhaa Imeongezwa kikamilifu",
                        'message_eng':'Item added successfully'
                    }
       try:  
           val = request.POST.get('itm')
           sup = int(request.POST.get('sup',0))
           idr = int(request.POST.get('idr',0))
           idj = int(request.POST.get('idj',0))
           rangi = json.loads(request.POST.get('rangi'))
           todo = todoFunct(request)
           duka = todo['duka']

          
           item=bidhaa_stoku.objects.filter(pk=val,Interprise__owner=duka.owner.id)
           if item.exists():
               itm = item.last()
               if bidhaa_stoku.objects.filter(bidhaa = itm.bidhaa,Interprise=duka.id).exists():
                   data={
                         'success':False,
                     'message_swa':"Bidhaa Tayari imeshasajiriwa hivyo haitasajiriwa kwa mara nyigine",
                    'message_eng':'The item was already registered hence was not reistered any more '
              
                   }

               else:

                    # regist = ItemRegister()
                    # regist.qty = (float(itm.idadi_jum)*float(idj))+float(idr)
                    # regist.By = request.user
                    # regist.date = datetime.datetime.now(tz=timezone.utc)
                    # regist.save()


                    produStock =  bidhaa_stoku()
                    produStock.bidhaa=itm.bidhaa
                    produStock.idadi=(float(itm.bidhaa.idadi_jum)*float(idj))+float(idr)
                    # produStock.owner=User.objects.get(pk=intp.admin)
                    produStock.Interprise=duka
                    if wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id).exists():
                        produStock.msambaji = wasambazaji.objects.get(pk=sup)
                    else:    
                        produStock.msambaji = itm.msambaji

                    produStock.Bei_kununua=itm.Bei_kununua
                    produStock.Bei_kuuza=itm.Bei_kuuza
                    produStock.Bei_kuuza_jum=itm.Bei_kuuza_jum
                    produStock.op_name = UserExtend.objects.get(user=request.user)
                    produStock.expire_date = itm.expire_date
                    produStock.sirio=itm.sirio
                    produStock.tanguliziwa=0
                    
                    produStock.save()
                    itm={
                            "itm":produStock,
                            "request":request,
                            "out":False
                            }

                    updateOrder(itm)

                    adjno = 1
                    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                                adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                                adjno = adj_no.code_num

                    if adjno <10:
                            adj_str = '000'+str(adjno)
                    elif adjno <100 and adjno >=10:
                            adj_str = '00' +str(adjno)    
                    elif adjno <1000 and adjno >=100:
                            adj_str = '0' +str(adjno)    
                    elif adjno <10000 and adjno >=1000:
                            adj_str =str(adjno)


                    adj = stokAdjustment()
                    adj.Interprise = duka
                    adj.date = datetime.datetime.now(tz=timezone.utc)
                    adj.Recodeddate = date.today()
                    adj.code = adj_str
                    adj.code_num = adjno + 1
                    adj.Na = todo['cheo']
                    adj.registered = True
                    if (float(itm['itm'].bidhaa.idadi_jum)*float(idj))+float(idr) > 0:
                        adj.Ongezwa  = True
                    adj.save()    


                    
                    reg = productChangeRecord()
                    reg.prod = produStock  
                    reg.qty =  (float(itm['itm'].bidhaa.idadi_jum)*float(idj))+float(idr)      
                    reg.adjst = adj    
                 
                    reg.save()


                    if len(rangi) > 0:
                    
                        for r in rangi:
                            rang = color_produ()  
                            color = produ_colored()
                            recC = received_color()
                            recC.qty 
                            
                            if color_produ.objects.filter(pk=r['val'],bidhaa__owner=duka.owner.user.id).exists():
                                rang = color_produ.objects.filter(pk=r['val'],bidhaa__owner=duka.owner.user.id).last()
                            else:
                                rang.color_code = r['color_code']
                                rang.color_name = r['color_name']
                                rang.nick_name = r['other_name']
                                rang.colored = True
                                rang.bidhaa = itm.bidhaa
                                rang.save()
                            
                            color.bidhaa=produStock
                            color.color=rang
                            color.Interprise=duka
                            color.idadi=(float(itm.bidhaa.idadi_jum)*float(r['idadi_jum']))+float(r['idadi_rej'])
                            color.owner = duka.owner.user
                            color.save()

                            regC = ColorChange()
                            regC.change = reg
                            regC.color = color
                            regC.qty = float(color.idadi)
                            regC.save()



                            if len(r['sized']) > 0:
                                idd=0 

                                for s in r['sized']:
                                    szs = sizes()
                                    szd = produ_size() 
                                    if sizes.objects.filter(pk=s['val'],color=rang.id).exists():
                                        szs=sizes.objects.filter(pk=s['val'],color=rang.id).last()
                                    else: 
                                        szs.size = s['size']
                                        szs.color =  rang 
                                        szs.save()

                                    szd.bidhaa = produStock
                                    szd.sized = szs
                                    szd.Interprise = duka
                                    szd.idadi = (float(itm.bidhaa.idadi_jum)*float(s['idadi_jum']))+float(s['idadi_rej'])
                                    szd.owner = duka.owner.user
                                    szd.save()

                                    regS = SizeChange()
                                    regS.size = szd
                                    regS.color = regC
                                    regS.qty = float(szd.idadi)
                                    regS.save()

                                    idd+=szd.idadi

                                color.idadi=idd
                                color.save()
                                regC.qty=idd
                                regC.save()

                            rang.idadi = r['other_name']

           else:
               data={
                   'success':False,
                     'message_swa':"Bidhaa haijaongezwa kutokana na bidhaa iliyo chaguliwa kutotambulika kuwepo kwenye tawi lolote",
                    'message_eng':'The item selected was not found in any of owner branch '
               }




       except:
            traceback.print_exc()
            data={
                    'success':False,
                     'message_swa':"Bidhaa haijaongezwa kutokana Hitilafu",
                    'message_eng':'Item was not added please try again '
            
            }

       return JsonResponse(data)
     else:   
           return render(request,'pagenotFound.html',todoFunct(request))  

# USAJIRI WA BIDHAA..................................................................//
@login_required(login_url='login')
def saveItmAttr(request):
     if request.method == "POST":
       try:  
            setAttr=request.POST.get('itmAttr')
            isSet=int(request.POST.get('AttrSet'))
            itm = int(request.POST.get('itm'))

            todo = todoFunct(request)
            duka = todo['duka']
            cheo = todo['cheo']

            data = {
                'success':True,
                'msg_swa':'Kielelezo cha bidhaa/huduma kimebadilishwa kikamilifu',
                'msg_eng':'Item/service attribute changed successfully'
            }

            if cheo.product_edit or cheo.owner :
               item = bidhaa.objects.get(pk=itm,owner=duka.owner.user)
               if isSet:
                   item.colorAttr = setAttr
               else:
                   item.colorAttr  = None 
               item.save()      
            else:
                  data={
                         'success':False,
                        'msg_swa':'Hauna Ruhusa ya kufanya oparesheni hii kwa sasa ',
                        'msg_eng':'You have no permission for stock adjustments'
                    }   

            return JsonResponse(data)   

       except:
             data={
                'success':False,
                'message_swa':'Taarifa za bidhaa hazijaongezwa kutokana na hitilafu Tafadhari jaribu tena kwa ukamilifu',
                'message_eng':'Item info not added. Please try again to fill correct item detail'
            }
             return JsonResponse(data) 
     else:
           return render(request,'pagenotFound.html',todoFunct(request)) 


@login_required(login_url='login')
def ongezaBidhaa(request):
     if request.method == "POST":
       try: 
          todo = todoFunct(request)    
          duka =  todo['duka'] 
          intp=todo['cheo']
          if intp.owner or (intp.addproduct and not intp.viewi) :
            seltax=int(request.POST.get('saleWithtax'))
            putax=int(request.POST.get('puchWithtax'))
            name=request.POST.get('jina')
            sambazaji=request.POST.get('sambazaji')
            idadi=int(request.POST.get('idadi'))
            vipimo_jum=request.POST.get('vipimo_jum')
            code=request.POST.get('code')
            kampuni=request.POST.get('kampuni')
            sambazaji=request.POST.get('sambazaji')
            kuuza_reja=request.POST.get('kuuza_reja')
            ainai=request.POST.get('aina')
            kununua=int(request.POST.get('kununua'))
            kuuza_jum=request.POST.get('kuuza_jum')
            # punguzo=request.POST.get('punguzo')
            pimoreja=request.POST.get('pimoreja')
            uwiano=int(request.POST.get('uwiano'))
            # stoku_nje=int(request.POST.get('stoku_nje'))
            # stoku_name=request.POST.get('stoku_name')
            # idadi_stocku=int(request.POST.get('idadi_stocku'))
            maelezo=request.POST.get('maelezo')
            expire=request.POST.get('expire')
            malipo=request.POST.get('malipo')
            bei_reja=int(request.POST.get('bei_reja'))
            idadi_reja=int(request.POST.get('idadi_reja'))
            rangi=json.loads(request.POST.get('rangi'))
            namba=request.POST.get('namba')
            material=int(request.POST.get('material'))
            new=request.POST.get('new')
            colorAttr = request.POST.get('colorAttr')
            thereColorAttr = int(request.POST.get('thereIsColorAttr'))

            service = int(request.POST.get('service'))
            timel = int(request.POST.get('timeP'))

            tarehe_ya_manunuzi=request.POST.get('tarehe')
            stoku_idadi=0
            stoku_id=0

            colored_id = []


            if not expire:
                expire = None


            idadi=idadi_reja + (idadi*uwiano)


            produ=bidhaa()
            produStock=bidhaa_stoku() 
            # regist = ItemRegister()




            if not bidhaa.objects.filter(bidhaa_jina=name,owner=duka.owner.user.id).exists():
                 
                try:
                    ainai_int = int(ainai or 0)
                except (TypeError, ValueError):
                    ainai_int = 0

                try:
                    kampuni_int = int(kampuni or 0)
                except (TypeError, ValueError):
                    kampuni_int = 0

                if kampuni_int:
                    produ.kampuni = makampuni.objects.get(pk=kampuni_int)
                else:
                    produ.kampuni = None
                if ainai_int:
                    selected_aina = bidhaa_aina.objects.get(pk=ainai_int)
                    produ.bidhaa_aina = selected_aina
                    produ.Mahi = selected_aina.mahi
                else:
                    produ.bidhaa_aina = None
                    produ.Mahi = None
                produ.idadi_jum=float(uwiano)
                produ.change_date=datetime.datetime.now(tz=timezone.utc)
                produ.maelezo = maelezo
                produ.vipimo = pimoreja
                produ.vipimo_jum = vipimo_jum
                produ.bidhaa_jina = name
                produ.saletaxInluded = seltax
                produ.purchtaxInluded = putax
                produ.namba = namba
                produ.material = material
                produ.owner = User.objects.get(pk=intp.admin)
                if thereColorAttr:
                    produ.colorAttr = colorAttr

                # regist.qty = idadi
                # regist.By = request.user
                # regist.date = datetime.datetime.now(tz=timezone.utc)
                # regist.save()

                produStock.bidhaa=produ
                produStock.idadi=idadi
                # produStock.owner=User.objects.get(pk=intp.admin)
                produStock.Interprise=intp.Interprise
                if wasambazaji.objects.filter(pk=sambazaji).exists():
                    produStock.msambaji = wasambazaji.objects.get(pk=sambazaji)
                produStock.Bei_kununua=kununua
                produStock.Bei_kuuza=kuuza_reja
                produStock.Bei_kuuza_jum=kuuza_jum
                produStock.op_name = UserExtend.objects.get(user=request.user)
                produStock.expire_date = expire
                produStock.sirio=code
                produStock.tanguliziwa=0
                produStock.service=service
                produStock.timely=timel
                # produStock.ongezwa=regist

                adj = stokAdjustment()
                adjno = 1
                if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                            adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                            adjno = adj_no.code_num
                produ.save()

                if adjno <10:
                        adj_str = '000'+str(adjno)
                elif adjno <100 and adjno >=10:
                        adj_str = '00' +str(adjno)    
                elif adjno <1000 and adjno >=100:
                        adj_str = '0' +str(adjno)    
                elif adjno <10000 and adjno >=1000:
                        adj_str =str(adjno)  

                adj.Interprise = duka
                adj.date = datetime.datetime.now(tz=timezone.utc)  
                adj.code = adj_str
                adj.code_num = adjno + 1
                adj.Na = todo['cheo']
                adj.registered = True
                if idadi > 0:
                    adj.Ongezwa = True
                adj.save() 


                produStock.ongezwa=adj
                produStock.save()


 


                reg = productChangeRecord()
                reg.prod = produStock  
                reg.qty =  idadi     
                reg.adjst =  adj     

                reg.save()


                if len(rangi) > 0:
                    for r in rangi:
                         rang = color_produ()  
                         color = produ_colored()
                         
                         rang.color_code = r['color_code']
                         rang.color_name = r['color_name']
                         rang.nick_name = r['other_name']
                         rang.colored = True
                         rang.bidhaa = produ
                         rang.save()
                         
                         color.bidhaa=produStock
                         color.color=rang
                         color.Interprise=duka
                         color.idadi=(float(produ.idadi_jum)*float(r['idadi_jum']))+float(r['idadi_rej'])
                         color.owner = duka.owner.user
                         color.save()
                         
                         regC = ColorChange()
                         regC.change = reg
                         regC.color = color
                         regC.qty = float(color.idadi)
                         regC.save()

                         colored_id.append({
                             'pos':r['pos'],
                             'id':color.id
                         })


                         if len(r['sized']) > 0:
                             idd=0 

                             for s in r['sized']:
                                 szs = sizes()
                                 szd = produ_size() 

                                 szs.size = s['size']
                                 szs.color =  rang 
                                 szs.save()

                                 szd.bidhaa = produStock
                                 szd.sized = szs
                                 szd.Interprise = duka
                                 szd.idadi = (float(produ.idadi_jum)*float(s['idadi_jum']))+float(s['idadi_rej'])
                                 szd.owner = duka.owner.user
                                 szd.save()
                                 regS = SizeChange()
                                 regS.size = szd
                                 regS.color = regC
                                 regS.qty = float(szd.idadi)
                                 regS.save()

                                 idd+=szd.idadi

                             color.idadi=idd
                             color.save()
                             regC.qty = idd
                             regC.save()

                         rang.idadi = r['other_name']

               
                

                
                data={
                        'success':True,
                        'message_swa':'Taarifa za bidhaa zimeongezwa kikamilifu',
                        'message_eng':'Item info added succeffuly',
                        'itm':produStock.id,
                        'Color':colored_id
                    }
                return JsonResponse(data) 
            else:
                data={
                    'success':False,
                    'message_swa':'jina la bidhaa tayari limeshawekwa. Tafadhari badili jina kama bidhaa hii ni tofauiti na bidhaa iliyoingizwa hapo awari',
                    'message_eng':'The same item name exists. Item info was not saved'
                }
                return JsonResponse(data)
          else:
              data={
                  'success':False,
                  'message_swa':'Hauna ruhusa ya kuongeza bidhaa kwa sasa tafadhari wasiliana na uongozi wako',
                  'message_eng':'You have no permission on this operation please contact your admin'
              }
              return JsonResponse(data)      
       except:
             traceback.print_exc()
             data={
                'success':False,
                'message_swa':'Taarifa za bidhaa hazijaongezwa kutokana na hitilafu Tafadhari jaribu tena kwa ukamilifu',
                'message_eng':'Item info not added. Please try again to fill correct item detail'
            }
             return JsonResponse(data) 
     else:
           return render(request,'pagenotFound.html',todoFunct(request)) 


@login_required(login_url='login')
def itemsExcelImport(request):
    if request.method != 'POST':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        duka = todo['duka']
        intp = todo['cheo']
        if not intp or not duka.Interprise:
            return JsonResponse({
                'success': False,
                'message_swa': 'Duka halipatikani',
                'message_eng': 'Shop not found',
            })
        if not (intp.owner or (intp.addproduct and not intp.viewi)):
            return JsonResponse({
                'success': False,
                'message_swa': 'Hauna ruhusa ya kuongeza bidhaa',
                'message_eng': 'You have no permission to add items',
            })
        payload = json.loads(request.body.decode('utf-8') if request.body else '{}')
        rows = payload.get('rows') or []
        if not isinstance(rows, list) or len(rows) == 0:
            return JsonResponse({
                'success': False,
                'message_swa': 'Hakuna data ya kuimport',
                'message_eng': 'No rows to import',
            })
        if len(rows) > 500:
            return JsonResponse({
                'success': False,
                'message_swa': 'Upeo ni mistari 500 kwa wakati mmoja',
                'message_eng': 'Maximum 500 rows per import',
            })
        summary = bulk_import_items(duka, intp, request.user, rows)
        return JsonResponse({
            'success': summary['created'] > 0,
            'created': summary['created'],
            'failed': summary['failed'],
            'results': summary['results'],
            'message_swa': f"Imeongezwa {summary['created']} bidhaa, {summary['failed']} hazikufanikiwa",
            'message_eng': f"Added {summary['created']} items, {summary['failed']} failed",
        })
    except json.JSONDecodeError:
        return JsonResponse({
            'success': False,
            'message_swa': 'Faili si sahihi',
            'message_eng': 'Invalid import data',
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Imeshindikana kuimport bidhaa',
            'message_eng': 'Failed to import items',
        })


def _items_excel_lang_swa(todo):
    useri = todo.get('useri')
    try:
        return int(getattr(useri, 'langSet', 0) or 0) == 0
    except (TypeError, ValueError):
        return True


def _items_excel_download_response(content, filename):
    response = HttpResponse(
        content,
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    )
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response


@login_required(login_url='login')
def itemsExcelTemplate(request):
    if request.method != 'GET':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        lang_swa = _items_excel_lang_swa(todo)
        content = build_items_xlsx_bytes(data_rows=None, lang_swa=lang_swa)
        filename = 'template_bidhaa.xlsx' if lang_swa else 'items_template.xlsx'
        return _items_excel_download_response(content, filename)
    except Exception:
        traceback.print_exc()
        return render(request, 'pagenotFound.html', todoFunct(request))


@login_required(login_url='login')
def itemsExcelAiPrompt(request):
    """Return AI prompt text for reformatting a messy product list into the Excel template."""
    try:
        todo = todoFunct(request)
        lang_swa = _items_excel_lang_swa(todo)
        if request.method == 'POST':
            business = (request.POST.get('business') or '').strip()
        else:
            business = (request.GET.get('business') or '').strip()
        prompt = build_ai_items_format_prompt(
            lang_swa=lang_swa,
            business_description=business,
        )
        return JsonResponse({
            'success': True,
            'prompt': prompt,
            'lang_swa': lang_swa,
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Imeshindikana kutengeneza maelekezo',
            'message_eng': 'Could not build the prompt',
        }, status=500)


@login_required(login_url='login')
def itemsExcelExport(request):
    if request.method != 'GET':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        intp = todo['cheo'].Interprise
        lang_swa = _items_excel_lang_swa(todo)
        filters = {
            'f': request.GET.get('f'),
            'bf': request.GET.get('bf'),
            'sup': request.GET.get('sup'),
            'uncat': request.GET.get('uncat'),
        }
        rows = fetch_export_rows(intp, filters, lang_swa=lang_swa)
        if not rows:
            return HttpResponse(
                'No items to export' if not lang_swa else 'Hakuna bidhaa za kupakua',
                status=404,
            )
        content = build_items_xlsx_bytes(
            data_rows=rows,
            lang_swa=lang_swa,
            include_instructions=False,
            include_example=False,
        )
        stamp = datetime.datetime.now().strftime('%Y-%m-%d')
        filename = f"{'bidhaa' if lang_swa else 'items'}_{stamp}.xlsx"
        return _items_excel_download_response(content, filename)
    except Exception:
        traceback.print_exc()
        return render(request, 'pagenotFound.html', todoFunct(request))


@login_required(login_url='login')
def itemsExcelImportFile(request):
    if request.method != 'POST':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        duka = todo['duka']
        intp = todo['cheo']
        if not intp or not duka.Interprise:
            return JsonResponse({
                'success': False,
                'message_swa': 'Duka halipatikani',
                'message_eng': 'Shop not found',
            })
        if not (intp.owner or (intp.addproduct and not intp.viewi)):
            return JsonResponse({
                'success': False,
                'message_swa': 'Hauna ruhusa ya kuongeza bidhaa',
                'message_eng': 'You have no permission to add items',
            })
        upload = request.FILES.get('file')
        if not upload:
            return JsonResponse({
                'success': False,
                'message_swa': 'Chagua faili la Excel',
                'message_eng': 'Choose an Excel file',
            })
        name = (upload.name or '').lower()
        if not (name.endswith('.xlsx') or name.endswith('.zip')):
            return JsonResponse({
                'success': False,
                'message_swa': 'Tumia faili la .xlsx au .zip (Excel + picha)',
                'message_eng': 'Use .xlsx or .zip (Excel + images)',
            })
        xlsx_file, image_map = extract_import_bundle(upload)
        if workbook_is_classify(xlsx_file):
            return JsonResponse({
                'success': False,
                'message_swa': 'Faili hili ni la kupanga Kundi/Aina/Chapa. Tumia kitufe cha "Panga kategoria", si Pakia Excel ya bidhaa mpya.',
                'message_eng': 'This file classifies Group/Category/Brand. Use "Classify items", not Upload Excel for new items.',
            })
        rows = parse_uploaded_xlsx(xlsx_file)
        if not rows:
            return JsonResponse({
                'success': False,
                'message_swa': 'Hakuna mistari sahihi kwenye faili',
                'message_eng': 'No valid rows found in file',
            })
        groups = group_import_rows(rows)
        preview_only = request.POST.get('preview') == '1' or request.GET.get('preview') == '1'
        if preview_only:
            preview = []
            for g in groups[:15]:
                master = g.get('master') or {}
                preview.append({
                    'row': g.get('start_row', 0),
                    'jina_la_bidhaa': master.get('jina_la_bidhaa', ''),
                    'aina': master.get('aina', ''),
                    'bei_kununua': master.get('bei_kununua', 0),
                    'rangi_model': master.get('rangi_model', ''),
                    'size': master.get('size', ''),
                    'variants': len(g.get('variants') or []),
                })
            return JsonResponse({
                'success': True,
                'count': len(groups),
                'row_count': len(rows),
                'preview': preview,
            })
        try:
            offset = max(0, int(request.POST.get('offset') or 0))
        except (TypeError, ValueError):
            offset = 0
        try:
            limit = int(request.POST.get('limit') or 50)
        except (TypeError, ValueError):
            limit = 50
        limit = max(1, min(limit, 50))
        total = len(groups)
        batch = groups[offset:offset + limit]
        summary = bulk_import_groups(duka, intp, request.user, batch, image_map=image_map)
        processed = offset + len(batch)
        done = processed >= total
        return JsonResponse({
            'success': summary['created'] > 0 or (done and summary['failed'] == 0),
            'created': summary['created'],
            'failed': summary['failed'],
            'results': summary['results'],
            'offset': offset,
            'limit': limit,
            'processed': processed,
            'total': total,
            'done': done,
            'message_swa': f"Imeongezwa {summary['created']} bidhaa, {summary['failed']} hazikufanikiwa",
            'message_eng': f"Added {summary['created']} items, {summary['failed']} failed",
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Imeshindikana kusoma faili la Excel',
            'message_eng': 'Failed to read Excel file',
        })


def _can_classify_items(intp):
    return bool(intp and (intp.owner or (intp.product_edit and not intp.viewi)))


@login_required(login_url='login')
def itemsClassifyExport(request):
    if request.method != 'GET':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        intp = todo['cheo'].Interprise
        lang_swa = _items_excel_lang_swa(todo)
        rows = fetch_classify_rows(intp)
        if not rows:
            return HttpResponse(
                'No items to export' if not lang_swa else 'Hakuna bidhaa za kupakua',
                status=404,
            )
        content = build_classify_xlsx_bytes(rows, lang_swa=lang_swa, intp=intp)
        stamp = datetime.datetime.now().strftime('%Y-%m-%d')
        filename = f"{'panga_kategoria' if lang_swa else 'classify_items'}_{stamp}.xlsx"
        return _items_excel_download_response(content, filename)
    except Exception:
        traceback.print_exc()
        return render(request, 'pagenotFound.html', todoFunct(request))


@login_required(login_url='login')
def itemsClassifyAiPrompt(request):
    try:
        todo = todoFunct(request)
        lang_swa = _items_excel_lang_swa(todo)
        if request.method == 'POST':
            business = (request.POST.get('business') or '').strip()
        else:
            business = (request.GET.get('business') or '').strip()
        prompt = build_ai_classify_prompt(
            lang_swa=lang_swa,
            business_description=business,
        )
        return JsonResponse({
            'success': True,
            'prompt': prompt,
            'lang_swa': lang_swa,
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Imeshindikana kutengeneza maelekezo',
            'message_eng': 'Could not build the prompt',
        }, status=500)


@login_required(login_url='login')
def itemsClassifyImportFile(request):
    if request.method != 'POST':
        return render(request, 'pagenotFound.html', todoFunct(request))
    try:
        todo = todoFunct(request)
        duka = todo['duka']
        intp = todo['cheo']
        if not intp or not duka.Interprise:
            return JsonResponse({
                'success': False,
                'message_swa': 'Duka halipatikani',
                'message_eng': 'Shop not found',
            })
        if not _can_classify_items(intp):
            return JsonResponse({
                'success': False,
                'message_swa': 'Hauna ruhusa ya kuhariri bidhaa',
                'message_eng': 'You have no permission to edit items',
            })
        upload = request.FILES.get('file')
        if not upload:
            return JsonResponse({
                'success': False,
                'message_swa': 'Chagua faili la Excel',
                'message_eng': 'Choose an Excel file',
            })
        name = (upload.name or '').lower()
        if not name.endswith('.xlsx'):
            return JsonResponse({
                'success': False,
                'message_swa': 'Tumia faili la .xlsx la kupanga kategoria',
                'message_eng': 'Use the .xlsx classification file',
            })
        if not workbook_is_classify(upload):
            return JsonResponse({
                'success': False,
                'message_swa': 'Faili si template ya kupanga Kundi/Aina/Chapa. Pakua template kutoka "Panga kategoria".',
                'message_eng': 'This is not the Group/Category/Brand template. Download it from "Classify items".',
            })
        rows = parse_classify_xlsx(upload)
        if not rows:
            return JsonResponse({
                'success': False,
                'message_swa': 'Hakuna mistari yenye ID ya bidhaa',
                'message_eng': 'No rows with item IDs found',
            })
        preview_only = request.POST.get('preview') == '1' or request.GET.get('preview') == '1'
        if preview_only:
            preview = []
            for r in rows[:20]:
                preview.append({
                    'row': r.get('_row_num', 0),
                    'bidhaa_id': r.get('bidhaa_id'),
                    'jina_la_bidhaa': r.get('jina_la_bidhaa', ''),
                    'kundi': r.get('kundi', ''),
                    'aina': r.get('aina', ''),
                    'chapa': r.get('chapa', ''),
                })
            return JsonResponse({
                'success': True,
                'count': len(rows),
                'preview': preview,
            })
        try:
            offset = max(0, int(request.POST.get('offset') or 0))
        except (TypeError, ValueError):
            offset = 0
        try:
            limit = int(request.POST.get('limit') or 80)
        except (TypeError, ValueError):
            limit = 80
        limit = max(1, min(limit, 80))
        total = len(rows)
        batch = rows[offset:offset + limit]
        summary = apply_classify_rows(duka, intp, batch)
        processed = offset + len(batch)
        done = processed >= total
        updated = summary['updated']
        failed = summary['failed']
        return JsonResponse({
            'success': updated > 0 or (done and failed == 0),
            'updated': updated,
            'failed': failed,
            'skipped': summary['skipped'],
            'results': summary['results'],
            'offset': offset,
            'limit': limit,
            'processed': processed,
            'total': total,
            'done': done,
            'message_swa': f"Imesasishwa {updated}, {failed} hazikufanikiwa, {summary['skipped']} zimeachwa",
            'message_eng': f"Updated {updated}, {failed} failed, {summary['skipped']} skipped",
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Imeshindikana kusoma faili la Excel',
            'message_eng': 'Failed to read Excel file',
        })


# USAJIRI KUTOKA MATAWI MENGINE............................//
def _allowed_other_branch_perms(todo):
    duka = todo.get('duka')
    useri = todo.get('useri')
    if not duka or not useri or not getattr(duka, 'owner_id', None):
        return InterprisePermissions.objects.none()
    return (
        InterprisePermissions.objects.filter(
            user=useri,
            Allow=True,
            Interprise__owner=duka.owner,
        )
        .exclude(Interprise_id=duka.id)
        .select_related('Interprise')
        .order_by('Interprise__name')
    )


def _rangi_qty_total(rangi, uwiano):
    total = 0.0
    for r in rangi or []:
        sized = r.get('sized') or []
        if sized:
            for s in sized:
                total += (uwiano * float(s.get('idadi_jum') or 0)) + float(s.get('idadi_rej') or 0)
        else:
            total += (uwiano * float(r.get('idadi_jum') or 0)) + float(r.get('idadi_rej') or 0)
    return total


def _apply_rangi_to_stock(duka, src, produStock, reg, rangi):
    if not rangi:
        return
    uwiano = float(src.bidhaa.idadi_jum or 1)
    for r in rangi:
        rang = color_produ()
        if color_produ.objects.filter(pk=r.get('val') or 0, bidhaa=src.bidhaa).exists():
            rang = color_produ.objects.filter(pk=r.get('val'), bidhaa=src.bidhaa).last()
        else:
            rang.color_code = r.get('color_code') or '#ffffff'
            rang.color_name = r.get('color_name') or ''
            rang.nick_name = r.get('other_name') or ''
            rang.colored = True
            rang.bidhaa = src.bidhaa
            rang.save()

        color = produ_colored()
        color.bidhaa = produStock
        color.color = rang
        color.Interprise = duka
        color.idadi = (uwiano * float(r.get('idadi_jum') or 0)) + float(r.get('idadi_rej') or 0)
        color.owner = duka.owner.user
        color.save()

        regC = ColorChange()
        regC.change = reg
        regC.color = color
        regC.qty = float(color.idadi)
        regC.save()

        sized = r.get('sized') or []
        if sized:
            idd = 0
            for s in sized:
                if sizes.objects.filter(pk=s.get('val') or 0, color=rang.id).exists():
                    szs = sizes.objects.filter(pk=s.get('val'), color=rang.id).last()
                else:
                    szs = sizes()
                    szs.size = s.get('size') or ''
                    szs.color = rang
                    szs.save()
                szd = produ_size()
                szd.bidhaa = produStock
                szd.sized = szs
                szd.Interprise = duka
                szd.idadi = (uwiano * float(s.get('idadi_jum') or 0)) + float(s.get('idadi_rej') or 0)
                szd.owner = duka.owner.user
                szd.save()
                regS = SizeChange()
                regS.size = szd
                regS.color = regC
                regS.qty = float(szd.idadi)
                regS.save()
                idd += float(szd.idadi)
            color.idadi = idd
            color.save()
            regC.qty = idd
            regC.save()


def _register_item_from_other_stock(todo, request, stock_id, sup, idj, idr, rangi=None):
    duka = todo['duka']
    try:
        stock_id = int(stock_id)
        sup = int(sup or 0)
        idj = float(idj or 0)
        idr = float(idr or 0)
    except (TypeError, ValueError):
        return {'ok': False, 'swa': 'Taarifa si sahihi', 'eng': 'Invalid item data'}
    if not isinstance(rangi, list):
        rangi = []

    item = bidhaa_stoku.objects.filter(pk=stock_id, Interprise__owner=duka.owner.id)
    if not item.exists():
        return {
            'ok': False,
            'swa': 'Bidhaa haijatambulika kwenye tawi lolote',
            'eng': 'The item selected was not found in any owner branch',
        }
    src = item.last()
    if bidhaa_stoku.objects.filter(bidhaa=src.bidhaa, Interprise=duka.id).exists():
        return {
            'ok': False,
            'already': True,
            'swa': f'{src.bidhaa.bidhaa_jina} tayari imeshasajiriwa',
            'eng': f'{src.bidhaa.bidhaa_jina} is already registered',
        }

    uwiano = float(src.bidhaa.idadi_jum or 1)
    qty = (uwiano * idj) + idr
    if rangi:
        qty = _rangi_qty_total(rangi, uwiano)

    produStock = bidhaa_stoku()
    produStock.bidhaa = src.bidhaa
    produStock.idadi = qty
    produStock.Interprise = duka
    if wasambazaji.objects.filter(pk=sup, owner=duka.owner.user.id).exists():
        produStock.msambaji = wasambazaji.objects.get(pk=sup)
    else:
        produStock.msambaji = src.msambaji
    produStock.Bei_kununua = src.Bei_kununua
    produStock.Bei_kuuza = src.Bei_kuuza
    produStock.Bei_kuuza_jum = src.Bei_kuuza_jum
    produStock.op_name = UserExtend.objects.get(user=request.user)
    produStock.expire_date = src.expire_date
    produStock.sirio = src.sirio
    produStock.tanguliziwa = 0
    produStock.save()

    updateOrder({'itm': produStock, 'request': request, 'out': False})

    adjno = 1
    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
        adjno = stokAdjustment.objects.filter(Interprise=duka.id).last().code_num
    if adjno < 10:
        adj_str = '000' + str(adjno)
    elif adjno < 100:
        adj_str = '00' + str(adjno)
    elif adjno < 1000:
        adj_str = '0' + str(adjno)
    else:
        adj_str = str(adjno)

    adj = stokAdjustment()
    adj.Interprise = duka
    adj.date = datetime.datetime.now(tz=timezone.utc)
    adj.Recodeddate = date.today()
    adj.code = adj_str
    adj.code_num = adjno + 1
    adj.Na = todo['cheo']
    adj.registered = True
    if produStock.idadi > 0:
        adj.Ongezwa = True
    adj.save()

    reg = productChangeRecord()
    reg.prod = produStock
    reg.qty = produStock.idadi
    reg.adjst = adj
    reg.save()
    _apply_rangi_to_stock(duka, src, produStock, reg, rangi)
    return {'ok': True, 'name': src.bidhaa.bidhaa_jina}


@login_required(login_url='login')
def UsajiriTokaMatawi(request):
    todo = todoFunct(request)
    duka = todo.get('duka')
    if not duka or not duka.Interprise:
            return redirect('/userdash')
    branches = _allowed_other_branch_perms(todo)
    suppliers = wasambazaji.objects.filter(owner=duka.owner.user.id).order_by('jina')
    todo.update({
        'allowed_branches': branches,
        'branch_suppliers': suppliers,
    })
    return render(request, 'usajiri_toka_nje.html', todo)


@login_required(login_url='login')
def searchOtherBranchItems(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'items': []})
    try:
        todo = todoFunct(request)
        duka = todo.get('duka')
        if not duka or not duka.Interprise:
            return JsonResponse({'success': False, 'items': []})

        allowed = {
            p.Interprise_id: p.Interprise.name
            for p in _allowed_other_branch_perms(todo)
        }
        try:
            branch_ids = [int(x) for x in json.loads(request.POST.get('branches', '[]') or '[]')]
        except (TypeError, ValueError, json.JSONDecodeError):
            branch_ids = []
        branch_ids = [i for i in branch_ids if i in allowed]
        if not branch_ids:
            return JsonResponse({
                'success': False,
                'items': [],
                'message_swa': 'Chagua tawi angalau moja',
                'message_eng': 'Select at least one branch',
            })

        q = str(request.POST.get('q', '') or '').strip()
        local_ids = bidhaa_stoku.objects.filter(Interprise=duka).values_list('bidhaa_id', flat=True)
        qs = (
            bidhaa_stoku.objects.filter(
                Interprise_id__in=branch_ids,
                Interprise__owner=duka.owner,
            )
            .exclude(bidhaa_id__in=local_ids)
            .select_related('bidhaa', 'Interprise', 'msambaji', 'bidhaa__bidhaa_aina', 'bidhaa__kampuni')
            .order_by('bidhaa__bidhaa_jina', '-pk')
        )
        if q:
            qs = qs.filter(
                Q(bidhaa__bidhaa_jina__icontains=q)
                | Q(sirio__icontains=q)
                | Q(bidhaa__namba__icontains=q)
            )

        seen = set()
        rows = []
        bidhaa_ids = []
        for rec in qs.iterator():
            if rec.bidhaa_id in seen:
                continue
            seen.add(rec.bidhaa_id)
            bidhaa_ids.append(rec.bidhaa_id)
            uwiano = float(rec.bidhaa.idadi_jum or 1)
            rows.append({
                'id': rec.id,
                'bidhaa_id': rec.bidhaa_id,
                'bidhaaN': rec.bidhaa.bidhaa_jina,
                'ainaN': rec.bidhaa.bidhaa_aina.aina if rec.bidhaa.bidhaa_aina_id else '',
                'brand': rec.bidhaa.kampuni.kampuni_jina if rec.bidhaa.kampuni_id else '',
                'stName': rec.Interprise.name,
                'st': rec.Interprise_id,
                'msambaji_id': rec.msambaji_id or 0,
                'vendor': rec.msambaji.jina if rec.msambaji_id else '',
                'vipimo': rec.bidhaa.vipimo or '',
                'vipimoJum': rec.bidhaa.vipimo_jum or '',
                'uwiano': uwiano,
                'colorAttr': rec.bidhaa.colorAttr or '',
                'sirio': rec.sirio or '',
                'Bei_kuuza': float(rec.Bei_kuuza or 0),
                'img': '',
                'colors': [],
            })

        pics = {}
        colors_by_bidhaa = {}
        if bidhaa_ids:
            for im in picha_bidhaa.objects.filter(bidhaa_id__in=bidhaa_ids).select_related('picha'):
                if im.bidhaa_id in pics:
                    continue
                try:
                    pics[im.bidhaa_id] = im.picha.picha.url
                except Exception:
                    pics[im.bidhaa_id] = ''
            size_map = {}
            for sz in sizes.objects.filter(color__bidhaa_id__in=bidhaa_ids).order_by('pk'):
                size_map.setdefault(sz.color_id, []).append({'id': sz.id, 'size': sz.size})
            for cl in color_produ.objects.filter(bidhaa_id__in=bidhaa_ids, colored=True).order_by('pk'):
                colors_by_bidhaa.setdefault(cl.bidhaa_id, []).append({
                    'id': cl.id,
                    'color_code': cl.color_code or '#ffffff',
                    'color_name': cl.color_name or '',
                    'nick_name': cl.nick_name or '',
                    'sizes': size_map.get(cl.id, []),
                })
        for row in rows:
            row['img'] = pics.get(row['bidhaa_id'], '')
            row['colors'] = colors_by_bidhaa.get(row['bidhaa_id'], [])

        return JsonResponse({'success': True, 'items': rows})
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'items': [],
            'message_swa': 'Hitilafu wakati wa kutafuta',
            'message_eng': 'Search failed',
        })


@login_required(login_url='login')
def registeredItemsRegisterBulk(request):
    if request.method != 'POST':
        return JsonResponse({'success': False})
    try:
        todo = todoFunct(request)
        duka = todo.get('duka')
        if not duka or not duka.Interprise:
            return JsonResponse({'success': False})
        try:
            payload = json.loads(request.POST.get('items', '[]') or '[]')
        except (TypeError, ValueError, json.JSONDecodeError):
            payload = []
        if not isinstance(payload, list) or not payload:
            return JsonResponse({
                'success': False,
                'message_swa': 'Chagua bidhaa angalau moja',
                'message_eng': 'Select at least one item',
            })

        created, failed, skipped = 0, 0, 0
        errors = []
        for row in payload[:400]:
            try:
                result = _register_item_from_other_stock(
                    todo,
                    request,
                    row.get('itm'),
                    row.get('sup', 0),
                    row.get('idj', 0),
                    row.get('idr', 0),
                    row.get('rangi') or [],
                )
                if result.get('ok'):
                    created += 1
                elif result.get('already'):
                    skipped += 1
                else:
                    failed += 1
                    if result.get('swa'):
                        errors.append(result['swa'])
            except Exception:
                traceback.print_exc()
                failed += 1

        return JsonResponse({
            'success': created > 0,
            'created': created,
            'failed': failed,
            'skipped': skipped,
            'message_swa': f'Zimeongezwa {created}. Zilizokwisha {skipped}. Hazikufanikiwa {failed}.',
            'message_eng': f'Added {created}. Already registered {skipped}. Failed {failed}.',
            'errors': errors[:8],
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message_swa': 'Bidhaa hazijaongezwa kutokana na hitilafu',
            'message_eng': 'Items were not added, please try again',
        })

@login_required(login_url='login')
def kupunguzaBidhaa(request):  
    todo = todoFunct(request)
    duka = todo['duka']
    adjno = 1
    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                adjno = adj_no.code_num

    if adjno <10:
            adj_str = '000'+str(adjno)
    elif adjno <100 and adjno >=10:
            adj_str = '00' +str(adjno)    
    elif adjno <1000 and adjno >=100:
            adj_str = '0' +str(adjno)    
    elif adjno <10000 and adjno >=1000:
            adj_str =str(adjno)
    tumizi = matumizi.objects.filter(owner=duka.owner.user.id) 
    todo.update({
        'adjst':adj_str,
        'tumizi':tumizi,
    })        
    if not duka.Interprise:
        return redirect('/userdash')
    else:  
       return render(request,'Stokuadjustment.html',todo)

@login_required(login_url='login')
def kuongezaBidhaa(request):  
    todo = todoFunct(request)
    duka = todo['duka']
    adjno = 1
    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                adjno = adj_no.code_num

    if adjno <10:
            adj_str = '000'+str(adjno)
    elif adjno <100 and adjno >=10:
            adj_str = '00' +str(adjno)    
    elif adjno <1000 and adjno >=100:
            adj_str = '0' +str(adjno)    
    elif adjno <10000 and adjno >=1000:
            adj_str =str(adjno)

    todo.update({
        'adjst':adj_str
    })        
    if not duka.Interprise:
        return redirect('/userdash')
    else: 
      return render(request,'addStokuItems.html',todo)

@login_required(login_url='login')
def Zipungue(request):  
    if request.method == "POST":
        try:
                waste=int(request.POST.get('waste'))
                dimage=int(request.POST.get('dimage'))
                expire=int(request.POST.get('expire'))
                use=int(request.POST.get('use'))
                others=int(request.POST.get('others'))
                name = request.POST.get('matumizi')
                mpya = int(request.POST.get('newExp'))
                whch = request.POST.get('tumizi_id')
                #  fromStore=request.POST.get('kutokastoku')
                #  stoku_name=request.POST.get('stoku_name')
                desc=request.POST.get('desc')
                code=request.POST.get('code')
                tare=request.POST.get('date')
                itm=json.loads(request.POST.get('itm'))

                todo = todoFunct(request)
                duka = todo['duka']
                cheo = todo['cheo']

                if todo.get('shift_management_enabled') and not todo.get('shift_operation_allowed'):
                    return JsonResponse(shift_operation_block_payload(todo), status=403)


                if len(itm)>0 and ((cheo.stokAdjs and not cheo.viewi) or cheo.user == duka.owner)  :
                    adj = stokAdjustment()
        
                    adjno = 1
                    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                                adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                                adjno = adj_no.code_num

                    if adjno <10:
                            adj_str = '000'+str(adjno)
                    elif adjno <100 and adjno >=10:
                            adj_str = '00' +str(adjno)    
                    elif adjno <1000 and adjno >=100:
                            adj_str = '0' +str(adjno)    
                    elif adjno <10000 and adjno >=1000:
                            adj_str =str(adjno)

                    adj.Interprise = duka        
                    adj.date = datetime.datetime.now(tz=timezone.utc)        
                    adj.Recodeddate = tare 
                    adj.code_num = adjno + 1 
                    adj.Na = todo['cheo']
                    adj.desc = desc
                    adj.haribika = dimage
                    adj.tumika = use
                    adj.expire = expire
                    adj.others = others
                    adj.potea = waste
                    adj.op = True
                    if code != ''  :   
                        adj.code = code  
                    else:    
                        adj.code = adj_str    

                    adj.save()

                    for it in itm:
                        pr=bidhaa_stoku.objects.filter(pk=it['val'],Interprise=duka.id)
                        prc =  productChangeRecord()  
                        if pr.exists() and (pr.last().idadi >= it['idadi'] or pr.last().produced.notsure ):
                            
                            if pr.last().produced:
                                if pr.last().produced.notsure:
                                    productionList.objects.filter(pk=pr.last().produced.id).update(qty=F('qty')+float(it['idadi']))
                                else:
                                    pr.update(idadi=F('idadi')-float(it['idadi']))    
                            else: 
                                pr.update(idadi=F('idadi')-float(it['idadi']))
                                any_other = bidhaa_stoku.objects.filter(bidhaa=pr.last().bidhaa,idadi__gt=0,inapacha=True).exclude(pk=pr.last().id)
                                if pr.last().idadi == 0 and any_other.exists():
                                    pr.update(inapacha=True)
                                    lany = any_other.last()
                                    lany.inapacha = False
                                    lany.save()
                                    itm={
                                         "itm":pr.last(),
                                          "request":request,
                                          "out":True,
                                          "other":lany
                                    }

                                    updateOrder(itm)

                                

                            prc.prod=pr.last()
                            prc.qty=float(it['idadi'])
                            prc.adjst=adj
                            prc.save()

                            if len(it['color'])>0:
                                for cl in it['color']:
                                    rang = produ_colored.objects.get(pk=cl['color'],Interprise=duka)
                                
                                    adj_c = ColorChange()
                                    adj_c.change = prc
                                    adj_c.color = rang
                                    adj_c.qty = float(cl['idadi'])
                                    adj_c.save()

                                    rang.idadi = float(rang.idadi) - float(cl['idadi'])
                                    rang.save()

                                    if len(it['size'])>0: 
                                        for sz in it['size']:
                                            if sz['color'] == cl['color']: 
                                                szd = produ_size.objects.get(pk=sz['size'])
                                                adj_sz = SizeChange()
                                                adj_sz.qty = float(sz['idadi'])
                                                adj_sz.color = adj_c
                                                adj_sz.size = szd
                                                adj_sz.save()
                                                szd.idadi=float(szd.idadi) - float(sz['idadi'])
                                                szd.save()
                    to_comfirm = InterprisePermissions.objects.filter(Interprise=duka.id,Allow=True)
                    if to_comfirm.exists():
                        for tn in to_comfirm:
                            comf = stockAdjst_confirm()
                            comf.userP = tn
                            comf.adjs = adj
                            comf.save()
                    stockAdjst_confirm.objects.filter(userP=todo['cheo'].id).update(confirmed=True,tarehe=datetime.datetime.now(tz=timezone.utc)) 
                    
                  
                  #MATUMIZI .......................................//
                    if (mpya or matumizi.objects.filter(pk=whch,owner=duka.owner.user).exists()):
                        if  mpya:
                            if matumizi.objects.filter(matumizi__istartswith=name,owner=duka.owner.user).exists():
                                matum = matumizi.objects.filter(matumizi__istartswith=name,owner=duka.owner.user).last()
                            else:
                                    matum = matumizi()
                                    matum.owner = duka.owner.user
                                    matum.matumizi = name
                                    matum.save()
                        else:
                            matum = matumizi.objects.get(pk=whch,owner=duka.owner.user)  

                        rec = rekodiMatumizi()
                        rec.Interprise=duka
                        rec.matumizi = matum 

                        amo = productChangeRecord.objects.filter(adjst=adj.id).aggregate(sumi=Sum(F("qty")*F('prod__Bei_kununua')/F('prod__bidhaa__idadi_jum'),output_field=FloatField()))['sumi']
                        
                        rec.tarehe = datetime.datetime.now(tz=timezone.utc)
                        rec.date = tare
                        rec.kiasi = float(amo)
                        rec.by = todo['cheo']
                        rec.maelezo = desc
                        rec.adjst = adj
                        
                        rec.save()
                    
                    data={
                        'bil':adj.id,
                        'success':True,
                        'msg_swa':'Bidhaa zimepunguzwa stoku',
                        'msg_eng':'Items reduced from stock'
                    }           

                    return JsonResponse(data)                 
                else:
                    data={
                         'success':False,
                        'msg_swa':'Hauna Ruhusa ya kufanya oparesheni hii kwa sasa ',
                        'msg_eng':'You have no permission for stock adjustments'
                    }   
                    return JsonResponse(data)
        except:
            data={
                'success':False,
                'msg_swa':'Oparesheni haikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
                'msg_eng':'The operation was not successfully please try again'
            }     

        return JsonResponse(data)    
    else:
        return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def Ziongezeke(request):  
    if request.method == "POST":
        try:
           
                nw=int(request.POST.get('nw'))
                sup=int(request.POST.get('sup',0))
                 #  fromStore=request.POST.get('kutokastoku')
                #  stoku_name=request.POST.get('stoku_name')
                desc=request.POST.get('desc')
                code=request.POST.get('code')
                tare=request.POST.get('date')
                itm=json.loads(request.POST.get('itm'))

                todo = todoFunct(request)
                duka = todo['duka']
                cheo = todo['cheo']

                if todo.get('shift_management_enabled') and not todo.get('shift_operation_allowed'):
                    return JsonResponse(shift_operation_block_payload(todo), status=403)


                if len(itm)>0 and ((cheo.stokAdjs and not cheo.viewi) or cheo.user == duka.owner)  :
                    adj = stokAdjustment()
        
                    adjno = 1
                    if stokAdjustment.objects.filter(Interprise=duka.id).exists():
                                adj_no = stokAdjustment.objects.filter(Interprise=duka.id).last()      
                                adjno = adj_no.code_num

                    if adjno <10:
                            adj_str = '000'+str(adjno)
                    elif adjno <100 and adjno >=10:
                            adj_str = '00' +str(adjno)    
                    elif adjno <1000 and adjno >=100:
                            adj_str = '0' +str(adjno)    
                    elif adjno <10000 and adjno >=1000:
                            adj_str =str(adjno)

                    adj.Interprise = duka        
                    adj.date = datetime.datetime.now(tz=timezone.utc)        
                    adj.Recodeddate = tare 
                    adj.code_num = adjno + 1 
                    adj.Na = todo['cheo']
                    adj.desc = desc
                    adj.Ongezwa = True
                    
                    adj.op = True
                    if code != ''  :   
                        adj.code = code  
                    else:    
                        adj.code = adj_str    

                    adj.save()

                    for it in itm:
                        pr=bidhaa_stoku.objects.filter(pk=it['val'],Interprise=duka.id)
                        prc =  productChangeRecord()  
                        lpr = pr.last()
                        if pr.exists() :
                            if nw:
                                npr = bidhaa_stoku()
                                
                                npr.bidhaa = lpr.bidhaa
                                npr.Interprise = duka
                                npr.idadi = float(it['idadi'])
                                supl = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)
                                if supl.exists():
                                    npr.msambaji = supl.last()
                                npr.Bei_kununua = lpr.Bei_kununua
                                npr.Bei_kuuza = lpr.Bei_kuuza
                                npr.Bei_kuuza_jum = lpr.Bei_kuuza_jum
                                npr.op_name = todo['useri']
                                npr.sirio = lpr.sirio
                                npr.ongezwa = adj
                                npr.save()
                                lpr = npr
                                itm={

                                    "itm":npr,
                                    "request":request,
                                    "out":False
                                    }

                                updateOrder(itm)

                            else:
                                pr.update(idadi=F('idadi')+float(it['idadi']))

                            prc.prod=lpr

                            prc.qty=float(it['idadi'])
                            prc.adjst=adj
                            prc.save()

                            if len(it['color'])>0:
                                for cl in it['color']:
                                    rang = produ_colored.objects.get(pk=cl['color'],Interprise=duka)
                                    cQ = rang.idadi 
                                    if nw:
                                        lcl = rang
                                        rang = produ_colored()
                                        rang.bidhaa = lpr
                                        rang.color = lcl.color
                                        rang.Interprise = duka
                                        rang.owner = duka.owner.user
                                        cQ = 0
                                    rang.idadi = float(cQ) + float(cl['idadi'])
                                    rang.save()    

                                    adj_c = ColorChange()
                                    adj_c.change = prc
                                    adj_c.color = rang
                                    adj_c.qty = float(cl['idadi'])
                                    adj_c.save()
                                          


                                    if len(it['size'])>0: 
                                        for sz in it['size']:
                                            if sz['color'] == cl['color']: 
                                                szd = produ_size.objects.get(pk=sz['size'])
                                                sQ = szd.idadi
                                                if nw:
                                                    lszd = szd
                                                    sQ = 0
                                                    szd = produ_size()
                                                    szd.bidhaa = lszd.bidhaa
                                                    szd.sized = lszd.sized
                                                    szd.Interprise = duka
                                                    szd.owner = duka.owner.user

                                                szd.idadi=float(sQ) + float(sz['idadi'])
                                                szd.save()
                                                adj_sz = SizeChange()
                                                adj_sz.qty = float(sz['idadi'])
                                                adj_sz.color = adj_c
                                                adj_sz.size = szd
                                                adj_sz.save()

                                         
                    to_comfirm = InterprisePermissions.objects.filter(Interprise=duka.id,Allow=True)
                   
                    if to_comfirm.exists():
                        for tn in to_comfirm:
                            comf = stockAdjst_confirm()
                            comf.userP = tn
                            comf.adjs = adj
                            comf.save()

                    stockAdjst_confirm.objects.filter(userP=todo['cheo'].id).update(confirmed=True,tarehe=datetime.datetime.now(tz=timezone.utc))        

                    data={
                        'bil':adj.id,
                        'success':True,
                        'msg_swa':'Bidhaa zimepunguzwa stoku',
                        'msg_eng':'Items reduced from stock'
                    }           

                    return JsonResponse(data)                 
                else:
                    data={
                         'success':False,
                        'msg_swa':'Hauna Ruhusa ya kufanya oparesheni hii kwa sasa ',
                        'msg_eng':'You have no permission for stock adjustments'
                    }                     
       
        except:
            data={
                'success':False,
                'msg_swa':'Oparesheni haikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
                'msg_eng':'The operation was not successfully please try again'
            }     

        return JsonResponse(data)    
    else:
        return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def Ziruditena(request):
    if request.method == "POST":
        try:
            adj=request.POST.get('adj',0)
            todo = todoFunct(request)
            duka = todo['duka']
            adjs = stokAdjustment.objects.filter(pk=adj,Interprise=duka.id)

            if adjs.exists():
                adjm  = adjs.last()
               
                if adjm.Na == todo['cheo'] or duka.owner == todo['useri']:
                    prodList = productChangeRecord.objects.filter(adjst=adjm.id)
                    adjColor = ColorChange.objects.filter(change__adjst=adjm.id)
                    adjSize = SizeChange.objects.filter(color__change__adjst=adjm.id)
                    if prodList.exists():
                        for l in prodList:
                            if adjm.Ongezwa:
                                 bidhaa_stoku.objects.filter(pk=l.prod.id).update(idadi=F('idadi')-l.qty)
                            else:
                                 bidhaa_stoku.objects.filter(pk=l.prod.id).update(idadi=F('idadi')+l.qty)
                    if adjColor.exists():
                        for c in adjColor:
                            if adjm.Ongezwa:
                               produ_colored.objects.filter(pk=c.color.id).update(idadi=F('idadi')-c.qty)        
                            else:
                               produ_colored.objects.filter(pk=c.color.id).update(idadi=F('idadi')+c.qty)        

                                
                    if adjSize.exists():
                        for s in adjSize:
                          if adjm.Ongezwa:  
                             produ_size.objects.filter(pk=s.size.id).update(idadi=F('idadi')-s.qty)    
                          else:
                             produ_size.objects.filter(pk=s.size.id).update(idadi=F('idadi')+s.qty)    
                                                
                    #  Check whether no other inputs recorded
                    adjs.update(full_Return=True,Na=todo['cheo'])
                    rekodiMatumizi.objects.filter(adjst=adjm.id).delete()


                                         
                    to_comfirm = InterprisePermissions.objects.filter(Interprise=duka.id,Allow=True)
                   
                    if to_comfirm.exists():
                        for tn in to_comfirm:
                            comf = stockAdjst_confirm()
                            comf.userP = tn
                            comf.adjs = adjm
                            comf.Return = 1
                            comf.save()

                    stockAdjst_confirm.objects.filter(userP=todo['cheo'].id).update(confirmed=True,tarehe=datetime.datetime.now(tz=timezone.utc))        


                    data = {
                        'success':True,
                        'msg_swa':'Kitendo cha Kutengua marekebisho ya kuongeza/kupunguza yamefanikiwa ',
                        'msg_eng':'Stock adjustment undo was succefully',
                                     
                    
                    }

                    return JsonResponse(data)
                else:
                    data={
                        'success':False,
                        'msg_swa':'Huna ruhusa ya kufanya hivyo kwa sasa',
                        'msg_eng':'You have no permission for this action'
                    }

                    return JsonResponse(data)
            else:
                data={
                    'success':False,
                    'msg_eng':'Adjustment not Found',
                    'msg_swa':'Orodha ya marekebisho stoku haikupatikana'
                } 

                return JsonResponse(data)       
        except:
                data={
                    'success':False,
                    'msg_swa':'Oparesheni haikufanikiwa tafadhari jaribu tena',
                    'msg_eng':'Oparation was not successfully please try a'
                }
                return JsonResponse(data)
    else:
        return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def futaKabisa(request):
    if request.method == "POST":
        try:
            adj=request.POST.get('adj',0)
            todo = todoFunct(request)
            duka = todo['duka']
            adjs = stokAdjustment.objects.filter(pk=adj,Interprise=duka.id)

            if adjs.exists():
                adjm  = adjs.last()
               
                if  duka.owner == todo['useri']:
                    
                    data = {
                            'success':True,
                            'msg_swa':'Kitendo cha kurekebisha stoku kutokana na marekebisho ya kuongeza/kupunguza yamefanikiwa ',
                            'msg_eng':'Stock adjustment undo was succefully',
                             'dl':1           
                        
                        }

                    confrm=stockAdjst_confirm.objects.filter(adjs=adjm,Return=True).exclude(userP=todo['cheo'].id) 
                    if not confrm.exists() or confrm.filter(confirmed=True).exists():
                        adjs.delete()      
                    else:
                        data = {
                            'success':False,
                            'msg_swa':'Kitendo hakikufanikiwa kwa sababu ya kutokuwepo uhakiki wa angalau mtumiaji mmoja kati ya waliopo kuhakiki',
                            'msg_eng':'The action was not successfully because no one else confirmed the undo of this adjustment'
                        }

                    

                    return JsonResponse(data)
                else:
                    data={
                        'success':False,
                        'msg_swa':'Huna ruhusa ya kufanya hivyo kwa sasa',
                        'msg_eng':'You have no permission for this action'
                    }

                    return JsonResponse(data)
            else:
                data={
                    'success':False,
                    'msg_eng':'Adjustment not Found',
                    'msg_swa':'Orodha ya marekebisho stoku haikupatikana'
                } 

                return JsonResponse(data)       
        except:
                data={
                    'success':False,
                    'msg_swa':'Oparesheni haikufanikiwa tafadhari jaribu tena',
                    'msg_eng':'Oparation was not successfully please try a'
                }
                return JsonResponse(data)
    else:
        return render(request,'pagenotFound.html',todoFunct(request))


@login_required(login_url='login')
def stokAdjFunct(request):
    undo = int(request.GET.get('un',0))
    todo  = todoFunct(request)
    duka=todo['duka']
    
    adjs = stokAdjustment.objects.filter(Interprise=duka,full_Return=undo).exclude(registered=True)

        
     
    num = adjs.count()
    adj = adjs.order_by("-pk")

    
    p=Paginator(adj,15)
    page_num =request.GET.get('page',1)


   
    try:
          page = p.page(page_num)

    except EmptyPage:
         page= p.page(1)

    pg_number = p.num_pages
    calpage = []

    for p in page:
            lis_t = productChangeRecord.objects.filter(adjst=p.id).annotate(uwiano=F('prod__bidhaa__idadi_jum'),thamani=F('prod__Bei_kununua'))
            tot = lis_t.aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']


            lis_t2 = lis_t.filter(prod__produced__production__production__Interprise=duka.id,thamani=0)

            if lis_t2.exists():
                itm_cost = 0
                for li in lis_t2:
                    pdcd = bidhaa_stoku.objects.filter(produced__production__production=li.prod.produced.production.production.id)
                    
                    # prices sum for all produced on this produced
                    prices_sum = pdcd.aggregate(sum=Sum(F('Bei_kuuza')*F('produced__qty')))['sum']
                    
                    # cost of items used for production.....
                    mat_cost = productChangeRecord.objects.filter(adjst__production=li.prod.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    
                    #Other expenses .........................//
                    exp = toaCash.objects.filter(produxn__produxn=li.prod.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    
                    prod_sumu = float(mat_cost)

                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prc = li.prod.Bei_kuuza*li.prod.produced.qty
                        pr_ratio = prc/prices_sum
                        prQty = float(li.prod.produced.qty)
                        if prQty == 0 :
                            itm_cost = 0
                        else:    
                            itm_cost = (float(pr_ratio) * float(prod_sumu)  ) / float(li.prod.produced.qty)
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        itm_cost = float(prod_sumu)/float(qtysm)  

                    tot = float(tot) + float(float(itm_cost)*float(li.qty))                 


            calpage.append({
                'ad':p,
                'total':tot
            })
            

    todo.update({
    'p_num':page_num,
     'pages':pg_number,
    'adj_num':num,
     'page':page,
    'bili':calpage,      
    'un':undo,
    })

    return todo

@login_required(login_url='login')
def AllAdjs(request):
#     manunuzi.objects.filter(Q(pk=336) | Q( pk=334) | Q(pk=335) ).delete() 
    todo = stokAdjFunct(request)
    # stokAdjustment.objects.filter(Interprise=todo['duka'].id).delete()   
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
      return render(request,'allAdjst.html',todo)

@login_required(login_url='login')
def viewAdjst(request): 
    try:
        todo = stokAdjFunct(request)
        duka = todo['duka']
        adj=request.GET.get('item_valued',0)
        code=request.GET.get('code',0)
        undo=request.GET.get('un',0)

        adjst = stokAdjustment.objects.filter(Q(pk=adj)|Q(code=code),Interprise=duka.id,full_Return=undo)

        if adjst.exists():
            the_bill = adjst.last()
            lis_t = productChangeRecord.objects.filter(adjst=the_bill.id)
            reList = []

            for li in lis_t:
                pic = picha_bidhaa.objects.filter(bidhaa=li.prod.bidhaa.id)
                picha=''
                if pic.exists() and pic.last().picha.picha:
                    picha = pic.last().picha.picha.url

                itm_cost = 0
                if li.prod.produced:
                    pdcd = bidhaa_stoku.objects.filter(produced__production__production=li.prod.produced.production.production.id)
                    
                    # prices sum for all produced on this produced
                    prices_sum = pdcd.aggregate(sum=Sum(F('Bei_kuuza')*F('produced__qty')))['sum']
                    
                    # cost of items used for production.....
                    mat_cost = productChangeRecord.objects.filter(adjst__production=li.prod.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    
                    #Other expenses .........................//
                    exp = toaCash.objects.filter(produxn__produxn=li.prod.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    
                    prod_sumu = float(mat_cost)

                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prs = li.prod.Bei_kuuza*li.prod.produced.qty
                        pr_ratio = prs/prices_sum
                        itm_cost = (float(pr_ratio) * float(prod_sumu)) / float(li.prod.produced.qty)    
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        itm_cost = float(prod_sumu) /float(qtysm)   

                reList.append({
                    'itm':li,
                    'picha':picha,
                    'cost':itm_cost,
                    'produced':int(li.prod.produced is not None)
                })


            color = ColorChange.objects.filter(change__adjst=the_bill.id)
            size = SizeChange.objects.filter(color__change__adjst=the_bill.id)

            comfirm_ = stockAdjst_confirm.objects.filter(adjs=the_bill.id)
            uc = stockAdjst_confirm.objects.filter(adjs=the_bill.id,userP=todo['cheo'].id,confirmed=False,dinied=False)
            
            
            bei_u = []
            for li in lis_t:
                the_bei = bei_za_bidhaa.objects.filter(item=li.prod.bidhaa.id)
                for p in the_bei:
                    bei = [{
                        'unit':p.jina,
                        'qty':p.idadi,
                        'price':p.bei,
                        'prod':p.item.id

                    }]
                    bei_u+=bei 

            prod_sum = 0    
            # cost by purchase prise
            tot = lis_t.exclude(prod__produced__production__production__Interprise=duka.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']   
           
            #Cost throug production 
            tot2 = lis_t.filter(prod__produced__production__production__Interprise=duka.id)
            if tot:
                prod_sum =  tot              
            
            if tot2.exists():
                for ps in tot2:
                    prdcd =bidhaa_stoku.objects.filter(produced__production__production=ps.prod.produced.production.production.id) 
                   
                    
                    prices_sum = prdcd.aggregate(sum=Sum(F('Bei_kuuza')*F('produced__qty')))['sum']
                   
                    mat_t = productChangeRecord.objects.filter(adjst__production=ps.prod.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    exp = toaCash.objects.filter(produxn__produxn=ps.prod.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    prod_sumu = float(mat_t)
                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prc = ps.prod.Bei_kuuza * ps.prod.produced.qty
                        pr_ratio = prc/prices_sum
                        prod_sum += ((float(pr_ratio) * float(ps.qty) * float(prod_sumu)) / float(ps.prod.produced.qty))  
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        prod_sum += float(prod_sumu) *float(ps.qty)/float(qtysm)
                      


                        
                        


            
                    
            
            todo.update(
                {
                    'list':reList,
                    'color':color,
                    'size':size,
                    'prices':bei_u,
                    'the_bill':the_bill,
                    'cm':comfirm_.filter(Return=0),
                    'cmR':comfirm_.filter(Return=1),
                    'uc':uc,
                    'total':prod_sum,
                    'un':undo
                    # 'all_sum':tot+prod_sum
                }
            )
            if not duka.Interprise:
                return redirect('/userdash')
            else: 
               return render(request,'viewAdjst.html',todo) 
        else:
            adjstI = stokAdjustment.objects.filter(Q(pk=adj)|Q(code=code))
            if adjstI.exists():
                duka = adjstI.last().Interprise
                per = InterprisePermissions.objects.filter(user=todo['useri'].id,Allow=True,Interprise=duka.id)
                if per.exists():
                    InterprisePermissions.objects.filter(user=todo['useri'].id).update(default=False)
                    per.update(default=True)

                    return redirect(request,'/stoku/viewAdjst?item_valued='+str(adj)+'un='+str(undo))
                else:
                   return render(request,'pagenotFound.html',todoFunct(request))       
            else:
               return render(request,'pagenotFound.html',todoFunct(request))            

    except:
        return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def printAdjstNames(request): 
    try:
        todo = stokAdjFunct(request)
        duka = todo['duka']
        adj=request.GET.get('item_valued',0)
        code=request.GET.get('code',0)
        langSel = int(request.GET.get('lang',0))
        undo = int(request.GET.get('un',0))

        adjst = stokAdjustment.objects.filter(pk=adj,Interprise=duka.id)

        if adjst.exists():
            the_bill = adjst.last()
           

            comfirm_ = stockAdjst_confirm.objects.filter(adjs=the_bill.id)
            
            
            todo.update(
                {
                    
                    'the_bill':the_bill,
                    'cm':comfirm_.filter(Return=undo),
                    'langSel':langSel
                    
                    # 'all_sum':tot+prod_sum
                }
            )
            if not duka.Interprise:
                return redirect('/userdash')
            else: 
              return render(request,'printAdjstNames.html',todo) 

        else:
           
          return render(request,'pagenotFound.html',todoFunct(request))            

    except:
        return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def printAdjst(request): 
    try:
        todo = stokAdjFunct(request)
        duka = todo['duka']
        adj=request.GET.get('item_valued',0)
        code=request.GET.get('code',0)
        langSel = int(request.GET.get('lang',0))

        

        adjst = stokAdjustment.objects.filter(Q(pk=adj)|Q(code=code),Interprise=duka.id)

        if adjst.exists():
            the_bill = adjst.last()
            lis_t = productChangeRecord.objects.filter(adjst=the_bill.id)
            reList = []

            for li in lis_t:
                pic = picha_bidhaa.objects.filter(bidhaa=li.prod.bidhaa.id)
                picha=''
                if pic.exists() and pic.last().picha.picha:
                    picha = pic.last().picha.picha.url

                itm_cost = 0
                if li.prod.produced:
                    pdcd = bidhaa_stoku.objects.filter(produced__production__production=li.prod.produced.production.production.id)
                    
                    # prices sum for all produced on this produced
                    prices_sum = pdcd.aggregate(sum=Sum(F('Bei_kuuza')*F('produced__qty')))['sum']
                    
                    # cost of items used for production.....
                    mat_cost = productChangeRecord.objects.filter(adjst__production=li.prod.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    
                    #Other expenses .........................//
                    exp = toaCash.objects.filter(produxn__produxn=li.prod.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    
                    prod_sumu = float(mat_cost)

                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prs = li.prod.Bei_kuuza*li.prod.produced.qty
                        pr_ratio = prs/prices_sum
                        itm_cost = (float(pr_ratio) * float(prod_sumu)) / float(li.prod.produced.qty)    
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        itm_cost = float(prod_sumu) /float(qtysm)   

                reList.append({
                    'itm':li,
                    'picha':picha,
                    'cost':itm_cost,
                    'produced':int(li.prod.produced is not None)
                })


            color = ColorChange.objects.filter(change__adjst=the_bill.id)
            size = SizeChange.objects.filter(color__change__adjst=the_bill.id)

            comfirm_ = stockAdjst_confirm.objects.filter((Q(confirmed=True)|Q(dinied=True)),adjs=the_bill.id)
            uc = stockAdjst_confirm.objects.filter(adjs=the_bill.id,userP=todo['cheo'].id,confirmed=False,dinied=False)
            
            
            bei_u = []
            for li in lis_t:
                the_bei = bei_za_bidhaa.objects.filter(item=li.prod.bidhaa.id)
                for p in the_bei:
                    bei = [{
                        'unit':p.jina,
                        'qty':p.idadi,
                        'price':p.bei,
                        'prod':p.item.id

                    }]
                    bei_u+=bei 

            prod_sum = 0    
            # cost by purchase prise
            tot = lis_t.exclude(prod__produced__production__production__Interprise=duka.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']   
           
            #Cost throug production 
            tot2 = lis_t.filter(prod__produced__production__production__Interprise=duka.id)
            if tot:
                prod_sum =  tot              
            
            if tot2.exists():
                for ps in tot2:
                    prdcd =bidhaa_stoku.objects.filter(produced__production__production=ps.prod.produced.production.production.id) 
                   
                    
                    prices_sum = prdcd.aggregate(sum=Sum(F('Bei_kuuza')*F('produced__qty')))['sum']
                   
                    mat_t = productChangeRecord.objects.filter(adjst__production=ps.prod.produced.production.production.id).annotate(thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum')).aggregate(sum=Sum(F('thamani')*F('qty')/F('uwiano')))['sum']
                    exp = toaCash.objects.filter(produxn__produxn=ps.prod.produced.production.production.id).aggregate(sum=Sum(F('Amount')))['sum']
                    prod_sumu = float(mat_t)
                    if exp:
                        prod_sumu += float(exp)  

                    if prices_sum > 0:
                        prc = ps.prod.Bei_kuuza * ps.prod.produced.qty
                        pr_ratio = prc/prices_sum
                        prod_sum += ((float(pr_ratio) * float(ps.qty) * float(prod_sumu)) / float(ps.prod.produced.qty))  
                    else:
                        qtysm = pdcd.aggregate(sum=Sum('produced__qty'))['sum']
                        prod_sum += float(prod_sumu) *float(ps.qty)/float(qtysm)
                      


                        
                        


            
                    
            
            todo.update(
                {
                    'list':reList,
                    'color':color,
                    'size':size,
                    'prices':bei_u,
                    'the_bill':the_bill,
                    'cm':comfirm_,
                    'uc':uc,
                    'total':prod_sum,
                    'langSel':langSel
                }
            )
            if not duka.Interprise:
                return redirect('/userdash')
            else: 
                return render(request,'printAdj.html',todo) 
        else:
            adjstI = stokAdjustment.objects.filter(Q(pk=adj)|Q(code=code))
            if adjstI.exists():
                duka = adjstI.last().Interprise
                per = InterprisePermissions.objects.filter(user=todo['useri'].id,Allow=True,Interprise=duka.id)
                if per.exists():
                    InterprisePermissions.objects.filter(user=todo['useri'].id).update(default=False)
                    per.update(default=True)
                    if not duka.Interprise:
                        return redirect('/userdash')
                    else: 
                        return render(request,'/stoku/viewAdjst?item_valued='+str(adj))
                else:
                   return render(request,'pagenotFound.html',todoFunct(request))       
            else:
               return render(request,'pagenotFound.html',todoFunct(request))            

    except:
        return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def comfirmAdst(request):
    if request.method == "POST":
        try:
            todo = todoFunct(request)
            duka = todo['duka']  
            ad = request.POST.get('adj',0)
            desc = request.POST.get('desc')
            comf = int(request.POST.get('comf',0))
            deny = int(request.POST.get('deny',0))

            

            adj = stockAdjst_confirm.objects.filter(adjs=ad,userP=todo['cheo'].id)
           

            if adj.exists():
                adj.update(tarehe=datetime.datetime.now(tz=timezone.utc),confirmed=comf,dinied=deny,desc=desc)

                data = {
                    'success':True,
                    'msg_swa':'Umefanikiwa kuhakiki marekebisho yaliyofanyika stoku',
                    'msg_eng':'You have successfully comfirmed the stoku adjustment recorded'
                }

                return JsonResponse(data)
        except:
            data={
                'success':False,
                'msg_swa':'Uhakiki haukufanikiwa tafadhari jaribu tena kwa usahihi',
                'msg_eng':'Adjustment comfirm was not successfully'
            }   

            return JsonResponse(data)

from PIL import Image as PILImage
import io

def generate_avg_hash(img_file, size=16):
    img = PILImage.open(img_file).convert('L').resize((size, size), PILImage.LANCZOS)
    pixels = list(img.getdata())
    avg = sum(pixels) / len(pixels)
    # Tunairudisha kama String ya 0 na 1 ili iwe rahisi kusave kwenye CharField
    return "".join(['1' if p > avg else '0' for p in pixels])          
  

from django.db.models import F
from PIL import Image as PILImage
import io

@login_required(login_url='login')
def tafutaPicha(request):
    if request.method == "POST":
        try:
            from django.core.files.storage import default_storage

            uploaded_img = request.FILES.get('IMG')

            if not uploaded_img:
                return JsonResponse({'success': False, 'msg_swa': 'Picha inahitajika', 'msg_eng': 'Image required'})

            scope = request.POST.get('scope', 'wilaya')
            allowed_scopes = {'wilaya', 'mkoa', 'kanda', 'nchi'}
            if scope not in allowed_scopes:
                scope = 'wilaya'

            # 1. Soma text/terms kutoka Google Vision
            uploaded_img.seek(0)
            vision_data = picha_to_text(uploaded_img)
            query_terms = vision_terms_set(vision_data)

            # 2. Eneo la mtumiaji: wilaya → mkoa → kanda → nchi
            todo = todoFunct(request)
            useri = todo['useri']

            place_ids = {
                'wilaya': None,
                'mkoa': None,
                'kanda': None,
                'nchi': None,
            }

            if useri and useri.mtaa and useri.mtaa.kata and useri.mtaa.kata.wilaya:
                place_ids['wilaya'] = useri.mtaa.kata.wilaya.id
                if useri.mtaa.kata.wilaya.mkoa:
                    place_ids['mkoa'] = useri.mtaa.kata.wilaya.mkoa.id
                    if useri.mtaa.kata.wilaya.mkoa.kanda:
                        place_ids['kanda'] = useri.mtaa.kata.wilaya.mkoa.kanda.id
                        if useri.mtaa.kata.wilaya.mkoa.kanda.nchi:
                            place_ids['nchi'] = useri.mtaa.kata.wilaya.mkoa.kanda.nchi.id

            pic_fields = (
                'bidhaa_id',
                'bidhaa__bidhaa_jina',
                'picha__picha',
                'picha__picha_hash',
            )

            def pic_url_from(pic):
                pic_name = pic.get('picha__picha')
                if not pic_name:
                    return ''
                pic_name = str(pic_name)
                if pic_name.startswith('http://') or pic_name.startswith('https://'):
                    return pic_name
                try:
                    return default_storage.url(pic_name)
                except Exception:
                    return f"/media/{pic_name.lstrip('/')}"

            PIC_CANDIDATE_LIMIT = 800
            MATCH_STOCK_LIMIT = 80
            LOCATIONS_PER_ITEM = 8
            PLACES_PER_ITEM = 40

            best_matches = {}
            if query_terms:
                pics_qs = picha_bidhaa_by_terms(query_terms).values(*pic_fields)[:PIC_CANDIDATE_LIMIT]
                for pic in pics_qs:
                    scored_row = score_vision_match(query_terms, pic.get('picha__picha_hash'))
                    if not scored_row:
                        continue
                    bidhaa_id = pic['bidhaa_id']
                    current = best_matches.get(bidhaa_id)
                    if (not current) or (scored_row['similarity'] > current['similarity']):
                        best_matches[bidhaa_id] = {
                            'bidhaa_id': bidhaa_id,
                            'jina': pic['bidhaa__bidhaa_jina'],
                            'picha': pic_url_from(pic),
                            'similarity': scored_row['similarity'],
                            'distance': scored_row['distance'],
                            'bidhaa_stoku_id': None,
                            'shop_id': None,
                            'locations': [],
                            'scopes': {
                                'wilaya': False,
                                'mkoa': False,
                                'kanda': False,
                                'nchi': False,
                            },
                        }

            if len(best_matches) > MATCH_STOCK_LIMIT:
                top_ids = [
                    row['bidhaa_id']
                    for row in sorted(best_matches.values(), key=lambda x: x['similarity'], reverse=True)[:MATCH_STOCK_LIMIT]
                ]
                best_matches = {bid: best_matches[bid] for bid in top_ids}

            stock_rows = []
            if best_matches:
                stock_rows = list(bidhaa_stoku.objects.filter(
                    bidhaa_id__in=list(best_matches.keys()),
                    Interprise__marketing__gt=0,
                ).values(
                'id',
                'bidhaa_id',
                'Interprise_id',
                'Interprise__name',
                'Interprise__marketing',
                'Interprise__mtaa__mtaa',
                    'Interprise__mtaa__kata_id',
                'Interprise__mtaa__kata__kata',
                    'Interprise__mtaa__kata__wilaya_id',
                'Interprise__mtaa__kata__wilaya__wilaya',
                    'Interprise__mtaa__kata__wilaya__mkoa_id',
                    'Interprise__mtaa__kata__wilaya__mkoa__mkoa',
                    'Interprise__mtaa__kata__wilaya__mkoa__kanda_id',
                    'Interprise__mtaa__kata__wilaya__mkoa__kanda__kanda',
                    'Interprise__mtaa__kata__wilaya__mkoa__kanda__nchi_id',
                ))

            id_keys = {
                'wilaya': 'Interprise__mtaa__kata__wilaya_id',
                'mkoa': 'Interprise__mtaa__kata__wilaya__mkoa_id',
                'kanda': 'Interprise__mtaa__kata__wilaya__mkoa__kanda_id',
                'nchi': 'Interprise__mtaa__kata__wilaya__mkoa__kanda__nchi_id',
            }
            scope_order = ('wilaya', 'mkoa', 'kanda', 'nchi')

            def stock_scopes(st):
                flags = {'wilaya': False, 'mkoa': False, 'kanda': False, 'nchi': False}
                marketing = int((st.get('Interprise__marketing') if isinstance(st, dict) else 0) or 0)
                if marketing <= 0:
                    return flags
                for level in scope_order:
                    wanted = place_ids.get(level)
                    if wanted and st.get(id_keys[level]) == wanted:
                        flags[level] = True
                if not any(place_ids.values()):
                    flags['nchi'] = True
                return flags

            by_bid = {}
            for st in stock_rows:
                bid = st['bidhaa_id']
                if bid not in by_bid:
                    by_bid[bid] = []
                by_bid[bid].append(st)

            scope_counts = {'wilaya': 0, 'mkoa': 0, 'kanda': 0, 'nchi': 0}

            for bid, row in best_matches.items():
                shops = by_bid.get(bid, [])
                seen = set()
                merged = {'wilaya': False, 'mkoa': False, 'kanda': False, 'nchi': False}
                locations = []
                places_map = {}
                primary = None
                for st in shops:
                    shop_id = st['Interprise_id']
                    flags = stock_scopes(st)
                    if not any(flags.values()):
                        continue
                    for level in scope_order:
                        if flags[level]:
                            merged[level] = True
                    place = {
                    'shop': st['Interprise__name'] or '',
                    'mtaa': st['Interprise__mtaa__mtaa'] or '',
                        'kata_id': st['Interprise__mtaa__kata_id'],
                    'kata': st['Interprise__mtaa__kata__kata'] or '',
                        'wilaya_id': st['Interprise__mtaa__kata__wilaya_id'],
                    'wilaya': st['Interprise__mtaa__kata__wilaya__wilaya'] or '',
                        'mkoa_id': st['Interprise__mtaa__kata__wilaya__mkoa_id'],
                    'mkoa': st['Interprise__mtaa__kata__wilaya__mkoa__mkoa'] or '',
                        'kanda_id': st['Interprise__mtaa__kata__wilaya__mkoa__kanda_id'],
                        'kanda': st['Interprise__mtaa__kata__wilaya__mkoa__kanda__kanda'] or '',
                        'nchi_id': st['Interprise__mtaa__kata__wilaya__mkoa__kanda__nchi_id'],
                        'shop_id': shop_id,
                        'stock_id': st['id'],
                        'marketing': int(st.get('Interprise__marketing') or 0),
                        'scopes': flags,
                    }
                    place_key = shop_id
                    if place_key and place_key not in places_map and len(places_map) < PLACES_PER_ITEM:
                        places_map[place_key] = place
                    if shop_id in seen:
                        continue
                    seen.add(shop_id)
                    if len(locations) < LOCATIONS_PER_ITEM:
                        locations.append({
                            'shop': place['shop'],
                            'mtaa': place['mtaa'],
                            'kata': place['kata'],
                            'wilaya': place['wilaya'],
                            'mkoa': place['mkoa'],
                            'kanda': place['kanda'],
                            'kata_id': place['kata_id'],
                            'wilaya_id': place['wilaya_id'],
                            'mkoa_id': place['mkoa_id'],
                            'kanda_id': place['kanda_id'],
                            'nchi_id': place['nchi_id'],
                            'shop_id': shop_id,
                            'stock_id': st['id'],
                            'marketing': place['marketing'],
                            'scopes': flags,
                        })
                    if primary is None or (
                        flags.get(scope) and not stock_scopes(primary).get(scope)
                    ):
                        primary = st
                    elif flags.get('wilaya') and primary is not None and not stock_scopes(primary).get('wilaya'):
                        primary = st

                row['scopes'] = merged
                row['locations'] = locations
                row['places'] = list(places_map.values())
                if primary:
                    row['bidhaa_stoku_id'] = primary['id']
                    row['shop_id'] = primary['Interprise_id']

                for level in scope_order:
                    if merged[level]:
                        scope_counts[level] += 1

            all_results = list(best_matches.values())
            all_results.sort(key=lambda x: x['similarity'], reverse=True)
            scoped = [r for r in all_results if r.get('scopes', {}).get(scope)]

            return JsonResponse({
                'success': True,
                'results': scoped[:40],
                'all_results': all_results,
                'count': len(scoped),
                'scope': scope,
                'scope_counts': scope_counts,
                'user_place': place_ids,
            })

        except Exception as e:
            return JsonResponse({'success': False, 'msg_swa': f'Hitilafu: {str(e)}', 'msg_eng': 'Error occurred'})
    
    return render(request, 'pagenotFound.html')


def is_pixel_hash(value):
    text = (value or '').strip()
    if not text:
        return False
    compact = ''.join(ch for ch in text if ch not in ' \t\r\n,[]')
    return bool(compact) and set(compact) <= {'0', '1'} and len(compact) >= 64


def stored_picha_name(photo):
    name = (getattr(photo.picha, 'name', None) or '').replace('\\', '/').lstrip('/')
    if name.startswith('http://') or name.startswith('https://'):
        for marker in ('/media/', '/products/', '/pics/'):
            idx = name.find(marker)
            if idx != -1:
                if marker == '/media/':
                    return name[idx + len(marker):]
                return name[idx + 1:]
        return name.rsplit('/', 1)[-1]
    if name.startswith('media/'):
        return name[6:]
    return name


def open_stored_picha(photo):
    """
    DEBUG=True  (local): soma kutoka MEDIA_ROOT (disk).
    DEBUG=False (production): soma kutoka GCP bucket (GCS_STORAGE_INSTANCE).
    """
    name = stored_picha_name(photo)
    if not name:
        raise FileNotFoundError('Picha haina jina kwenye database')

    if settings.DEBUG:
        storage = default_storage
    else:
        if not hasattr(settings, 'GCS_STORAGE_INSTANCE'):
            raise FileNotFoundError('GCS_STORAGE_INSTANCE haipo (DEBUG=False inahitaji GCP bucket)')
        storage = settings.GCS_STORAGE_INSTANCE

    try:
        return storage.open(name, 'rb')
    except Exception:
        base = os.path.basename(name)
        for alt in (f'products/{base}', f'pics/{base}'):
            if alt == name:
                continue
            try:
                return storage.open(alt, 'rb')
            except Exception:
                continue
        raise


def normalize_term(term):
    import unicodedata as ud
    text = ud.normalize('NFKD', str(term or ''))
    text = ''.join(ch for ch in text if not ud.combining(ch))
    return text.strip().lower()


def vision_terms_text(vision_data):
    if not vision_data or not vision_data.get('success'):
        return ''
    terms = vision_data.get('terms') or []
    return ' '.join(str(t).strip().lower() for t in terms if str(t).strip())


def vision_terms_set(vision_data):
    return stored_terms_set(vision_terms_text(vision_data))


def stored_terms_set(value):
    if is_pixel_hash(value):
        return set()
    parts = re.split(r'[\s,;|/]+', str(value or ''))
    return {normalize_term(t) for t in parts if normalize_term(t)}


def distinctive_vision_terms(query_terms):
    skip = {'and', 'the', 'of', 'or', 'for', 'with', 'from'}
    terms = [t for t in query_terms if len(t) >= 4 and t not in skip]
    return terms[:12] or list(query_terms)[:8]


def picha_bidhaa_by_terms(query_terms):
    terms = distinctive_vision_terms(query_terms)
    q = Q()
    for t in terms:
        q |= Q(picha__picha_hash__icontains=t)
    if not q:
        return picha_bidhaa.objects.none()
    return picha_bidhaa.objects.filter(q).exclude(
        Q(picha__picha_hash='') | Q(picha__picha_hash__isnull=True)
    )


def score_vision_match(query_terms, stored_hash_str):
    stored_terms = stored_terms_set(stored_hash_str)
    if not query_terms or not stored_terms:
        return None
    inter = query_terms & stored_terms
    if not inter:
        return None
    similarity = round(200.0 * len(inter) / (len(query_terms) + len(stored_terms)), 1)
    if similarity <= 15:
        return None
    return {
        'similarity': similarity,
        'distance': len(query_terms | stored_terms) - len(inter),
        'shared': len(inter),
    }


def picha_vision_counts():
    qs = picha_yenyewe.objects.exclude(picha='').exclude(picha__isnull=True)
    total = qs.count()
    pending = 0
    for photo in qs.only('picha_hash').iterator():
        stored = (photo.picha_hash or '').strip()
        if (not stored) or is_pixel_hash(stored):
            pending += 1
    return {
        'total': total,
        'pending': pending,
        'updated_already': total - pending,
    }


def backfill_picha_vision_terms(limit=10, force=False, after_id=0):
    qs = picha_yenyewe.objects.exclude(picha='').exclude(picha__isnull=True).order_by('id')
    if after_id:
        qs = qs.filter(id__gt=after_id)
    updated = 0
    failed = 0
    processed = 0
    skipped_already = 0
    errors = []
    last_id = after_id
    skip_samples = []

    key_path = getattr(settings, 'GCP_JSON_KEY_PATH', '')
    key_exists = bool(key_path and os.path.exists(key_path))
    if not key_exists:
        msg = f'GCP Vision key haipo: {key_path or "(GCP_JSON_KEY_PATH tupu)"}'
        print('vision backfill:', msg)
        errors.append(msg)

    for photo in qs.iterator():
        stored = (photo.picha_hash or '').strip()
        if stored and not is_pixel_hash(stored) and not force:
            skipped_already += 1
            if len(skip_samples) < 3:
                skip_samples.append(f'#{photo.id}: {stored[:80]}')
            continue

        processed += 1
        last_id = photo.id
        fh = None
        try:
            fh = open_stored_picha(photo)
            vision_data = picha_to_text(fh)
        except Exception as e:
            failed += 1
            err = f'#{photo.id}: {e}'
            print('vision backfill fail:', err)
            errors.append(err)
            continue
        finally:
            if fh is not None:
                try:
                    fh.close()
                except Exception:
                    pass

        if not vision_data.get('success'):
            failed += 1
            err = f"#{photo.id}: {vision_data.get('error')}"
            print('vision backfill fail:', err)
            errors.append(err)
            continue

        photo.picha_hash = vision_terms_text(vision_data)
        photo.save(update_fields=['picha_hash'])
        updated += 1

        if limit and processed >= limit:
            break

    if processed == 0:
        msg = (
            f'Hakuna picha iliyochakatwa. skipped_already={skipped_already}, '
            f'after_id={after_id}, key_exists={key_exists}'
        )
        print('vision backfill:', msg)
        errors.append(msg)
        if skip_samples:
            print('vision backfill skip samples:', skip_samples)
            errors.extend(skip_samples)

    counts = picha_vision_counts()
    summary = {
        'updated': updated,
        'failed': failed,
        'processed': processed,
        'skipped_already': skipped_already,
        'last_id': last_id,
        'key_exists': key_exists,
        'errors': errors[:12],
    }
    print('vision backfill summary:', summary)
    counts.update(summary)
    return counts


def picha_to_text(img_file):
    """Tuma picha Google Vision (OCR + labels) na rudisha terms zote."""
    if not img_file:
        return {'success': False, 'error': 'Picha haikupatikana'}

    key_path = getattr(settings, 'GCP_JSON_KEY_PATH', '')
    if not key_path or not os.path.exists(key_path):
        return {'success': False, 'error': 'GCP Vision key haipo (secrets/gcp-vision-key.json)'}

    try:
        from google.cloud import vision
        from google.oauth2 import service_account

        creds = service_account.Credentials.from_service_account_file(key_path)
        client = vision.ImageAnnotatorClient(credentials=creds)

        img_file.seek(0)
        content = img_file.read()
        image = vision.Image(content=content)
        response = client.annotate_image({
            'image': image,
            'features': [
                {'type_': vision.Feature.Type.TEXT_DETECTION},
                {'type_': vision.Feature.Type.LABEL_DETECTION, 'max_results': 15},
            ],
        })

        if response.error.message:
            return {'success': False, 'error': response.error.message}

        def all_terms(words):
            cleaned = []
            for w in words:
                term = str(w).strip().lower()
                if term:
                    cleaned.append(term)
            return cleaned

        full_text = ''
        words = []
        if response.text_annotations:
            full_text = response.text_annotations[0].description or ''
            words = all_terms(full_text.split())

        labels = []
        label_terms = []
        if response.label_annotations:
            for label in response.label_annotations:
                labels.append({
                    'description': label.description,
                    'score': round(float(label.score), 3),
                })
                label_terms.extend(all_terms(label.description.split()))

        terms = list(dict.fromkeys(words + label_terms))
        return {
            'success': True,
            'text': full_text,
            'words': words,
            'labels': labels,
            'terms': terms,
        }
    except Exception as e:
        return {'success': False, 'error': str(e)}

# place picrure...........................

@login_required(login_url='login')
def kuwekaPicha(request):
     if request.method == 'POST' :
       try:
          picha = request.FILES['IMG']
          vision_data = picha_to_text(picha)
          picha_hash_value = vision_terms_text(vision_data)
          picha.seek(0)
          # ----------------



          value=request.POST.get('hold-color-id')
          idm=request.POST.get('hold-produ-id')

          todo = todoFunct(request)
          duka = todo['duka']
          gcs_storage = default_storage
          if not settings.DEBUG:
            #   default_storage = GoogleCloudStorage()
               gcs_storage = settings.GCS_STORAGE_INSTANCE

          ext = picha.name.split('.')[-1]
          filename = f"products/{duka.id}_{int(time.time())}.{ext}"
          path = gcs_storage.save(filename, picha)

          
        #   print(f"Storage inayotumika sasa hivi ni: {gcs_storage.__class__}")
          size= picha.size
          colorin=None
          husiana=picha_bidhaa()
          entp=todoFunct(request)['cheo'].Interprise
          itm = bidhaa_stoku.objects.get(pk=idm,Interprise__owner=entp.owner.id)
          SIZES = picha_bidhaa.objects.filter(bidhaa=itm.bidhaa.id).aggregate(Sizes=Sum('picha__pic_size'))['Sizes'] or 0
          colorr = None
          COLORED = False
        #   print(value)           
          if  int(value)>0:
   
            colorr = produ_colored.objects.filter(pk=value,Interprise=entp.id)
            COLORED = colorr.exists()
            colorrV = colorr.last()

            SIZES = picha_bidhaa.objects.filter(color_produ=colorrV.color.id).aggregate(Sizes=Sum('picha__pic_size'))['Sizes'] or 0
           

          if float(SIZES + size)/float(1024) <= 500:

            # print(picha_hash_value)

            if COLORED :
                # if THECOLOR.exists() :
                    photo=picha_yenyewe.objects.create(
                        picha=path,
                        pic_size=picha.size,
                        owner= entp.owner.user,     
                        picha_hash=picha_hash_value,
                              
                    )


                    husiana.picha=photo
                    husiana.color_produ=colorrV.color
                    husiana.bidhaa=colorrV.bidhaa.bidhaa
                    # husiana.owner=entp
                    husiana.save() 
                    colorin=colorrV.color.id

                # else: 
                #     color_value =  produ_colored.objects.filter(bidhaa=idm).exclude(color__colored=True).last()
                #     photo=picha_yenyewe.objects.create(
                #         picha=picha,
                #         pic_size=picha.size,
                #         owner=entp.owner.user                

                #     )                
                #     husiana.picha=photo
                #     husiana.color_produ=color_value.color
                #     husiana.bidhaa=color_value.bidhaa.bidhaa
                #     husiana.Interprise=entp
                #     husiana.save()                 
                #     colorin=color_value.color.id

            else:    
                    hamna_rangi = color_produ()
                    hamna_rangi.color_code='#ffffff'
                    hamna_rangi.color_name='none'
                    hamna_rangi.colored=False
                    hamna_rangi.bidhaa=itm.bidhaa
                    hamna_rangi.save()

                    coloring=produ_colored()
                    coloring.bidhaa=itm
                    coloring.color=hamna_rangi
                    coloring.idadi=0
                    coloring.Interprise=entp
                    coloring.owner=entp.owner.user
                    coloring.save()


                    photo=picha_yenyewe.objects.create(
                    picha=path,
                    pic_size=picha.size,
                    owner=entp.owner.user,
                    picha_hash=picha_hash_value,


                )
                    husiana.picha=photo
                    husiana.color_produ=hamna_rangi
                    husiana.bidhaa=itm.bidhaa
                    # husiana.Interprise=entp
                    husiana.save()  

                    colorin=hamna_rangi.id

            itemImg=[]
        
            pics = picha_bidhaa.objects.filter(picha__owner= entp.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
            if pics.exists():
                for im in pics:

                    itemImg.append({
                        'picha__picha':im.picha.picha.url,
                        'picha':im.picha.id,
                        'id':im.id,
                        'color_produ':im.rangi,
                        'bidhaa':im.bidhaa.id

                    }) 
            data = {
                'success':True,
                'img' : itemImg,
                'color':colorin,
                'msg_swa':'Picha imeongezwa kikamilifu',
                'msg_eng':'Image uploaded successfully'


            }
          
          else:
            data = {
                'success':False,
                'msg_swa':'Hakuna nafasi ya kutosha kwa ajili ya picha hii, Nafasi ya Picha kwa kila bidhaa ni 500KB  ',
                 'msg_eng':'No enough space for image, the available space for each item is 500KB'
            }
          return JsonResponse(data)
       except:
            traceback.print_exc()
            data = {
            'success':False,
             'msg_swa':'Picha haikufanikiwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
            'msg_eng':'The image was not succefully please try again correctly'
          
            }
            return JsonResponse(data)
     else:
           return render(request,'pagenotFound.html',todoFunct(request)) 
        
#KUONDOA PICHA YA BIDHAA...................................................................//
@login_required(login_url='login')
def ondoaPicha(request): 
    if request.method == "POST":    
        try: 
            picha_link=request.POST.get('value')
            # entp=todoFunct(request)['cheo'].Interprise
            todo = todoFunct(request) 
            duka = todo['duka'] 
            cheo = todo['cheo']
            if (cheo.picDescription and cheo.product_edit and not cheo.viewi) or duka.owner == cheo.user:        
                picha_id = picha_bidhaa.objects.get(pk=picha_link).picha.id
                
                kapicha=picha_bidhaa.objects.get(pk=picha_link)
                coloring= kapicha.color_produ.id
                # zipo_gapi_kwa_rangi=picha_bidhaa.objects.filter(bidhaa=kapicha.bidhaa.id).count()
                # size_zilizopo=produ_size.objects.filter(bidhaa=kapicha.bidhaa.id).count()
                # # if zipo_gapi_kwa_rangi<=1 and size_zilizopo<1:
                #         if color_produ.objects.filter(pk=kapicha.color_produ.id,colored=False).exists():
                #             colored=color_produ.objects.get(pk=kapicha.color_produ.id,colored=False)
                #             colored.delete()            
                
                zipo_gapi=picha_bidhaa.objects.filter(picha=picha_id).count()
                if zipo_gapi <=1:
                    # if color_produ.objects.filter(pk=kapicha.color_produ.id,colored=False).exists():
                    photo=picha_yenyewe.objects.get(pk=kapicha.picha.id)
                    photo.picha.delete(save=True)
                    photo.delete()
                    
                else:
                    kapicha.delete()    
                itemImg=[]
            
                pics = picha_bidhaa.objects.filter(picha__owner= duka.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
                if pics.exists():
                    for im in pics:
                        itemImg.append({
                            'picha__picha':im.picha.picha.url,
                            'picha':im.picha.id,
                            'id':im.id,
                            'color_produ':im.rangi,
                            'bidhaa':im.bidhaa.id

                        })             
                data = {
                    'success':True,
                    'img' : itemImg,
                    'color':coloring

                }
                return JsonResponse(data)
            else:
                data = {
                'success':False,
                'message_swa':'Hauna Ruhusa ya Kubadili vielelezo vya bidhaa',
                'message_eng':'You have no permission to change item features'
            
                }
                return JsonResponse(data)  
        except:
                data = {
                'success':False,
                'message_swa':'Picha haikufanikiwa kuondolewa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
                'message_eng':'The image was not succefully removed please try again correctly'
            
                }
                return JsonResponse(data)        
    else:
           return render(request,'pagenotFound.html',todoFunct(request))  

# SIZE REMOVAL....................................................................................................................................//
@login_required(login_url='login')
def ondoa_size(request): 
    try: 
      if request.method == "POST":
        size_id=request.POST.get('valued')

        size_to_delete = produ_size.objects.get(pk=size_id , Interprise=todoFunct(request)['cheo'].Interprise)

        size_to_delete.delete()

        zipo_ngapi=list(produ_size.objects.select_related('bidhaa').filter(bidhaa=size_to_delete.bidhaa.id).values('id','color','size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))
      
        data={
               'sizing':zipo_ngapi,
               'rangi':size_to_delete.color.id,
              'success':True,
              'message_swa':'Size imeondolewa kwa ukamilifu',
              'message_eng':'The item size has been removed successfully'
                     
        }
            
        return JsonResponse(data)
      else:
           return render(request,'pagenotFound.html',todoFunct(request)) 
    except:
        data={
             
              'success':False,
              'message_swa':'Oparesheni ya kuondoa size haijafanikiwa kutokana na hitilafu',
              'message_eng':'Oparation was not succeffully due to error please try again'
                     
        }
            
        return JsonResponse(data)

# COLOR REMOVAL....................................................................................................................................//
@login_required(login_url='login')
def ondoa_color(request): 
    try: 

      if request.method == "POST":
        rangi_id=request.POST.get('valued')
        intp=todoFunct(request)['cheo'].Interprise 


        produ =produ_colored.objects.get(pk=rangi_id,Interprise=intp).bidhaa.id

        rangi_meshi=produ_colored.objects.get(pk=rangi_id).color.id
        #kama sio mpya angalia bidhaa nyingine ambazo zina rangi kama hii.............//
        zilizopo= produ_colored.objects.filter(color=produ_colored.objects.get(pk=rangi_id).color.id).count()   
        #kama zipo nyingine basi marekebisho ya rangi hii yatasaviwa kama rangi mpya vingineyo rangi iliyopo itabadilishwa
        if zilizopo <=1:

            zipo_gapi=picha_bidhaa.objects.filter(color_produ=rangi_meshi).count()
            if zipo_gapi ==1:
                picha=picha_bidhaa.objects.get(color_produ=rangi_meshi)
                photo=picha_yenyewe.objects.get(pk=picha.picha.id)
                photo.picha.delete(save=True)
                photo.delete()
            rangi=color_produ.objects.get(pk=produ_colored.objects.get(pk=rangi_id).color.id)
            rangi.delete()

        else:    
            rangi_produ=produ_colored.objects.get(pk=rangi_id)
            rangi_produ.delete()
            
   
        bidhaaRangi =list(produ_colored.objects.select_related('bidhaa_stoku','color_produ').filter(Interprise=todoFunct(request)['cheo'].Interprise,bidhaa=produ).values('id','bidhaa','color','idadi','color__color_code','color__color_name','color__colored','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__colorAttr').order_by("-pk"))  
        data={
             'rangi':bidhaaRangi,
              'success':True,
              'message_swa':'Rangi imeondolewa kwa ukamilifu',
              'message_eng':'The color has been removed successfully'
                     
        }

         

        return JsonResponse(data)    
      else:
           return render(request,'pagenotFound.html',todoFunct(request))  
    except:
         
            data={
                            'success':False,
                            'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                            'message_eng':'The Operation was unsuccessfully please try again'
                        }

            return JsonResponse(data)

#SIZE SAVINGS....................................................................//
@login_required(login_url='login')
def save_size(request): 
    try: 
      if request.method == "POST":
         name=request.POST.get('valued')
         size_name=request.POST.get('size_name')
         color_code=request.POST.get('color_code')
         mpya=request.POST.get('mpya')
         rangi_id=request.POST.get('rangi')
         size_id=request.POST.get('size')
         idadi_jum=int(request.POST.get('idadi_jum'))
         idadi_reja=int(request.POST.get('idadi_reja'))
         intp=todoFunct(request)['cheo'].Interprise 
         produ = bidhaa_stoku.objects.get(pk=name)
        
        
        #  Angalia kama ni update ya size au size mpya kwa kutumia mpya valiable.............................//
         sizing=produ_size()
         sizen=sizes()

         idadi_halisi=0 
         idadi_ya_rangi=0
            #  Angalia idadi ya bidhaa zilizopo kwa rangi hii ili kuangalia kama zimezidi.......................//

         if produ_size.objects.filter(bidhaa=produ.id).exists():
            idadi_sum=produ_size.objects.filter(bidhaa=produ.id).aggregate(Sum('idadi'))
            idadi_halisi=idadi_sum['idadi__sum']
        
            if produ_size.objects.filter(bidhaa=produ.id,sized__color=rangi_id).count()>1:
                idadi_color=produ_size.objects.filter(bidhaa=produ.id,sized__color=rangi_id).exclude(pk=size_id).aggregate(Sum('idadi'))
                idadi_ya_rangi=idadi_color['idadi__sum']  

         if mpya == 'false':

            sizing=produ_size.objects.get(pk=size_id,Interprise=intp)
            sizen=sizes.objects.get(pk=sizing.sized.id)


            if produ.idadi>=(float(idadi_reja)+(float(idadi_jum)*float(produ.bidhaa.idadi_jum))):
                colored_sum=produ_colored.objects.filter(bidhaa=name,color=rangi_id).aggregate(Sum('idadi'))
                colored_one= colored_sum['idadi__sum']  

                if colored_one >=(float(idadi_ya_rangi) + float(idadi_reja)+(float(idadi_jum)*float(produ.bidhaa.idadi_jum))) or color_produ.objects.filter(pk=rangi_id,colored=False).exists():
                    sizen.size=size_name
                    # sizing.idadi=  idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum) 
                    sizen.save()
                    sizing.save() 
                    
                    # sized=list(produ_size.objects.select_related('bidhaa_stoku').filter(Interprise=intp).values('id','color','size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))

                    data={   'rangi':rangi_id,
                                # 'sizing':sized,
                                'success':True,
                                'szn':True,
                                'message_swa':'kielelezo cha size kwa bidhaa kimefanikiwa',
                                'message_eng':'the size attribute for Item updated succeffully'
                        }

                    return JsonResponse(data)   
                else:
                    data={
                                    'success':False,
                                    'message_swa':'idadi ya bidhaa kwa size hii imezidi zilizopo stoku  kwa rangi iliyochaguliwa ',
                                    'message_eng':'The quantity for this size exceeds the actual number of selected color items in stock'
                                }

                    return JsonResponse(data)   

            else:    
                data={
                    'success':False,
                    'message_swa':'idadi ya bidhaa kwa size hii imezidi Idadi ya bidhaa zilizopo',
                    'message_eng':'The quantity for this size exceeds the actual number of items in stock'
                }

                return JsonResponse(data)                                      
         else:

            sizen.size = size_name

            sizing.bidhaa=produ
            sizing.Interprise=intp
            sizing.owner=intp.owner.user
            sizing.idadi=  idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum) 



           

            if produ.idadi>=(idadi_halisi + idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum)):

                if color_produ.objects.filter(pk=rangi_id).exists():
                    rangi_id=color_produ.objects.get(pk=rangi_id)
                    sizen.color=rangi_id

                    # fiding the color sum of total items and compare it to the added size sum..............................................................//
                    let = produ_colored.objects.filter(bidhaa=name,color=rangi_id.id,Interprise=intp).aggregate(Sum('idadi'))['idadi__sum']
                   
                    if let>=(idadi_ya_rangi + idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum)) or color_produ.objects.filter(pk=rangi_id.id,colored=False).exists():
                        sizen.save()

                        sizing.sized=sizen
                        sizing.save() 

                        sized=list(produ_size.objects.select_related('bidhaa_stoku,sizes').filter(bidhaa=name).values('id','sized__color','sized__size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))

                        data={   'rangi':rangi_id.id,
                                    'sizing':sized,
                                    'success':True,
                                    'message_swa':'kielelezo cha size kwa bidhaa kimefanikiwa',
                                    'message_eng':'the size attribute for Item updated succeffully'
                            }

                        return JsonResponse(data)
                    else:
                            data={
                                            'success':False,
                                            'message_swa':'idadi ya bidhaa kwa size hii imezidi zilizopo stoku  kwa rangi iliyochaguliwa ',
                                            'message_eng':'The quantity for this size exceeds the actual number of selected color items in stock'
                                        }

                            return JsonResponse(data)                     
                else:
                    if produ_colored.objects.filter(bidhaa=name).exists():
                        color_av = produ_colored.objects.filter(bidhaa=name).last()
                        rangi_id= color_produ.objects.get(pk=color_av.color.id)
                    else:
                        rangi_id=color_produ()
                        rangi_id = color_produ()
                        rangi_id.color_code='#ffffff'
                        rangi_id.color_name='none'
                        rangi_id.colored=False
                        rangi_id.save()

                        coloring=produ_colored()
                        coloring.bidhaa=bidhaa.objects.get(pk=name)
                        coloring.color=rangi_id
                        coloring.idadi=0
                        coloring.Interprise=intp
                        coloring.owner=intp.owner.user
                        coloring.save()
        

                    sizen.color=rangi_id
                    sizen.save()
                    sizing.sized = sizen
                    sizing.save() 

                    sized=list(produ_size.objects.select_related('bidhaa_stoku,sizes').filter(bidhaa=name).values('id','sized__color','sized__size','bidhaa','idadi','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum'))

                    data={   'rangi':rangi_id.id,
                            'sizing':sized,
                            'success':True,
                            'message_swa':'kielelezo cha size kwa bidhaa kimefanikiwa',
                            'message_eng':'the size attribute for Item updated succeffully'
                    }

                    return JsonResponse(data)

            else:    
                data={
                    'success':False,
                    'message_swa':'idadi ya bidhaa kwa size hii imezidi Idadi ya bidhaa zilizopo',
                    'message_eng':'The quantity for this size exceeds the actual number of items in stock'
                }

                return JsonResponse(data)
      else:
           return render(request,'pagenotFound.html',todoFunct(request))       
    except:
        data={
                    'success':False,
                    'message_swa':'Taarifa za size hazikufanikiwa kutokana na hitilafu tafadhari jaribu tena kwa usahihi',
                    'message_eng':'Size is not saved due to error please try again correctly'
                }
        return JsonResponse(data)

# Add size from purchase............................................................................................................................//
@login_required(login_url='login')
def addSize(request): 
    try:  
      if request.method == "POST":
            name=request.POST.get('valued')
            size_name=request.POST.get('size_name')
            rangi_id=request.POST.get('rangi')
            intp=todoFunct(request)['cheo'].Interprise 
          

            siz = sizes()
            siz.size = size_name
            siz.color=color_produ.objects.get(pk=rangi_id,bidhaa__owner=intp.owner.user.id)
            siz.save()
            sized=list(sizes.objects.select_related('color_produ').filter(color__bidhaa__owner=intp.owner.user).values('id','color','size','color__bidhaa','color__bidhaa__idadi_jum','color__bidhaa__vipimo','color__bidhaa__vipimo_jum'))

            data={   
                    'sizing':sized,
                    'success':True,
                    'message_swa':'kielelezo cha size kwa bidhaa kimefanikiwa',
                    'message_eng':'the size attribute for Item added succeffully'
            } 
            return JsonResponse(data)       
    
      else:
           return render(request,'pagenotFound.html',todoFunct(request)) 
    except:   
            data={   
                    'success':False,
                    'message_swa':'kielelezo cha size kwa bidhaa hajifanikiwa',
                    'message_eng':'the size attribute for Item was not added please try again'
            } 
            return JsonResponse(data)      

# key HIghlights SAVING....................................................................................................................................//
@login_required(login_url='login')
def addColor(request): 
     if request.method == "POST":
         try:  
            name=request.POST.get('valued')
            color_name=request.POST.get('color_name')
            color_code=request.POST.get('color_code')
            nick_name=request.POST.get('other_name')
            intp=todoFunct(request)['cheo'].Interprise 

            color =  color_produ()
            produ = bidhaa.objects.get(pk=name,owner=intp.owner.user)


            color.color_code = color_code
            color.color_name = color_name
            color.nick_name = nick_name
            color.colored = True
            color.bidhaa =produ
            color.save()

            colr =  list(color_produ.objects.select_related('bidhaa').filter(bidhaa__owner=intp.owner.user).values('color_code','color_name','colored','bidhaa','id','bidhaa__idadi_jum','bidhaa__vipimo','bidhaa__vipimo_jum'))

            data={
                        'rangi':colr,
                        'success':True,
                        'message_swa':'kielelezo cha rangi kwa bidhaa kimefanikiwa',
                        'message_eng':'Color attribute for Item added succeffully'
                    }
         except:
                data={
                    'success':False,
                    'messae_swa':'Kielelezo cha rani kwa bidhaa hakikufanikiwa',
                    'messae_eng':'Color was not saved'

                }        
         return JsonResponse(data)     
     else:
           return render(request,'pagenotFound.html',todoFunct(request)) 
    
# key HIghlights SAVING....................................................................................................................................//
@login_required(login_url='login')
def getSizeColor(request): 
     if request.method == "POST":

        try: 
            intp=todoFunct(request)['cheo'].Interprise 
            itemImg=[]
        
            pics = picha_bidhaa.objects.filter(picha__owner= intp.owner.user).annotate(rangi=F('color_produ'),size=F('picha__pic_size'))
            if pics.exists():
                for im in pics:
                    itemImg.append({
                        'picha__picha':im.picha.picha.url,
                        'picha':im.picha.id,
                        'id':im.id,
                        'color_produ':im.rangi,
                        'bidhaa':im.bidhaa.id

                    })  
            colr =  list(color_produ.objects.select_related('bidhaa').filter(bidhaa__owner=intp.owner.user).values('color_code','color_name','nick_name','colored','bidhaa','id','bidhaa__idadi_jum','bidhaa__vipimo','bidhaa__vipimo_jum'))
            sized=list(sizes.objects.select_related('color_produ').filter(color__bidhaa__owner=intp.owner.user).values('id','color','size','color__bidhaa','color__bidhaa__idadi_jum','color__bidhaa__vipimo','color__bidhaa__vipimo_jum'))
            itms = list(bidhaa_stoku.objects.select_related('wasambazaji','bidhaa','Interprise', 'bidhaa_aina', 'makampuni').filter(Interprise=intp).annotate(namba=F('bidhaa__namba'),curenci=F('Interprise__currencii'),vat=F('Interprise__vatper'),vat_allow=F('Interprise__vat_allow')).values('msambaji_id__jina','bidhaa__bidhaa_aina_id__aina','bidhaa__kampuni_id__kampuni_jina',
        'id','bidhaa','bidhaa__bidhaa_jina','Bei_kununua','Bei_kuuza','bidhaa__bidhaa_jina','Bei_kuuza_jum','idadi',
            'bidhaa__idadi_jum','bidhaa__vipimo','bidhaa__vipimo_jum','tanguliziwa','sirio','bidhaa__change_date','namba',
            'vat_allow','op_name','bidhaa__maelezo','curenci','zibaki','msambaji_id','vat','bidhaa__kampuni_id','bidhaa__bidhaa_aina_id','expire_date','bidhaa__saletaxInluded','bidhaa__purchtaxInluded'
        ).distinct('bidhaa'))

            data = dict()

            data['color'] = colr
            data['size'] = sized
            data['bizaa'] = itms
            data['picha'] = itemImg

            return JsonResponse(data)
        except:
            
            data = dict()
            data['color'] = []
            data['size'] = []
            data['bizaa'] = []
            data['picha'] = []

            return JsonResponse(data)
            

     else:
           return render(request,'pagenotFound.html',todoFunct(request)) 

# key HIghlights REMOVAL....................................................................................................................................//
@login_required(login_url='login')
def ondoa_sifa(request): 
    try: 
       if request.method == "POST":
         name=request.POST.get('value')
         intp=todoFunct(request)['cheo'].Interprise
         sifa=bidhaa_sifa.objects.get(pk=name,owner=intp.owner.user.id) 
         sifa.delete() 
         sifia=list(bidhaa_sifa.objects.filter(owner=intp.owner.user).values('sifa','bidhaa','id'))

         data={     'sifa':sifia,
                    'success':True,
                    'message_swa':'kielelezo cha sifa muhimu kwa bidhaa kimeondolewa',
                    'message_eng':'the key highlights attribute for an Item removed succeffully',
                     'sm':True
            }

         return JsonResponse(data)         
       else:
           return render(request,'pagenotFound.html',todoFunct(request))   
   
    except:      
        data={
                 'success':False,
                   'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                     'message_eng':'The Operation was unsuccessfully please try again'
                        }

        return JsonResponse(data)
         

# key HIghlights SAVING....................................................................................................................................//
@login_required(login_url='login')
def ondoa_keficha(request): 
    try: 
       if request.method == "POST":
         name=request.POST.get('value')
         intp=todoFunct(request)['cheo'].Interprise
         sifa=key_sifa.objects.get(pk=name,owner=intp.owner.user.id) 
         sifa.delete() 
         keySifa=list(key_sifa.objects.filter(owner=intp.owner.user).values('sifa','bidhaa','id','key'))

         data={   'keysifa':keySifa,
                    'success':True,
                    'message_swa':'kielelezo cha Maelezo ya kina kwa bidhaa kimeondolewa',
                    'message_eng':'the General info attribute for an Item removed succeffully'
            }

         return JsonResponse(data)         
       else:
           return render(request,'pagenotFound.html',todoFunct(request))     
    except:      
        data={
                 'success':False,
                   'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                     'message_eng':'The Operation was unsuccessfully please try again'
                        }

        return JsonResponse(data)

# GENERAL FEATURES SAVING....................................................................................................................................//
@login_required(login_url='login')
def maelezo_kina(request): 
    
    if request.method == "POST":
      try:     
         name=request.POST.get('valued')
         sifa_data=request.POST.get('sifa')
         idn=request.POST.get('value')
         elezo=request.POST.get('elezo')
         new=int(request.POST.get('new'))
         
         intp=todoFunct(request)['cheo'].Interprise
         produ=bidhaa.objects.get(pk=name,owner=intp.owner.user) 
         keyFicha= key_sifa()
       
         if not new:
             keyFicha=key_sifa.objects.get(pk=idn,owner=intp.owner.user)
         else:
             keyFicha.bidhaa=produ
             keyFicha.owner=intp.owner.user 
         keyFicha.key=sifa_data
         keyFicha.sifa=elezo
         keyFicha.save()
         keySifa=list(key_sifa.objects.filter(bidhaa=produ.id).values('sifa','bidhaa','id','key'))

         data={   'keysifa':keySifa,
                    'success':True,
                    'message_swa':'kielelezo cha sifa muhimu kwa bidhaa kimefanikiwa',
                    'message_eng':'the key highlights attribute for an Item stored succeffully',
                    'ks':True
            }

         return JsonResponse(data)

      except:
        
        data={
                    'success':False,
                    'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                        'message_eng':'The Operation was unsuccessfully please try again'
                        }

        return JsonResponse(data)         
    else:
        return render(request,'pagenotFound.html',todoFunct(request)) 

         

# key HIghlights SAVING....................................................................................................................................//
@login_required(login_url='login')
def sifa_muhimu(request): 
    try: 
      if request.method == "POST":
         name=request.POST.get('valued')
         sifa_data=request.POST.get('sifa')
         idn=request.POST.get('value')
         new=int(request.POST.get('new'))

         intp=todoFunct(request)['cheo'].Interprise
         produ=bidhaa.objects.get(pk=name,owner=intp.owner.user)  
         sifa=bidhaa_sifa()
         if not new:
             sifa=bidhaa_sifa.objects.get(pk=idn,owner=intp.owner.user)
         else:    
            sifa.owner=intp.owner.user
            sifa.bidhaa=produ
         sifa.sifa=sifa_data
         sifa.save()

         sifia=list(bidhaa_sifa.objects.filter(bidhaa=produ.id).values('sifa','bidhaa','id'))


         data={     'sifa':sifia,
                    'success':True,
                    'message_swa':'kielelezo cha sifa muhimu kwa bidhaa kimefanikiwa',
                    'message_eng':'the key highlights attribute for an Item stored succeffully',
                    'sm':True,
                     
            }

         return JsonResponse(data)
      else:
           return render(request,'pagenotFound.html',todoFunct(request)) 
    except:
        
        data={
                 'success':False,
                   'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                     'message_eng':'The Operation was unsuccessfully please try again'
                        }

        return JsonResponse(data)


# COLOR SAVING....................................................................................................................................//
@login_required(login_url='login')
def save_color(request): 
    try: 

      if request.method == "POST":
         name=request.POST.get('valued')
         color_name=request.POST.get('color_name')
         nick_name=request.POST.get('other_name')
         color_code=request.POST.get('color_code')
         mpya=request.POST.get('mpya')
         rangi_id=request.POST.get('rangi')
         idadi_jum=int(request.POST.get('idadi_jum'))
         idadi_reja=int(request.POST.get('idadi_reja'))

         entp=todoFunct(request)['cheo'].Interprise
         produ = bidhaa_stoku.objects.get(pk=name)
        #  Angalia kama kuna update ya rangi au ni rangi mpya inawekwa.................//
        #  print('mpya:',mpya)
         if mpya == 'true':
            rangi=color_produ()
            rangi_produ=produ_colored()
         else:
            #kama sio mpya angalia bidhaa nyingine ambazo zina rangi kama hii.............//
            zilizopo= produ_colored.objects.filter(color=produ_colored.objects.get(pk=rangi_id).color.id).count()   
           #kama zipo nyingine basi marekebisho ya rangi hii yatasaviwa kama rangi mpya vingineyo rangi iliyopo itabadilishwa
            if zilizopo <1:
                rangi=color_produ()
            else:    
                rangi=color_produ.objects.get(pk=produ_colored.objects.get(pk=rangi_id).color.id)
            
            rangi_produ=produ_colored.objects.get(pk=rangi_id)
            if idadi_jum==0 and idadi_reja==0:
                 idadi_reja=rangi_produ.idadi
         idadi_halisi=0
         if produ_colored.objects.filter(bidhaa=produ,Interprise=entp).exists():
            #  Angalia idadi ya bidhaa zilizopo kwa rangi hii ili kuangalia kama zimezidi.............//
             if produ_colored.objects.filter(bidhaa=produ,Interprise=entp).exclude(pk=rangi_id).exists():
                idadi_sum=produ_colored.objects.filter(bidhaa=produ,Interprise=entp).exclude(pk=rangi_id).aggregate(Sum('idadi'))
                idadi_halisi=idadi_sum['idadi__sum']

         rangi.color_code=color_code
         rangi.nick_name=nick_name
         rangi.color_name=color_name
         rangi.colored=True
         rangi.bidhaa=produ.bidhaa


         rangi_produ.bidhaa=produ
         rangi_produ.color=rangi
         rangi_produ.Interprise=entp
         rangi_produ.owner=entp.owner.user
         rangi_produ.idadi=idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum)
        #  Angalia kama idadi inazidi bidhaa zilizopo...............................................................//
         if produ.idadi>=(idadi_halisi + idadi_reja+(idadi_jum*produ.bidhaa.idadi_jum)):
            haina_rangi=0
            if picha_bidhaa.objects.filter(bidhaa=name).exists():
                # Angalia kwenye bidhaa na picha kama kuna picha za bidhaa hii...
                no_color_produ=picha_bidhaa.objects.filter(bidhaa=name).last()
                 # Angalia kwanza kama bidhaa hii ina picha ambazo tayari zimehifadhiwa kwa namna kwamba hazina rangi.......................................................//
                haina_rangi = color_produ.objects.filter(pk=no_color_produ.color_produ.id,colored=False).count() 
            if haina_rangi<=0:
                # kama hamna save
                rangi.save()
                rangi_produ.save()

                bidhaaRangi =list(produ_colored.objects.select_related('bidhaa_stoku','color_produ').filter(Interprise=todoFunct(request)['cheo'].Interprise,bidhaa=produ).values('id','bidhaa','color','idadi','color__color_code','color__color_name','color__colored','bidhaa__bidhaa__vipimo','bidhaa__bidhaa__vipimo_jum','bidhaa__bidhaa__idadi_jum','bidhaa__idadi','bidhaa__bidhaa__colorAttr'))  

                data={
                    'rangi':bidhaaRangi,
                    'success':True,
                    'message_swa':'kielelezo cha rangi kwa bidhaa kimefanikiwa',
                    'message_eng':'Color attribute for Item updated succeffully',
                    'cs':True
                }

                return JsonResponse(data)
            else:
                data={
                    'success':False,
                    'message_swa':'kielelezo cha rangi kwa bidhaa hakijafanikiwa kutokana na kuwapo kwa picha zinazoashiria bidhaa hii kutokuwa na rangi hivyo Ondoa kwanza picha hizo',
                    'message_eng':'Color attribute for Item was not succeffuly due to presence of uncolored image(s) please remove the image(s) to add color to the item'
                }

                return JsonResponse(data)                    

         else:
            data={
                'success':False,
                'message_swa':'idadi ya bidhaa kwa rangi hii imezidi Idadi ya bidhaa zilizopo',
                'message_eng':'The quantity for this color exceeds the actual number of items in stock'
            }

            return JsonResponse(data)
      else:
           return render(request,'pagenotFound.html',todoFunct(request))    
    except:
         
            data={
                            'success':False,
                            'message_swa':'Oparesheni haikufanikiwa Tafadhari Jaribu tena kwa usahihi',
                            'message_eng':'The Operation was unsuccessfully please try again'
                        }

            return JsonResponse(data)



@login_required(login_url='login')
def bidhaatransfer(request):  
    todo = todoFunct(request)
    transferno = 1
    transfer_str=''
    if transfer.objects.filter(Interprise=todo['duka']).exists():
       transfer_no = transfer.objects.filter(Interprise=todo['duka']).last()
    
       transferno = transfer_no.bill_no

    if transferno <10:
          transfer_str = '0000'+str(transferno)
    elif transferno <100 and transferno >=10:
          transfer_str = '000' +str(transferno)    
    elif transferno <1000 and transferno >=100:
          transfer_str = '00' +str(transferno)    
    elif transferno <10000 and transferno >=1000:
          transfer_str = '0' +str(transferno)    
    elif transferno >=10000:
          transfer_str =str(transferno) 
    hamisha_kwenda = Interprise.objects.filter(owner=todo['duka'].owner.id,Interprise=True).exclude(pk=todo['duka'].id).values('id','name')

    todo.update({'transfer': transfer_str, 'hamisha_kwenda': hamisha_kwenda})
        
    
    
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:        
       return render(request,'itemtransfer.html',todo)

@login_required(login_url='login')
def bidhaaoda(request):  
    todo=todoFunct(request)


    transferno = 1
    transfer_str=''
    if transfer.objects.filter(Interprise=todo['duka']).exists():
       transfer_no = transfer.objects.filter(Interprise=todo['duka']).last()
    
       transferno = transfer_no.bill_no

    if transferno <10:
          transfer_str = '0000'+str(transferno)
    elif transferno <100 and transferno >=10:
          transfer_str = '000' +str(transferno)    
    elif transferno <1000 and transferno >=100:
          transfer_str = '00' +str(transferno)    
    elif transferno <10000 and transferno >=1000:
          transfer_str = '0' +str(transferno)    
    elif transferno >=10000 :
          transfer_str =str(transferno) 


    todo.update({
     'transfer': transfer_str,    
    })
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:        
      return render(request,'kuagiza.html',todo)



@login_required(login_url='login')
def addtranfer(request):
    if request.method == "POST":
       try: 
            todo = todoFunct(request)
            if todo.get('shift_management_enabled') and not todo.get('shift_operation_allowed'):
                return JsonResponse(shift_operation_block_payload(todo), status=403)

            dukap = todo['cheo']
            duka = todo['duka']

            oda=int(request.POST.get('oda'))
            code = request.POST.get('code')
            date = request.POST.get('date')
            to = int(request.POST.get('to'))
            reason = request.POST.get('reason')
            dt = json.loads(request.POST.get('itm'))
            request_id = str(request.POST.get('request_id') or '').strip()

            data = {
                'success':True,
                'msg_swa' : 'Data za kurekodi uhamishaji wa bidhaa kutoka '+duka.name +' zimefanikiwa kikamilifu',
                'msg_eng':'Transfer transaction from '+duka.name +' was recordered successfully'
            }

            if  Interprise.objects.filter(pk =to,owner=duka.owner.id).exists():

                # Prevent duplicate processing of the same transfer request.
                if request_id:
                    lock_key = f"addtransfer-lock:{duka.id}:{request_id}"
                    saved_key = f"addtransfer-saved:{duka.id}:{request_id}"
                    already_saved = cache.get(saved_key)
                    if already_saved:
                        return JsonResponse(already_saved)

                    if not cache.add(lock_key, 1, timeout=30):
                        return JsonResponse({
                            'success': False,
                            'msg_swa': 'Muamala huu unaendelea kushughulikiwa, tafadhari subiri kidogo',
                            'msg_eng': 'This transfer request is already being processed, please wait'
                        })

                toentp = Interprise.objects.get(pk=to)
                if bool(oda):
                    temp = toentp
                    toentp = duka  
                    duka = temp

                tr_no = 1
                tr_code =''

                if transfer.objects.filter(Interprise__owner=duka.owner.id).exists():
                    tr_noo = transfer.objects.filter(Interprise__owner=duka.owner.id).last()
                    tr_no = tr_noo.bill_no + 1

                if tr_no <10:
                    tr_code = '0000'+str(tr_no)
                elif tr_no <100 and tr_no >=10:
                    tr_code = '000' +str(tr_no)    
                elif tr_no <1000 and tr_no >=100:
                    tr_code = '00' +str(tr_no)    
                elif tr_no <10000 and tr_no >=1000:
                    tr_code = '0' +str(tr_no)    
                elif tr_no >=10000 :
                    tr_code =str(tr_no)


                tr_to = transfer()
                tr_to.Interprise = duka
                tr_to.bill_no = tr_no
                tr_to.tarehe = datetime.datetime.now(tz=timezone.utc)
                tr_to.date = date

               

                if code == '' :
                   tr_to.code = tr_code
                else:
                    tr_to.code = code
                if bool(oda):
                    tr_to.order = True
                else:      
                    tr_to.By = dukap  

                tr_to.save() 

                # Record Notiications for the transfer ......................................//
                notice = Notifications()
                notice.Interprise = duka
                notice.date= datetime.datetime.now(tz=timezone.utc)
                notice.itmTr= True
                notice.itmTr_map= tr_to
                if duka.owner.user.id == request.user.id:
                    notice.admin_read = True
                else:
                    notice.Incharge_reade = True
                    
                notice.Incharge = todo['useri']    
                notice.save()
                


                rc = receive()
                rc.Interprise =  toentp  
                rc.transfer = tr_to
                rc.reasons = reason
                if bool(oda):
                    rc.By = dukap
                apply_record_admin_flag(rc, dukap)
                rc.save()

                # Record Notiications where to receive ......................................//
                notice = Notifications()
                notice.Interprise = toentp
                notice.date= datetime.datetime.now(tz=timezone.utc)
                notice.itmRcv= True
                notice.itmRcv_map= rc
                if duka.owner.user.id == request.user.id:
                    notice.admin_read = True
                else:
                    notice.Incharge_reade = True
                if getattr(rc, 'admin_approved', False):
                    notice.admin_read = True
                    notice.AnyUser_read = True
                    notice.Incharge_reade = True

                notice.Incharge = todo['useri']    
                notice.save()


                 
                for li in dt:
                    
                    idd = float(li['idadi']) * float(li['uwiano'])

                    rcL = receiveList()
                    rcL.receive = rc
                    rcL.qty = idd
                    rcL.uwiano = float(li['uwiano'])
                    rcL.save()
      
                    itm_ = bidhaa_stoku.objects.get(pk=li['val'],Interprise__owner=duka.owner.id)
                    prd=bidhaa_stoku()
                    if bool(oda):
                        # prd.inapacha = True 
                        idd = float(0)
                    if bidhaa_stoku.objects.filter(bidhaa=itm_.bidhaa.id,Interprise=toentp.id,inapacha=False).exists():
                       bidhaa_stoku.objects.filter(bidhaa=itm_.bidhaa.id,Interprise=toentp.id,inapacha=False).update(inapacha=True) 
                             
                    sumi = bidhaa_stoku.objects.filter(bidhaa=itm_.bidhaa.id,idadi__gt=0,Interprise=toentp.id).aggregate(sumi=Sum('idadi'))['sumi'] or 0
                    prd.bidhaa = itm_.bidhaa
                    prd.Interprise = toentp
                    prd.idadi =idd 
                    prd.msambaji = itm_.msambaji
                    prd.Bei_kununua = itm_.Bei_kununua
                    prd.Bei_kuuza = itm_.Bei_kuuza
                    prd.Bei_kuuza_jum = itm_.Bei_kuuza_jum
                    prd.expire_date = itm_.expire_date
                    prd.op_name = itm_.op_name
                    prd.sirio = itm_.sirio
                    prd.uhamisho = rcL
                    # trace if an item was purchased, manufactured or added
                    prd.produced = itm_.produced
                    prd.ongezwa = itm_.ongezwa
                    prd.manunuzi = itm_.manunuzi
                    prd.service = itm_.service

                    prd.save()
                    itm={

                            "itm":prd,
                            "request":request,
                            "out":False
                            }

                    updateOrder(itm)

                    rcL.before = float(sumi)
                    rcL.save()
                    
                    tr_l = transferList()
                    tr_l.kwenda = rcL
                    tr_l.toka = itm_
                    tr_l.qty_before = itm_.idadi
                    tr_l.save()

                    if len(li['color'])>0:
                        for cl in li['color']:
                            rang= produ_colored.objects.get(pk=cl['color'],Interprise=duka)
                            sumiC= produ_colored.objects.filter(color=rang.color.id,Interprise=toentp.id,idadi__gt=0).aggregate(sumi=Sum('idadi'))['sumi'] or 0
                           
                            rc_c = received_color()
                            rc_c.qty = float(cl['idadi'])
                            rc_c.qty_before = float(sumiC)
                            rc_c.save()


                            c_rang = produ_colored()
                            c_rang.bidhaa = prd
                            c_rang.color = rang.color
                            c_rang.idadi = float(cl['idadi'])
                            c_rang.Interprise = toentp
                            c_rang.received = rc_c
                            c_rang.owner = toentp.owner.user
                            c_rang.save()

                            if  not bool(oda):
                                produ_colored.objects.filter(pk=cl['color'],Interprise=duka).update(idadi=F('idadi')-float(cl['idadi']))


                            trf_c = transfered_color()
                            trf_c.toka = rang
                            trf_c.kwenda = rc_c
                            trf_c.save()

                    if len(li['size'])>0: 
                        for sz in li['size']:
                            szd = produ_size.objects.get(pk=sz['size'])
                            sumiS = produ_size.objects.filter(sized=szd.sized.id,Interprise=toentp.id,idadi__gt=0).aggregate(sumi=Sum('idadi'))['sumi'] or 0

                            rc_sz = received_size()
                            rc_sz.qty = float(sz['idadi'])
                            rc_sz.qty_before = float(sumiS)
                            rc_sz.save()

                            the_sz = produ_size()
                            the_sz.bidhaa = prd
                            the_sz.sized = szd.sized
                            the_sz.Interprise = toentp
                            the_sz.received = rc_sz
                            the_sz.idadi = float(sz['idadi'])
                            the_sz.owner = toentp.owner.user
                            the_sz.save()

                            tr_sz = transfered_size()
                            tr_sz.toka = szd
                            tr_sz.kwenda = rc_sz
                            tr_sz.save()

                            if not bool(oda):
                                produ_size.objects.filter(pk=sz['size']).update(idadi=F('idadi')-float(sz['idadi']))

                    if not bool(oda):
                        anyother =  bidhaa_stoku.objects.filter(bidhaa=itm_.bidhaa.id,Interprise=duka.id,idadi__gt=0,inapacha=False).exclude(pk=itm_.id)
                        if anyother.exists() and itm_.idadi == idd:
                            itm_.inapacha = True
                            lastp=anyother.last()
                            lastp.inapacha = False
                            lastp.save()

                            itm={
                                "itm":itm_,
                                "request":request,
                                "out":True,
                                "other":lastp
                                }
						
                            updateOrder(itm) 

                        itm_.idadi = float(float(itm_.idadi) - float(idd))    
                        itm_.save()
                       
                    last_produ =  bidhaa_stoku.objects.filter(Interprise=toentp,bidhaa=prd.bidhaa.id).exclude(pk=prd.id).last()
                    if last_produ is not None:
                        last_produ.inapacha = True
                        last_produ.save()
                    
                to_comfirm = InterprisePermissions.objects.filter(Interprise=toentp.id)
                for tn in to_comfirm:
                   comf = received_confirm()
                   comf.user = tn.user
                   comf.receive = rc
                   
                   comf.save()




                data.update({
                     'bil':rc.id
                 })

                if request_id:
                    cache.set(saved_key, data, timeout=180)
                    cache.delete(lock_key)

               


                return JsonResponse(data)
            else:
                data = {
                'success':False,
                'msg_swa' : 'rekodi haikufanikiwa kutokana na stoku  ambayo bidhaa zinahamiswa kutokupatikana',
                'msg_eng':'Transfer transaction from '+duka.name +' was not recordered  because the destination stock was not found please try again'
         
                }

       except:
            traceback.print_exc()
            if request.method == "POST":
                try:
                    request_id = str(request.POST.get('request_id') or '').strip()
                    if request_id:
                        cache.delete(f"addtransfer-lock:{todo['duka'].id}:{request_id}")
                except:
                    pass
            data = {
                'success':False,
                'msg_swa' : 'Data za kurekodi uhamishaji wa bidhaa kutoka '+duka.name+' hazikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
                'msg_eng':'Transfer transaction from '+duka.name +' was not recordered please try again'
            }     

            return JsonResponse(data)  
    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 


@login_required(login_url='login')
def markReceive(request):
      if request.method == "POST":
       try:     
         bil=request.POST.get('bilMark')
         desc=request.POST.get('MarkBillDesc')
         mark=int(request.POST.get('bilMarked'))
         todo = todoFunct(request)
         duka = todo['duka']

         billed = receive.objects.filter(pk=bil,Interprise=duka.id)
         
         data={
                   'success':True,
                   'msg_swa':"Notisi ya kupokea bidhaa imewekewa alama kikamilifu",
                 'msg_eng':"Receive Note marked successfully" 
         }
         if billed.exists():
            billed.update(mark =mark,markDesc=desc)
            if not mark:
                  data ={
                     'success':True,
                   'msg_swa':"Alama iliyowekwa kwenye Notisi ya kupokea bidhaa imeondolewa kikamilifu",
                   'msg_eng':"Receive Notice unmarked successfully"    
                  }
         else:
            data={
                  'success':False,
                  'msg_swa':"Notisi Haikupatikana",
                  'msg_eng':"Receive note was not Found" 
                  }         

         return JsonResponse(data)    

       except:
             data={
                   'success':False,
                   'msg_swa':"Kitendo Hakikufanikiwa Kutokana na hitilafu tafadhari jaribu tena",
                   'msg_eng':"Action was not successfully please try again" 
             }  

             return JsonResponse(data)  

@login_required(login_url='login')
def markAddReg(request):
      if request.method == "POST":
       try:     
         bil=request.POST.get('bilMark')
         desc=request.POST.get('MarkBillDesc')
         mark=int(request.POST.get('bilMarked'))
         todo = todoFunct(request)
         duka = todo['duka']

         billed = stokAdjustment.objects.filter(pk=bil,Interprise=duka.id)
         
         data={
                   'success':True,
                   'msg_swa':"Notisi ya Kuongeza bidhaa imewekewa alama kikamilifu",
                 'msg_eng':"Adding Adjustment Note marked successfully" 
         }
         if billed.exists():
            billed.update(mark =mark,markDesc=desc)
            if not mark:
                  data ={
                     'success':True,
                   'msg_swa':"Alama iliyowekwa kwenye Notisi ya Kuongeza bidhaa imeondolewa kikamilifu",
                   'msg_eng':"Adjustment Notice unmarked successfully"    
                  }
         else:
            data={
                  'success':False,
                  'msg_swa':"Notisi Haikupatikana",
                  'msg_eng':"Adjustment note was not Found" 
                  }         

         return JsonResponse(data)    

       except:
             data={
                   'success':False,
                   'msg_swa':"Kitendo Hakikufanikiwa Kutokana na hitilafu tafadhari jaribu tena",
                   'msg_eng':"Action was not successfully please try again" 
             }  

             return JsonResponse(data)  


@login_required(login_url='login')
def hamisha_oda(request): 
    if request.method == "POST":
        i =  int(request.POST.get('itm'))
        todo = todoFunct(request)
       
        if receive.objects.filter(pk=i,transfer__Interprise=todo['duka'],transfer__order=True).exists():
            rec = receive.objects.get(pk=i)
            

            itm=bidhaa_stoku.objects.filter(uhamisho__receive=rec.id)
           
            sum_r = transferList.objects.filter(kwenda__receive=rec.id)

            sumi = itm.aggregate(Sum('uhamisho__qty'))
            sum_ri = sum_r.aggregate(Sum('toka__idadi'))

         #Compare the required items with the present one matches
            if sumi['uhamisho__qty__sum'] <= sum_ri['toka__idadi__sum']:
                for itn in itm:
                    
                    from_it = transferList.objects.get(kwenda=itn.uhamisho)
                    bidhaa_stoku.objects.filter(pk=from_it.toka.id).update(idadi=F('idadi')-itn.uhamisho.qty)
                    
                    clr_t = produ_colored.objects.filter(bidhaa = itn.id)

                    for cr in clr_t:
                        trnsc = transfered_color.objects.get(kwenda=cr.received)
                        produ_colored.objects.filter(pk=trnsc.toka.id).update(idadi=F('idadi')-trnsc.kwenda.qty)
                    
                    szn= produ_size.objects.filter(bidhaa=itn.id)
                    for sz in szn:
                        trs= transfered_size.objects.get(kwenda=sz.received)
                        produ_size.objects.filter(pk=trs.toka.id).update(idadi=F('idadi')-trs.kwenda.qty)

                    prod=bidhaa_stoku.objects.get(pk=itn.id)
                    prod.idadi=prod.uhamisho.qty 
                    prod.save()
                    

                data = {
                'success':True,
                'msg_swa' : 'rekodi ya bidhaa kuhamishwa kwenda '+rec.Interprise.name+ ' imefanikiwa kikamilifu' ,
                'msg_eng':'Ordered Items transfer to '+rec.Interprise.name+' was noted successfully',
                'bil':rec.id
                }
            
                transfer.objects.filter(pk=rec.transfer.id).update(order=False,By=request.user)
                return JsonResponse(data)

            else:
                data ={
                'success':False,
                'msg_swa' : 'rekodi ya bidhaa kuhamishwa kwenda '+rec.Interprise.name+ ' Haikufanikiwa kutokana na bidhaa zinazohitajika kuzidi zilizopo stoku' ,
                'msg_eng':'Ordered Items transfer to '+rec.Interprise.name+' was not recorded because the requiered items exceeds onstock items',
                'bil':rec.id
                }   

            return JsonResponse(data)

        else:
                 
            data = {
            'success':False,
            'msg_swa' : 'Notisi ya kuhamisha bidhaa haijafanikiwa kutokana na hitilafu tafadhali jaribu tena kwa usahihi' ,
            'msg_eng':'Transfer order was not converted please try again',
            
             }
     
            return JsonResponse(data)
   
    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 

def trans_data(request):
    todo = todoFunct(request)
    lis_t = int(request.GET.get('lis_t',1))

    trans = receive.objects.filter(transfer__Interprise=todo['duka'])
    num = trans.count()
    trans=trans.order_by("-pk")

    p=Paginator(trans,15)
    page_num = request.GET.get('page',1)

    try:
        page = p.page(page_num)
    except:
        page = p.page(1)  
    pg_number = p.num_pages 

    todo.update({
        'pages':pg_number,
        'p_num':page_num,
        'bili':page,
        'bil_num':num,
        'got':1
    })    

    return todo

def receve_data(request):
    todo = todoFunct(request)
    lis_t = int(request.GET.get('lis_t',1))

    trans = receive.objects.filter(Interprise=todo['duka'])
    num = trans.count()
    trans=trans.order_by("-pk")

    p=Paginator(trans,15)
    page_num = request.GET.get('page',1)

    try:
        page = p.page(page_num)
    except:
        page = p.page(1)  
    pg_number = p.num_pages 

    todo.update({
        'pages':pg_number,
        'p_num':page_num,
        'bili':page,
        'bil_num':num,
        'got':1
    })    

    return todo

@login_required(login_url='login')
def ondoa_oda(request): 
    if request.method == "POST":
        rec = int(request.POST.get('itm'))
        try:

            todo = todoFunct(request)

            if receive.objects.filter(pk=rec,Interprise=todo['duka'],transfer__order=True):  
                rcv = receive.objects.get(pk=rec,Interprise=todo['duka'],transfer__order=True)
                tr=transfer.objects.get(pk=rcv.transfer.id)
                tr.delete()

                data = {
                    'success':True,
                    'msg_swa':'Notisi ya kuagiza bidhaa imeondolewa kikamilifu',
                    'msg_eng':'Receive order note has removed successfully'

                }

            return JsonResponse(data)

        except:
           data = {
                'success':False,
                'msg_swa':'Notisi ya kuagiza bidhaa haijaondolewa kutokana na hitilafu au tayari imeshatumwa tafadhari jaribu tena',
                'msg_eng':'Receive order note was not removed  please try again'

            }

           return JsonResponse(data)

    else:
           return render(request,'pagenotFound.html',todoFunct(request))             

@login_required(login_url='login')
def hakiki_oda(request): 
    if request.method == "POST":
        todo = todoFunct(request)
        duka = todo['duka']
        raw = request.POST.get('itm', '')
        ids = []
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                ids = [int(x) for x in parsed]
            else:
                ids = [int(parsed)]
        except (TypeError, ValueError, json.JSONDecodeError):
            try:
                ids = [int(x) for x in str(raw).split(',') if str(x).strip()]
            except ValueError:
                ids = []

        valid_ids = list(
            receive.objects.filter(pk__in=ids, Interprise=duka.id)
            .exclude(transfer__order=True)
            .values_list('id', flat=True)
        )
        received_confirm.objects.filter(
            receive_id__in=valid_ids,
            user__user=request.user,
        ).update(confirmed=True, tarehe=datetime.datetime.now(tz=timezone.utc))
        first_id = valid_ids[0] if valid_ids else 0
        data={
            'success': bool(valid_ids),
            'msg_swa':'Uhakiki wa kupokea bidhaa umefanikiwa' if valid_ids else 'Notisi ya kupokea haikupatikana',
            'msg_eng':'Receive confirmed successfully' if valid_ids else 'Receive note was not found',
            'bil': first_id,
            'ids': valid_ids,
        }

        return JsonResponse(data)

    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def transferNote(request): 
    
    todo = trans_data(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
       return  render(request,'transfer.html',todo)

@login_required(login_url='login')
def receiveNote(request):
    try:
        todo = receve_data(request)
        if not todo['duka'].Interprise:
            return redirect('/userdash')
        return render(request, 'receives.html', todo)
    except Exception:
        traceback.print_exc()
        return render(request, 'pagenotFound.html', todoFunct(request))

@login_required(login_url='login')
def viewReceives(request): 
    
    intp= request.GET.get('item_valued','')
    back= request.GET.get('back_to','')
    code = request.GET.get('code','')
    # lis_t= request.GET.get('lis_t',1)
    page_num =request.GET.get('page',1)

    todo = receve_data(request)
    duka = todo['duka']

    note_zote = receive.objects.filter(Interprise=todo['duka'])
    note_ = note_zote.last()
    got = False

    if intp!='':
        if receive.objects.filter(Interprise=todo['duka'],pk=intp).exists():
           note_ = receive.objects.get(Interprise=todo['duka'],pk=intp)
           got = True
    elif receive.objects.filter(Interprise=todo['duka'],transfer__code=code).exists() and intp == '':
        note_ = receive.objects.get(Interprise=todo['duka'],transfer__code=code)
        got = True
    lis_t = bidhaa_stoku.objects.filter(uhamisho__receive=note_.id)

    bei_u = []
    reList = []

    for li in lis_t:
        pic = picha_bidhaa.objects.filter(bidhaa=li.bidhaa.id)
        picha=''
        if pic.exists() and pic.last().picha.picha:
            picha = pic.last().picha.picha.url

        reList.append({
            'itm':li,
            'picha':picha
        })


    for li in lis_t:
          the_bei = bei_za_bidhaa.objects.filter(item=li.bidhaa.id)
          for p in the_bei:
            bei = [{
                  'unit':p.jina,
                  'qty':p.idadi,
                  'price':p.bei,
                  'prod':p.item.id

            }]
            bei_u+=bei 

    color = produ_colored.objects.filter(bidhaa__uhamisho__receive=note_.id)              
    size = produ_size.objects.filter(bidhaa__uhamisho__receive=note_.id)  


    comfirmd =   received_confirm.objects.filter(receive=note_.id,confirmed=True)
    user_comfirm = received_confirm.objects.filter(user__user=request.user.id,receive=note_.id)
    
   

    if got:

        todo.update({
        'list':reList,
        'prices':bei_u,
        'size':size,
        'color':color,
        'the_bill':note_,
        'uc':user_comfirm.last(),
        'cm':comfirmd
          })

        

        if not duka.Interprise:
            return redirect('/userdash')
        else:         
            return render(request,'viewReceive.html',todo)
    else:
        todo.update({
            'got':0
        })
        if not duka.Interprise:
            return redirect('/userdash')
        else:  
            return render(request,'receives.html',todo)
           
@login_required(login_url='login')
def viewtransfer(request): 

    intp= request.GET.get('item_valued','')
    back= request.GET.get('back_to','')
    code = request.GET.get('code','')
    # lis_t= request.GET.get('lis_t',1)
    page_num =request.GET.get('page',1)

    todo = trans_data(request)

    note_zote = receive.objects.filter(transfer__Interprise=todo['duka'])
    note_ = note_zote.last()
    got = False
    if intp!='':
        if receive.objects.filter(transfer__Interprise=todo['duka'],pk=intp).exists():
           note_ = receive.objects.get(transfer__Interprise=todo['duka'],pk=intp)
           got =True
    elif receive.objects.filter(transfer__Interprise=todo['duka'],transfer__code=code).exists() and intp == '':
        note_ = receive.objects.get(transfer__Interprise=todo['duka'],transfer__code=code)
        got =True

    lis_t = bidhaa_stoku.objects.filter(uhamisho__receive=note_.id)

    reList = []
    for li in lis_t:
        pic = picha_bidhaa.objects.filter(bidhaa=li.bidhaa.id)
        picha=''
        if pic.exists() and pic.last().picha.picha:
            picha = pic.last().picha.picha.url

        reList.append({
            'itm':li,
            'picha':picha
        })

    bei_u = []

    for li in lis_t:
          the_bei = bei_za_bidhaa.objects.filter(item=li.bidhaa.id)
          for p in the_bei:
            bei = [{
                  'unit':p.jina,
                  'qty':p.idadi,
                  'price':p.bei,
                  'prod':p.item.id

            }]
            bei_u+=bei 

    color = produ_colored.objects.filter(bidhaa__uhamisho__receive=note_.id)              
    size = produ_size.objects.filter(bidhaa__uhamisho__receive=note_.id)  
    comfirmd =   received_confirm.objects.filter(receive=note_.id,confirmed=True)

    if got:
        todo.update({
            'list':reList,
            'prices':bei_u,
            'size':size,
            'color':color,
            'the_bill':note_,
            'cm':comfirmd
        })
        if not todo['duka'].Interprise:
            return redirect('/userdash')
        else: 
            return  render(request,'viewTransfer.html',todo)
    else:
        todo.update({
            'got':0
        })
        if not todo['duka'].Interprise:
            return redirect('/userdash')
        else:         
           return  render(request,'transfer.html',todo)

@login_required(login_url='login')
def unseenTransfers(request):
    todo = todoFunct(request)
    duka = todo['duka']
    pent = todo.get('pent')
    useri = todo['useri']
    ent_ids = [duka]
    if pent:
        ent_ids.append(pent)

    notice = Notifications.objects.filter(
        Q(admin_read=False, Interprise__owner__user=request.user.id) |
        Q(Incharge=useri.id, Incharge_reade=False) |
        Q(admin_read=False, AnyUser_read=False, Incharge_reade=False),
        Interprise__in=ent_ids,
        itmTr=True,
        itmTr_map__isnull=False,
    ).select_related('itmTr_map')

    if not notice.exists():
        return redirect('/stoku/transferNote')

    transfer_ids = list(notice.values_list('itmTr_map_id', flat=True).distinct())
    receives = (
        receive.objects.filter(transfer_id__in=transfer_ids)
        .select_related(
            'transfer',
            'Interprise',
            'transfer__Interprise',
            'transfer__By__user__user',
        )
        .order_by('transfer__tarehe', 'transfer__code', 'id')
    )

    items_by_rcv = transfer_receive_item_rows(receives)

    groups = []
    for rcv in receives:
        rows = items_by_rcv.get(rcv.id, [])
        groups.append({
            'bill': rcv,
            'items': rows,
            'has_color': any(r.get('color') for r in rows),
            'has_size': any(r.get('size') for r in rows),
        })

    if not groups:
        return redirect('/stoku/transferNote')

    note_ids = list(notice.values_list('id', flat=True))
    qs = Notifications.objects.filter(pk__in=note_ids)
    if useri and (duka.owner == useri or (pent and pent.owner == useri)):
        qs.update(admin_read=True)
    qs.filter(Incharge=useri).update(Incharge_reade=True)
    qs.update(AnyUser_read=True)

    if len(groups) == 1:
        return redirect('/stoku/viewTransfer?item_valued=' + str(groups[0]['bill'].id))

    todo.update({
        'groups': groups,
        'unseen_count': len(groups),
    })
    if not duka.Interprise:
        return redirect('/userdash')
    return render(request, 'unseenTransfers.html', todo)

@login_required(login_url='login')
def unseenReceives(request):
    todo = todoFunct(request)
    duka = todo['duka']
    pent = todo.get('pent')
    useri = todo['useri']
    ent_ids = [duka]
    if pent:
        ent_ids.append(pent)

    notice = Notifications.objects.filter(
        Q(admin_read=False, Interprise__owner__user=request.user.id) |
        Q(Incharge=useri.id, Incharge_reade=False) |
        Q(admin_read=False, AnyUser_read=False, Incharge_reade=False),
        Interprise__in=ent_ids,
        itmRcv=True,
        itmRcv_map__isnull=False,
    ).select_related('itmRcv_map')
    notice = exclude_pending_receive_info(notice, duka, pent)

    if not notice.exists():
        return redirect('/stoku/receiveNote')

    receive_ids = list(notice.values_list('itmRcv_map_id', flat=True).distinct())
    receives = (
        receive.objects.filter(pk__in=receive_ids)
        .select_related(
            'transfer',
            'Interprise',
            'transfer__Interprise',
            'transfer__By__user__user',
        )
        .order_by('transfer__tarehe', 'transfer__code', 'id')
    )

    items_by_rcv = transfer_receive_item_rows(receives)

    conf_map = {
        c.receive_id: c
        for c in received_confirm.objects.filter(receive__in=receives, user__user=request.user.id)
    }

    groups = []
    pending_confirm_ids = []
    for rcv in receives:
        uc = conf_map.get(rcv.id)
        is_order = bool(rcv.transfer and rcv.transfer.order)
        can_confirm = (
            (not is_order)
            and uc is not None
            and not uc.confirmed
            and not getattr(rcv, 'admin_approved', False)
        )
        if can_confirm:
            pending_confirm_ids.append(rcv.id)
        rows = items_by_rcv.get(rcv.id, [])
        groups.append({
            'bill': rcv,
            'items': rows,
            'can_confirm': can_confirm,
            'user_confirmed': bool((uc and uc.confirmed) or getattr(rcv, 'admin_approved', False)),
            'has_color': any(r.get('color') for r in rows),
            'has_size': any(r.get('size') for r in rows),
        })

    if not groups:
        return redirect('/stoku/receiveNote')

    note_ids = list(notice.values_list('id', flat=True))
    qs = Notifications.objects.filter(pk__in=note_ids)
    if useri and (duka.owner == useri or (pent and pent.owner == useri)):
        qs.update(admin_read=True)
    qs.filter(Incharge=useri).update(Incharge_reade=True)
    qs.update(AnyUser_read=True)

    if len(groups) == 1:
        return redirect('/stoku/viewReceives?item_valued=' + str(groups[0]['bill'].id))

    todo.update({
        'groups': groups,
        'unseen_count': len(groups),
        'pending_confirm_ids': pending_confirm_ids,
        'pending_confirm_count': len(pending_confirm_ids),
    })
    if not duka.Interprise:
        return redirect('/userdash')
    return render(request, 'unseenReceives.html', todo)

@login_required(login_url='login')
def bidhaaAina(request):  
    todo = todoFunct(request)
    f = request.GET.get('f',0)
    sup = request.GET.get('sup',0)
    bf = request.GET.get('bf',0)
    duka = todo['duka']
    
    sp = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)
 
    brand = makampuni.objects.filter(pk=bf,Interprise__owner=duka.owner.id)
    mahi=mahitaji.objects.filter(pk=f,Interprise=duka.id)
    todo.update({
        'mahi':mahi,
        'f':f,
        'bf':bf,
        'brand':brand,
        'sup':sup,
        'supp':sp

    })

    if not duka.Interprise:
        return redirect('/userdash')
    else: 
       return render(request,'bidhaaAina.html',todo)

@login_required(login_url='login')
def bidhaapanel(request):  
    f=request.GET.get('f',0)
    sup=request.GET.get('sup',0)
    todo = todoFunct(request)
    duka = todo['duka']
    
   

    pr=bidhaa.objects.filter(pk=f,owner=duka.owner.user.id)
    sp = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)
    edit =  Notifications.objects.filter(Interprise=duka.id,Item_map__prod=f).order_by('-pk')
    todo.update(
        {
            'f':f,
            'prod':pr,
            'edit':edit,
            'supp':sp,
            'sup':sup
        }
    )
    if not duka.Interprise:
        return redirect('/userdash')
    else:     
       return render(request,'bidhaa.html',todo)    

@login_required(login_url='login')
def bidhaaReg(request):  
    todo = todoFunct(request)
    f = request.GET.get('f',0)
    bf = request.GET.get('bf',0)
    sup = request.GET.get('sup',0)
    duka = todo['duka']
    brand = makampuni.objects.filter(pk=bf,Interprise__owner=duka.owner.id)
    aina = bidhaa_aina.objects.filter(pk=f,Interprise__owner=duka.owner.id)
    edit=Notifications.objects.filter(ItemCatEdit=True,ItemCat_map__aina=f) 
    sp = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)

    todo.update({
      'f':f,
      'bf':bf,
      'aina':aina,
      'edit':edit,
      'brand':brand,
      'sup':sup,
      'supp':sp
    })
    if not duka.Interprise:
        return redirect('/userdash')
    else: 
        return render(request,'registeredItems.html',todo)


def _is_stock_recon_admin(todo, request=None):
    duka = todo.get('duka')
    useri = todo.get('useri')
    own = getattr(duka, 'owner', None) if duka else None
    return bool(own and useri and own.id == useri.id)


def _next_adj_code(duka):
    last = stokAdjustment.objects.filter(Interprise=duka.id).last()
    adjno = last.code_num if last and last.code_num else 1
    if adjno < 10:
        adj_str = '000' + str(adjno)
    elif adjno < 100:
        adj_str = '00' + str(adjno)
    elif adjno < 1000:
        adj_str = '0' + str(adjno)
    else:
        adj_str = str(adjno)
    return adjno, adj_str


def _create_recon_adjustment(duka, cheo, desc, ongezwa=False):
    adjno, adj_str = _next_adj_code(duka)
    adj = stokAdjustment()
    adj.Interprise = duka
    adj.date = datetime.datetime.now(tz=timezone.utc)
    adj.Recodeddate = datetime.datetime.now(tz=timezone.utc).date()
    adj.code_num = adjno + 1
    adj.Na = cheo
    adj.desc = desc
    adj.op = True
    adj.recon = True
    adj.code = adj_str
    if ongezwa:
        adj.Ongezwa = True
    else:
        adj.others = True
    adj.save()
    return adj


def _confirm_stock_adj(duka, cheo, adj):
    for tn in InterprisePermissions.objects.filter(Interprise=duka.id, Allow=True):
        comf = stockAdjst_confirm()
        comf.userP = tn
        comf.adjs = adj
        comf.save()
    stockAdjst_confirm.objects.filter(userP=cheo.id, adjs=adj).update(
        confirmed=True,
        tarehe=datetime.datetime.now(tz=timezone.utc),
    )


def _recon_unit_choices(row):
    choices = []
    small = (row.get('units') or '').strip() or 'pc'
    try:
        bei_small = float(row.get('bei_kuuza') or 0)
    except (TypeError, ValueError):
        bei_small = 0.0
    choices.append({'unit': small, 'qty': 1.0, 'bei': bei_small})
    try:
        uw = float(row.get('uwiano') or 1)
    except (TypeError, ValueError):
        uw = 1.0
    jum = (row.get('units_jum') or '').strip()
    if uw > 1:
        try:
            bei_jum = float(row.get('bei_kuuza_jum') or 0)
        except (TypeError, ValueError):
            bei_jum = 0.0
        choices.append({'unit': jum or small, 'qty': uw, 'bei': bei_jum})
    seen = {(c['unit'].lower(), round(float(c['qty']), 5)) for c in choices}
    for extra in row.get('extra_units') or []:
        name = (extra.get('unit') or '').strip()
        try:
            q = float(extra.get('qty') or 0)
        except (TypeError, ValueError):
            q = 0.0
        if q <= 0:
            continue
        key = (name.lower(), round(q, 5))
        if key in seen:
            continue
        seen.add(key)
        try:
            bei_extra = float(extra.get('bei') or 0)
        except (TypeError, ValueError):
            bei_extra = 0.0
        choices.append({'unit': name, 'qty': q, 'bei': bei_extra})
    return choices


def _recon_allowed_unit_qty(row, unit_qty):
    try:
        uq = Decimal(str(unit_qty if unit_qty not in (None, '') else '1'))
    except (TypeError, ValueError, InvalidOperation):
        return Decimal('1')
    if uq <= 0:
        return Decimal('1')
    for choice in (row.get('unit_choices') or _recon_unit_choices(row)):
        try:
            cq = Decimal(str(choice.get('qty') or 1))
        except (TypeError, ValueError, InvalidOperation):
            continue
        if abs(cq - uq) <= Decimal('0.0001'):
            return cq
    return Decimal('1')


def _stock_recon_rows(duka):
    # Distinct catalog item (bidhaa_stoku.bidhaa), same grouping as /staff/shifts/view.
    grouped_qs = (
        bidhaa_stoku.objects.filter(
            Interprise=duka.id,
            is_grouped_item=False,
            service=False,
            bidhaa_id__isnull=False,
            idadi__gt=0,
        )
        .values('bidhaa_id')
        .annotate(
            item_name=F('bidhaa__bidhaa_jina'),
            namba=F('bidhaa__namba'),
            units=F('bidhaa__vipimo'),
            units_jum=F('bidhaa__vipimo_jum'),
            uwiano=F('bidhaa__idadi_jum'),
            aina_id=F('bidhaa__bidhaa_aina_id'),
            aina_name=F('bidhaa__bidhaa_aina__aina'),
            current_qty=Sum('idadi'),
            bei_kuuza=Max('Bei_kuuza'),
            bei_kuuza_jum=Max('Bei_kuuza_jum'),
        )
    )
    rows = []
    for g in grouped_qs:
        aina_id = g.get('aina_id')
        uw = g.get('uwiano') or 1
        try:
            uw = float(uw)
        except (TypeError, ValueError):
            uw = 1.0
        try:
            bei_kuuza = float(g.get('bei_kuuza') or 0)
        except (TypeError, ValueError):
            bei_kuuza = 0.0
        try:
            bei_kuuza_jum = float(g.get('bei_kuuza_jum') or 0)
        except (TypeError, ValueError):
            bei_kuuza_jum = 0.0
        rows.append({
            'bidhaa_id': g['bidhaa_id'],
            'item_name': (g.get('item_name') or '') or '',
            'namba': ((g.get('namba') or '') or '').strip(),
            'units': (g.get('units') or '') or '',
            'units_jum': (g.get('units_jum') or '') or '',
            'uwiano': uw if uw else 1.0,
            'aina_id': aina_id if aina_id else -1,
            'aina_name': (g.get('aina_name') or '') or '',
            'current_qty': Decimal(str(g.get('current_qty') or 0)),
            'bei_kuuza': bei_kuuza,
            'bei_kuuza_jum': bei_kuuza_jum,
        })
    rows = sorted(rows, key=lambda r: (r['item_name'] or '').lower())
    bidhaa_ids = [r['bidhaa_id'] for r in rows]
    pics = {}
    extras = {}
    if bidhaa_ids:
        for im in picha_bidhaa.objects.filter(bidhaa_id__in=bidhaa_ids).select_related('picha'):
            if im.bidhaa_id in pics:
                continue
            try:
                pics[im.bidhaa_id] = im.picha.picha.url if im.picha and im.picha.picha else ''
            except Exception:
                pics[im.bidhaa_id] = ''
        for pr in bei_za_bidhaa.objects.filter(item_id__in=bidhaa_ids):
            try:
                qty = float(pr.idadi or 0)
            except (TypeError, ValueError):
                qty = 0.0
            if qty <= 0:
                continue
            try:
                bei_val = float(pr.bei or 0)
            except (TypeError, ValueError):
                bei_val = 0.0
            extras.setdefault(pr.item_id, []).append({
                'unit': (pr.jina or '').strip(),
                'qty': qty,
                'bei': bei_val,
            })
    for r in rows:
        r['current_qty'] = float(r['current_qty'])
        r['img'] = pics.get(r['bidhaa_id'], '') or ''
        r['extra_units'] = extras.get(r['bidhaa_id'], [])
        r['unit_choices'] = _recon_unit_choices(r)
        r.pop('extra_units', None)
        r.pop('bei_kuuza', None)
        r.pop('bei_kuuza_jum', None)
    return rows


@login_required(login_url='login')
def stock_recon_adjust(request):
    try:
        todo = todoFunct(request)
        duka = todo.get('duka')
        if not duka or not duka.Interprise:
            return redirect('/userdash')
        if not _is_stock_recon_admin(todo, request):
            return render(request, 'errorpage.html', todo)

        todo.update({
            'recon_rows': _stock_recon_rows(duka),
            'staff_page': 'stock_recon',
        })
        return render(request, 'stock_recon_adjust.html', todo)
    except Exception:
        traceback.print_exc()
        return render(request, 'errorpage.html', todoFunct(request))


@login_required(login_url='login')
def save_stock_recon_adjust(request):
    if request.method != 'POST':
        return JsonResponse({'success': False, 'msg': 'Invalid method'}, status=405)
    try:
        todo = todoFunct(request)
        duka = todo.get('duka')
        cheo = todo.get('cheo')
        if not duka or not duka.Interprise:
            return JsonResponse({'success': False, 'msg': 'Invalid business context'}, status=403)
        if not _is_stock_recon_admin(todo, request):
            return JsonResponse({
                'success': False,
                'msg_swa': 'Uhakiki huu wa stoku unafanywa na admin tu.',
                'msg_eng': 'This stock reconciliation is for admin only.',
            }, status=403)

        try:
            payload = json.loads(request.POST.get('items', '[]') or '[]')
        except (TypeError, ValueError, json.JSONDecodeError):
            payload = []
        if not isinstance(payload, list) or not payload:
            return JsonResponse({
                'success': False,
                'msg_swa': 'Hakuna bidhaa za kuhifadhi.',
                'msg_eng': 'No items to save.',
            })

        desc = (request.POST.get('desc') or '').strip() or 'Stock reconciliation adjustment'
        live = {row['bidhaa_id']: row for row in _stock_recon_rows(duka)}
        reduces = []
        adds = []
        for item in payload:
            try:
                bidhaa_id = int(item.get('bidhaa_id') or 0)
                counted = Decimal(str(item.get('counted') if item.get('counted') not in (None, '') else '0'))
            except (TypeError, ValueError, InvalidOperation):
                continue
            row = live.get(bidhaa_id)
            if not row:
                continue
            if counted < 0:
                return JsonResponse({
                    'success': False,
                    'msg_swa': f"Idadi ya {row.get('item_name')} haiwezi kuwa chini ya 0.",
                    'msg_eng': f"Counted qty for {row.get('item_name')} cannot be below 0.",
                })
            unit_qty = _recon_allowed_unit_qty(row, item.get('unit_qty'))
            counted = counted * unit_qty
            current = Decimal(str(row.get('current_qty') or 0))
            diff = counted - current
            if abs(diff) <= Decimal('0.0001'):
                continue
            if diff > 0:
                adds.append((row, diff))
            else:
                reduces.append((row, -diff))

        if not reduces and not adds:
            return JsonResponse({
                'success': False,
                'msg_swa': 'Hakuna tofauti ya kuhifadhi. Jaza idadi halisi iliyopo sasa.',
                'msg_eng': 'No differences to save. Fill the actual counted stock.',
            })

        with transaction.atomic():
            reduce_id = None
            add_id = None
            if reduces:
                adj = _create_recon_adjustment(duka, cheo, desc, ongezwa=False)
                for row, qty in reduces:
                    used = consume_bidhaa_qty(
                        duka,
                        row['bidhaa_id'],
                        qty,
                        request,
                        item_name=row.get('item_name') or '',
                    )
                    if not used:
                        raise stock_out_error(row.get('item_name') or '', qty, 0)
                    for batch, taken in used:
                        prc = productChangeRecord()
                        prc.prod = batch
                        prc.qty = taken
                        prc.adjst = adj
                        prc.save()
                _confirm_stock_adj(duka, cheo, adj)
                reduce_id = adj.id
            if adds:
                adj = _create_recon_adjustment(duka, cheo, desc, ongezwa=True)
                for row, qty in adds:
                    used = add_bidhaa_qty(
                        duka,
                        row['bidhaa_id'],
                        qty,
                        request,
                        item_name=row.get('item_name') or '',
                    )
                    if not used:
                        raise ValueError(f"NO_STOCK_LOT|{row.get('item_name') or 'bidhaa'}")
                    for batch, taken in used:
                        prc = productChangeRecord()
                        prc.prod = batch
                        prc.qty = taken
                        prc.adjst = adj
                        prc.save()
                _confirm_stock_adj(duka, cheo, adj)
                add_id = adj.id

        view_id = reduce_id or add_id
        return JsonResponse({
            'success': True,
            'reduce_id': reduce_id,
            'add_id': add_id,
            'redirect_url': f'/stoku/viewAdjst?item_valued={view_id}' if view_id else '/stoku/AllAdjs',
            'msg_swa': 'Uhakiki wa stoku umehifadhiwa kama reconciliation adjustment.',
            'msg_eng': 'Stock count was saved as a reconciliation adjustment.',
        })
    except ValueError as exc:
        short = stock_short_messages(exc)
        if short:
            return JsonResponse({'success': False, **short})
        msg = str(exc)
        if msg.startswith('NO_STOCK_LOT|'):
            name = msg.split('|', 1)[1]
            return JsonResponse({
                'success': False,
                'msg_swa': f'Hakuna lot ya kuongezea stoku ya {name}.',
                'msg_eng': f'No stock lot is available to add quantity for {name}.',
            })
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'msg_swa': 'Oparesheni haikufanikiwa. Tafadhali jaribu tena.',
            'msg_eng': 'The operation was not successful. Please try again.',
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'msg_swa': 'Oparesheni haikufanikiwa kutokana na hitilafu. Tafadhali jaribu tena.',
            'msg_eng': 'The operation failed due to an error. Please try again.',
        }, status=500)


@login_required(login_url='login')
def bidhaaKundi(request):  
    todo=todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
       return render(request,'parentCategories.html',todo)

@login_required(login_url='login')
def groupedItemsPage(request):
    todo = todoFunct(request)
    duka = todo['duka']
    if not duka.Interprise:
        return redirect('/userdash')

    grouped_items = grouped_item.objects.filter(Interprise=duka).order_by('-id')
    category_options = list(
        bidhaa_aina.objects.filter(Interprise__owner=duka.owner)
        .select_related('mahi')
        .order_by('aina')
    )
    member_candidates = bidhaa_stoku.objects.filter(
        Interprise=duka,
        service=False,
        is_grouped_item=False
    ).select_related('bidhaa').order_by('bidhaa__bidhaa_jina', '-id')

    grouped_members_candidates_data = []
    seen_bidhaa = {}
    for m in member_candidates:
        bidhaa_id = m.bidhaa.id
        if bidhaa_id in seen_bidhaa:
            seen_bidhaa[bidhaa_id]['stock_total'] += Decimal(str(m.idadi or 0))
            continue

        try:
            ratio = Decimal(str(m.bidhaa.idadi_jum or 1))
            if ratio <= 0:
                ratio = Decimal('1')
        except Exception:
            ratio = Decimal('1')

        buy_wholesale = Decimal(str(m.Bei_kununua or 0))
        buy_retail = buy_wholesale / ratio
        sell_retail = Decimal(str(m.Bei_kuuza or 0))
        sell_wholesale = Decimal(str(m.Bei_kuuza_jum or 0))

        member_data = {
            'id': m.id,
            'bidhaa_id': bidhaa_id,
            'category_id': m.bidhaa.bidhaa_aina_id,
            'name': m.bidhaa.bidhaa_jina,
            'stock_total': Decimal(str(m.idadi or 0)),
            'ratio': float(ratio),
            'has_jumla_reja': bool(ratio != 1),
            'buy_wholesale': float(buy_wholesale),
            'buy_retail': float(buy_retail),
            'sell_wholesale': float(sell_wholesale),
            'sell_retail': float(sell_retail),
        }
        grouped_members_candidates_data.append(member_data)
        seen_bidhaa[bidhaa_id] = member_data

    for row in grouped_members_candidates_data:
        row['stock'] = float(row['stock_total'])
        del row['stock_total']

    todo.update({
        'grouped_items_data': grouped_items,
        'grouped_members_candidates': member_candidates,
        'grouped_members_candidates_data': grouped_members_candidates_data,
        'grouped_category_options': category_options,
    })
    return render(request, 'groupedItems.html', todo)

@login_required(login_url='login')
def bidhaaChapa(request):  
    f = request.GET.get('f',0)
    todo =todoFunct(request)
    duka=todo['duka']

    ain=bidhaa_aina.objects.filter(pk=f,Interprise=duka.id)
    todo.update({
        'f':f,
        'aina':ain
    })
    if not duka.Interprise:
        return redirect('/userdash')
    else:     
       return render(request,'bidhaaChapa.html',todo)

@login_required(login_url='login')
def sambazajitu(request):  
    todo =todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
        return render(request,'suppliers.html',todo)

@login_required(login_url='login')
def servicepanel(request):  
    f=request.GET.get('f',0)
    sup=request.GET.get('sup',0)
    todo = todoFunct(request)
    duka = todo['duka']
    
    pr=bidhaa_aina.objects.filter(pk=f,Interprise__owner=duka.owner.id)
    sp = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)
    edit =  Notifications.objects.filter(Interprise=duka.id,Item_map__prod=f).order_by('-pk')
    todo.update(
        {
            'f':f,
            'prod':pr,
            'edit':edit,
            'supp':sp,
            'sup':sup
        }
    )
    if not duka.Interprise:
        return redirect('/userdash')
    else:     
        return render(request,'servicesList.html',todo)    

@login_required(login_url='login')
def servicesAina(request):  
    todo = todoFunct(request)
    f = request.GET.get('f',0)
    sup = request.GET.get('sup',0)
    bf = request.GET.get('bf',0)
    duka = todo['duka']
    
    sp = wasambazaji.objects.filter(pk=sup,owner=duka.owner.user.id)
 
    brand = makampuni.objects.filter(pk=bf,Interprise__owner=duka.owner.id)
    mahi=mahitaji.objects.filter(pk=f,Interprise=duka.id)
    todo.update({
        'mahi':mahi,
        'f':f,
        'bf':bf,
        'brand':brand,
        'sup':sup,
        'supp':sp

    })
    if not duka.Interprise:
        return redirect('/userdash')
    else:     
        return render(request,'servicesAina.html',todo)

@login_required(login_url='login')
def serviceKundi(request):  
    todo=todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
       return render(request,'serviceKundi.html',todo)


# Interprises navigations................................................//
@login_required(login_url='login')
def interpnavi(request,intp):
    todo = todoFunct(request)
    cheo = todo['cheo']
    curr_ent=cheo

    entp=Interprise.objects.filter(pk=intp,owner=cheo.user.id).exists()
    if entp:
      entpn=Interprise.objects.get(pk=intp,owner=cheo.user.id)
      
      new_ent= InterprisePermissions.objects.get(Interprise=entpn,user__user=request.user.id)
      
      curr_ent.default=False

      new_ent.default=True

      curr_ent.save()
      new_ent.save()
      return redirect('bidhaapanel')

      def message_def(boolean,swa,eng):
          data = {
              'success':boolean,
              'message_swa':swa,
              'message_eng':eng
          }
          return data



@login_required(login_url='login')
def ShowItemToVistors(request):
    if request.method == "POST":
       try:
        todo = todoFunct(request) 
        cheo = todo['cheo']
        duka = todo['duka']
        chk= int(request.POST.get('chk')) 
        itm = int(request.POST.get('itm'))

        if cheo.owner or ( cheo.product_edit and not cheo.viewi ):
            prod = bidhaa_stoku.objects.get(pk=itm,Interprise=duka.id)
            prod.showToVistors = chk
            prod.save()

            msg_swa = 'Bidhaa Haitaoneshwa kwa Watembeleaji'
            msg_eng = 'The Item will not be displayed to vistors'


            if chk:
                
                msg_swa = 'Bidhaa Itaoneshwa kwa Watembeleaji'
                msg_eng = 'The Item will be displayed to vistors'



            data =  {
                'success':True,
                'msg_swa':msg_swa,
                'msg_eng':msg_eng
            }

            return JsonResponse(data)

        else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya Kubadili taarifa za bidhaa kwa sasa. Tafadhari wasiliana na Uongozi wako',
                    'message_eng':'You have no permission to edit item. Please contact the admin'
                } 
                return JsonResponse(data)  


       except:
            data={
                'success':False,
                'msg_swa':'Kitendo Hakikufanikiwa Kutokana na Hitilafu Tafadhari Jaribu Tena Kwa usahihi',
                'msg_eng':'Action was not successfully please try again correctly'
            }

            return JsonResponse(data)

    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def ItemVoice(request):
    if request.method == "POST":
       try:
        todo = todoFunct(request) 
        cheo = todo['cheo']
        duka = todo['duka']
        itm = int(request.POST.get('itm',0))
        aina = int(request.POST.get('aina',0))
        brand = int(request.POST.get('brand',0))
        kundi = int(request.POST.get('kundi',0))

       

        audio = request.FILES['audioFile']

        if cheo.owner or ( cheo.product_edit and not cheo.viewi ):
            prod = None
            
            SIZES = 0 
            if itm:
              prod = bidhaa.objects.get(pk=itm,owner=duka.owner.user.id)
            if aina:
              prod =  bidhaa_aina.objects.get(pk=aina,Interprise__owner=duka.owner.id)   
              
            if brand:
               prod = makampuni.objects.get(pk=brand,Interprise__owner=duka.owner.id)   
               
            if kundi:
               prod = mahitaji.objects.get(pk=kundi,Interprise__owner=duka.owner.id)   
               
            siz = audio.size
            
            Item = bidhaa_stoku.objects.filter(Interprise=duka.id)

            BforSize = len(Item.filter(bidhaa__Asize__gt=1).distinct('bidhaa'))
            BAforSize =  len(Item.filter(bidhaa__bidhaa_aina__Asize__gt=1).distinct('bidhaa__bidhaa_aina'))
            MahforSize = len(Item.filter(bidhaa__bidhaa_aina__mahi__Asize__gt=1).distinct('bidhaa__bidhaa_aina__mahi'))
            BrforSize = len(Item.filter(bidhaa__kampuni__Asize__gt=1).distinct('bidhaa__kampuni'))
            
            SIZES = float(BforSize) + float(BAforSize) + float(MahforSize) + float(BrforSize)

           

            if siz/1024 <=2000  and SIZES <= 15: 
                gcs_storage = default_storage
                if not settings.DEBUG:
                    gcs_storage = settings.GCS_STORAGE_INSTANCE
                ext = audio.name.split('.')[-1]
                filename = f"{prod.id}_{prod.__class__.__name__}_voice.{ext}"
                path = gcs_storage.save(f'audio/{filename}', audio) 

                prod.audio = path
                prod.Asize = float(siz)
                prod.save()


                success = True
                msg_swa = 'Maelezo kwa sauti yameongezwa kikamilifu'
                msg_eng = 'Voice Description addede successfully'
            else:
                 
                if siz/1024 > 2000: 
                    success = False
                    msg_swa = 'Faili la sauti limezidi ukubwa unaotakiwa'
                    msg_eng = 'Audio file exceeded the required size'
                else:
                        
                    success = False
                    msg_swa = 'Hakuna nafasi ya kutosha kwa faili la sauti kuhifadhiwa tafadhari punguza saizi'
                    msg_eng = 'No enough space for the file'

            data =  {
                'success':success,
                'msg_swa':msg_swa,
                'msg_eng':msg_eng
            }

            return JsonResponse(data)

        else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya Kubadili taarifa za bidhaa kwa sasa. Tafadhari wasiliana na Uongozi wako',
                    'message_eng':'You have no permission to edit item. Please contact the admin'
                } 
                return JsonResponse(data)  


       except:
            data={
                'success':False,
                'msg_swa':'Kitendo Hakikufanikiwa Kutokana na Hitilafu Tafadhari Jaribu Tena Kwa usahihi',
                'msg_eng':'Action was not successfully please try again correctly'
            }

            return JsonResponse(data)

    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 

@login_required(login_url='login')
def RemoveItemAudio(request):
    if request.method == "POST":
       try:
        todo = todoFunct(request) 
        cheo = todo['cheo']
        duka = todo['duka']
     
        itm = int(request.POST.get('itm',0))
        aina = int(request.POST.get('aina',0))
        brand = int(request.POST.get('brand',0))
        kundi = int(request.POST.get('kundi',0))        

        if cheo.owner or ( cheo.product_edit and not cheo.viewi ):

            prod = None

            if itm:
              prod = bidhaa.objects.get(pk=itm,owner=duka.owner.user.id)
              
            if aina:
              prod =  bidhaa_aina.objects.get(pk=aina,Interprise__owner=duka.owner.id)   

            if brand:
               prod = makampuni.objects.get(pk=brand,Interprise__owner=duka.owner.id)   
            
            if kundi:
               prod = mahitaji.objects.get(pk=kundi,Interprise__owner=duka.owner.id)   

            
            prod.audio.delete(save=True)  

            data =  {
                'success':True,
                'msg_swa':'Maelezo ya Sauti yameondolewa Kikamilifu',
                'msg_eng':'Voice Desc removed successfully'
            }

            return JsonResponse(data)

        else:
                data={
                    'success':False,
                    'message_swa':'Hauna ruhusa ya Kubadili taarifa za bidhaa kwa sasa. Tafadhari wasiliana na Uongozi wako',
                    'message_eng':'You have no permission to edit item. Please contact the admin'
                } 
                return JsonResponse(data)  


       except:
            data={
                'success':False,
                'msg_swa':'Kitendo Hakikufanikiwa Kutokana na Hitilafu Tafadhari Jaribu Tena Kwa usahihi',
                'msg_eng':'Action was not successfully please try again correctly'
            }

            return JsonResponse(data)

    else:
           return render(request,'pagenotFound.html',todoFunct(request)) 


# ============== GROUPED ITEMS ENDPOINTS ==============

@login_required(login_url='login')
def grouped_items_list(request):
    """List grouped items for a duka"""
    todo = todoFunct(request)
    duka = todo.get('duka')
    
    if not duka:
        return JsonResponse({'success': False, 'msg': 'Duka not found'})
    
    try:
        from datetime import date
        selected_date = request.GET.get('date', str(date.today()))
        
        items = get_grouped_items_for_duka(duka.id, date=selected_date)
        return JsonResponse({
            'success': True,
            'items': items,
            'date': selected_date
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_members(request):
    """Get members of a grouped item"""
    todo = todoFunct(request)
    duka = todo.get('duka')
    grouped_id = request.GET.get('grouped_id', 0)
    
    try:
        grouped_id = int(grouped_id)
        if not grouped_item.objects.filter(id=grouped_id, Interprise=duka).exists():
            return JsonResponse({'success': False, 'msg': 'Grouped item not found'})
        members = get_grouped_item_members(grouped_id)
        return JsonResponse({
            'success': True,
            'members': members
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


def _redistribute_ml_entries(ml_entries, rep_stock, alloc_queue):
    """
    Reassign mauzoList entries from rep_stock to actual member stocks.
    alloc_queue: list of (bidhaa_stoku, sold_qty, on_shelf_qty) — members with sold_qty > 0.
    Splits entries as needed to match member allocations exactly.
    """
    # Build working list: [(entry, remaining_qty_to_assign)]
    remaining_entries = [(e, Decimal(str(e.idadi))) for e in ml_entries]

    for member_stock, sold_qty, _on_shelf in alloc_queue:
        if sold_qty <= Decimal('0.001'):
            continue
        remaining_to_assign = sold_qty

        while remaining_to_assign > Decimal('0.001') and remaining_entries:
            entry, entry_remaining = remaining_entries[0]
            take = min(entry_remaining, remaining_to_assign)

            if abs(entry_remaining - take) < Decimal('0.001'):
                # Assign the whole entry to this member
                entry.produ = member_stock
                entry.save(update_fields=['produ'])
                remaining_entries.pop(0)
            else:
                # Split: assign `take` to this member, leave leftover for next member
                leftover = entry_remaining - take
                entry.idadi = take
                entry.produ = member_stock
                entry.save(update_fields=['idadi', 'produ'])

                # Create a new entry for the leftover (will be processed by next member)
                new_entry = mauzoList(
                    mauzo=entry.mauzo,
                    idadi=leftover,
                    vat_included=entry.vat_included,
                    vat_set=entry.vat_set,
                    jum=entry.jum,
                    bei=entry.bei,
                    bei_og=entry.bei_og,
                    produ=rep_stock,
                    serial=entry.serial,
                    returned=Decimal('0'),
                    packed=entry.packed,
                    match=entry.match,
                    saveT=entry.saveT,
                    serviceReturn=Decimal('0'),
                )
                new_entry.save()
                remaining_entries[0] = (new_entry, leftover)

            remaining_to_assign -= take


@login_required(login_url='login')
def grouped_items_member_adjustment(request):
    """
    GET:  Show per-member adjustment form for grouped item sales.
    POST: Receive JSON with on-shelf quantities, replace mauzoList.produ entries
          with actual member bidhaa_stoku, reduce member stock, and clear
          partial_item_reduction_qty.
    """
    todo = todoFunct(request)
    duka = todo.get('duka')

    if not duka:
        return render(request, 'pagenotFound.html', todo)

    # ── POST: process adjustment ──────────────────────────────────────────────
    if request.method == 'POST':
        errors = []
        try:
            payload = json.loads(request.body)
            adj_date = payload.get('date', str(date.today()))
            # Validate date format
            try:
                import datetime as _dt
                _dt.datetime.strptime(adj_date, '%Y-%m-%d')
            except ValueError:
                adj_date = str(date.today())

            adjustments = payload.get('adjustments', [])

            with transaction.atomic():
                for adj in adjustments:
                    grouped_id = adj.get('grouped_id')
                    members_input = adj.get('members', [])

                    try:
                        gi = grouped_item.objects.get(id=grouped_id, Interprise=duka)
                    except grouped_item.DoesNotExist:
                        errors.append(f'Grouped item {grouped_id} not found')
                        raise ValueError('stop')

                    # Representative bidhaa_stoku for this grouped_item
                    rep_stock = bidhaa_stoku.objects.filter(
                        is_grouped_item=True,
                        grouped_item_ref=gi,
                        Interprise=duka,
                    ).first()

                    if not rep_stock:
                        errors.append(
                            f'{"Stoku ya representative haipatikani kwa" if True else "Representative stock not found for"} {gi.name}'
                        )
                        raise ValueError('stop')

                    # Total sold for this grouped item on adj_date
                    total_sold_agg = mauzoList.objects.filter(
                        mauzo__Interprise=duka,
                        mauzo__date=adj_date,
                        produ=rep_stock,
                    ).aggregate(total=Sum('idadi'))
                    total_sold = total_sold_agg['total'] or Decimal('0')

                    # Get grouped member bidhaa IDs first
                    member_stock_ids = list(
                        grouped_item_member.objects.filter(
                            grouped=gi,
                            active=True,
                            bidhaa_stoku__isnull=False,
                        ).values_list('bidhaa_stoku_id', flat=True)
                    )

                    member_bidhaa_ids = list(
                        bidhaa_stoku.objects.filter(
                            id__in=member_stock_ids,
                            Interprise=duka,
                        ).exclude(bidhaa_id__isnull=True).values_list('bidhaa_id', flat=True).distinct()
                    )

                    locked_member_stocks = list(
                        bidhaa_stoku.objects.select_for_update().filter(
                            Interprise=duka,
                            bidhaa_id__in=member_bidhaa_ids,
                            is_grouped_item=False,
                            service=False,
                        ).select_related('bidhaa').order_by('id')
                    )

                    stock_by_id = {s.id: s for s in locked_member_stocks}
                    stocks_by_bidhaa = {}
                    for s in locked_member_stocks:
                        if not s.bidhaa_id:
                            continue
                        stocks_by_bidhaa.setdefault(s.bidhaa_id, []).append(s)

                    # Build allocation queue from user input
                    alloc_queue = []
                    total_member_sold = Decimal('0')
                    processed_bidhaa_ids = set()
                    member_sold_debug_rows = []

                    for m_input in members_input:
                        try:
                            stock_id = int(m_input.get('stock_id') or m_input.get('item_id'))
                        except (TypeError, ValueError):
                            errors.append('stock_id si sahihi kwenye payload')
                            raise ValueError('stop')
                        on_shelf_raw = m_input.get('on_shelf_qty', 0)
                        on_shelf = Decimal(str(on_shelf_raw))
                        if on_shelf < Decimal('0'):
                            errors.append('On shelf qty haiwezi kuwa chini ya 0')
                            raise ValueError('stop')

                        member_stock = stock_by_id.get(stock_id)
                        if not member_stock:
                            errors.append(f'Member stock {stock_id} not found')
                            raise ValueError('stop')

                        bidhaa_id = member_stock.bidhaa.id
                        if not bidhaa_id:
                            errors.append(f'Bidhaa haipo kwa member stock {stock_id}')
                            raise ValueError('stop')

                        if bidhaa_id in processed_bidhaa_ids:
                            errors.append('Bidhaa moja imewekwa mara mbili kwenye adjustment')
                            raise ValueError('stop')
                        processed_bidhaa_ids.add(bidhaa_id)

                        related_stocks = stocks_by_bidhaa.get(bidhaa_id, [])
                        if not related_stocks:
                            errors.append(f'Hakuna member stocks kwa bidhaa {bidhaa_id}')
                            raise ValueError('stop')

                        total_before = sum((Decimal(str(s.idadi or 0)) for s in related_stocks), Decimal('0'))
                        sold_total = total_before - on_shelf
                        if sold_total < Decimal('-0.001'):
                            name = member_stock.bidhaa.bidhaa_jina if member_stock.bidhaa else str(stock_id)
                            errors.append(
                                f'Idadi ya shelfu ya "{name}" inazidi stoku iliyopo ({total_before})'
                            )
                            raise ValueError('stop')

                        sold_total = max(sold_total, Decimal('0'))
                        total_member_sold += sold_total

                        member_name = member_stock.bidhaa.bidhaa_jina if member_stock.bidhaa else str(bidhaa_id)
                        member_sold_debug_rows.append({
                            'bidhaa_id': bidhaa_id,
                            'name': member_name,
                            'input_stock_id': stock_id,
                            'total_before': total_before,
                            'on_shelf': on_shelf,
                            'sold_total': sold_total,
                        })

                        # Distribute sold total across all rows with same bidhaa_id (FIFO by stock id)
                        remaining_sold = sold_total
                        for rel_stock in related_stocks:
                            rel_before = Decimal(str(rel_stock.idadi or 0))
                            sold_qty = min(rel_before, remaining_sold)
                            keep_qty = rel_before - sold_qty
                            alloc_queue.append((rel_stock, sold_qty, keep_qty))
                            remaining_sold -= sold_qty

                    # remove possible duplicates while preserving first result
                    dedup_alloc = {}
                    for rel_stock, sold_qty, keep_qty in alloc_queue:
                        dedup_alloc[rel_stock.id] = (rel_stock, sold_qty, keep_qty)
                    alloc_queue = list(dedup_alloc.values())

                    print(
                        f"[GROUPED ADJ DEBUG] grouped_id={gi.id} grouped_name={gi.name} "
                        f"date={adj_date} total_grouped_sold={total_sold} total_member_sold={total_member_sold}"
                    )
                    for row in member_sold_debug_rows:
                        print(
                            f"[GROUPED ADJ MEMBER SOLD] grouped_id={gi.id} bidhaa_id={row['bidhaa_id']} "
                            f"name={row['name']} input_stock_id={row['input_stock_id']} "
                            f"total_before={row['total_before']} on_shelf={row['on_shelf']} sold={row['sold_total']}"
                        )

                    # Validate that member totals match grouped total
                    if total_sold > Decimal('0') and abs(total_member_sold - total_sold) > Decimal('0.01'):
                        print(
                            f"[GROUPED ADJ MISMATCH] grouped_id={gi.id} grouped_name={gi.name} "
                            f"total_member_sold={total_member_sold} total_grouped_sold={total_sold}"
                        )
                        errors.append(
                            f'Jumla ya member sold ({total_member_sold}) haifanani na grouped total ({total_sold}) kwa {gi.name}'
                        )
                        raise ValueError('stop')

                    # Redistribute mauzoList entries to actual member stocks
                    if total_sold > Decimal('0'):
                        ml_entries = list(
                            mauzoList.objects.filter(
                                mauzo__Interprise=duka,
                                mauzo__date=adj_date,
                                produ=rep_stock,
                            ).order_by('id')
                        )
                        _redistribute_ml_entries(ml_entries, rep_stock, alloc_queue)

                    # Reduce actual member stock and clear partial_item_reduction_qty
                    for member_stock, sold, on_shelf in alloc_queue:
                        member_stock.idadi = on_shelf
                        member_stock.partial_item_reduction_qty = Decimal('0')
                        member_stock.save(update_fields=['idadi', 'partial_item_reduction_qty'])

                    # Clear representative stock partial_item_reduction_qty
                    rep_stock.partial_item_reduction_qty = Decimal('0')
                    rep_stock.save(update_fields=['partial_item_reduction_qty'])

            return JsonResponse({'success': True, 'msg': 'Imehifadhiwa' if True else 'Saved'})

        except ValueError:
            return JsonResponse({'success': False, 'msg': errors[0] if errors else 'Validation error'})
        except Exception as e:
            return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})

    # ── GET: build adjustment form data ──────────────────────────────────────
    try:
        grouped_sales_qs = mauzoList.objects.filter(
            mauzo__Interprise=duka,
            produ__is_grouped_item=True,
            produ__grouped_item_ref__isnull=False,
        ).select_related('produ__grouped_item_ref')

        # Aggregate total sold per grouped_item
        gi_totals = {}
        for entry in grouped_sales_qs:
            gi = entry.produ.grouped_item_ref
            if gi.id not in gi_totals:
                gi_totals[gi.id] = {
                    'grouped_id': gi.id,
                    'grouped_name': gi.name,
                    'bei_kuuza': float(gi.Bei_kuuza),
                    'total_sold': Decimal('0'),
                }
            gi_totals[gi.id]['total_sold'] += Decimal(str(entry.idadi or 0))

        grouped_data = []
        grand_total_sold = Decimal('0')

        for gi_id, data in gi_totals.items():
            members_qs = grouped_item_member.objects.filter(
                grouped_id=gi_id,
                active=True,
                bidhaa_stoku__isnull=False,
            ).select_related('bidhaa_stoku__bidhaa')

            # Adjustment page must show actual on-hand stock, not grouped POS display qty.
            member_bidhaa_ids = set()
            bidhaa_member_meta = {}
            for m in members_qs:
                stock = m.bidhaa_stoku
                if not stock or not stock.bidhaa_id:
                    continue
                member_bidhaa_ids.add(stock.bidhaa_id)
                if stock.bidhaa_id not in bidhaa_member_meta:
                    bidhaa_member_meta[stock.bidhaa_id] = {
                        'stock_id': stock.id,
                        'name': stock.bidhaa.bidhaa_jina if stock.bidhaa else '-',
                        'vipimo': stock.bidhaa.vipimo if stock.bidhaa else '',
                    }

            bidhaa_qty_map = {}
            if member_bidhaa_ids:
                for s in bidhaa_stoku.objects.filter(
                    Interprise=duka,
                    service=False,
                    is_grouped_item=False,
                    bidhaa_id__in=member_bidhaa_ids,
                ):
                    actual_qty = Decimal(str(s.idadi or 0))
                    bidhaa_qty_map[s.bidhaa_id] = bidhaa_qty_map.get(s.bidhaa_id, Decimal('0')) + actual_qty

            members = []
            for bidhaa_id, meta in bidhaa_member_meta.items():
                members.append({
                    'stock_id': meta['stock_id'],
                    'name': meta['name'],
                    'vipimo': meta['vipimo'],
                    'idadi': float(bidhaa_qty_map.get(bidhaa_id, Decimal('0'))),
                })

            data['members'] = members
            grand_total_sold += data['total_sold']
            data['total_sold'] = float(data['total_sold'])
            grouped_data.append(data)

        todo.update({
            'grouped_nav_active': 'adjust',
            'grouped_adjustment_data': grouped_data,
            'grouped_adjustment_total_groups': len(grouped_data),
            'grouped_adjustment_grand_total_sold': float(grand_total_sold),
        })
        return render(request, 'grouped_member_adjustment.html', todo)

    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_reconciliation_list(request):
    """List pending reconciliations for grouped items"""
    todo = todoFunct(request)
    duka = todo.get('duka')
    
    if not duka:
        return JsonResponse({'success': False, 'msg': 'Duka not found'})
    
    try:
        from datetime import date
        selected_date = request.GET.get('date', str(date.today()))
        
        reconciliations = grouped_item_reconciliation.objects.filter(
            Interprise=duka,
            date=selected_date
        ).select_related('grouped','by').values(
            'id', 'grouped__id', 'grouped__name', 'recorded_qty', 'actual_qty', 'status'
        )
        
        data = []
        for r in reconciliations:
            data.append({
                'id': r['id'],
                'grouped_id': r['grouped__id'],
                'grouped_name': r['grouped__name'],
                'recorded_qty': float(r['recorded_qty']),
                'actual_qty': float(r['actual_qty']) if r['actual_qty'] else None,
                'status': r['status']
            })
        
        return JsonResponse({
            'success': True,
            'reconciliations': data,
            'date': selected_date
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_sales_track(request):
    """Render grouped item sales tracking page."""
    todo = todoFunct(request)
    duka = todo.get('duka')

    if not duka:
        return render(request, 'pagenotFound.html', todo)

    try:
        grouped_sales_qs = mauzoList.objects.filter(
            mauzo__Interprise=duka,
            produ__is_grouped_item=True,
            produ__grouped_item_ref__isnull=False,
        ).select_related(
            'mauzo',
            'produ',
            'produ__grouped_item_ref',
        ).order_by('-mauzo__tarehe', '-id')

        rows = []
        total_qty = Decimal('0')
        total_amount = Decimal('0')
        sale_ids = set()

        for entry in grouped_sales_qs:
            qty = Decimal(str(entry.idadi or 0))
            price = Decimal(str(entry.bei or 0))
            amount = qty * price
            sale_ids.add(entry.mauzo_id)
            total_qty += qty
            total_amount += amount
            rows.append({
                'sale_id': entry.mauzo_id,
                'sale_code': entry.mauzo.code if entry.mauzo else '',
                'invoice_no': entry.mauzo.Invo_no if entry.mauzo else '',
                'date': entry.mauzo.tarehe if entry.mauzo else None,
                'grouped_id': entry.produ.grouped_item_ref_id if entry.produ else None,
                'grouped_name': entry.produ.grouped_item_ref.name if entry.produ and entry.produ.grouped_item_ref else (entry.produ.bidhaa.bidhaa_jina if entry.produ else ''),
                'qty': qty,
                'unit_price': price,
                'amount': amount,
            })

        todo.update({
            'grouped_nav_active': 'track',
            'grouped_sales_rows': rows,
            'grouped_sales_sales_count': len(sale_ids),
            'grouped_sales_lines_count': len(rows),
            'grouped_sales_total_qty': total_qty,
            'grouped_sales_total_amount': total_amount,
        })
        return render(request, 'grouped_sales_track.html', todo)
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_approve_reconciliation(request):
    """Approve grouped item reconciliation and reduce stock"""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'msg': 'Invalid method'})
    
    todo = todoFunct(request)
    cheo = todo.get('cheo')
    
    if not cheo:
        return JsonResponse({'success': False, 'msg': 'Permission denied'})
    
    try:
        recon_id = int(request.POST.get('recon_id', 0))
        actual_qty = float(request.POST.get('actual_qty', 0))
        
        if not recon_id or actual_qty < 0:
            return JsonResponse({'success': False, 'msg': 'Invalid data'})
        
        result = approve_grouped_item_reconciliation(recon_id, actual_qty, cheo)
        return JsonResponse(result)
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_register(request):
    """Register grouped item and attach existing bidhaa_stoku members."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'msg': 'Invalid method'})

    todo = todoFunct(request)
    duka = todo.get('duka')
    cheo = todo.get('cheo')

    if not duka or not cheo:
        return JsonResponse({'success': False, 'msg': 'Permission denied'})

    if not (cheo.owner or (cheo.product_edit and not cheo.viewi)):
        return JsonResponse({'success': False, 'msg': 'No permission to register grouped items'})

    name = (request.POST.get('name') or '').strip()
    description = (request.POST.get('description') or '').strip()
    category_id = int(request.POST.get('category_id', 0) or 0)
    member_ids = request.POST.getlist('member_ids')
    image_file = request.FILES.get('image')

    try:
        bei_kuuza = Decimal(str(request.POST.get('bei_kuuza', '0')).strip())
    except InvalidOperation:
        return JsonResponse({'success': False, 'msg': 'Bei imejazwa vibaya'})

    bei_kununua = Decimal('0')

    if not name:
        return JsonResponse({'success': False, 'msg': 'Jina la grouped item linahitajika'})
    if category_id <= 0:
        return JsonResponse({'success': False, 'msg': 'Chagua category ya grouped item'})
    if bei_kuuza <= 0:
        return JsonResponse({'success': False, 'msg': 'Bei ya kuuza inatakiwa kuwa zaidi ya 0'})
    if not member_ids:
        return JsonResponse({'success': False, 'msg': 'Chagua angalau bidhaa moja ya kuunganisha'})

    try:
        selected_category = bidhaa_aina.objects.filter(id=category_id, Interprise__owner=duka.owner).select_related('mahi').last()
        if not selected_category:
            return JsonResponse({'success': False, 'msg': 'Category uliyochagua haipo'})

        grouped_name_exists = grouped_item.objects.filter(Interprise=duka, name__iexact=name).exists()
        if grouped_name_exists:
            return JsonResponse({'success': False, 'msg': 'Grouped item yenye jina hili tayari ipo'})

        with transaction.atomic():
            grouped = grouped_item.objects.create(
                Interprise=duka,
                name=name,
                description=description,
                Bei_kununua=bei_kununua,
                Bei_kuuza=bei_kuuza,
            )

            valid_members = bidhaa_stoku.objects.filter(
                id__in=member_ids,
                Interprise=duka,
                service=False,
                is_grouped_item=False
            )

            if not valid_members.exists():
                raise ValueError('Hakuna bidhaa halali zilizopatikana kwa grouped item')

            members_total_qty = valid_members.aggregate(sum_qty=Sum('idadi'))['sum_qty'] or Decimal('0')

            grouped_item_member.objects.bulk_create([
                grouped_item_member(grouped=grouped, bidhaa_stoku=member)
                for member in valid_members
            ])

            brand_name = (duka.name or '').strip()
            if not brand_name:
                owner_name = ''
                if duka.owner and getattr(duka.owner, 'user', None):
                    owner_name = (duka.owner.user.get_full_name() or duka.owner.user.username or '').strip()
                brand_name = owner_name or 'Grouped Items'

            brand = makampuni.objects.filter(
                Interprise=duka,
                kampuni_jina__iexact=brand_name,
            ).last()

            if not brand:
                brand = makampuni.objects.filter(
                    Interprise__owner=duka.owner,
                    kampuni_jina__iexact=brand_name,
                ).order_by('id').last()

            if not brand or brand.Interprise_id != duka.id:
                brand = makampuni.objects.create(
                    Interprise=duka,
                    kampuni_jina=brand_name,
                )

            grouped_product = bidhaa.objects.create(
                owner=duka.owner.user,
                bidhaa_jina=name,
                kampuni=brand,
                bidhaa_aina=selected_category,
                idadi_jum=Decimal('1'),
                vipimo='pc',
                vipimo_jum='pc',
                Mahi=selected_category.mahi,
                change_date=datetime.datetime.now(tz=timezone.utc),
                maelezo=description or 'Grouped item',
                saletaxInluded=False,
                purchtaxInluded=False,
                material=False,
                fractions=False,
                namba=f'GRP-{grouped.id}',
            )

            grouped_stock = bidhaa_stoku.objects.create(
                bidhaa=grouped_product,
                Interprise=duka,
                idadi=Decimal('0'),
                Bei_kununua=float(0),
                Bei_kuuza=bei_kuuza,
                Bei_kuuza_jum=bei_kuuza,
                op_name=duka.owner,
                service=False,
                is_grouped_item=True,
                grouped_item_ref=grouped,
            )

            if image_file:
                gcs_storage = default_storage
                if not settings.DEBUG:
                    gcs_storage = settings.GCS_STORAGE_INSTANCE

                ext = image_file.name.split('.')[-1]
                filename = f"products/grouped_{duka.id}_{int(time.time())}.{ext}"
                path = gcs_storage.save(filename, image_file)

                saved_photo = picha_yenyewe.objects.create(
                    picha=path,
                    pic_size=image_file.size,
                    owner=duka.owner.user,
                )

                no_color = color_produ.objects.filter(bidhaa=grouped_product, colored=False).last()
                if not no_color:
                    no_color = color_produ.objects.create(
                        color_code='#ffffff',
                        color_name='none',
                        colored=False,
                        bidhaa=grouped_product,
                    )

                if not produ_colored.objects.filter(bidhaa=grouped_stock, color=no_color).exists():
                    produ_colored.objects.create(
                        bidhaa=grouped_stock,
                        color=no_color,
                        Interprise=duka,
                        idadi=Decimal('0'),
                        owner=duka.owner.user,
                    )

                picha_bidhaa.objects.create(
                    color_produ=no_color,
                    picha=saved_photo,
                    bidhaa=grouped_product,
                )

        display_qty = members_total_qty
        return JsonResponse({
            'success': True,
            'msg': 'Grouped item imesajiliwa kikamilifu',
            'grouped_id': grouped.id,
            'stock_id': grouped_stock.id,
            'representative_stock_idadi': 0,
            'display_quantity': float(display_qty),
            'members_count': len(member_ids),
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_reconciliation_detail(request):
    """Get grouped item detail plus members and reconciliation data."""
    todo = todoFunct(request)
    duka = todo.get('duka')
    try:
        grouped_id = int(request.GET.get('grouped_id', 0))
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'msg': 'Invalid grouped_id'})
    selected_date = request.GET.get('date', str(date.today()))

    try:
        grouped = grouped_item.objects.get(id=grouped_id, Interprise=duka)
    except grouped_item.DoesNotExist:
        return JsonResponse({'success': False, 'msg': 'Grouped item not found'})

    members = get_grouped_item_members(grouped.id)
    recon = grouped_item_reconciliation.objects.filter(
        grouped=grouped,
        Interprise=duka,
        date=selected_date
    ).values('id', 'recorded_qty', 'actual_qty', 'status').last()

    return JsonResponse({
        'success': True,
        'grouped_item': {
            'id': grouped.id,
            'name': grouped.name,
            'description': grouped.description,
            'bei_kununua': float(grouped.Bei_kununua),
            'bei_kuuza': float(grouped.Bei_kuuza),
            'idadi': float(grouped.idadi),
        },
        'members': members,
        'reconciliation': recon
    })


@login_required(login_url='login')
def grouped_items_detail(request):
    """Get grouped item details for viewing/editing."""
    try:
        todo = todoFunct(request)
        duka = todo.get('duka')
        
        if not duka:
            return JsonResponse({'success': False, 'msg': 'Duka not found'})
        
        try:
            grouped_id = int(request.GET.get('grouped_id', 0))
        except (TypeError, ValueError):
            return JsonResponse({'success': False, 'msg': 'Invalid grouped_id'})

        try:
            grouped = grouped_item.objects.get(id=grouped_id, Interprise=duka)
        except grouped_item.DoesNotExist:
            return JsonResponse({'success': False, 'msg': 'Grouped item not found'})

        grouped_stock = bidhaa_stoku.objects.select_related('bidhaa').filter(
            grouped_item_ref=grouped,
            Interprise=duka,
            is_grouped_item=True,
        ).last()

        grouped_product = grouped_stock.bidhaa if grouped_stock else None

        # Get image URL if exists
        image_url = None
        if grouped_product:
            try:
                picha_entry = picha_bidhaa.objects.filter(
                    bidhaa=grouped_product
                ).select_related('picha').last()

                if picha_entry and picha_entry.picha and picha_entry.picha.picha:
                    image_url = picha_entry.picha.picha.url
            except Exception:
                pass

        members = get_grouped_item_members(grouped.id)
        
        return JsonResponse({
            'success': True,
            'grouped_item': {
                'id': grouped.id,
                'name': grouped.name,
                'description': grouped.description,
                'category_id': grouped_product.bidhaa_aina_id if grouped_product and grouped_product.bidhaa_aina_id else 0,
                'bei_kununua': float(grouped.Bei_kununua),
                'bei_kuuza': float(grouped.Bei_kuuza),
                'image_url': image_url,
            },
            'members': [m['id'] for m in members]
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return JsonResponse({'success': False, 'msg': f'Server error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_update(request):
    """Update grouped item details."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'msg': 'Method not allowed'})
    
    todo = todoFunct(request)
    duka = todo.get('duka')
    
    try:
        grouped_id = int(request.POST.get('grouped_id', 0))
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'msg': 'Invalid grouped_id'})

    try:
        grouped = grouped_item.objects.get(id=grouped_id, Interprise=duka)
    except grouped_item.DoesNotExist:
        return JsonResponse({'success': False, 'msg': 'Grouped item not found'})

    # Get form data
    name = request.POST.get('name', '').strip()
    category_id = request.POST.get('category_id', '').strip()
    bei_kuuza = request.POST.get('bei_kuuza', '0')
    description = request.POST.get('description', '').strip()
    member_ids = request.POST.getlist('member_ids')

    # Validate
    if not name:
        return JsonResponse({'success': False, 'msg': 'Name is required'})
    if not bei_kuuza or Decimal(bei_kuuza) <= 0:
        return JsonResponse({'success': False, 'msg': 'Selling price must be > 0'})

    try:
        bei_kununua = Decimal('0')
        bei_kuuza = Decimal(bei_kuuza)
        category_id_int = int(category_id) if category_id else None
    except (ValueError, InvalidOperation):
        return JsonResponse({'success': False, 'msg': 'Invalid price format'})

    try:
        grouped_stock = bidhaa_stoku.objects.select_related('bidhaa').filter(
            grouped_item_ref=grouped,
            Interprise=duka,
            is_grouped_item=True,
        ).last()
        grouped_product = grouped_stock.bidhaa if grouped_stock else None

        # Update grouped item
        grouped.name = name
        grouped.Bei_kununua = bei_kununua
        grouped.Bei_kuuza = bei_kuuza
        grouped.description = description
        grouped.save()

        # Update product if exists
        if grouped_product:
            grouped_product.bidhaa_jina = name
            grouped_product.maelezo = description
            if category_id_int:
                grouped_product.bidhaa_aina_id = category_id_int
            grouped_product.save()

        if grouped_stock:
            grouped_stock.idadi = Decimal('0')
            grouped_stock.Bei_kununua = bei_kununua
            grouped_stock.Bei_kuuza = bei_kuuza
            grouped_stock.Bei_kuuza_jum = bei_kuuza
            grouped_stock.save(update_fields=['idadi', 'Bei_kununua', 'Bei_kuuza', 'Bei_kuuza_jum'])

        # Handle image upload if present
        image_file = request.FILES.get('image')
        if image_file:
            try:
                ext = image_file.name.split('.')[-1].lower()
                gcs_storage = default_storage
                filename = f"products/grouped_{duka.id}_{int(time.time())}.{ext}"
                path = gcs_storage.save(filename, image_file)
                
                saved_photo = picha_yenyewe.objects.create(
                    picha=path,
                    pic_size=image_file.size,
                    owner=duka.owner.user
                )

                if not grouped_product:
                    return JsonResponse({'success': False, 'msg': 'Grouped product not found for image upload'})
                
                # Get or create color produ entry
                try:
                    color_entry = color_produ.objects.filter(bidhaa=grouped_product, colored=False).last()
                    if not color_entry:
                        color_entry = color_produ.objects.create(
                            color_code='#ffffff',
                            color_name='none',
                            colored=False,
                            bidhaa=grouped_product,
                        )
                except color_produ.DoesNotExist:
                    color_entry = color_produ.objects.create(
                        color_code='#ffffff',
                        color_name='none',
                        colored=False,
                        bidhaa=grouped_product,
                    )
                
                # Link via picha_bidhaa
                picha_bidhaa.objects.filter(bidhaa=grouped_product).delete()
                picha_bidhaa.objects.create(
                    bidhaa=grouped_product,
                    picha=saved_photo,
                    color_produ=color_entry
                )
            except Exception as e:
                return JsonResponse({'success': False, 'msg': f'Image upload error: {str(e)}'})

        # Update members from submitted multi-select values
        try:
            member_ids = [int(member_id) for member_id in member_ids if member_id]
        except (ValueError, TypeError):
            return JsonResponse({'success': False, 'msg': 'Invalid member selection'})

        grouped_item_member.objects.filter(grouped=grouped).delete()
        for member_id in member_ids:
            try:
                member_bidhaa = bidhaa_stoku.objects.get(
                    id=member_id,
                    Interprise=duka,
                    is_grouped_item=False,
                )
                grouped_item_member.objects.create(
                    grouped=grouped,
                    bidhaa_stoku=member_bidhaa
                )
            except bidhaa_stoku.DoesNotExist:
                pass

        return JsonResponse({
            'success': True,
            'msg': 'Grouped item updated successfully',
            'grouped_id': grouped.id,
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


@login_required(login_url='login')
def grouped_items_delete(request):
    """Delete grouped item - check for pending sales before deletion."""
    if request.method != 'POST':
        return JsonResponse({'success': False, 'msg': 'Method not allowed'})
    
    todo = todoFunct(request)
    duka = todo.get('duka')
    
    try:
        grouped_id = int(request.POST.get('grouped_id', 0))
    except (TypeError, ValueError):
        return JsonResponse({'success': False, 'msg': 'Invalid grouped_id'})

    try:
        grouped = grouped_item.objects.get(id=grouped_id, Interprise=duka)
    except grouped_item.DoesNotExist:
        return JsonResponse({'success': False, 'msg': 'Grouped item not found'})

    try:
        # Find representative stock row (the one marking this group)
        representative_stock = bidhaa_stoku.objects.filter(
            grouped_item_ref=grouped,
            is_grouped_item=True,
            Interprise=duka
        ).first()
        
        if representative_stock:
            # Check if there are pending mauzoList entries linked to representative stock
            pending_sales = mauzoList.objects.filter(produ=representative_stock).exists()
            if pending_sales:
                return JsonResponse({
                    'success': False,
                    'msg': 'Cannot delete grouped item with pending sales. Please clear/reconcile sales first.'
                })
        
        # Safe to delete - remove members, reconciliations, representative stock
        grouped_item_member.objects.filter(grouped=grouped).delete()
        grouped_item_reconciliation.objects.filter(grouped=grouped).delete()
        
        if representative_stock:
            representative_stock.delete()
        
        # Delete grouped item
        grouped.delete()

        return JsonResponse({
            'success': True,
            'msg': 'Grouped item and representative stock deleted successfully',
        })
    except Exception as e:
        return JsonResponse({'success': False, 'msg': f'Error: {str(e)}'})


def _can_edit_stock_place(todo):
    cheo = todo.get('cheo')
    if not cheo:
        return False
    return bool(cheo.owner or (cheo.product_edit and not cheo.viewi))


@login_required(login_url='login')
def stockSidesPage(request):
    todo = todoFunct(request)
    duka = todo.get('duka')
    if not duka or not duka.Interprise:
        return redirect('/userdash')
    from stoku.stock_place import serialize_sides
    import json
    from django.utils.safestring import mark_safe
    categories = list(
        bidhaa_aina.objects.filter(Interprise__owner=duka.owner).order_by('aina').values('id', 'aina')
    )
    sides = serialize_sides(duka.id)
    todo.update({
        'stock_sides_json': mark_safe(json.dumps(sides)),
        'stock_categories': categories,
    })
    return render(request, 'stockSides.html', todo)


@login_required(login_url='login')
def stockLocationData(request):
    todo = todoFunct(request)
    duka = todo.get('duka')
    if not duka:
        return JsonResponse({'success': False})
    from stoku.stock_place import place_dict, serialize_sides
    bidhaa_id = int(request.GET.get('bidhaa') or 0)
    place = None
    if bidhaa_id:
        place = stock_item_place.objects.filter(Interprise=duka, bidhaa_id=bidhaa_id).select_related('side', 'row', 'column').first()
    return JsonResponse({
        'success': True,
        'sides': serialize_sides(duka.id),
        'place': place_dict(place),
    })


@login_required(login_url='login')
def stockSideSave(request):
    if request.method != 'POST':
        return JsonResponse({'success': False})
    todo = todoFunct(request)
    if not _can_edit_stock_place(todo):
        return JsonResponse({'success': False, 'msg_swa': 'Hauna ruhusa', 'msg_eng': 'No permission'})
    duka = todo['duka']
    from stoku.stock_place import serialize_sides
    try:
        sid = int(request.POST.get('id') or 0)
        name = (request.POST.get('name') or '').strip()
        if not name:
            return JsonResponse({'success': False, 'msg_swa': 'Weka jina la upande', 'msg_eng': 'Enter side name'})
        if sid:
            side = stock_side.objects.get(pk=sid, Interprise=duka)
            side.name = name
            side.save()
        else:
            side = stock_side.objects.create(Interprise=duka, name=name, sort=stock_side.objects.filter(Interprise=duka).count())
        aina_ids = request.POST.getlist('aina') or []
        if request.POST.get('aina_csv'):
            aina_ids = [x for x in str(request.POST.get('aina_csv')).split(',') if x]
        cats = bidhaa_aina.objects.filter(pk__in=aina_ids, Interprise__owner=duka.owner)
        side.aina.set(cats)
        return JsonResponse({
            'success': True,
            'sides': serialize_sides(duka.id),
            'msg_swa': 'Upande umehifadhiwa',
            'msg_eng': 'Side saved',
        })
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False, 'msg_swa': 'Hitilafu', 'msg_eng': 'Error'})


@login_required(login_url='login')
def stockSideDelete(request):
    if request.method != 'POST':
        return JsonResponse({'success': False})
    todo = todoFunct(request)
    if not _can_edit_stock_place(todo):
        return JsonResponse({'success': False, 'msg_swa': 'Hauna ruhusa', 'msg_eng': 'No permission'})
    duka = todo['duka']
    from stoku.stock_place import serialize_sides
    try:
        sid = int(request.POST.get('id') or 0)
        stock_side.objects.filter(pk=sid, Interprise=duka).delete()
        return JsonResponse({'success': True, 'sides': serialize_sides(duka.id)})
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False})


@login_required(login_url='login')
def stockSideSlotSave(request):
    if request.method != 'POST':
        return JsonResponse({'success': False})
    todo = todoFunct(request)
    if not _can_edit_stock_place(todo):
        return JsonResponse({'success': False, 'msg_swa': 'Hauna ruhusa', 'msg_eng': 'No permission'})
    duka = todo['duka']
    from stoku.stock_place import serialize_sides
    kind = request.POST.get('kind')
    try:
        side = stock_side.objects.get(pk=int(request.POST.get('side') or 0), Interprise=duka)
        name = (request.POST.get('name') or '').strip()
        slot_id = int(request.POST.get('id') or 0)
        if not name:
            return JsonResponse({'success': False, 'msg_swa': 'Weka jina', 'msg_eng': 'Enter a name'})
        Model = stock_row if kind == 'row' else stock_column
        if slot_id:
            obj = Model.objects.get(pk=slot_id, side=side)
            obj.name = name
            obj.save()
        else:
            Model.objects.create(side=side, name=name, sort=Model.objects.filter(side=side).count())
        return JsonResponse({'success': True, 'sides': serialize_sides(duka.id)})
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False, 'msg_swa': 'Hitilafu', 'msg_eng': 'Error'})


@login_required(login_url='login')
def stockSideSlotDelete(request):
    if request.method != 'POST':
        return JsonResponse({'success': False})
    todo = todoFunct(request)
    if not _can_edit_stock_place(todo):
        return JsonResponse({'success': False})
    duka = todo['duka']
    from stoku.stock_place import serialize_sides
    kind = request.POST.get('kind')
    try:
        side = stock_side.objects.get(pk=int(request.POST.get('side') or 0), Interprise=duka)
        Model = stock_row if kind == 'row' else stock_column
        Model.objects.filter(pk=int(request.POST.get('id') or 0), side=side).delete()
        return JsonResponse({'success': True, 'sides': serialize_sides(duka.id)})
    except Exception:
        traceback.print_exc()
        return JsonResponse({'success': False})

