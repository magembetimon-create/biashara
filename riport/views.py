
# Create your views here.
# from asyncio.windows_events import NULL
# from email.policy import default

from genericpath import exists
from typing import Dict
from django.db import reset_queries
from django.db.models.fields import NullBooleanField
from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.models import User, auth
# from graphene import NonNull
from management.models import  UserExtend,stokAdjustment,ForPrintingPupose,InterpriseVisotrs,savedStockState,SaveAkauntState,ItemsState,ColorState,SizeState,production_color,toaCash,production_size, manunuziList,productionListDate,purchased_size,ColorChange,SizeChange,purchased_color,sale_return,productChangeRecord,transferList,rekodiMatumizi,MatumiziReceiptAttachment,SavedRiport,ChangedService,Cash_order_return,sale_return_mauzo_fidia,sa_col_ret,sa_size_ret,sa_ret,pu_ret,Kanda,Workers,sales_color,sales_size,AnswerTo,stockAdjst_confirm,question_to,chatTo,chats,Interprise,deliveryAgents,bei_za_bidhaa, color_produ,mauzoList,order_from,bidhaa_sifa, key_sifa,produ_colored,produ_size,picha_bidhaa,bidhaa_stoku,picha_bidhaa,bidhaa_aina, receive,receiveList,transfer,user_Interprise,HudumaNyingine,Huduma_za_kifedha,businessReg,manunuzi,Interprise_contacts,InterprisePermissions,PaymentAkaunts, mauzoni,staff_akaunt_permissions, wekaCash
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.http import HttpResponse, JsonResponse
from django.db.models import Case, DateTimeField, F, When
from django.core import serializers
from django.db.models import Q
# from datetime import datetime
from django.core.paginator import Paginator,EmptyPage

from django.utils import timezone
timezone.now()

from datetime import date,timedelta,timezone

import time  
import pytz
import datetime
import re
import json
import traceback
from django.db.models import Sum
from django.utils.dateparse import parse_datetime
from django.utils.timezone import is_naive, make_aware
from collections import defaultdict
from decimal import Decimal
import random 

from accaunts.todos import Todos
from staff.views import enterprise_period_report_context

# Create your views here.
def todoFunct(request):
  usr = Todos(request)
  return usr.todoF()

# SALES .........................................................................//
@login_required(login_url='login')
def riportPage(request):
    todo = todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
      return render(request,'riportPage.html',todo)

@login_required(login_url='login')
def generalPeriodReport(request):
    """Calendar-period summary (same KPIs as shift report, ignoring shift windows)."""
    todo = todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    try:
        todo.update(enterprise_period_report_context(todo, request, calendar=True))
        return render(request, 'staff/shifts_report.html', todo)
    except Exception:
        traceback.print_exc()
        return render(request, 'errorpage.html', todoFunct(request))


@login_required(login_url='login')
def riportMauzo(request):
  todo = todoFunct(request)   
  if not todo['duka'].Interprise:
      return redirect('/userdash')
  else:   
      return render(request,'ripotMauzo.html',todo)  


@login_required(login_url='login')
def shiftRiport(request):
  todo = todoFunct(request)
  if not todo['duka'].Interprise:
    return redirect('/userdash')
  else:
    return render(request,'riportShift.html',todo)

@login_required(login_url='login')
def theInvo(request):
  try:
    todo = todoFunct(request)   
    duka = todo['duka']

    inv = int(request.POST.get('val',0)) 

    
    invoo=mauzoni.objects.filter(pk=inv,Interprise__owner=duka.owner.id)
   
    invo = invoo.last()
    list_mauzo = mauzoList.objects.filter(mauzo=invo.id).exclude(idadi=F('returned'))
    reList = []

    for li in list_mauzo:
            pic = picha_bidhaa.objects.filter(bidhaa=li.produ.bidhaa.id)
            picha=''
            if pic.exists() and pic.last().picha.picha:
                  picha = pic.last().picha.picha.url
            beid = li.produ.Bei_kuuza 
            if li.bei > beid :
              beid = li.bei   

            reList.append({
                  'picha':picha,
                  'val':li.id,
                  'prod':li.produ.bidhaa.id,
                  'bidhaa':li.produ.id,
                  'sold':li.bei,
                  'bei':beid,
                  'bei_jum':li.produ.Bei_kuuza_jum,
                  'vat_include':li.vat_included,
                  'vat_set':li.vat_set,
                  'idadi':li.idadi-li.returned,
                  'jum':li.jum,
                  'maelezo':li.produ.bidhaa.maelezo,
                  'vipimo':li.produ.bidhaa.vipimo,
                  'vipimo_jum':li.produ.bidhaa.vipimo_jum,
                  'jina':li.produ.bidhaa.bidhaa_jina,
                  'uwiano':li.produ.bidhaa.idadi_jum,
                  'serial':li.serial,
                  'timely':li.produ.timely,
                  'muda':li.saveT
                  
            })

    bei_used = []

    for li in list_mauzo:
          the_bei = bei_za_bidhaa.objects.filter(item=li.produ.bidhaa.id)
          for p in the_bei:
            bei = [{
                  'unit':p.jina,
                  'qty':p.idadi,
                  'price':p.bei,
                  'prod':p.item.id

            }]
            bei_used+=bei
    colors= sales_color.objects.filter(mauzo__mauzo=invo.id).exclude(idadi=F('returned')).annotate(color_name=F('color__color__color_name'),color_code=F('color__color__color_code')).values()
    sizen= sales_size.objects.filter(mauzo__mauzo=invo.id).exclude(idadi=F('returned')).annotate(sized=F('size__sized__size')).values()

    malipo = wekaCash.objects.filter(invo=invo.id).annotate(ByF=F('by__user__user__first_name'),ByL=F('by__user__user__last_name'),akaunti=F('Akaunt__Akaunt_name')).values()
    fidia = sale_return_mauzo_fidia.objects.filter(ivo=invo.id).annotate(ref=F('sale_rtn__code')).values()
    logo = ''
    if invo.Interprise.logo:
      logo = invo.Interprise.logo.url

    chages = ChangedService.objects.filter(Q(from_serv=invo.id)|Q(to_serv__To=invo.id)|Q(From__From=invo.id))      
    
    f_name = 'None'
    l_name = 'None'
    activeAddress = ''
    activePlace = ''

    if invo.By is not None:
      f_name = invo.By.user.user.first_name
      l_name = invo.By.user.user.last_name

    if invo.online:
        activeAddress = invo.user_customer.enteprise.mtaa.mtaa+ ', '+ invo.user_customer.enteprise.mtaa.kata.kata +', ' + invo.user_customer.enteprise.mtaa.kata.wilaya.wilaya + ', '+ invo.user_customer.enteprise.mtaa.kata.wilaya.mkoa.mkoa + ' ,'+ invo.user_customer.enteprise.mtaa.kata.wilaya.mkoa.kanda.nchi.name
        activePlace = invo.user_customer.jengo
    data ={
      'success':True,
      'fidia':list(fidia),
      'itms':reList,
      'bei':bei_used,
      'color':list(colors),
      'size':list(sizen),
      'malipo':list(malipo),
      'invo':{'f_name':f_name,'OnlineAddress':activeAddress,'onlineJengo':activePlace,'l_name':l_name,'online':invo.online,'vat':invo.Interprise.vatper,'change':invo.change,'Changed':invo.Changed,'service':invo.service,'servFrom':invo.servFrom,'servTo':invo.servTo,'Intp_code':invo.Interprise.Intp_code,'logo':logo,'jengo':invo.Interprise.jengo,'duka':invo.Interprise.name,'mtaa':invo.Interprise.mtaa.mtaa,'wilaya':invo.Interprise.mtaa.kata.wilaya.wilaya,'kata':invo.Interprise.mtaa.kata.kata,'mkoa':invo.Interprise.mtaa.kata.wilaya.mkoa.mkoa,'nchi':invo.Interprise.mtaa.kata.wilaya.mkoa.kanda.nchi.name,'code':invo.code,'amount':invo.amount,'ilolipwa':invo.ilolipwa,'date':invo.date,'kulipa':invo.kulipa,'tarehe':invo.tarehe,'mteja_jina':invo.mteja_jina,'simu':invo.simu,'address':invo.address},
     
      'changed':list(chages.filter(from_serv=invo.id).values()),
      'changedFrom':list(chages.filter(From__From=invo.id).values()),
      'changedTo':list(chages.filter(to_serv__To=invo.id).values())    
    
    }  
    return JsonResponse(data)

  except:

    data={
      'success':False
    }

    return JsonResponse(data)  

@login_required(login_url='login')
def saveRiport(request):
  if request.method == "POST":
    try:
      title = request.POST.get('SaveRiportName')
      desc = request.POST.get('saveReportDesc')
      fr = request.POST.get('fromT')
      to = request.POST.get('toT')
      sale = int(request.POST.get('sa',0))
      ret = int(request.POST.get('ret',0))
      serv = int(request.POST.get('serv',0))
      todo = todoFunct(request)


      data = {
        'success':True,
        'msg_swa':'Riport imehifadiwa kikamilifu',
        'msg_eng':'Riport saved successfully'
      }

      if   SavedRiport.objects.filter(From=fr,to=to,By=todo['cheo'].id,sales=sale,SReturn=ret).exists():
            data =  {
            'success':False,
            'msg_swa':'Riport tayari imeshahifadiwa tafadhari ondoa ripoti ya awali kwanza kama unataka kuhifadhi kwa muda ule ule',
            'msg_eng':'The same duration report exists please remove the previous riport first'
          } 
      else:    
           svRiport = SavedRiport()
           svRiport.By = todo['cheo']
           svRiport.From = fr
           svRiport.to = to
           svRiport.desc = desc
           svRiport.title = title
           svRiport.sales = sale
           svRiport.SReturn = ret
           svRiport.serviceIncome = serv
           svRiport.save()

      return JsonResponse(data)

    except:
      data={
        'success':False,
        'msg_swa':'Kitendo hakikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
        'msg_eng':'The action was mot complete please try again'
      }

      return JsonResponse(data)
  else:
    return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def removeSaved(request):
  if request.method == "POST":
    try:
      
      val = request.POST.get('val')
      todo = todoFunct(request)

      data = {
        'success':True,
        'msg_swa':'Riport imeondolewa kikamilifu',
        'msg_eng':'Riport was removed successfully'
      }

      repo =  SavedRiport.objects.filter(pk=val,By=todo['cheo'].id)

      if repo.exists():  
         repo.delete()
      else:
          data={
          'success':False,
          'msg_swa':'Hakuna Ripoti iliyopatikana',
          'msg_eng':'Riport was not found'
        }     

      return JsonResponse(data)

    except:
      data={
        'success':False,
        'msg_swa':'Kitendo hakikufanikiwa kutokana na hitilafu tafadhari jaribu tena',
        'msg_eng':'The action was mot complete please try again'
      }

      return JsonResponse(data)
  else:
    return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def getSavedRiport(request):
  if request.method == "POST":
    todo = todoFunct(request)
    sale = int(request.POST.get('s',0))
    ret = int(request.POST.get('ret',0))
    serv = int(request.POST.get('serv',0))
    riport = SavedRiport.objects.filter(By=todo['cheo'].id,sales=sale,SReturn=ret,serviceIncome=serv).values()
    
    data = {
      'riport':list(riport)
    }
    return JsonResponse(data)
  else:
    return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def SalesData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        r = int(request.POST.get('r',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)
    
      
        lst=mauzoni.objects.filter(tarehe__gte=tf,Interprise__in=br,service=False,order=False).annotate(Na=F('By__user'),duka=F('Interprise'),dukan=F('Interprise__name'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name')).exclude(tarehe__gt=tt).values()
        itms = mauzoList.objects.filter(mauzo__tarehe__gte=tf,mauzo__Interprise__in=br,mauzo__service=False,mauzo__order=False).exclude(mauzo__tarehe__gt=tt).annotate(By=F('mauzo__By__user'),duka=F('mauzo__Interprise'),vat=F('mauzo__Interprise__vatper'),kipimo=F('produ__bidhaa__vipimo'),bidhaa=F('produ__bidhaa'),bidhaaN=F('produ__bidhaa__bidhaa_jina'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),date=F('mauzo__date'),user=F('mauzo__By'),online=F('mauzo__online'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('mauzo__tarehe')).values()
        malipo = wekaCash.objects.filter(invo__Interprise__in=br,invo__service=False,invo__order=False,invo__tarehe__gte=tf).exclude(invo__tarehe__gt=tt).annotate(date=F('invo__date'),taree=F('invo__tarehe'),akaunti=F('Akaunt__Akaunt_name'),amount=F('Akaunt__Amount'),Na=F('invo__By__user'),online=F('invo__online'),duka=F('Interprise')).values()

        data = {
          'data':list(lst),
          'itms':list(itms),
          'pay':list(malipo),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)

# SALES ITEMS RETURN......................................//
@login_required(login_url='login')
def SalesReturn(request):
  todo = todoFunct(request)
  duka = todo['duka']
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)  
  retrns = sale_return.objects.filter(Interprise__in=br).order_by('id')   
  if retrns.exists():
    todo.update({
      'last':retrns.last(),
      'first':retrns.first()
    })
  if not duka.Interprise:
      return redirect('/userdash')
  else: 
      return render(request,'riportSalesReturn.html',todo)  

@login_required(login_url='login')
def SalesReturnData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)
    
      
        lst=sale_return.objects.filter(tarehe__gte=tf,ivo__Interprise__in=br,ivo__service=False,ivo__order=False).annotate(Na=F('By__user'),mteja=F('ivo__mteja_jina'),InvoCode=F('ivo__code'),duka=F('Interprise'),dukan=F('Interprise__name'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name')).exclude(tarehe__gt=tt).values()
        itms = sa_ret.objects.filter(ret__tarehe__gte=tf,ret__Interprise__in=br).exclude(ret__tarehe__gt=tt).annotate(By=F('sa_list__mauzo__By__user'),duka=F('sa_list__mauzo__Interprise'),kipimo=F('sa_list__produ__bidhaa__vipimo'),bidhaa=F('sa_list__produ__bidhaa'),bidhaaN=F('sa_list__produ__bidhaa__bidhaa_jina'),aina=F('sa_list__produ__bidhaa__bidhaa_aina'),bei=F('sa_list__bei'),code=F('ret__code'),user=F('sa_list__mauzo__By'),thamani=F('sa_list__produ__Bei_kununua'),uwiano=F('sa_list__produ__bidhaa__idadi_jum'),tarehe=F('ret__tarehe')).values()

        data = {
          'data':list(lst),
          'itms':list(itms),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)

@login_required(login_url='login')
def theItmReturn(request):
  try:
    todo = todoFunct(request)   
    duka = todo['duka']

    inv = int(request.POST.get('val',0)) 
    invoo=sale_return.objects.filter(pk=inv,Interprise__owner=duka.owner.id)
   
    invo = invoo.last()
    list_mauzo = sa_ret.objects.filter(ret=invo.id)
    reList = []

    for li in list_mauzo:
            pic = picha_bidhaa.objects.filter(bidhaa=li.sa_list.produ.bidhaa.id)
            picha=''
            if pic.exists() and pic.last().picha.picha:
                  picha = pic.last().picha.picha.url
            beid = li.sa_list.produ.Bei_kuuza 
            if li.sa_list.bei > beid :
              beid = li.sa_list.bei   

            reList.append({
                  'picha':picha,
                  'val':li.sa_list.id,
                  'prod':li.sa_list.produ.bidhaa.id,
                  'bidhaa':li.sa_list.produ.id,
                  'sold':li.sa_list.bei,
                  'bei':beid,
                  'bei_jum':li.sa_list.produ.Bei_kuuza_jum,
                  'vat_include':li.sa_list.vat_included,
                  'vat_set':li.sa_list.vat_set,
                  'idadi':li.idadi,
                  'jum':li.sa_list.jum,
                  'maelezo':li.sa_list.produ.bidhaa.maelezo,
                  'vipimo':li.sa_list.produ.bidhaa.vipimo,
                  'vipimo_jum':li.sa_list.produ.bidhaa.vipimo_jum,
                  'jina':li.sa_list.produ.bidhaa.bidhaa_jina,
                  'uwiano':li.sa_list.produ.bidhaa.idadi_jum,
                  'serial':li.sa_list.serial,
                  
            })

    bei_used = []

    for li in list_mauzo:
          the_bei = bei_za_bidhaa.objects.filter(item=li.sa_list.produ.bidhaa.id)
          for p in the_bei:
            bei = [{
                  'unit':p.jina,
                  'qty':p.idadi,
                  'price':p.bei,
                  'prod':p.item.id

            }]
            bei_used+=bei
    colors= sa_col_ret.objects.filter(ret=invo.id).annotate(color_name=F('sa_list__color__color__color_name'),val=F('sa_list'),itm=F('sa_list__mauzo'),color_code=F('sa_list__color__color__color_code')).values()
    sizen= sa_size_ret.objects.filter(ret=invo.id).annotate(sized=F('sa_list__size__sized__size'),color=F('sa_list__color')).values()

  

    malipo =  sale_return_mauzo_fidia.objects.filter(sale_rtn=invo.id).annotate(ByF=F('recordi__by__user__user__first_name'),ByL=F('recordi__by__user__user__last_name'),akaunti=F('recordi__Akaunt__Akaunt_name'),Amount=F('recordi__Amount'),before=F('recordi__before'),After=F('recordi__After'),tarehe=F('recordi__tarehe'),tareheInvo=F('ivo__tarehe'),InvoCode=F('ivo__code')).values()
    logo = ''
    if invo.Interprise.logo:
      logo = invo.Interprise.logo.url


    data ={
      'success':True,
      'itms':reList,
      'bei':bei_used,
      'color':list(colors),
      'size':list(sizen),
      'malipo':list(malipo),
      'invo':{'invoCode':invo.ivo.code,'f_name':invo.By.user.user.first_name,'l_name':invo.By.user.user.last_name,'maelezo':invo.maelezo,'service':invo.ivo.service,'Intp_code':invo.Interprise.Intp_code,'logo':logo,'jengo':invo.Interprise.jengo,'duka':invo.Interprise.name,'mtaa':invo.Interprise.mtaa.mtaa,'wilaya':invo.Interprise.mtaa.kata.wilaya.wilaya,'mkoa':invo.Interprise.mtaa.kata.wilaya.mkoa.mkoa,'kata':invo.Interprise.mtaa.kata.kata,'nchi':invo.Interprise.mtaa.kata.wilaya.mkoa.kanda.nchi,'code':invo.code,'amount':invo.amount,'ilolipwa':invo.ilolipwa,'date':invo.date,'tarehe':invo.tarehe,'mteja_jina':invo.ivo.mteja_jina,'simu':invo.ivo.simu,'address':invo.ivo.address,'kulipa':invo.kulipa}
         
    }  
    return JsonResponse(data)

  except:

    data={
      'success':False
    }

    return JsonResponse(data)  


# AMOUNT RETURN ................................................//
@login_required(login_url='login')
def AmountReturn(request):
  todo = todoFunct(request)
  duka = todo['duka']
  s = int(request.GET.get('s',0))
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)
  retrns = Cash_order_return.objects.filter(ivo__Interprise__in=br,ivo__service=s).annotate(tarehe=F('record__tarehe')).order_by('id')   
  if retrns.exists():
    todo.update({
      'last':retrns.last(),
      'first':retrns.first()
    })

  if not duka.Interprise:
      return redirect('/userdash')
  else:     
      return render(request,'riportAmountReturn.html',todo)  

@login_required(login_url='login')
def SalesAmountR(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=Cash_order_return.objects.filter(record__tarehe__gte=tf,ivo__Interprise__in=br,ivo__service=serv).annotate(Na=F('By__user'),tarehe=F('record__tarehe'),mteja=F('ivo__mteja_jina'),InvoCode=F('ivo__code'),duka=F('ivo__Interprise'),dukan=F('ivo__Interprise__name'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name'),akaunti=F('record__Akaunt__Akaunt_name'),CurrentA=F('record__Akaunt__Amount')).exclude(record__tarehe__gt=tt).values()
        

        data = {
          'data':list(lst),
          'itms':[],
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def TheAmountR(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        inv = int(request.POST.get('val',0)) 
        serv = int(request.POST.get('s',0))

        duka = todo['duka']
        
        br = [duka.id]

        lst=Cash_order_return.objects.filter(pk=inv,ivo__Interprise__owner=duka.owner.id,ivo__service=serv).annotate(Na=F('By__user'),simu=F('ivo__simu'),tarehe=F('record__tarehe'),pesa=F('ivo__amount'),akaunti=F('record__Akaunt__Akaunt_name'),kabla=F('record__before'),baada=F('record__After'),address=F('ivo__address'),mteja=F('ivo__mteja_jina'),InvoCode=F('ivo__code'),mtaa=F('ivo__Interprise__mtaa'),wilaya=F('ivo__Interprise__wilaya'),mkoa=F('ivo__Interprise__mkoa'),duka=F('ivo__Interprise'),dukan=F('ivo__Interprise__name'),order=F('ivo__order'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name')).values()
        

        data = {
          'invo':list(lst),
          
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'invo':[],
       

      }
      return JsonResponse(data)

# SERVICES ..........................................//
@login_required(login_url='login')
def riportServiceIncome(request):
    todo = todoFunct(request)
    if not todo['duka'].Interprise:
        return redirect('/userdash')
    else:     
       return render(request,'riportServiceIncome.html',todo)

@login_required(login_url='login')
def riportServiceChange(request):
    todo = todoFunct(request)
    duka = todo['duka']
    br = [duka.id]
    for b in todo['matawi']:
      br.append(b.Interprise.id)    
    changed = mauzoni.objects.filter(Interprise__in=br,service=True,change=True).order_by('id')   

    if changed.exists():
      todo.update({
        'last':changed.last(),
        'first':changed.first()
      })
    if not duka.Interprise:
        return redirect('/userdash')
    else:       
      return render(request,'riportServiceChange.html',todo)


@login_required(login_url='login')
def ServiceData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        r = int(request.POST.get('r',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
      
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)
    
      
        lst=mauzoni.objects.filter(tarehe__gte=tf,Interprise__in=br,ignore=False,service=True,order=False).annotate(Na=F('By__user'),duka=F('Interprise'),dukan=F('Interprise__name'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name')).exclude(tarehe__gt=tt).values()
        itms = mauzoList.objects.filter(mauzo__tarehe__gte=tf,mauzo__Interprise__in=br,mauzo__service=True,mauzo__ignore=False,mauzo__order=False).exclude(mauzo__tarehe__gt=tt).annotate(By=F('mauzo__By__user'),duka=F('mauzo__Interprise'),vat=F('mauzo__Interprise__vatper'),receved=F('mauzo__receved'),timely=F('produ__timely'),kipimo=F('produ__bidhaa__vipimo'),bidhaa=F('produ__bidhaa'),bidhaaN=F('produ__bidhaa__bidhaa_jina'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),date=F('mauzo__date'),user=F('mauzo__By'),online=F('mauzo__online'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('mauzo__tarehe')).values()
        malipo = wekaCash.objects.filter(invo__Interprise__in=br,invo__service=True,invo__order=False,invo__tarehe__gte=tf).exclude(invo__tarehe__gt=tt).annotate(date=F('invo__date'),taree=F('invo__tarehe'),akaunti=F('Akaunt__Akaunt_name'),amount=F('Akaunt__Amount'),receved=F('invo__receved'),Na=F('invo__By__user'),online=F('invo__online'),duka=F('Interprise')).values()

        data = {
          'data':list(lst),
          'itms':list(itms),
          'pay':list(malipo),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)

@login_required(login_url='login')
def ServiceChanged(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        r = int(request.POST.get('r',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
       
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)
    
      
        lst=mauzoni.objects.filter(tarehe__gte=tf,Interprise__in=br,change=True,service=True,receved=True).annotate(Na=F('By__user'),duka=F('Interprise'),dukan=F('Interprise__name'),f_name=F('By__user__user__first_name'),l_name=F('By__user__user__last_name')).exclude(tarehe__gt=tt).values()
        itms = mauzoList.objects.filter(mauzo__tarehe__gte=tf,mauzo__Interprise__in=br,mauzo__service=True,mauzo__change=True,mauzo__receved=True).exclude(mauzo__tarehe__gt=tt).annotate(By=F('mauzo__By__user'),duka=F('mauzo__Interprise'),vat=F('mauzo__Interprise__vatper'),timely=F('produ__timely'),kipimo=F('produ__bidhaa__vipimo'),bidhaa=F('produ__bidhaa'),bidhaaN=F('produ__bidhaa__bidhaa_jina'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),date=F('mauzo__date'),user=F('mauzo__By'),online=F('mauzo__online'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('mauzo__tarehe'),code=F('mauzo__code'),rudisha=F('mauzo__Changed')).values()
        # malipo = wekaCash.objects.filter(invo__Interprise__in=br,invo__service=True,invo__receved=True,invo__tarehe__gte=tf).exclude(invo__tarehe__gt=tt).annotate(date=F('invo__date'),taree=F('invo__tarehe'),akaunti=F('Akaunt__Akaunt_name'),amount=F('Akaunt__Amount'),Na=F('invo__By__user'),online=F('invo__online'),duka=F('Interprise')).values()

        data = {
          'data':list(lst),
          'itms':list(itms),
          # 'pay':list(malipo),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)


@login_required(login_url='login')
def AmountServReturn(request):
  todo = todoFunct(request)
  duka = todo['duka']
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)
  retrns = Cash_order_return.objects.filter(ivo__Interprise__in=br,ivo__service=1).annotate(tarehe=F('record__tarehe')).order_by('id')   
  if retrns.exists():
    todo.update({
      'last':retrns.last(),
      'first':retrns.first()
    })
  if not duka.Interprise:
    return redirect('/userdash')
  else:    
        return render(request,'riportServAmountReturn.html',todo)  



# ADUSTMENT BY ADDING ..........................................//
@login_required(login_url='login')
def AddingAdjRiport(request):
    todo = todoFunct(request)
    duka = todo['duka']
    br = [duka.id]
    for b in todo['matawi']:
      br.append(b.Interprise.id)
    lastPu = stokAdjustment.objects.filter(Q(Ongezwa=True)|Q(registered=True),Interprise__in=br).annotate(tarehe=F('date')).order_by('id')
  
    if lastPu.exists():
      todo.update({
        'last':lastPu.last(),
        'first':lastPu.first()
      })
    if not duka.Interprise:
        return redirect('/userdash')
    else:       
       return render(request,'riportAddingAdj.html',todo)

@login_required(login_url='login')
def AddingAdjData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        mark = int(request.POST.get('mark',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        # lst=bidhaa_stoku.objects.filter(manunuzi__manunuzi__order=False,manunuzi__manunuzi__Interprise__in=br,manunuzi__manunuzi__tarehe__gte=tf).exclude(manunuzi__manunuzi__tarehe__gt=tt)
        itms = mauzoList.objects.filter(produ__ongezwa__date__gte=tf,produ__ongezwa__Interprise__in=br,mauzo__service=False,mauzo__order=False).exclude(produ__ongezwa__date__gt=tt)
        # costs =   rekodiMatumizi.objects.filter(manunuzi_id__order=False,manunuzi_id__tarehe__gte=tf,manunuzi_id__Interprise__in=br).exclude(manunuzi_id__tarehe__gt=tt) 
        adjst = productChangeRecord.objects.filter(prod__ongezwa__date__gte=tf,prod__ongezwa__Interprise__in=br).exclude(prod__ongezwa__date__gt=tt)
        transfer = transferList.objects.filter(toka__ongezwa__date__gte=tf,toka__ongezwa__Interprise__in=br).exclude(toka__ongezwa__date__gt=tt)

        if mark:
          # lst=bidhaa_stoku.objects.filter(manunuzi__manunuzi__order=False,manunuzi__manunuzi__Interprise=duka.id,manunuzi__manunuzi__mark=1)
          itms = mauzoList.objects.filter(produ__ongezwa__mark=1,produ__ongezwa__Interprise__in=br,mauzo__service=False,mauzo__order=False)
          # costs =   rekodiMatumizi.objects.filter(manunuzi_id__order=False,manunuzi_id__mark=1,manunuzi_id__Interprise__in=br)
          adjst = productChangeRecord.objects.filter(prod__ongezwa__mark=1,prod__ongezwa__Interprise__in=br)
          transfer = transferList.objects.filter(toka__ongezwa__mark=1,toka__ongezwa__Interprise__in=br)

       
        # lst = lst.annotate(bili=F('manunuzi__manunuzi'),material=F('bidhaa__material'),tarehe=F('manunuzi__manunuzi__tarehe'),bqty=F('manunuzi__idadi'),rudi=F('manunuzi__rudi'),qtyBefore=F('manunuzi__before'),kipimo=F('bidhaa__vipimo'),date=F('manunuzi__manunuzi__date'),dukaN=F('manunuzi__manunuzi__Interprise__name'),shopN=F('Interprise__name'),shop=F('Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),duka=F('manunuzi__manunuzi__Interprise'),uwiano=F('bidhaa__idadi_jum'),marked=F('manunuzi__manunuzi__mark'),code=F('manunuzi__manunuzi__code'),paid=F('manunuzi__manunuzi__ilolipwa'),supplier=F('manunuzi__manunuzi__supplier_id__jina'),vendor=F('manunuzi__manunuzi__supplier_id'))
        itms = itms.annotate(bili=F('produ__ongezwa'),add=F('produ__ongezwa__Ongezwa'),reg=F('produ__ongezwa__registered'),vat=F('mauzo__Interprise__vatper'),kipimo=F('produ__bidhaa__vipimo'),shop=F('mauzo__Interprise'),duka=F('produ__ongezwa__Interprise'),date=F('produ__ongezwa__Recodeddate'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('produ__ongezwa__date'),marked=F('produ__ongezwa__mark'))
        # costs = costs.annotate(bili=F('manunuzi_id'),Tarehe=F('manunuzi_id__tarehe'),marked=F('manunuzi_id__mark'),duka=F('manunuzi_id__Interprise'),shop=F('Interprise'),bdate=F('manunuzi_id__date'),vendor=F('manunuzi_id__supplier_id')) 

        adjst = adjst.annotate(bili=F('prod__ongezwa'),add=F('prod__ongezwa__Ongezwa'),first_name=F('prod__ongezwa__Na__user__user__first_name'),last_name=F('prod__ongezwa__Na__user__user__last_name'),code=F('prod__ongezwa__code'),reg=F('prod__ongezwa__registered'),bidhaaN=F('prod__bidhaa__bidhaa_jina'),dukaN=F('prod__ongezwa__Interprise__name'),shopN=F('prod__Interprise__name'),bqty=F('qty'),kipimo=F('prod__bidhaa__vipimo'),idadi=F('prod__idadi'),Bei_kununua=F('prod__Bei_kununua'),material=F('prod__bidhaa__material'),mfg=F('adjst__production'),tumika=F('adjst__tumika'),Ongeza=F('adjst__Ongezwa'),shop=F('prod__Interprise'),duka=F('prod__ongezwa__Interprise'),tha=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum'),tarehe=F('prod__ongezwa__date'),date=F('prod__ongezwa__Recodeddate'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'))
        transfer= transfer.annotate(bili=F('toka__ongezwa'),add=F('toka__ongezwa__Ongezwa'),reg=F('toka__ongezwa__registered'),kwenda_duka=F('kwenda__receive__Interprise'),tarehe=F('toka__ongezwa__date'),shop=F('toka__Interprise'),duka=F('toka__ongezwa__Interprise'),date=F('toka__ongezwa__Recodeddate'),idadi=F('kwenda__qty'),tha=F('toka__Bei_kununua'),uwiano=F('toka__bidhaa__idadi_jum'),bidhaa_id=F('toka__bidhaa'),aina=F('toka__bidhaa__bidhaa_aina'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'))

        data = {
          'data':list(adjst.values()),
          'mauzo':list(itms.values()),
          # 'cost':list(costs.values()),
          'adjst':list(adjst.values()),
          'transfer':list(transfer.values()),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        # 'cost':[],
        'mauzo':[],
        'adjst':[],
        'transfer':[]
      }
      return JsonResponse(data)

@login_required(login_url='login')
def theAddAdj(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        val = int(request.POST.get('val',0))
        al = int(request.POST.get('al',0))

        duka = todo['duka']

        bil = stokAdjustment.objects.get(pk=val,Interprise__owner=duka.owner)

        # pucolor = ColorChange.objects.filter(manunuzi__manunuzi=bil.id).annotate(color_name=F('color__color__color_name'),bidhaa_a=F('bidhaa__bidhaa'),color_code=F('color__color__color_code')).values()
        # puSize = SizeChange.objects.filter(manunuzi__manunuzi=bil.id).annotate(size_name=F('size__sized__size'),bidhaa_a=F('bidhaa__bidhaa')).values()

        sto_color = produ_colored.objects.filter(bidhaa__ongezwa=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sto_size = produ_size.objects.filter(bidhaa__ongezwa=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
    
        sale_color = sales_color.objects.filter(bidhaa__ongezwa=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sale_size = sales_size.objects.filter(bidhaa__ongezwa=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()


        

        adjC = ColorChange.objects.filter(change__prod__ongezwa=bil.id).annotate(color_name=F('color__color__color_name'),color_code=F('color__color__color_code'),add=F('color__bidhaa__ongezwa__Ongezwa'),reg=F('color__bidhaa__ongezwa__registered'),uzalishaji=F('change__adjst__production'),bidhaa_id=F('color__bidhaa'),tumika=F('change__adjst__tumika'),Ongeza=F('change__adjst__Ongezwa'),bidhaa_a=F('color__bidhaa__bidhaa')).values()
        adjS = SizeChange.objects.filter(color__change__prod__ongezwa=bil.id).annotate(size_name=F('size__sized__size'),uzalishaji=F('color__change__adjst__production'),add=F('color__color__bidhaa__ongezwa__Ongezwa'),reg=F('color__color__bidhaa__ongezwa__registered'),bidhaa_id=F('color__color__bidhaa'),tumika=F('color__change__adjst__tumika'),Ongeza=F('color__change__adjst__Ongezwa'),bidhaa_a=F('color__color__bidhaa__bidhaa')).values()
        by = 'Hakuna'
        if bil.Na:
          by = bil.Na.user.user.first_name + ' ' + bil.Na.user.user.last_name
        data={
        'id':bil.id,'desc':bil.desc,'code':bil.code,'date':bil.Recodeddate,'tarehe':bil.date,'By':by,'mark':bil.mark,'markDesc':bil.markDesc,
        'success':True,

        'itms_C':list(adjC),
        'itms_S':list(adjS),

        'adjst_S':list(adjS),
        'adjst_C':list(adjC),

        'sale_C':list(sale_color),
        'sale_S':list(sale_size),

        'stock_C':list(sto_color),
        'stock_S':list(sto_size),
      }

        if al:
              # lst = bidhaa_stoku.objects.filter(ongezwa=bil.id).annotate(shop=F('Interprise'),duka=F('ongezwa__Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production__production'),ProdCode=F('produced__production__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
              sale = mauzoList.objects.filter(produ__ongezwa=bil.id).annotate(shop=F('produ__Interprise'),duka=F('produ__ongezwa__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
          
              transfer = transferList.objects.filter(toka__ongezwa=bil.id).annotate(shop=F('toka__Interprise'),kwenda_duka=F('kwenda__receive__Interprise'),duka=F('toka__ongezwa__Interprise'),bidhaa_id=F('toka__bidhaa'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
            
              adjst = productChangeRecord.objects.filter(prod__ongezwa=bil.id).annotate(shop=F('prod__Interprise'),shopN=F('prod__Interprise__name'),kipimo=F('prod__bidhaa__vipimo'),Bei_kununua=F('prod__Bei_kununua'),idadi=F('prod__idadi'),bidhaaN=F('prod__bidhaa__bidhaa_jina'),duka=F('prod__ongezwa__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),bqty=F('qty'),
              mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
              service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
             
              data.update({
                      'data':list(adjst.values()),
                      'mauzo':list(sale.values()),
                      'cost':[],
                      'adjst':list(adjst.values()),
                      'transfer':list(transfer.values()),   
                     
              })
        return JsonResponse(data) 
   
    except:
      data={
        'success':False,
      }

      return JsonResponse(data)    
  else:
     return render(request,'pagenotFound.html',todoFunct(request))    

# PURCHASES ..........................................//
@login_required(login_url='login')
def purchasesRiport(request):
    todo = todoFunct(request)
    duka = todo['duka']
    br = [duka.id]
    for b in todo['matawi']:
      br.append(b.Interprise.id)
    lastPu = manunuzi.objects.filter(Interprise__in=br,order=False).order_by('id')
    if lastPu.exists():
      todo.update({
        'last':lastPu.last(),
        'first':lastPu.first()
      })
    if not duka.Interprise:
        return redirect('/userdash')
    else:       
       return render(request,'riportPurchases.html',todo)

@login_required(login_url='login')
def PurchaseData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        mark = int(request.POST.get('mark',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=bidhaa_stoku.objects.filter(manunuzi__manunuzi__order=False,manunuzi__manunuzi__Interprise__in=br,manunuzi__manunuzi__tarehe__gte=tf,manunuzi__manunuzi__full_returned=False).exclude(manunuzi__manunuzi__tarehe__gt=tt)
        itms = mauzoList.objects.filter(produ__manunuzi__manunuzi__order=False,produ__manunuzi__manunuzi__tarehe__gte=tf,produ__manunuzi__manunuzi__Interprise__in=br,mauzo__service=False,mauzo__order=False).exclude(produ__manunuzi__manunuzi__tarehe__gt=tt)
        costs =   rekodiMatumizi.objects.filter(manunuzi_id__order=False,manunuzi_id__tarehe__gte=tf,manunuzi_id__Interprise__in=br).exclude(manunuzi_id__tarehe__gt=tt) 
        adjst = productChangeRecord.objects.filter(prod__manunuzi__manunuzi__tarehe__gte=tf,prod__manunuzi__manunuzi__Interprise__in=br).exclude(prod__manunuzi__manunuzi__tarehe__gt=tt)
        transfer = transferList.objects.filter(toka__manunuzi__manunuzi__tarehe__gte=tf,toka__manunuzi__manunuzi__Interprise__in=br).exclude(toka__manunuzi__manunuzi__tarehe__gt=tt)

        if mark:
          lst=bidhaa_stoku.objects.filter(manunuzi__manunuzi__order=False,manunuzi__manunuzi__Interprise=duka.id,manunuzi__manunuzi__mark=1)
          itms = mauzoList.objects.filter(produ__manunuzi__manunuzi__order=False,produ__manunuzi__manunuzi__mark=1,produ__manunuzi__manunuzi__Interprise__in=br,mauzo__service=False,mauzo__order=False)
          costs =   rekodiMatumizi.objects.filter(manunuzi_id__order=False,manunuzi_id__mark=1,manunuzi_id__Interprise__in=br)
          adjst = productChangeRecord.objects.filter(prod__manunuzi__manunuzi__mark=1,prod__manunuzi__manunuzi__Interprise__in=br)
          transfer = transferList.objects.filter(toka__manunuzi__manunuzi__mark=1,toka__manunuzi__manunuzi__Interprise__in=br)

       
        lst = lst.annotate(bili=F('manunuzi__manunuzi'),material=F('bidhaa__material'),tarehe=F('manunuzi__manunuzi__tarehe'),bqty=F('manunuzi__idadi'),rudi=F('manunuzi__rudi'),qtyBefore=F('manunuzi__before'),kipimo=F('bidhaa__vipimo'),date=F('manunuzi__manunuzi__date'),dukaN=F('manunuzi__manunuzi__Interprise__name'),shopN=F('Interprise__name'),shop=F('Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),duka=F('manunuzi__manunuzi__Interprise'),uwiano=F('bidhaa__idadi_jum'),marked=F('manunuzi__manunuzi__mark'),code=F('manunuzi__manunuzi__code'),paid=F('manunuzi__manunuzi__ilolipwa'),supplier=F('manunuzi__manunuzi__supplier_id__jina'),vendor=F('manunuzi__manunuzi__supplier_id'))
        itms = itms.annotate(bili=F('produ__manunuzi__manunuzi'),vat=F('mauzo__Interprise__vatper'),kipimo=F('produ__bidhaa__vipimo'),shop=F('mauzo__Interprise'),duka=F('produ__manunuzi__manunuzi__Interprise'),date=F('produ__manunuzi__manunuzi__date'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('produ__manunuzi__manunuzi__tarehe'),marked=F('produ__manunuzi__manunuzi__mark'),vendor=F('produ__manunuzi__manunuzi__supplier_id'))
        costs = costs.annotate(bili=F('manunuzi_id'),Tarehe=F('manunuzi_id__tarehe'),marked=F('manunuzi_id__mark'),duka=F('manunuzi_id__Interprise'),shop=F('Interprise'),bdate=F('manunuzi_id__date'),vendor=F('manunuzi_id__supplier_id')) 

        adjst = adjst.annotate(bili=F('prod__manunuzi__manunuzi'),bidhaa=F('prod__bidhaa__bidhaa_jina'),mfg=F('adjst__production'),tumika=F('adjst__tumika'),Ongeza=F('adjst__Ongezwa'),shop=F('prod__Interprise'),duka=F('prod__manunuzi__manunuzi__Interprise'),tha=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum'),tarehe=F('prod__manunuzi__manunuzi__tarehe'),date=F('prod__manunuzi__manunuzi__date'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),vendor=F('prod__manunuzi__manunuzi__supplier_id'))
        transfer= transfer.annotate(bili=F('toka__manunuzi__manunuzi'),kwenda_duka=F('kwenda__receive__Interprise'),tarehe=F('toka__manunuzi__manunuzi__tarehe'),shop=F('toka__Interprise'),duka=F('toka__manunuzi__manunuzi__Interprise'),date=F('toka__manunuzi__manunuzi__date'),idadi=F('kwenda__qty'),tha=F('toka__Bei_kununua'),uwiano=F('toka__bidhaa__idadi_jum'),bidhaa_id=F('toka__bidhaa'),aina=F('toka__bidhaa__bidhaa_aina'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),vendor=F('toka__manunuzi__manunuzi__supplier_id'))

        data = {
          'data':list(lst.values()),
          'mauzo':list(itms.values()),
          'cost':list(costs.values()),
          'adjst':list(adjst.values()),
          'transfer':list(transfer.values()),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'cost':[],
        'mauzo':[],
        'adjst':[],
        'transfer':[]
      }
      return JsonResponse(data)

@login_required(login_url='login')
def theBill(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        val = int(request.POST.get('val',0))
        al = int(request.POST.get('al',0))

        duka = todo['duka']

        bil = manunuzi.objects.get(pk=val,Interprise__owner=duka.owner)

        pucolor = purchased_color.objects.filter(manunuzi__manunuzi=bil.id).annotate(color_name=F('color__color__color_name'),bidhaa_a=F('bidhaa__bidhaa'),color_code=F('color__color__color_code')).values()
        puSize = purchased_size.objects.filter(manunuzi__manunuzi=bil.id).annotate(size_name=F('size__sized__size'),bidhaa_a=F('bidhaa__bidhaa')).values()

        sto_color = produ_colored.objects.filter(bidhaa__manunuzi__manunuzi=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sto_size = produ_size.objects.filter(bidhaa__manunuzi__manunuzi=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
    
        sale_color = sales_color.objects.filter(bidhaa__manunuzi__manunuzi=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sale_size = sales_size.objects.filter(bidhaa__manunuzi__manunuzi=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()


        

        adjC = ColorChange.objects.filter(change__prod__manunuzi__manunuzi=bil.id).annotate(uzalishaji=F('change__adjst__production'),bidhaa_id=F('color__bidhaa'),tumika=F('change__adjst__tumika'),Ongeza=F('change__adjst__Ongezwa'),bidhaa_a=F('color__bidhaa__bidhaa')).values()
        adjS = SizeChange.objects.filter(color__change__prod__manunuzi__manunuzi=bil.id).annotate(uzalishaji=F('color__change__adjst__production'),bidhaa_id=F('color__color__bidhaa'),tumika=F('color__change__adjst__tumika'),Ongeza=F('color__change__adjst__Ongezwa'),bidhaa_a=F('color__color__bidhaa__bidhaa')).values()
        by = 'Hakuna'
        if bil.By:
          by = bil.By.user.user.first_name + ' ' + bil.By.user.user.last_name
        data={
        'id':bil.id,'code':bil.code,'phone':bil.supplier_id.code,'address':bil.supplier_id.address,'simu1':bil.supplier_id.simu1,'simu2':bil.supplier_id.simu2,'supplier':bil.supplier_id.jina,'date':bil.date,'tarehe':bil.tarehe,'By':by,'mark':bil.mark,'markDesc':bil.markDesc,
        'success':True,

        'itms_C':list(pucolor),
        'itms_S':list(puSize),

        'adjst_S':list(adjS),
        'adjst_C':list(adjC),

        'sale_C':list(sale_color),
        'sale_S':list(sale_size),

        'stock_C':list(sto_color),
        'stock_S':list(sto_size),
      }
        if al:
              lst = bidhaa_stoku.objects.filter(manunuzi__manunuzi=bil.id).annotate(shop=F('Interprise'),rudi=F('manunuzi__rudi'),paid=F('manunuzi__manunuzi__ilolipwa'),shopN=F('Interprise__name'),bqty=F('manunuzi__idadi'),duka=F('manunuzi__manunuzi__Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production__production'),ProdCode=F('produced__production__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
              sale = mauzoList.objects.filter(produ__manunuzi__manunuzi=bil.id).annotate(shop=F('produ__Interprise'),duka=F('produ__manunuzi__manunuzi__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
          
              transfer = transferList.objects.filter(toka__manunuzi__manunuzi=bil.id).annotate(shop=F('toka__Interprise'),kwenda_duka=F('kwenda__receive__Interprise'),duka=F('toka__manunuzi__manunuzi__Interprise'),bidhaa_id=F('toka__bidhaa'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
            
              adjst = productChangeRecord.objects.filter(prod__manunuzi__manunuzi=bil.id).annotate(shop=F('prod__Interprise'),duka=F('prod__manunuzi__manunuzi__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
              mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
              service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
              
              costs =   rekodiMatumizi.objects.filter(manunuzi_id=bil.id).annotate(bili=F('manunuzi_id'),Tarehe=F('manunuzi_id__tarehe'),marked=F('manunuzi_id__mark'),duka=F('manunuzi_id__Interprise'),shop=F('Interprise'),bdate=F('manunuzi_id__date'),vendor=F('manunuzi_id__supplier_id')) 

              data.update({
                      'data':list(lst.values()),
                      'mauzo':list(sale.values()),
                      'cost':list(costs.values()),
                      'adjst':list(adjst.values()),
                      'transfer':list(transfer.values()),      
              })
        return JsonResponse(data) 
   
    except:
      data={
        'success':False,
      }

      return JsonResponse(data)    
  else:
     return render(request,'pagenotFound.html',todoFunct(request))    


# PRODUCTION ..........................................//
@login_required(login_url='login')
def prodxnRiport(request):
    todo = todoFunct(request)
    duka = todo['duka']
    br = [duka.id]
    for b in todo['matawi']:
      br.append(b.Interprise.id)
    lastPu = productionListDate.objects.filter(production__Interprise__in=br).annotate(tarehe=F('date')).order_by('id')
 
    if lastPu.exists():
      todo.update({
        'last':lastPu.last(),
        'first':lastPu.first()
      })
    if not duka.Interprise:
        return redirect('/userdash')
    else:       
         return render(request,'riportProdxn.html',todo)

@login_required(login_url='login')
def prodxnData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        mark = int(request.POST.get('mark',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=bidhaa_stoku.objects.filter(produced__production__production__Interprise__in=br,produced__production__date__gte=tf).exclude(produced__production__date__gt=tt)
        itms = mauzoList.objects.filter(produ__produced__production__date__gte=tf,produ__produced__production__production__Interprise__in=br,mauzo__service=False,mauzo__order=False).exclude(produ__produced__production__date__gt=tt)
        # costs =   rekodiMatumizi.objects.filter(manunuzi_id__date__gte=tf,manunuzi_id__Interprise__in=br).exclude(manunuzi_id__tarehe__gt=tt) 
        adjst = productChangeRecord.objects.filter(prod__produced__production__date__gte=tf,prod__produced__production__production__Interprise__in=br).exclude(prod__produced__production__date__gt=tt)
        transfer = transferList.objects.filter(toka__produced__production__date__gte=tf,toka__produced__production__production__Interprise__in=br).exclude(toka__produced__production__date__gt=tt)

        if mark:
          lst=bidhaa_stoku.objects.filter(produced__production__production__Interprise__in=br,produced__production__mark=1)
          itms = mauzoList.objects.filter(produ__produced__production__mark=1,produ__produced__production__production__Interprise__in=br,mauzo__service=False,mauzo__order=False)
          # costs =   rekodiMatumizi.objects.filter(matumiziDeti__produxn__mark=1,manunuzi_id__Interprise__in=br)
          adjst = productChangeRecord.objects.filter(prod__produced__production__mark=1,prod__produced__production__production__Interprise__in=br)
          transfer = transferList.objects.filter(toka__produced__production__mark=1,toka__produced__production__production__Interprise__in=br)

       
        lst = lst.annotate(bili=F('produced__production'),prod=F('produced__production__production'),prodCode=F('produced__production__production__code'),Na=F('produced__production__Na'),first_name=F('produced__production__Na__user__user__first_name'),last_name=F('produced__production__Na__user__user__last_name'),material=F('bidhaa__material'),tarehe=F('produced__production__date'),bqty=F('produced__qty'),kipimo=F('bidhaa__vipimo'),date=F('produced__production__date'),dukaN=F('produced__production__production__Interprise__name'),shopN=F('Interprise__name'),shop=F('Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),duka=F('produced__production__production__Interprise'),uwiano=F('bidhaa__idadi_jum'),marked=F('produced__production__mark'),code=F('produced__production__code'))
        itms = itms.annotate(bili=F('produ__produced__production'),Na=F('produ__produced__production__Na'),vat=F('mauzo__Interprise__vatper'),kipimo=F('produ__bidhaa__vipimo'),shop=F('mauzo__Interprise'),duka=F('produ__produced__production__production__Interprise'),date=F('produ__produced__production__date'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('produ__produced__production__date'),marked=F('produ__produced__production__mark'))
        # costs = costs.annotate(bili=F('manunuzi_id'),Tarehe=F('manunuzi_id__tarehe'),marked=F('manunuzi_id__mark'),duka=F('manunuzi_id__Interprise'),shop=F('Interprise'),bdate=F('manunuzi_id__date'),vendor=F('manunuzi_id__supplier_id')) 

        adjst = adjst.annotate(bili=F('prod__produced__production'),Na=F('prod__produced__production__Na'),bidhaa=F('prod__bidhaa__bidhaa_jina'),mfg=F('adjst__production'),tumika=F('adjst__tumika'),Ongeza=F('adjst__Ongezwa'),shop=F('prod__Interprise'),duka=F('prod__produced__production__production__Interprise'),tha=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum'),tarehe=F('prod__produced__production__date'),date=F('prod__produced__production__date'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'))
        transfer= transfer.annotate(bili=F('toka__produced__production'),Na=F('toka__produced__production__Na'),kwenda_duka=F('kwenda__receive__Interprise'),tarehe=F('toka__produced__production__date'),shop=F('toka__Interprise'),duka=F('toka__produced__production__production__Interprise'),date=F('toka__produced__production__date'),idadi=F('kwenda__qty'),tha=F('toka__Bei_kununua'),uwiano=F('toka__bidhaa__idadi_jum'),bidhaa_id=F('toka__bidhaa'),aina=F('toka__bidhaa__bidhaa_aina'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'))

        data = {
          'data':list(lst.values()),
          'mauzo':list(itms.values()),
          'cost':[],
          'adjst':list(adjst.values()),
          'transfer':list(transfer.values()),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        # 'cost':[],
        'mauzo':[],
        'adjst':[],
        'transfer':[]
      }
      return JsonResponse(data)

@login_required(login_url='login')
def theBatch(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        val = int(request.POST.get('val',0))
        al = int(request.POST.get('al',0))

        duka = todo['duka']

        bil = productionListDate.objects.get(pk=val,production__Interprise__owner=duka.owner)

        pucolor = production_color.objects.filter(product__production=bil.id).annotate(color_name=F('color__color__color_name'),bidhaa_a=F('color__bidhaa__bidhaa'),color_code=F('color__color__color_code')).values()
        puSize = production_size.objects.filter(color__product__production=bil.id).annotate(size_name=F('size__sized__size'),bidhaa_a=F('size__bidhaa__bidhaa')).values()

        sto_color = produ_colored.objects.filter(bidhaa__produced__production=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sto_size = produ_size.objects.filter(bidhaa__produced__production=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
    
        sale_color = sales_color.objects.filter(bidhaa__produced__production=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sale_size = sales_size.objects.filter(bidhaa__produced__production=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()


        

        adjC = ColorChange.objects.filter(change__prod__produced__production=bil.id).annotate(uzalishaji=F('change__adjst__production'),bidhaa_id=F('color__bidhaa'),tumika=F('change__adjst__tumika'),Ongeza=F('change__adjst__Ongezwa'),bidhaa_a=F('color__bidhaa__bidhaa')).values()
        adjS = SizeChange.objects.filter(color__change__prod__produced__production=bil.id).annotate(uzalishaji=F('color__change__adjst__production'),bidhaa_id=F('color__color__bidhaa'),tumika=F('color__change__adjst__tumika'),Ongeza=F('color__change__adjst__Ongezwa'),bidhaa_a=F('color__color__bidhaa__bidhaa')).values()
        by = 'Hakuna'
        if bil.Na:
          by = bil.Na.user.user.first_name + ' ' + bil.Na.user.user.last_name
        data={
        'id':bil.id,'code':bil.code,'desc':bil.production.desc,'from':bil.production.Recodeddate,'complete':bil.production.complete,'to':bil.production.endDate,'prod':bil.production.id,'prodCode':bil.production.code,'date':bil.date,'By':by,'mark':bil.mark,'markDesc':bil.markDesc,
        'success':True,

        'itms_C':list(pucolor),
        'itms_S':list(puSize),

        'adjst_S':list(adjS),
        'adjst_C':list(adjC),

        'sale_C':list(sale_color),
        'sale_S':list(sale_size),

        'stock_C':list(sto_color),
        'stock_S':list(sto_size),
      }
        if al:
              lst = bidhaa_stoku.objects.filter(produced__production=bil.id).annotate(shop=F('Interprise'),shopN=F('Interprise__name'),duka=F('produced__production__production__Interprise'),bqty=F('produced__qty'),bidhaaN=F('bidhaa__bidhaa_jina'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production__production'),ProdCode=F('produced__production__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
              sale = mauzoList.objects.filter(produ__produced__production=bil.id).annotate(shop=F('produ__Interprise'),duka=F('produ__produced__production__production__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
          
              transfer = transferList.objects.filter(toka__produced__production=bil.id).annotate(shop=F('toka__Interprise'),kwenda_duka=F('kwenda__receive__Interprise'),bidhaa_id=F('toka__bidhaa_id'),duka=F('toka__produced__production__production__Interprise'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
            
              adjst = productChangeRecord.objects.filter(prod__produced__production=bil.id).annotate(shop=F('prod__Interprise'),duka=F('prod__produced__production__production__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
              mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
              service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
             
              data.update({
                      'data':list(lst.values()),
                      'mauzo':list(sale.values()),
                      'cost':[],
                      'adjst':list(adjst.values()),
                      'transfer':list(transfer.values()),      
              })      

        return JsonResponse(data) 
   
    except:
      data={
        'success':False,
      }

      return JsonResponse(data)    
  else:
     return render(request,'pagenotFound.html',todoFunct(request))    


# ITEMS RECEIVES ..........................................//
@login_required(login_url='login')
def receivesRiport(request):
    todo = todoFunct(request)
    duka = todo['duka']
    br = [duka.id]
    for b in todo['matawi']:
      br.append(b.Interprise.id)
    lastPu = receive.objects.filter(Interprise__in=br).annotate(tarehe=F('transfer__tarehe')).order_by('id')
 
    if lastPu.exists():
      todo.update({
        'last':lastPu.last(),
        'first':lastPu.first()
      })
    if not duka.Interprise:
        return redirect('/userdash')
    else:       
        return render(request,'riportReceives.html',todo)

@login_required(login_url='login')
def transferedItemsRiport(request):
  todo = todoFunct(request)
  duka = todo['duka']
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)

  trf = transfer.objects.filter(Interprise__in=br).order_by('id')
  if trf.exists():
    todo.update({
      'last': trf.last(),
      'first': trf.first()
    })

  if not duka.Interprise:
    return redirect('/userdash')
  else:
    return render(request, 'riportTransferedItems.html', todo)


@login_required(login_url='login')
def TransferedItemsData(request):
  if request.method == 'POST':
    try:
      todo = todoFunct(request)
      tf = request.POST.get('tf')
      tt = request.POST.get('tt')
      branch = int(request.POST.get('branch', 0) or 0)
      transfer_to = int(request.POST.get('transfer_to', 0) or 0)

      duka = todo['duka']
      br = [duka.id]
      for b in todo['matawi']:
        br.append(b.Interprise.id)

      qs = receiveList.objects.filter(
        receive__transfer__tarehe__gte=tf,
        receive__transfer__tarehe__lte=tt,
        receive__transfer__Interprise__in=br,
        receive__Interprise__in=br,
      )

      if branch > 0:
        qs = qs.filter(receive__transfer__Interprise=branch)

      if transfer_to > 0:
        qs = qs.filter(receive__Interprise=transfer_to)

      rows = qs.values(
        'receive_id',
        'qty',
        'uwiano',
        transfer_code=F('receive__transfer__code'),
        from_branch_id=F('receive__transfer__Interprise_id'),
        from_branch_name=F('receive__transfer__Interprise__name'),
        to_branch_id=F('receive__Interprise_id'),
        to_branch_name=F('receive__Interprise__name'),
        tarehe=F('receive__transfer__tarehe'),
        buy_price=F('bidhaa_stoku__Bei_kununua'),
        sale_price=F('bidhaa_stoku__Bei_kuuza'),
        item_id=F('bidhaa_stoku__bidhaa_id'),
        item_name=F('bidhaa_stoku__bidhaa__bidhaa_jina'),
        item_unit=F('bidhaa_stoku__bidhaa__vipimo'),
        item_pack_unit=F('bidhaa_stoku__bidhaa__vipimo_jum'),
      )

      data = {
        'success': True,
        'rows': list(rows),
      }
      return JsonResponse(data)
    except:
      return JsonResponse({'success': False, 'rows': []})
  else:
    return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def ReceivesData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        d = int(request.POST.get('d',0))
        mark = int(request.POST.get('mark',0))
        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=bidhaa_stoku.objects.filter(uhamisho__receive__Interprise__in=br,uhamisho__receive__transfer__tarehe__gte=tf).exclude(uhamisho__receive__transfer__tarehe__gt=tt)
        itms = mauzoList.objects.filter(produ__uhamisho__receive__transfer__tarehe__gte=tf,produ__uhamisho__receive__Interprise__in=br,mauzo__service=False,mauzo__order=False).exclude(produ__uhamisho__receive__transfer__tarehe__gt=tt)
        # costs =   rekodiMatumizi.objects.filter(manunuzi_id__date__gte=tf,manunuzi_id__Interprise__in=br).exclude(manunuzi_id__tarehe__gt=tt) 
        adjst = productChangeRecord.objects.filter(prod__uhamisho__receive__transfer__tarehe__gte=tf,prod__uhamisho__receive__Interprise__in=br).exclude(prod__uhamisho__receive__transfer__tarehe__gt=tt)
        transfer = transferList.objects.filter(toka__uhamisho__receive__transfer__tarehe__gte=tf,toka__uhamisho__receive__Interprise__in=br).exclude(toka__uhamisho__receive__transfer__tarehe__gt=tt)

        if mark:
          lst=bidhaa_stoku.objects.filter(uhamisho__receive__Interprise__in=br,uhamisho__receive__mark=1)
          itms = mauzoList.objects.filter(produ__uhamisho__receive__mark=1,produ__uhamisho__receive__Interprise__in=br,mauzo__service=False,mauzo__order=False)
          # costs =   rekodiMatumizi.objects.filter(matumiziDeti__produxn__mark=1,manunuzi_id__Interprise__in=br)
          adjst = productChangeRecord.objects.filter(prod__uhamisho__receive__mark=1,prod__uhamisho__receive__Interprise__in=br)
          transfer = transferList.objects.filter(toka__uhamisho__receive__mark=1,toka__uhamisho__receive__Interprise__in=br)

       
        lst = lst.annotate(bili=F('uhamisho__receive'),Na=F('uhamisho__receive__transfer__Interprise'),Na_name=F('uhamisho__receive__transfer__Interprise__name'),material=F('bidhaa__material'),tarehe=F('uhamisho__receive__transfer__tarehe'),bqty=F('uhamisho__qty'),kipimo=F('bidhaa__vipimo'),date=F('uhamisho__receive__transfer__tarehe'),dukaN=F('uhamisho__receive__Interprise__name'),shopN=F('Interprise__name'),shop=F('Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),duka=F('uhamisho__receive__Interprise'),uwiano=F('bidhaa__idadi_jum'),marked=F('uhamisho__receive__mark'),code=F('uhamisho__receive__transfer__code'))
        itms = itms.annotate(bili=F('produ__uhamisho__receive'),Na=F('produ__uhamisho__receive__transfer__Interprise'),vat=F('mauzo__Interprise__vatper'),kipimo=F('produ__bidhaa__vipimo'),shop=F('mauzo__Interprise'),duka=F('produ__uhamisho__receive__Interprise'),date=F('produ__uhamisho__receive__transfer__tarehe'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),thamani=F('produ__Bei_kununua'),uwiano=F('produ__bidhaa__idadi_jum'),tarehe=F('produ__uhamisho__receive__transfer__tarehe'),marked=F('produ__uhamisho__receive__mark'))
        # costs = costs.annotate(bili=F('manunuzi_id'),Tarehe=F('manunuzi_id__tarehe'),marked=F('manunuzi_id__mark'),duka=F('manunuzi_id__Interprise'),shop=F('Interprise'),bdate=F('manunuzi_id__date'),vendor=F('manunuzi_id__supplier_id')) 

        adjst = adjst.annotate(bili=F('prod__uhamisho__receive'),Na=F('prod__uhamisho__receive__transfer__Interprise'),bidhaa=F('prod__bidhaa__bidhaa_jina'),mfg=F('adjst__production'),tumika=F('adjst__tumika'),Ongeza=F('adjst__Ongezwa'),shop=F('prod__Interprise'),duka=F('prod__uhamisho__receive__Interprise'),tha=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum'),tarehe=F('prod__uhamisho__receive__transfer__tarehe'),date=F('prod__uhamisho__receive__transfer__tarehe'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'))
        transfer= transfer.annotate(bili=F('toka__uhamisho__receive'),Na=F('toka__uhamisho__receive__transfer__Interprise'),kwenda_duka=F('kwenda__receive__Interprise'),tarehe=F('toka__uhamisho__receive__transfer__tarehe'),shop=F('toka__Interprise'),duka=F('toka__uhamisho__receive__Interprise'),date=F('toka__uhamisho__receive__transfer__tarehe'),idadi=F('kwenda__qty'),tha=F('toka__Bei_kununua'),uwiano=F('toka__bidhaa__idadi_jum'),bidhaa_id=F('toka__bidhaa'),aina=F('toka__bidhaa__bidhaa_aina'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'))

        data = {
          'data':list(lst.values()),
          'mauzo':list(itms.values()),
          'cost':[],
          'adjst':list(adjst.values()),
          'transfer':list(transfer.values()),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        # 'cost':[],
        'mauzo':[],
        'adjst':[],
        'transfer':[]
      }
      return JsonResponse(data)

@login_required(login_url='login')
def theReceive(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        val = int(request.POST.get('val',0))
        al = int(request.POST.get('al',0))

        duka = todo['duka']

        bil = receive.objects.get(pk=val,Interprise__owner=duka.owner)

        pucolor = produ_colored.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(color_name=F('color__color_name'),bidhaa_a=F('bidhaa__bidhaa'),qty=F('received__qty'),color_code=F('color__color_code')).values()
        puSize = produ_size.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(size_name=F('sized__size'),color_id=F('sized__color'),bidhaa_a=F('bidhaa__bidhaa'),qty=F('received__qty')).values()

        sto_color = produ_colored.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sto_size = produ_size.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
    
        sale_color = sales_color.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()
        sale_size = sales_size.objects.filter(bidhaa__uhamisho__receive=bil.id).annotate(bidhaa_a=F('bidhaa__bidhaa')).values()


        

        adjC = ColorChange.objects.filter(change__prod__uhamisho__receive=bil.id).annotate(uzalishaji=F('change__adjst__production'),bidhaa_id=F('color__bidhaa'),tumika=F('change__adjst__tumika'),Ongeza=F('change__adjst__Ongezwa'),bidhaa_a=F('color__bidhaa__bidhaa')).values()
        adjS = SizeChange.objects.filter(color__change__prod__uhamisho__receive=bil.id).annotate(uzalishaji=F('color__change__adjst__production'),bidhaa_id=F('color__color__bidhaa'),tumika=F('color__change__adjst__tumika'),Ongeza=F('color__change__adjst__Ongezwa'),bidhaa_a=F('color__color__bidhaa__bidhaa')).values()
        by = 'Hakuna'
        if bil.By:
          by = bil.By.user.user.first_name + ' ' + bil.By.user.user.last_name
        data={
        'id':bil.id,'code':bil.transfer.code,'from':bil.transfer.Interprise.id,'fromN':bil.transfer.Interprise.name,'date':bil.transfer.date,'tarehe':bil.transfer.tarehe,'By':by,'mark':bil.mark,'markDesc':bil.markDesc,
        'success':True,

        'itms_C':list(pucolor),
        'itms_S':list(puSize),

        'adjst_S':list(adjS),
        'adjst_C':list(adjC),

        'sale_C':list(sale_color),
        'sale_S':list(sale_size),

        'stock_C':list(sto_color),
        'stock_S':list(sto_size),
      }

        if al:
              lst = bidhaa_stoku.objects.filter(uhamisho__receive=bil.id).annotate(shop=F('Interprise'),shopN=F('Interprise__name'),duka=F('uhamisho__receive__Interprise'),bqty=F('uhamisho__qty'),bidhaaN=F('bidhaa__bidhaa_jina'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production__production'),ProdCode=F('produced__production__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
              sale = mauzoList.objects.filter(produ__uhamisho__receive=bil.id).annotate(shop=F('produ__Interprise'),duka=F('produ__uhamisho__receive__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
          
              transfer = transferList.objects.filter(toka__uhamisho__receive=bil.id).annotate(shop=F('toka__Interprise'),kwenda_duka=F('kwenda__receive__Interprise'),bidhaa_id=F('toka__bidhaa'),duka=F('toka__uhamisho__receive__Interprise'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
            
              adjst = productChangeRecord.objects.filter(prod__uhamisho__receive=bil.id).annotate(shop=F('prod__Interprise'),duka=F('prod__uhamisho__receive__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
              mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
              service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
             
              data.update({
                      'data':list(lst.values()),
                      'mauzo':list(sale.values()),
                      'cost':[],
                      'adjst':list(adjst.values()),
                      'transfer':list(transfer.values()),      
              })
        

        return JsonResponse(data) 
   
    except:
      data={
        'success':False,
      }

      return JsonResponse(data)    
  else:
     return render(request,'pagenotFound.html',todoFunct(request)) 

# REDUCING ADJUSTMENT......................................//
@login_required(login_url='login')
def ReduceAdj(request):
  todo = todoFunct(request)
  duka = todo['duka']
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)  
  adj = stokAdjustment.objects.filter(Interprise__in=br,Ongezwa=False,registered=False,full_Return=False).annotate(tarehe=F('date')).order_by('id')  

 
  if adj.exists():
    todo.update({
      'last':adj.last(),
      'first':adj.first()
    })
  if not duka.Interprise:
      return redirect('/userdash')
  else: 
     return render(request,'riportReduceAdj.html',todo)  

@login_required(login_url='login')
def ReduceAdjData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        duka = todo['duka']
        
        br = [duka.id]

        for b in todo['matawi']:
          br.append(b.Interprise.id)
    
      
        lst=stokAdjustment.objects.filter(date__gte=tf,Interprise__in=br,Ongezwa=False,registered=False,full_Return=False).annotate(duka=F('Interprise'),tarehe=F('date'),dukan=F('Interprise__name'),f_name=F('Na__user__user__first_name'),l_name=F('Na__user__user__last_name')).exclude(date__gt=tt).values()
        itms = productChangeRecord.objects.filter(adjst__date__gte=tf,adjst__Ongezwa=False,adjst__full_Return=False,adjst__registered=False,adjst__Interprise__in=br).exclude(adjst__date__gt=tt).annotate(By=F('adjst__Na'),duka=F('adjst__Interprise'),dukaN=F('adjst__Interprise__name'),haribika=F('adjst__haribika'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),potea=F('adjst__potea'),mfg=F('adjst__production'),kipimo=F('prod__bidhaa__vipimo'),bidhaa=F('prod__bidhaa'),bidhaaN=F('prod__bidhaa__bidhaa_jina'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),user=F('adjst__Na'),thamani=F('prod__Bei_kununua'),uwiano=F('prod__bidhaa__idadi_jum'),tarehe=F('adjst__date'),date=F('adjst__Recodeddate'),shelf=F('prod__idadi')).values()

        data = {
          'data':list(lst),
          'itms':list(itms),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)

@login_required(login_url='login')
def theReduceAdj(request):
  try:
    todo = todoFunct(request)   
    duka = todo['duka']

    inv = int(request.POST.get('val',0)) 
    invoo=stokAdjustment.objects.filter(pk=inv,Interprise__owner=duka.owner.id)
   
    invo = invoo.last()
    list_mauzo = productChangeRecord.objects.filter(adjst=invo.id)
    reList = []

    for li in list_mauzo:
            pic = picha_bidhaa.objects.filter(bidhaa=li.prod.bidhaa.id)
            picha=''
            if pic.exists() and pic.last().picha.picha:
                  picha = pic.last().picha.picha.url
       
            reList.append({
                  'picha':picha,
                  'val':li.id,
                  'prod':li.prod.id,
                  'idadi':li.qty,
                  'bei':li.prod.Bei_kununua,
                  'maelezo':li.prod.bidhaa.maelezo,
                  'vipimo':li.prod.bidhaa.vipimo,
                  'vipimo_jum':li.prod.bidhaa.vipimo_jum,
                  'jina':li.prod.bidhaa.bidhaa_jina,
                  'uwiano':li.prod.bidhaa.idadi_jum,
                  'prdcd':0,
               
                  
            })

    bei_used = []

    for li in list_mauzo:
          the_bei = bei_za_bidhaa.objects.filter(item=li.prod.bidhaa.id)
          for p in the_bei:
            bei = [{
                  'unit':p.jina,
                  'qty':p.idadi,
                  'price':p.bei,
                  'prod':p.item.id

            }]
            bei_used+=bei

    colors = ColorChange.objects.filter(change__adjst=invo.id).annotate(itm=F('change'),val=F('color__color'),idadi=F('qty'),color_name=F('color__color__color_name'),color_code=F('color__color__color_code')).values()
    sizen = SizeChange.objects.filter(color__change__adjst=invo.id).annotate(idadi=F('qty'),color_val=F('size__sized__color'),size_name=F('size__sized__size')).values()

    comfirm_ = stockAdjst_confirm.objects.filter(adjs=invo.id).annotate(admin=F('userP__admin'),f_name=F('userP__user__user__first_name'),l_name=F('userP__user__user__last_name'),u_name=F('userP__fanyakazi__jina'),cheo=F('userP__cheo')).values()
      
    logo = ''
    if invo.Interprise.logo:
      logo = invo.Interprise.logo.url
    
    
    prodxn = 0
    if invo.production:
        prodxn = invo.production.id   
    data ={
      'success':True,
      'itms':reList,
      'bei':bei_used,
      'color':list(colors),
      'size':list(sizen),
      'confirm':list(comfirm_),
      
      'invo':{'id':invo.id,'f_name':invo.Na.user.user.first_name,'tumika':invo.tumika,'haribika':invo.haribika,'expire':invo.expire,'potea':invo.potea,'mnf':prodxn,'tumika':invo.tumika,'l_name':invo.Na.user.user.last_name,'maelezo':invo.desc,'Intp_code':invo.Interprise.Intp_code,'logo':logo,'jengo':invo.Interprise.jengo,'duka':invo.Interprise.name,'mtaa':invo.Interprise.mtaa.mtaa,'kata':invo.Interprise.mtaa.kata.kata,'wilaya':invo.Interprise.mtaa.kata.wilaya.wilaya,'nchi':invo.Interprise.mtaa.kata.wilaya.mkoa.kanda.nchi.name,'mkoa':invo.Interprise.mtaa.kata.wilaya.mkoa,'code':invo.code,'date':invo.Recodeddate,'tarehe':invo.date}
         
    }  
    return JsonResponse(data)

  except:

    data={
      'success':False
    }

    return JsonResponse(data)  

# EXPIRED ITEMS REPORT................................................//
@login_required(login_url='login')
def ExpiredItems(request):
  todo = todoFunct(request)
  duka = todo['duka']
  s = int(request.GET.get('s',0))
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)
  expItems = bidhaa_stoku.objects.filter(Interprise__in=br,service=False,idadi__gt=0,expire_date__gte=date.today()).annotate(tarehe=F('expire_date')).order_by('expire_date')   
 
  if expItems.exists():
    todo.update({
      'last':expItems.last(),
      'first':expItems.first()
    })
  if not duka.Interprise:
    return redirect('/userdash')
  else:  
    return render(request,'riportExpiredItems.html',todo)  

@login_required(login_url='login')
def ExpiredData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

       

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=bidhaa_stoku.objects.filter(Interprise__in=br,service=False,idadi__gt=0).annotate(bidhaaN=F('bidhaa__bidhaa_jina'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),kipimo=F('bidhaa__vipimo'),uwiano=F('bidhaa__idadi_jum'),duka=F('Interprise'),dukaN=F('Interprise__name'),tarehe=F('expire_date'),date=F('expire_date'))
        about = lst.filter(expire_date__gte=tf).exclude(expire_date__gt=tt).values()
        expired = lst.filter(expire_date__lte=date.today()).values()

        data = {
          'data':list(about),
          'itms':list(expired),
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))


# EXPENSES ................................................//
@login_required(login_url='login')
def Expensesr(request):
  todo = todoFunct(request)
  if not todo['duka'].Interprise:
      return redirect('/userdash')
  else:   
     return render(request,'riportBusiExpenses.html',todo)  

@login_required(login_url='login')
def ExpensedData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

       

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=rekodiMatumizi.objects.filter(Interprise__in=br,tarehe__gte=tf).exclude(tarehe__gt=tt).annotate(
          duka=F('Interprise'),
          akauntiN=F('akaunti__Akaunt_name'),
          Aamount=F('akaunti__Amount'),
          dukaN=F('Interprise__name'),
          Na=F('by'),
          matumiziN=F('matumizi__matumizi'),
          f_name=F('by__user__user__first_name'),
          l_name=F('by__user__user__last_name'),
          worker_name=F('worker_recipient__jina'),
        )
        charges = toaCash.objects.filter(Interprise__in=br,tarehe__gte=tf,makato__gt=0).exclude(tarehe__gt=tt).annotate(duka=F('Interprise'),akaunti_id=F('Akaunt'),Na=F('by'),Aamount=F('Akaunt__Amount'))

        rec_rows = list(lst.values())
        rec_ids = [r['id'] for r in rec_rows]
        receipts = []
        if rec_ids:
          groups = {}
          order = []
          atts = MatumiziReceiptAttachment.objects.filter(
            rekodi_matumizi_id__in=rec_ids,
          ).select_related(
            'rekodi_matumizi',
            'rekodi_matumizi__matumizi',
            'rekodi_matumizi__Interprise',
          ).order_by('uploaded_at', 'id')
          for att in atts:
            if not att.image:
              continue
            rec = att.rekodi_matumizi
            if not rec:
              continue
            key = att.image.name or f'att-{att.id}'
            if key not in groups:
              try:
                url = att.image.url
              except Exception:
                url = ''
              if url:
                url = request.build_absolute_uri(url)
              groups[key] = {
                'id': att.id,
                'url': url,
                'amount': 0.0,
                'rec_ids': set(),
                'label': rec.matumizi.matumizi if rec.matumizi_id else '',
                'kind': 'purchase' if rec.manunuzil or rec.manunuzi_id else 'expense',
                'ref': f'EXP-{rec.id}',
                'branch': rec.Interprise.name if rec.Interprise_id else '',
                'duka': rec.Interprise_id,
                'Na': rec.by_id,
                'date': '',
                'datetime': '',
                'tarehe': rec.tarehe.isoformat() if rec.tarehe else '',
              }
              order.append(key)
              dt = rec.tarehe
              if dt:
                groups[key]['datetime'] = dt.isoformat()
                groups[key]['date'] = dt.date().isoformat() if hasattr(dt, 'date') else str(dt)
            row = groups[key]
            if rec.id not in row['rec_ids']:
              row['rec_ids'].add(rec.id)
              row['amount'] += float(rec.kiasi or 0)
          for key in order:
            row = groups[key]
            receipts.append({
              'id': row['id'],
              'url': row['url'],
              'amount': round(row['amount'], 2),
              'label': row['label'],
              'vendor': row['label'],
              'kind': row['kind'],
              'ref': row['ref'],
              'branch': row['branch'],
              'duka': row['duka'],
              'Na': row['Na'],
              'date': row['date'],
              'datetime': row['datetime'],
              'tarehe': row['tarehe'],
              'covers': len(row['rec_ids']),
            })

        data = {
          'data': rec_rows,
          'itms': list(charges.values()),
          'receipts': receipts,
          'success': True,
        }
    
        return JsonResponse(data)  
    except Exception:
      traceback.print_exc()
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[],
        'receipts':[],
      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

# INCOME & EXPENDITURE ................................................//
def _parse_report_dt(val):
  if not val:
    return None
  dt = parse_datetime(str(val))
  if dt is None:
    try:
      dt = datetime.datetime.fromisoformat(str(val).replace('Z', '+00:00'))
    except Exception:
      return None
  if is_naive(dt):
    dt = make_aware(dt)
  return dt


def _dt_ge(when, other):
  if when is None or other is None:
    return False
  try:
    if is_naive(when) and not is_naive(other):
      when = make_aware(when)
    elif is_naive(other) and not is_naive(when):
      other = make_aware(other)
  except Exception:
    pass
  try:
    return when >= other
  except TypeError:
    return False


def _dt_gt(when, other):
  if when is None or other is None:
    return False
  try:
    if is_naive(when) and not is_naive(other):
      when = make_aware(when)
    elif is_naive(other) and not is_naive(when):
      other = make_aware(other)
  except Exception:
    pass
  try:
    return when > other
  except TypeError:
    return False


def _dt_lt(when, other):
  if when is None or other is None:
    return False
  try:
    if is_naive(when) and not is_naive(other):
      when = make_aware(when)
    elif is_naive(other) and not is_naive(when):
      other = make_aware(other)
  except Exception:
    pass
  try:
    return when < other
  except TypeError:
    return False


def _dt_le(when, other):
  if when is None or other is None:
    return False
  try:
    if is_naive(when) and not is_naive(other):
      when = make_aware(when)
    elif is_naive(other) and not is_naive(when):
      other = make_aware(other)
  except Exception:
    pass
  try:
    return when <= other
  except TypeError:
    return False


def _item_cost(qty, buy, ratio):
  try:
    r = Decimal(str(ratio if ratio not in (None, 0) else 1))
    if r == 0:
      r = Decimal('1')
    return Decimal(str(qty or 0)) * Decimal(str(buy or 0)) / r
  except Exception:
    return Decimal('0')


def _sum_cost_rows(rows, qty_key, buy_key='Bei_kununua', ratio_key='uwiano'):
  total = Decimal('0')
  for row in rows:
    total += _item_cost(row.get(qty_key), row.get(buy_key), row.get(ratio_key))
  return total


def _stock_movements_since(br, at_dt):
  """Movements at/after at_dt. qty_add is added to current qty to reconstruct qty at at_dt."""
  rows = []

  sales = mauzoList.objects.filter(
    produ__Interprise__in=br,
    produ__service=False,
    produ__inapacha=False,
    mauzo__tarehe__gte=at_dt,
    mauzo__service=False,
    mauzo__order=False,
  ).values_list('produ_id', 'idadi', 'returned', 'serviceReturn', 'mauzo__tarehe')
  for pid, qty, ret, sret, when in sales:
    net = Decimal(str(qty or 0)) - Decimal(str(ret or 0)) - Decimal(str(sret or 0))
    rows.append((pid, net, when))

  old_returns = sa_ret.objects.filter(
    sa_list__produ__Interprise__in=br,
    sa_list__produ__service=False,
    ret__tarehe__gte=at_dt,
    sa_list__mauzo__tarehe__lt=at_dt,
  ).values_list('sa_list__produ_id', 'idadi', 'ret__tarehe')
  for pid, qty, when in old_returns:
    rows.append((pid, -Decimal(str(qty or 0)), when))

  transfers = transferList.objects.filter(
    toka__Interprise__in=br,
    toka__service=False,
    toka__inapacha=False,
    kwenda__receive__transfer__order=False,
    kwenda__receive__transfer__tarehe__gte=at_dt,
  ).values_list('toka_id', 'kwenda__qty', 'kwenda__receive__transfer__tarehe')
  for pid, qty, when in transfers:
    rows.append((pid, Decimal(str(qty or 0)), when))

  reductions = productChangeRecord.objects.filter(
    prod__Interprise__in=br,
    prod__service=False,
    prod__inapacha=False,
    adjst__date__gte=at_dt,
    adjst__Ongezwa=False,
  ).filter(
    Q(adjst__tumika=True) | Q(adjst__haribika=True) | Q(adjst__potea=True) | Q(adjst__expire=True) | Q(adjst__others=True) | Q(adjst__full_Return=True)
  ).values_list('prod_id', 'qty', 'adjst__date')
  for pid, qty, when in reductions:
    rows.append((pid, Decimal(str(qty or 0)), when))

  added = productChangeRecord.objects.filter(
    prod__Interprise__in=br,
    prod__service=False,
    prod__inapacha=False,
    adjst__date__gte=at_dt,
    adjst__Ongezwa=True,
  ).values_list('prod_id', 'qty', 'adjst__date')
  for pid, qty, when in added:
    rows.append((pid, -Decimal(str(qty or 0)), when))

  pu_returns = pu_ret.objects.filter(
    pu_list__Interprise__in=br,
    pu_list__service=False,
    ret__tarehe__gte=at_dt,
  ).values_list('pu_list_id', 'idadi', 'ret__tarehe')
  for pid, qty, when in pu_returns:
    rows.append((pid, Decimal(str(qty or 0)), when))

  return rows


def _delta_map(movements, pred):
  delta = defaultdict(lambda: Decimal('0'))
  for pid, qty, when in movements:
    if when and pred(when):
      delta[pid] += qty
  return delta


def stock_mali_for_period(br, tf, tt):
  items = bidhaa_stoku.objects.filter(
    Interprise__in=br,
    service=False,
    inapacha=False,
  ).annotate(
    uwiano=F('bidhaa__idadi_jum'),
    origin_pu=F('manunuzi__manunuzi__tarehe'),
    origin_add=F('ongezwa__date'),
    origin_tr=F('uhamisho__receive__transfer__tarehe'),
    origin_pr=F('produced__production__date'),
  ).values('id', 'idadi', 'Bei_kununua', 'uwiano', 'origin_pu', 'origin_add', 'origin_tr', 'origin_pr')

  movements = _stock_movements_since(br, tf)
  delta_open = _delta_map(movements, lambda when: _dt_ge(when, tf))
  delta_close = _delta_map(movements, lambda when: _dt_gt(when, tt))

  open_v = Decimal('0')
  close_v = Decimal('0')
  for row in items:
    origin = row['origin_pu'] or row['origin_add'] or row['origin_tr'] or row['origin_pr']
    buy = row['Bei_kununua']
    ratio = row['uwiano']
    iid = row['id']
    current = Decimal(str(row['idadi'] or 0))
    if origin is None or _dt_lt(origin, tf):
      qty_o = current + delta_open.get(iid, Decimal('0'))
      if qty_o > 0:
        open_v += _item_cost(qty_o, buy, ratio)
    if origin is None or _dt_le(origin, tt):
      qty_c = current + delta_close.get(iid, Decimal('0'))
      if qty_c > 0:
        close_v += _item_cost(qty_c, buy, ratio)

  purchases = _sum_cost_rows(list(bidhaa_stoku.objects.filter(
    Interprise__in=br, service=False, inapacha=False,
    manunuzi__isnull=False,
    manunuzi__manunuzi__order=False,
    manunuzi__manunuzi__tarehe__gte=tf,
  ).exclude(manunuzi__manunuzi__tarehe__gt=tt).annotate(
    uwiano=F('bidhaa__idadi_jum'),
    init_qty=F('manunuzi__idadi'),
  ).values('init_qty', 'Bei_kununua', 'uwiano')), 'init_qty')

  produced = _sum_cost_rows(list(bidhaa_stoku.objects.filter(
    Interprise__in=br, service=False, inapacha=False,
    produced__isnull=False,
    produced__production__date__gte=tf,
  ).exclude(produced__production__date__gt=tt).annotate(
    uwiano=F('bidhaa__idadi_jum'),
    init_qty=F('produced__qty'),
  ).values('init_qty', 'Bei_kununua', 'uwiano')), 'init_qty')

  received = _sum_cost_rows(list(bidhaa_stoku.objects.filter(
    Interprise__in=br, service=False, inapacha=False,
    uhamisho__isnull=False,
    uhamisho__receive__transfer__order=False,
    uhamisho__receive__transfer__tarehe__gte=tf,
  ).exclude(uhamisho__receive__transfer__tarehe__gt=tt).annotate(
    uwiano=F('bidhaa__idadi_jum'),
    init_qty=F('uhamisho__qty'),
  ).values('init_qty', 'Bei_kununua', 'uwiano')), 'init_qty')

  added = _sum_cost_rows(list(productChangeRecord.objects.filter(
    prod__Interprise__in=br, prod__service=False, prod__inapacha=False,
    adjst__Ongezwa=True, adjst__date__gte=tf,
  ).exclude(adjst__date__gt=tt).annotate(
    uwiano=F('prod__bidhaa__idadi_jum'),
    Bei_kununua=F('prod__Bei_kununua'),
  ).values('qty', 'Bei_kununua', 'uwiano')), 'qty')

  cogs = Decimal('0')
  for qty, ret, sret, buy, ratio in mauzoList.objects.filter(
    produ__Interprise__in=br, produ__service=False, produ__inapacha=False,
    mauzo__service=False, mauzo__order=False,
    mauzo__tarehe__gte=tf,
  ).exclude(mauzo__tarehe__gt=tt).values_list(
    'idadi', 'returned', 'serviceReturn', 'produ__Bei_kununua', 'produ__bidhaa__idadi_jum'
  ):
    net = Decimal(str(qty or 0)) - Decimal(str(ret or 0)) - Decimal(str(sret or 0))
    if net > 0:
      cogs += _item_cost(net, buy, ratio)

  reductions = _sum_cost_rows(list(productChangeRecord.objects.filter(
    prod__Interprise__in=br, prod__service=False, prod__inapacha=False,
    adjst__Ongezwa=False, adjst__date__gte=tf,
  ).exclude(adjst__date__gt=tt).filter(
    Q(adjst__tumika=True) | Q(adjst__haribika=True) | Q(adjst__potea=True) | Q(adjst__expire=True) | Q(adjst__others=True)
  ).annotate(
    uwiano=F('prod__bidhaa__idadi_jum'),
    Bei_kununua=F('prod__Bei_kununua'),
  ).values('qty', 'Bei_kununua', 'uwiano')), 'qty')

  transferred = _sum_cost_rows(list(transferList.objects.filter(
    toka__Interprise__in=br, toka__service=False, toka__inapacha=False,
    kwenda__receive__transfer__order=False,
    kwenda__receive__transfer__tarehe__gte=tf,
  ).exclude(kwenda__receive__transfer__tarehe__gt=tt).annotate(
    uwiano=F('toka__bidhaa__idadi_jum'),
    Bei_kununua=F('toka__Bei_kununua'),
    qty=F('kwenda__qty'),
  ).values('qty', 'Bei_kununua', 'uwiano')), 'qty')

  pu_returns = _sum_cost_rows(list(pu_ret.objects.filter(
    pu_list__Interprise__in=br, pu_list__service=False,
    ret__tarehe__gte=tf,
  ).exclude(ret__tarehe__gt=tt).annotate(
    uwiano=F('pu_list__bidhaa__idadi_jum'),
    Bei_kununua=F('pu_list__Bei_kununua'),
  ).values('idadi', 'Bei_kununua', 'uwiano')), 'idadi')

  received_in = purchases + produced + received + added
  other_out = reductions + transferred + pu_returns

  def money(v):
    return float(round(Decimal(v or 0), 2))

  return {
    'open_stock': money(open_v),
    'close_stock': money(close_v),
    'purchases': money(purchases),
    'produced': money(produced),
    'received': money(received),
    'added': money(added),
    'received_in': money(received_in),
    'cogs': money(cogs),
    'reductions': money(reductions),
    'transferred': money(transferred),
    'pu_returns': money(pu_returns),
    'other_out': money(other_out),
  }


def _iso_dt(dt):
  if not dt:
    return ''
  try:
    return dt.isoformat()
  except Exception:
    return str(dt)


def _qtyf(v):
  try:
    return float(Decimal(str(v or 0)))
  except Exception:
    return 0.0


def _report_branch_ids(todo, shop):
  duka = todo['duka']
  allowed = [duka.id]
  for b in todo['matawi']:
    allowed.append(b.Interprise.id)
  try:
    shop = int(shop)
  except (TypeError, ValueError):
    shop = duka.id
  if shop == 0:
    return allowed
  if shop in allowed:
    return [shop]
  return [duka.id]


def _sale_event_at(prefix=''):
  p = prefix
  return Case(
    When(
      **{f'{p}waiter_order_id__isnull': False, f'{p}Packed_at__isnull': False},
      then=F(f'{p}Packed_at'),
    ),
    default=F(f'{p}tarehe'),
    output_field=DateTimeField(),
  )


def _item_movements_since(item_ids, at_dt, br=None):
  if not item_ids:
    return []
  rows = []
  sales = mauzoList.objects.filter(
    produ_id__in=item_ids,
    mauzo__order=False,
    mauzo__service=False,
    mauzo__cart=False,
    mauzo__ignore=False,
  ).annotate(event_at=_sale_event_at('mauzo__')).filter(
    event_at__gte=at_dt,
  )
  if br:
    sales = sales.filter(mauzo__Interprise_id__in=br)
  for pid, qty, when in sales.values_list('produ_id', 'idadi', 'event_at'):
    rows.append((pid, Decimal(str(qty or 0)), when))

  old_returns = sa_ret.objects.filter(
    sa_list__produ_id__in=item_ids,
    ret__tarehe__gte=at_dt,
  )
  if br:
    old_returns = old_returns.filter(ret__Interprise_id__in=br)
  for pid, qty, when in old_returns.values_list('sa_list__produ_id', 'idadi', 'ret__tarehe'):
    rows.append((pid, -Decimal(str(qty or 0)), when))

  transfers = transferList.objects.filter(
    toka_id__in=item_ids,
    kwenda__receive__transfer__order=False,
    kwenda__receive__transfer__tarehe__gte=at_dt,
  )
  if br:
    transfers = transfers.filter(toka__Interprise_id__in=br)
  for pid, qty, when in transfers.values_list('toka_id', 'kwenda__qty', 'kwenda__receive__transfer__tarehe'):
    rows.append((pid, Decimal(str(qty or 0)), when))

  reductions = productChangeRecord.objects.filter(
    prod_id__in=item_ids,
    adjst__date__gte=at_dt,
    adjst__Ongezwa=False,
    adjst__registered=False,
  ).filter(
    Q(adjst__tumika=True) | Q(adjst__haribika=True) | Q(adjst__potea=True) | Q(adjst__expire=True) | Q(adjst__others=True) | Q(adjst__full_Return=True)
  )
  if br:
    reductions = reductions.filter(adjst__Interprise_id__in=br)
  for pid, qty, when in reductions.values_list('prod_id', 'qty', 'adjst__date'):
    rows.append((pid, Decimal(str(qty or 0)), when))

  added = productChangeRecord.objects.filter(
    prod_id__in=item_ids,
    adjst__date__gte=at_dt,
    adjst__Ongezwa=True,
  )
  if br:
    added = added.filter(adjst__Interprise_id__in=br)
  for pid, qty, when in added.values_list('prod_id', 'qty', 'adjst__date'):
    rows.append((pid, -Decimal(str(qty or 0)), when))

  registered = productChangeRecord.objects.filter(
    prod_id__in=item_ids,
    adjst__date__gte=at_dt,
    adjst__registered=True,
    adjst__Ongezwa=False,
  )
  if br:
    registered = registered.filter(adjst__Interprise_id__in=br)
  for pid, qty, when in registered.values_list('prod_id', 'qty', 'adjst__date'):
    rows.append((pid, -Decimal(str(qty or 0)), when))

  pu_returns = pu_ret.objects.filter(
    pu_list_id__in=item_ids,
    ret__tarehe__gte=at_dt,
  )
  if br:
    pu_returns = pu_returns.filter(pu_list__Interprise_id__in=br)
  for pid, qty, when in pu_returns.values_list('pu_list_id', 'idadi', 'ret__tarehe'):
    rows.append((pid, Decimal(str(qty or 0)), when))

  return rows


def _lot_origin(row):
  # Transfer/adjust/produce is the lot's birth in this branch; purchase FK can remain
  # from a source-branch bill after stock is received.
  return row.get('origin_tr') or row.get('origin_add') or row.get('origin_pr') or row.get('origin_pu')


def _perm_name_fields(prefix):
  return [
    f'{prefix}fanyakazi__jina',
    f'{prefix}user__user__first_name',
    f'{prefix}user__user__last_name',
    f'{prefix}cheo',
  ]


def _perm_name_from_row(row, prefix):
  name = str(row.get(f'{prefix}fanyakazi__jina') or '').strip()
  if not name:
    name = (
      f"{str(row.get(f'{prefix}user__user__first_name') or '').strip()} "
      f"{str(row.get(f'{prefix}user__user__last_name') or '').strip()}"
    ).strip()
  if not name:
    name = str(row.get(f'{prefix}cheo') or '').strip()
  return name


def _sale_actor(row):
  if row.get('mauzo__waiter_order_id'):
    return _perm_name_from_row(row, 'mauzo__waiter_order__'), 'waiter'
  name = _perm_name_from_row(row, 'mauzo__By__')
  return name, ('staff' if name else '')


def item_track_for_period(br, bidhaa_id, tf, tt):
  # All lots of this product (current and previous). New purchases mark older lots
  # inapacha=True, so tracking only inapacha=False hid every earlier bill/transfer.
  items = bidhaa_stoku.objects.filter(
    Interprise__in=br,
    bidhaa_id=bidhaa_id,
    service=False,
  ).annotate(
    dukaN=F('Interprise__name'),
    origin_pu=F('manunuzi__manunuzi__tarehe'),
    origin_add=F('ongezwa__date'),
    origin_tr=F('uhamisho__receive__transfer__tarehe'),
    origin_pr=F('produced__production__date'),
  ).values('id', 'idadi', 'Interprise_id', 'dukaN', 'origin_pu', 'origin_add', 'origin_tr', 'origin_pr')

  item_ids = [row['id'] for row in items]
  current = sum((Decimal(str(row['idadi'] or 0)) for row in items), Decimal('0'))
  movements = _item_movements_since(item_ids, tf, br=br)
  delta_open = _delta_map(movements, lambda when: _dt_ge(when, tf))
  delta_close = _delta_map(movements, lambda when: _dt_gt(when, tt))

  events = []
  in_kinds = {
    'purchase', 'added', 'registered', 'production', 'received', 'sale_return',
  }

  def add_ev(tarehe, kind, qty_in=0, qty_out=0, code='', note='', duka=0, dukaN='', by='', by_kind='', _ord=0):
    if not tarehe:
      return
    if not _dt_ge(tarehe, tf) or _dt_gt(tarehe, tt):
      return
    qi = Decimal(str(qty_in or 0))
    qo = Decimal(str(qty_out or 0))
    if qi == 0 and qo == 0:
      return
    events.append({
      'tarehe': _iso_dt(tarehe),
      'kind': kind,
      'qty_in': _qtyf(qi),
      'qty_out': _qtyf(qo),
      'code': code or '',
      'note': note or '',
      'duka': duka,
      'dukaN': dukaN or '',
      'by': by or '',
      'by_kind': by_kind or '',
      '_in': 0 if kind in in_kinds else 1,
      '_ord': _ord,
    })

  if not item_ids:
    pu_rows = pr_rows = rc_rows = adj_rows = sale_rows = ret_rows = tr_rows = prn_rows = []
  else:
    pu_rows = bidhaa_stoku.objects.filter(
      id__in=item_ids,
      Interprise_id__in=br,
      manunuzi__isnull=False,
      uhamisho__isnull=True,
      manunuzi__manunuzi__order=False,
      manunuzi__manunuzi__Interprise_id__in=br,
      manunuzi__manunuzi__tarehe__gte=tf,
    ).exclude(manunuzi__manunuzi__tarehe__gt=tt).values(
      'id', 'Interprise_id', 'Interprise__name', 'manunuzi__idadi',
      'manunuzi__manunuzi__tarehe', 'manunuzi__manunuzi__code',
      *_perm_name_fields('manunuzi__manunuzi__By__'),
    )
    pr_rows = bidhaa_stoku.objects.filter(
      id__in=item_ids,
      Interprise_id__in=br,
      produced__isnull=False,
      produced__production__production__Interprise_id__in=br,
      produced__production__date__gte=tf,
    ).exclude(produced__production__date__gt=tt).values(
      'id', 'Interprise_id', 'Interprise__name', 'produced__qty',
      'produced__production__date', 'produced__production__code',
      *_perm_name_fields('produced__production__Na__'),
    )
    rc_rows = bidhaa_stoku.objects.filter(
      id__in=item_ids,
      Interprise_id__in=br,
      uhamisho__isnull=False,
      uhamisho__receive__Interprise_id__in=br,
      uhamisho__receive__transfer__order=False,
      uhamisho__receive__transfer__tarehe__gte=tf,
    ).exclude(uhamisho__receive__transfer__tarehe__gt=tt).values(
      'id', 'Interprise_id', 'Interprise__name', 'uhamisho__qty',
      'uhamisho__receive__transfer__tarehe', 'uhamisho__receive__transfer__code',
      'uhamisho__receive__transfer__Interprise__name',
      *_perm_name_fields('uhamisho__receive__By__'),
    )
    adj_rows = productChangeRecord.objects.filter(
      prod_id__in=item_ids,
      prod__Interprise_id__in=br,
      adjst__Interprise_id__in=br,
      adjst__date__gte=tf,
    ).exclude(adjst__date__gt=tt).values(
      'id', 'qty', 'adjst__date', 'adjst__code', 'adjst__Ongezwa', 'adjst__haribika',
      'adjst__potea', 'adjst__expire', 'adjst__tumika', 'adjst__registered',
      'adjst__full_Return', 'adjst__others', 'adjst__production_id', 'adjst__desc',
      'prod__Interprise_id', 'prod__Interprise__name',
      *_perm_name_fields('adjst__Na__'),
    )
    sale_rows = mauzoList.objects.filter(
      produ_id__in=item_ids,
      produ__Interprise_id__in=br,
      mauzo__Interprise_id__in=br,
      mauzo__order=False,
      mauzo__service=False,
      mauzo__cart=False,
      mauzo__ignore=False,
    ).annotate(event_at=_sale_event_at('mauzo__')).filter(
      event_at__gte=tf,
    ).exclude(event_at__gt=tt).values(
      'id', 'idadi', 'returned', 'event_at', 'mauzo__code',
      'mauzo__waiter_order_id',
      'produ__Interprise_id', 'produ__Interprise__name',
      *_perm_name_fields('mauzo__waiter_order__'),
      *_perm_name_fields('mauzo__By__'),
    )
    ret_rows = sa_ret.objects.filter(
      sa_list__produ_id__in=item_ids,
      sa_list__produ__Interprise_id__in=br,
      ret__Interprise_id__in=br,
      ret__tarehe__gte=tf,
    ).exclude(ret__tarehe__gt=tt).values(
      'id', 'idadi', 'sa_list_id', 'ret__tarehe', 'ret__code',
      'sa_list__produ__Interprise_id', 'sa_list__produ__Interprise__name',
      *_perm_name_fields('ret__By__'),
    )
    tr_rows = transferList.objects.filter(
      toka_id__in=item_ids,
      toka__Interprise_id__in=br,
      kwenda__receive__transfer__order=False,
      kwenda__receive__transfer__tarehe__gte=tf,
    ).exclude(kwenda__receive__transfer__tarehe__gt=tt).values(
      'id', 'kwenda__qty', 'kwenda__receive__transfer__tarehe',
      'kwenda__receive__transfer__code', 'toka__Interprise_id',
      'toka__Interprise__name', 'kwenda__receive__Interprise__name',
      *_perm_name_fields('kwenda__receive__transfer__By__'),
    )
    prn_rows = pu_ret.objects.filter(
      pu_list_id__in=item_ids,
      pu_list__Interprise_id__in=br,
      ret__tarehe__gte=tf,
    ).exclude(ret__tarehe__gt=tt).values(
      'id', 'idadi', 'ret__tarehe', 'ret__code',
      'pu_list__Interprise_id', 'pu_list__Interprise__name',
      *_perm_name_fields('ret__By__'),
    )

  for r in pu_rows:
    add_ev(r['manunuzi__manunuzi__tarehe'], 'purchase', qty_in=r['manunuzi__idadi'],
           code=r['manunuzi__manunuzi__code'], duka=r['Interprise_id'], dukaN=r['Interprise__name'],
           by=_perm_name_from_row(r, 'manunuzi__manunuzi__By__'), by_kind='staff')

  for r in pr_rows:
    add_ev(r['produced__production__date'], 'production', qty_in=r['produced__qty'],
           code=r['produced__production__code'], duka=r['Interprise_id'], dukaN=r['Interprise__name'],
           by=_perm_name_from_row(r, 'produced__production__Na__'), by_kind='staff')

  for r in rc_rows:
    src = r.get('uhamisho__receive__transfer__Interprise__name') or ''
    add_ev(r['uhamisho__receive__transfer__tarehe'], 'received', qty_in=r['uhamisho__qty'],
           code=r['uhamisho__receive__transfer__code'],
           note=(('← ' + src) if src else ''),
           duka=r['Interprise_id'], dukaN=r['Interprise__name'],
           by=_perm_name_from_row(r, 'uhamisho__receive__By__'), by_kind='staff')

  for r in adj_rows:
    kind = 'adjust'
    qty_in = 0
    qty_out = r['qty']
    if r['adjst__registered']:
      kind = 'registered'
      qty_in = r['qty']
      qty_out = 0
    elif r['adjst__Ongezwa']:
      kind = 'added'
      qty_in = r['qty']
      qty_out = 0
    elif r['adjst__haribika']:
      kind = 'damage'
    elif r['adjst__potea']:
      kind = 'lost'
    elif r['adjst__expire']:
      kind = 'expire'
    elif r['adjst__full_Return']:
      kind = 'pu_return'
    elif r['adjst__tumika'] and r['adjst__production_id']:
      kind = 'used_production'
    elif r['adjst__tumika']:
      kind = 'used'
    add_ev(r['adjst__date'], kind, qty_in=qty_in, qty_out=qty_out,
           code=r['adjst__code'], note=r['adjst__desc'] or '',
           duka=r['prod__Interprise_id'], dukaN=r['prod__Interprise__name'],
           by=_perm_name_from_row(r, 'adjst__Na__'), by_kind='staff')

  for r in sale_rows:
    by, by_kind = _sale_actor(r)
    add_ev(r['event_at'], 'sale', qty_out=r['idadi'],
           code=r['mauzo__code'], duka=r['produ__Interprise_id'], dukaN=r['produ__Interprise__name'],
           by=by, by_kind=by_kind)

  sa_ret_by_line = defaultdict(lambda: Decimal('0'))
  for r in ret_rows:
    sa_ret_by_line[r['sa_list_id']] += Decimal(str(r['idadi'] or 0))
    add_ev(r['ret__tarehe'], 'sale_return', qty_in=r['idadi'],
           code=r['ret__code'], duka=r['sa_list__produ__Interprise_id'], dukaN=r['sa_list__produ__Interprise__name'],
           by=_perm_name_from_row(r, 'ret__By__'), by_kind='staff')

  for r in sale_rows:
    extra_ret = Decimal(str(r.get('returned') or 0)) - sa_ret_by_line.get(r['id'], Decimal('0'))
    if extra_ret > 0:
      by, by_kind = _sale_actor(r)
      add_ev(
        r['event_at'], 'sale_return', qty_in=extra_ret,
        code=r['mauzo__code'],
        duka=r['produ__Interprise_id'], dukaN=r['produ__Interprise__name'],
        by=by, by_kind=by_kind or 'waiter',
        _ord=1,
      )

  for r in tr_rows:
    dest = r.get('kwenda__receive__Interprise__name') or ''
    add_ev(r['kwenda__receive__transfer__tarehe'], 'transfer_out', qty_out=r['kwenda__qty'],
           code=r['kwenda__receive__transfer__code'],
           note=(('→ ' + dest) if dest else ''),
           duka=r['toka__Interprise_id'], dukaN=r['toka__Interprise__name'],
           by=_perm_name_from_row(r, 'kwenda__receive__transfer__By__'), by_kind='staff')

  for r in prn_rows:
    add_ev(r['ret__tarehe'], 'pu_return', qty_out=r['idadi'],
           code=r['ret__code'], duka=r['pu_list__Interprise_id'], dukaN=r['pu_list__Interprise__name'],
           by=_perm_name_from_row(r, 'ret__By__'), by_kind='staff')

  events.sort(key=lambda e: (e['tarehe'] or '', e.get('_ord', 0), e.get('_in', 1), e.get('code') or ''))

  born_in_period = set()
  if item_ids:
    for r in pu_rows:
      born_in_period.add(r['id'])
    for r in pr_rows:
      born_in_period.add(r['id'])
    for r in rc_rows:
      born_in_period.add(r['id'])

  open_qty = Decimal('0')
  close_qty = Decimal('0')
  for row in items:
    origin = _lot_origin(row)
    iid = row['id']
    cur = Decimal(str(row['idadi'] or 0))
    born_at_or_after_open = iid in born_in_period or (
      origin is not None and not _dt_lt(origin, tf)
    )
    if not born_at_or_after_open:
      open_qty += cur + delta_open.get(iid, Decimal('0'))
    born_after_close = origin is not None and _dt_gt(origin, tt)
    if not born_after_close:
      close_qty += cur + delta_close.get(iid, Decimal('0'))

  qty_in = sum((Decimal(str(e['qty_in'] or 0)) for e in events), Decimal('0'))
  qty_out = sum((Decimal(str(e['qty_out'] or 0)) for e in events), Decimal('0'))

  running = open_qty
  for ev in events:
    running += Decimal(str(ev['qty_in'] or 0)) - Decimal(str(ev['qty_out'] or 0))
    ev['balance'] = _qtyf(running)
    ev.pop('_in', None)
    ev.pop('_ord', None)

  info = bidhaa_stoku.objects.filter(bidhaa_id=bidhaa_id, Interprise__in=br).select_related('bidhaa', 'bidhaa__bidhaa_aina').first()
  name = ''
  unit = ''
  namba = ''
  aina = ''
  img = ''
  if info and info.bidhaa:
    name = info.bidhaa.bidhaa_jina or ''
    unit = info.bidhaa.vipimo or ''
    namba = info.bidhaa.namba or ''
    aina = info.bidhaa.bidhaa_aina.aina if info.bidhaa.bidhaa_aina else ''
  for im in picha_bidhaa.objects.filter(bidhaa_id=bidhaa_id).select_related('picha')[:1]:
    try:
      if im.picha and im.picha.picha:
        img = im.picha.picha.url
    except Exception:
      img = ''

  return {
    'open_qty': _qtyf(open_qty),
    'close_qty': _qtyf(close_qty),
    'current_qty': _qtyf(current),
    'qty_in': _qtyf(qty_in),
    'qty_out': _qtyf(qty_out),
    'events': events,
    'item': {
      'id': bidhaa_id,
      'name': name,
      'unit': unit,
      'namba': namba,
      'aina': aina,
      'img': img,
    },
  }


@login_required(login_url='login')
def IncomeExpenditure(request):
  todo = todoFunct(request)
  if not todo['duka'].Interprise:
      return redirect('/userdash')
  else:  
     return render(request,'riportIncomeExpend.html',todo)  

@login_required(login_url='login')
def incoExpndData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

       

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        expend=toaCash.objects.filter(Interprise__in=br,tarehe__gte=tf).exclude(tarehe__gt=tt).annotate(duka=F('Interprise'),akauntiN=F('Akaunt__Akaunt_name'),Aamount=F('Akaunt__Amount'),kiasi=F('Amount'),dukaN=F('Interprise__name'),Na=F('by'),matumiziN=F('matumizi__matumizi__matumizi'),expenses=F('matumizi__matumizi'),bill_code=F('bill__code'),f_name=F('by__user__user__first_name'),l_name=F('by__user__user__last_name')).order_by('id')
        income = wekaCash.objects.filter(Interprise__in=br,tarehe__gte=tf).exclude(tarehe__gt=tt).annotate(duka=F('Interprise'),akauntiN=F('Akaunt__Akaunt_name'),other_service=F('huduma_nyingine__huduma'),Aamount=F('Akaunt__Amount'),kiasi=F('Amount'),Na=F('by'),serv=F('invo__service'),f_name=F('by__user__user__first_name'),invo_code=F('invo__code'),cust_jina=F('invo__customer_id__jina'),l_name=F('by__user__user__last_name')).order_by('id')
      
        # check each payment account initial amount .........................................................//

        allac = PaymentAkaunts.objects.filter(Interprise__in=br)
        NotExisting = []

        for ac in allac:
          expnd = toaCash.objects.filter(Akaunt=ac.id,tarehe__gte=tf).exclude(tarehe__gt=tt)
          incm = wekaCash.objects.filter(Akaunt=ac.id,tarehe__gte=tf).exclude(tarehe__gt=tt)

          if not (expnd.exists() or incm.exists()):
            NotExisting.append({'id':ac.id,'duka':ac.Interprise.id,'name':ac.Akaunt_name,'Amount':ac.Amount,'added':ac.addedDate})
        
    
        InitialAmoForNonExisting = []
        if len(NotExisting) > 0:
          for ac in NotExisting:  
            expnd = toaCash.objects.filter(Akaunt=ac['id'],tarehe__lt=tf) 
            incm = wekaCash.objects.filter(Akaunt=ac['id'],tarehe__lt=tf)

            amount = 0
            if expnd.exists() and incm.exists():
              
              if expnd.last().tarehe > incm.last().tarehe:
                amount = expnd.last().After
              else:
                amount = incm.last().After
            elif expnd.exists() and not incm.exists():
              amount = expnd.last().After   

            elif incm.exists() and not expnd.exists():
                amount = incm.last().After
            else:
              amount = 0
              # print({'added':ac['added'].astimezone().strftime('%Y-%m-%d %H:%M:%S%z') ,'tt':tt})
              if  ac['added'].astimezone().strftime('%Y-%m-%d %H:%M:%S%z') < tt:
                amount = ac['Amount']   

        # .astimezone()
        #  today_morning = leo.strftime('%Y-%m-%d 00:00:00%z') 


            InitialAmoForNonExisting.append({
              'ac':ac['id'],
              'name':ac['name'],
              'amount':amount,
              'duka':ac['duka']
            })




        data = {
          'expend':list(expend.values()),
          'income':list(income.values()),
          'nonExisting':InitialAmoForNonExisting,
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'income':[],
        'expend':[],
        'nonExisting':[]

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def incoExpndStock(request):
  if request.method != 'POST':
    return render(request,'pagenotFound.html',todoFunct(request))
  try:
    todo = todoFunct(request)
    duka = todo['duka']
    if not duka.Interprise:
      return JsonResponse({'success': False}, status=403)

    allowed = [duka.id]
    for b in todo['matawi']:
      allowed.append(b.Interprise.id)

    try:
      shop = int(request.POST.get('d', duka.id))
    except (TypeError, ValueError):
      shop = duka.id

    if shop == 0:
      br = allowed
    elif shop in allowed:
      br = [shop]
    else:
      br = [duka.id]

    tf = _parse_report_dt(request.POST.get('tf'))
    tt = _parse_report_dt(request.POST.get('tt'))
    if not tf or not tt:
      return JsonResponse({'success': False, 'error': 'tarehe'})

    data = stock_mali_for_period(br, tf, tt)
    data['success'] = True
    return JsonResponse(data)
  except Exception:
    return JsonResponse({'success': False})

# AMOUNT TRANSFER ................................................//
@login_required(login_url='login')
def TansferR(request):
  todo = todoFunct(request)
  duka = todo['duka']
  s = int(request.GET.get('s',0))
  br = [duka.id]
  for b in todo['matawi']:
    br.append(b.Interprise.id)
  transfer = toaCash.objects.filter(Interprise__in=br,kuhamisha=True).order_by('id')   
 
  if transfer.exists():
    todo.update({
      'last':transfer.last(),
      'first':transfer.first()
    })
  if not duka.Interprise:
      return redirect('/userdash')
  else:  
     return render(request,'riportAmountTransfer.html',todo)  

@login_required(login_url='login')
def TransferData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

       

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst = toaCash.objects.filter(Interprise__in=br,tarehe__gte=tf,kuhamisha=True).exclude(tarehe__gt=tt).annotate(duka=F('Interprise'),akauntiN=F('Akaunt__Akaunt_name'),Aamount=F('Akaunt__Amount'),kiasi=F('Amount'),dukaN=F('Interprise__name'),Na=F('by'),matumiziN=F('matumizi__matumizi__matumizi'),expenses=F('matumizi__matumizi'),bill_code=F('bill__code'),f_name=F('by__user__user__first_name'),l_name=F('by__user__user__last_name')).order_by('id')
        itms = wekaCash.objects.filter(Interprise__in=br,tarehe__gte=tf,kuhamisha=True).exclude(tarehe__gt=tt).annotate(duka=F('Interprise'),akauntiN=F('Akaunt__Akaunt_name'),Aamount=F('Akaunt__Amount'),kiasi=F('Amount'),Na=F('by'),serv=F('invo__service'),f_name=F('by__user__user__first_name'),invo_code=F('invo__code'),l_name=F('by__user__user__last_name')).order_by('id')
        data = {
          'data':list(lst.values()),
          'itms':list(itms.values()),
          
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'itms':[]

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

# STOCK STATE & TRENDS ................................................//
@login_required(login_url='login')
def StockStateR(request):
  todo = todoFunct(request)
  if not todo['duka'].Interprise:
      return redirect('/userdash')
  else:   
     return render(request,'riportStockState.html',todo)  

@login_required(login_url='login')
def StockStateData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 
        duka = todo['duka']
        br = [duka.id]
        svd = int(request.POST.get('svd',0))
        cheo = todo['cheo']

        if svd > 0:
          
          svdState = savedStockState.objects.get(pk=svd,By__user=cheo.user,By__Allow=True)

          lst = ItemsState.objects.filter(state=svdState).annotate(duka=F('sbidhaa__Interprise'),namba=F('sbidhaa__bidhaa__namba'),Bei_kuuza=F('sbidhaa__Bei_kuuza'),bidhaaN=F('sbidhaa__bidhaa__bidhaa_jina'),kipimo=F('sbidhaa__bidhaa__vipimo'),service=F('sbidhaa__service'),material=F('sbidhaa__bidhaa__material'),tha=F('sbidhaa__Bei_kununua'),Bei_kununua=F('sbidhaa__Bei_kununua'),idadi=F('sbidhaa__idadi'),uwiano=F('sbidhaa__bidhaa__idadi_jum'),aina=F('sbidhaa__bidhaa__bidhaa_aina'),kundi=F('sbidhaa__bidhaa__bidhaa_aina__mahi'),addId=F('sbidhaa__ongezwa'),addCode=F('sbidhaa__ongezwa__code'),puId=F('sbidhaa__manunuzi__manunuzi'),rudi=F('sbidhaa__manunuzi__rudi'),puCode=F('sbidhaa__manunuzi__manunuzi__code'),TransId=F('sbidhaa__uhamisho__receive'),TransCode=F('sbidhaa__uhamisho__receive__transfer__code'),uhamisho_id=F('sbidhaa__uhamisho'),produced_id=F('sbidhaa__produced'),manunuzi_id=F('sbidhaa__manunuzi'),ProdId=F('sbidhaa__produced__production'),ProdCode=F('sbidhaa__produced__production__code'),ongezwa_id=F('sbidhaa__ongezwa'),initPu=F('sbidhaa__manunuzi__idadi'),initPuDate=F('sbidhaa__manunuzi__manunuzi__tarehe'),initAddedDate=F('sbidhaa__ongezwa__date'),initTr=F('sbidhaa__uhamisho__qty'),initTrDate=F('sbidhaa__uhamisho__receive__transfer__tarehe'),initPro=F('sbidhaa__produced__qty'),initProDate=F('sbidhaa__produced__production__date'),sale=F('sbidhaa__Bei_kuuza')).order_by('-pk')
          
          sale = mauzoList.objects.filter(mauzo__tarehe__gt=svdState.date,mauzo__order=False).annotate(duka=F('produ__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
      
          transfer = transferList.objects.filter(kwenda__receive__transfer__tarehe__gt=svdState.date).annotate(duka=F('toka__Interprise'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
        
          adjst = productChangeRecord.objects.filter(adjst__date__gt=svdState.date).annotate(duka=F('prod__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
          mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
          service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
        
          pay = SaveAkauntState.objects.filter(state=svdState).annotate(duka=F('sakaunt__Interprise'),Akaunt_name=F('sakaunt__Akaunt_name'),Amount=F('kiasi'),onesha=F('sakaunt__onesha'))

          data = {
            'svd':svd,
            'svdDate':svdState.date,
            'svdDesc':svdState.maelezo,
            'data':list(lst.values()),
            'mauzo':list(sale.values()),
            'adjst':list(adjst.values()),
            'transfer':list(transfer.values()),
            'svdData':[],
            'AllSavd':[],
            'pay':list(pay.values()),
            'success':True
          }
      
          return JsonResponse(data)  
        else:
            allSaved = savedStockState.objects.filter(By__user=cheo.user,Interprise__owner=duka.owner).annotate(duka=F('Interprise'))
            svdDt1=allSaved.filter(Interprise=duka)

            svdId1 = 0
            if svdDt1.exists():
              svdId1 = svdDt1.last().id
            svdD = [{
                'duka':duka.id,
                'svd':svdId1
            }] 

            for b in todo['matawi']:
              br.append(b.Interprise.id)
              svdId = 0
              svdDt=savedStockState.objects.filter(By__user=b.user,Interprise=b.Interprise)
              if svdDt.exists():
                svdId = svdDt.last().id
              svdD.append({
                'duka':b.Interprise.id,
                'svd':svdId
              })


            lst = bidhaa_stoku.objects.filter(Q(inapacha=False)|Q(idadi__gt=0),Interprise__in=br).exclude(manunuzi__manunuzi__full_returned=True).annotate(duka=F('Interprise'),namba=F('bidhaa__namba'),bidhaaN=F('bidhaa__bidhaa_jina'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),rudi=F('manunuzi__rudi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production'),ProdCode=F('produced__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
            sale = mauzoList.objects.filter(Q(produ__inapacha=False)|Q(produ__idadi__gt=0),produ__Interprise__in=br,mauzo__service=False).annotate(duka=F('produ__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
        
            transfer = transferList.objects.filter(Q(toka__inapacha=False)|Q(toka__idadi__gt=0),toka__Interprise__in=br).annotate(duka=F('toka__Interprise'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
          
            adjst = productChangeRecord.objects.filter(Q(prod__inapacha=False)|Q(prod__idadi__gt=0),prod__Interprise__in=br).annotate(duka=F('prod__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
            mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
            service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
          
            pay = PaymentAkaunts.objects.filter(Interprise__in=br).annotate(duka=F('Interprise'))

            data = {
              'svd':svd,
              'data':list(lst.values()),
              'mauzo':list(sale.values()),
              'adjst':list(adjst.values()),
              'transfer':list(transfer.values()),
              'svdDate':'',
              'svdDesc':'',
              'AllSavd':list(allSaved.order_by('-pk').values()),
              'svdData':svdD,
              'pay':list(pay.values()),
              'success':True
            }
        
            return JsonResponse(data)  


    except:
      data = {
        'success':False,
        'data':[],
        'pay':[],
        'mauzo':[]

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def ItemTrack(request):
  todo = todoFunct(request)
  if not todo['duka'].Interprise:
    return redirect('/userdash')
  return render(request, 'riportItemTrack.html', todo)

@login_required(login_url='login')
def ItemTrackSearch(request):
  if request.method != 'POST':
    return JsonResponse({'success': False, 'items': []})
  try:
    todo = todoFunct(request)
    duka = todo['duka']
    if not duka.Interprise:
      return JsonResponse({'success': False, 'items': []})
    br = _report_branch_ids(todo, request.POST.get('d', duka.id))
    q = (request.POST.get('q') or '').strip()
    if len(q) < 1:
      return JsonResponse({'success': True, 'items': []})
    rows = bidhaa_stoku.objects.filter(
      Interprise__in=br,
    ).filter(
      Q(bidhaa__bidhaa_jina__icontains=q) | Q(bidhaa__namba__icontains=q)
    ).values('bidhaa_id', 'bidhaa__bidhaa_jina', 'bidhaa__vipimo', 'bidhaa__namba', 'bidhaa__bidhaa_aina__aina').distinct()[:40]
    seen = set()
    items = []
    bid_ids = []
    for r in rows:
      bid = r['bidhaa_id']
      if bid in seen:
        continue
      seen.add(bid)
      bid_ids.append(bid)
      name = r['bidhaa__bidhaa_jina'] or ''
      namba = r['bidhaa__namba'] or ''
      unit = r['bidhaa__vipimo'] or ''
      aina = r['bidhaa__bidhaa_aina__aina'] or ''
      label = name
      if namba:
        label = f'{name} ({namba})'
      items.append({
        'id': bid,
        'label': label,
        'name': name,
        'namba': namba,
        'unit': unit,
        'aina': aina,
        'img': '',
      })
      if len(items) >= 20:
        break
    pics = {}
    if bid_ids:
      for im in picha_bidhaa.objects.filter(bidhaa_id__in=bid_ids).select_related('picha'):
        if im.bidhaa_id in pics:
          continue
        try:
          pics[im.bidhaa_id] = im.picha.picha.url if im.picha and im.picha.picha else ''
        except Exception:
          pics[im.bidhaa_id] = ''
    for it in items:
      it['img'] = pics.get(it['id'], '') or ''
    return JsonResponse({'success': True, 'items': items})
  except Exception:
    return JsonResponse({'success': False, 'items': []})

@login_required(login_url='login')
def ItemTrackData(request):
  if request.method != 'POST':
    return render(request, 'pagenotFound.html', todoFunct(request))
  try:
    todo = todoFunct(request)
    duka = todo['duka']
    if not duka.Interprise:
      return JsonResponse({'success': False}, status=403)
    bidhaa_id = int(request.POST.get('bidhaa', 0))
    if not bidhaa_id:
      return JsonResponse({'success': False, 'error': 'bidhaa'})
    br = _report_branch_ids(todo, request.POST.get('d', duka.id))
    tf = _parse_report_dt(request.POST.get('tf'))
    tt = _parse_report_dt(request.POST.get('tt'))
    if not tf or not tt:
      return JsonResponse({'success': False, 'error': 'tarehe'})
    data = item_track_for_period(br, bidhaa_id, tf, tt)
    data['success'] = True
    return JsonResponse(data)
  except Exception:
    return JsonResponse({'success': False})

@login_required(login_url='login')
def SaveInventory(request):
    if request.method == 'POST':
      try:  
          shop = int(request.POST.get('duka'))
          desc = request.POST.get('stateDesc')
          todo = todoFunct(request)
          cheo = todo['cheo']
 
          duka = todo['duka']

          ShopState = InterprisePermissions.objects.get(user=cheo.user,Interprise=shop,Interprise__owner=duka.owner,Allow=True)
          state = savedStockState()
          state.Interprise = ShopState.Interprise
          state.maelezo = desc
          state.date = datetime.datetime.now(tz=timezone.utc)
          state.By = ShopState
          state.save()

          items = bidhaa_stoku.objects.filter(Q(inapacha=False)|Q(idadi__gt=0),Interprise=ShopState.Interprise.id) 
          color = produ_colored.objects.filter(Q(bidhaa__idadi__gt=0)|Q(bidhaa__inapacha=False),color__colored=True,Interprise=ShopState.Interprise.id)
          sizen = produ_size.objects.filter(Q(bidhaa__idadi__gt=0)|Q(bidhaa__inapacha=False),Interprise=ShopState.Interprise.id)

          akaunts = PaymentAkaunts.objects.filter(Interprise=ShopState.Interprise.id)

          # SAVE PAY ACCOUNTS .............................//
          for p in akaunts:
            saveA = SaveAkauntState()
            saveA.sakaunt = p
            saveA.kiasi = float(p.Amount)
            saveA.state = state
            saveA.save()

          # SAVE ITEMS .............................//
          for it in items:
            saveIt = ItemsState()
            saveIt.sbidhaa = it
            saveIt.sidadi = float(it.idadi)
            
            saveIt.state = state
            saveIt.save()

          # SAVE COLOR .............................//
          for c in color:
            saveC = ColorState()
            saveC.scolor = c
            saveC.sidadi = float(c.idadi)
            saveC.state = state
            saveC.save()

          # SAVE COLOR .............................//
          for s in sizen:
            saveS = SizeState()
            saveS.ssize = s
            saveS.sidadi = float(s.idadi)
            saveS.state = state
            saveS.save()

            svdData = [{
              'By_id': state.By.id,
              'Interprise_id': state.Interprise.id,
              'date':state.date,
              'duka': state.Interprise.id,
              'id': state.id,
              'maelezo': state.maelezo
            }]


          data = {
                'success':True,
                'svd':svdData,
                'msg_swa':'Hali ya sasa ya Hesabu imehifadhiwa kikamilifu',
                'msg_eng':'The inventory state Saved successfully '
          }


          return JsonResponse(data)

      except:
              data = {
                'success':False,
                'msg_swa':'Kitendo Hakikufanyika kutokana na Hitilafu',
                'msg_eng':'The action was not sucessffully Please Try again correctly'

              }
              return JsonResponse(data)
    else:
          return render(request,'pagenotFound.html',todoFunct(request))  

# @login_required(login_url='login')
def PrintStockState(request):
    try:
        todo = {}

       
        svd=request.GET.get('svd',0)
        shop = request.GET.get('entp',0)
        INV = request.GET.get('inv',0),
        react = int(request.GET.get('r',0))


        rP = ForPrintingPupose.objects.filter(pk=react,expire__gte=datetime.datetime.now(tz=timezone.utc))
        if rP.exists():
                todo = {
                      'duka':rP.last().duka,
                      'useri':rP.last().user,
                      'pent':Interprise.objects.get(owner = rP.last().user,Interprise=False),
                      'cheo':InterprisePermissions.objects.get(user = rP.last().user,Interprise = rP.last().duka)
                }
        else:    
              todo =todoFunct(request)


        duka = todo['duka']
        cheo = todo['cheo']


        permit = InterprisePermissions.objects.get(Q(Allow=True)|Q(Interprise__owner=cheo.user),user=cheo.user,Interprise=shop)

        duka = permit.Interprise      

        langSel = int(request.GET.get('lang',0))

        todo.update({
          'langSel':langSel,
          'svd':svd,
          'shop':shop,
          'duka':duka,
          'INVENTORY':INV,
          'rct':react
        })
        if not todo['duka'].Interprise:
            return redirect('/userdash')
        else: 
            return render(request,'printInventory.html',todo) 
    except:
        todo = {
          'duka':{'name':'No Shop Found'},
           'shop':0

        }

        return render(request,'printInventory.html',todo) 

@login_required(login_url='login')
def RemoveSaved(request):
  if request.method == 'POST':
    try: 
      svd = request.POST.get('id',0)
      todo = todoFunct(request)
      cheo = todo['cheo']

      svdState = savedStockState.objects.get(pk=svd,By__user=cheo.user)
      
      savedStockState.objects.filter(pk=svdState.id).delete()
      
      data={
         'success':True,
         'msg_swa':'Hali ya Hesabu Imeondolewa Kikamilifu',
        'msg_eng':'Inventory State was Removed succefully '
      }

      return JsonResponse(data)


    except:
      data = {
        'success':False,
         'msg_swa':'Kitendo Hakikufanyika kutokana na Hitilafu',
        'msg_eng':'The action was not sucessffully Please Try again correctly'

      }
      return JsonResponse(data)  
  else:
     return render(request,'pagenotFound.html',todoFunct(request)) 

# @login_required(login_url='login')
def PrintItems(request):
    if request.method == 'GET':
      try:
          save = int(request.GET.get('svd',0))
          shop = int(request.GET.get('shop',0))
          
          react = int(request.GET.get('mob',0))

          print(react)

          todo = {}   
          rP = ForPrintingPupose.objects.filter(pk=react,expire__gte=datetime.datetime.now(tz=timezone.utc))
          if rP.exists():
                  todo = {
                        'duka':rP.last().duka,
                        'useri':rP.last().user,
                        'pent':Interprise.objects.get(owner = rP.last().user,Interprise=False),
                        'cheo':InterprisePermissions.objects.get(user = rP.last().user,Interprise = rP.last().duka)
                  }
          else:    
                todo =todoFunct(request)       


          duka = todo['duka']
          cheo = todo['cheo']

          permit = InterprisePermissions.objects.get(Q(Allow=True)|Q(Interprise__owner=cheo.user),user=cheo.user,Interprise=shop)

          if save>0:
            svdState = savedStockState.objects.get(pk=save,By__user=cheo.user,By__Allow=True)

            lst = ItemsState.objects.filter(state=svdState).annotate(duka=F('sbidhaa__Interprise'),namba=F('sbidhaa__bidhaa__namba'),Bei_kuuza=F('sbidhaa__Bei_kuuza'),bidhaaN=F('sbidhaa__bidhaa__bidhaa_jina'),kipimo=F('sbidhaa__bidhaa__vipimo'),service=F('sbidhaa__service'),material=F('sbidhaa__bidhaa__material'),tha=F('sbidhaa__Bei_kununua'),Bei_kununua=F('sbidhaa__Bei_kununua'),idadi=F('sbidhaa__idadi'),uwiano=F('sbidhaa__bidhaa__idadi_jum'),aina=F('sbidhaa__bidhaa__bidhaa_aina'),kundi=F('sbidhaa__bidhaa__bidhaa_aina__mahi'),addId=F('sbidhaa__ongezwa'),addCode=F('sbidhaa__ongezwa__code'),puId=F('sbidhaa__manunuzi__manunuzi'),rudi=F('sbidhaa__manunuzi__rudi'),puCode=F('sbidhaa__manunuzi__manunuzi__code'),TransId=F('sbidhaa__uhamisho__receive'),TransCode=F('sbidhaa__uhamisho__receive__transfer__code'),uhamisho_id=F('sbidhaa__uhamisho'),produced_id=F('sbidhaa__produced'),manunuzi_id=F('sbidhaa__manunuzi'),ProdId=F('sbidhaa__produced__production'),ProdCode=F('sbidhaa__produced__production__code'),ongezwa_id=F('sbidhaa__ongezwa'),initPu=F('sbidhaa__manunuzi__idadi'),initPuDate=F('sbidhaa__manunuzi__manunuzi__tarehe'),initAddedDate=F('sbidhaa__ongezwa__date'),initTr=F('sbidhaa__uhamisho__qty'),initTrDate=F('sbidhaa__uhamisho__receive__transfer__tarehe'),initPro=F('sbidhaa__produced__qty'),initProDate=F('sbidhaa__produced__production__date'),sale=F('sbidhaa__Bei_kuuza')).order_by('-pk')
            sto_color = ColorState.objects.filter(state=svdState).annotate(color_name=F('scolor__color__color_name'),idadi=F('scolor__idadi'),color_id=F('scolor__color'),material=F('scolor__bidhaa__bidhaa__material'),service=F('scolor__bidhaa__service'),bidhaa_id=F('scolor__bidhaa'),bidhaa_a=F('scolor__bidhaa__bidhaa'),qty=F('sidadi'),color_code=F('scolor__color__color_code'))
            sto_size = SizeState.objects.filter(state=svdState).annotate(size_name=F('ssize__sized__size'),size_id=F('ssize__sized'),color_id=F('ssize__sized__color'),idadi=F('ssize__idadi'),material=F('ssize__bidhaa__bidhaa__material'),service=F('ssize__bidhaa__service'),bidhaa_id=F('ssize__bidhaa'),bidhaa_a=F('ssize__bidhaa__bidhaa'),qty=F('sidadi'))
            pay = SaveAkauntState.objects.filter(state=svdState).annotate(duka=F('sakaunt__Interprise'),Akaunt_name=F('sakaunt__Akaunt_name'),Amount=F('kiasi'),onesha=F('sakaunt__onesha'))

            data = {
                'data':list(lst.values()),
              
                'adjst':[],
              

                'puC':[],
                'puS':[],

                'prodC':[],
                'prodS':[],

                'svdDate':svdState.date,
                'svdDesc':svdState.maelezo,

                 'SVD':1,

                'adjstC':[],
                'adjstS':[],

                'PRODUXN':duka.produxn,
                'SERVICE':duka.service,
                'SALES':duka.sales,


                'StoC':list(sto_color.values()),
                'StoS':list(sto_size.values()),

                # 'saleC':list(sale_color.values()),
                # 'saleS':list(sale_size.values()),

                'pay':list(pay.values()),
                'success':True
            }
            return JsonResponse(data)
          else:

            duka = permit.Interprise

            lst = bidhaa_stoku.objects.filter(Q(inapacha=False)|Q(idadi__gt=0),Interprise=duka).exclude(manunuzi__manunuzi__full_returned=True).annotate(duka=F('Interprise'),bidhaaN=F('bidhaa__bidhaa_jina'),namba=F('bidhaa__namba'),kipimo=F('bidhaa__vipimo'),material=F('bidhaa__material'),tha=F('Bei_kununua'),uwiano=F('bidhaa__idadi_jum'),aina=F('bidhaa__bidhaa_aina'),kundi=F('bidhaa__bidhaa_aina__mahi'),addId=F('ongezwa'),addCode=F('ongezwa__code'),puId=F('manunuzi__manunuzi'),rudi=F('manunuzi__rudi'),puCode=F('manunuzi__manunuzi__code'),TransId=F('uhamisho__receive'),TransCode=F('uhamisho__receive__transfer__code'),ProdId=F('produced__production'),ProdCode=F('produced__production__code'),initPu=F('manunuzi__idadi'),initPuDate=F('manunuzi__manunuzi__tarehe'),initAddedDate=F('ongezwa__date'),initTr=F('uhamisho__qty'),initTrDate=F('uhamisho__receive__transfer__tarehe'),initPro=F('produced__qty'),initProDate=F('produced__production__date'),sale=F('Bei_kuuza')).order_by('-pk')
            # sale = mauzoList.objects.filter(Q(produ__inapacha=False)|Q(produ__idadi__gt=0),produ__Interprise=duka,mauzo__service=False).annotate(duka=F('produ__Interprise'),service=F('produ__service'),material=F('produ__bidhaa__material'),uwiano=F('produ__bidhaa__idadi_jum'),bidhaa_id=F('produ__bidhaa'),aina=F('produ__bidhaa__bidhaa_aina'),kundi=F('produ__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('produ__uhamisho'),produced_id=F('produ__produced'),tha=F('produ__Bei_kununua'),sale=F('produ__Bei_kuuza'),manunuzi_id=F('produ__manunuzi'),ongezwa_id=F('produ__ongezwa'))
        
            # transfer = transferList.objects.filter(Q(toka__inapacha=False)|Q(toka__idadi__gt=0),toka__Interprise=duka).annotate(duka=F('toka__Interprise'),service=F('toka__service'),qty=F('kwenda__qty'),material=F('toka__bidhaa__material'),uwiano=F('toka__bidhaa__idadi_jum'),aina=F('toka__bidhaa__bidhaa_aina'),tha=F('toka__Bei_kununua'),sale=F('toka__Bei_kuuza'),kundi=F('toka__bidhaa__bidhaa_aina__mahi'),uhamisho_id=F('toka__uhamisho'),produced_id=F('toka__produced'),manunuzi_id=F('toka__manunuzi'),ongezwa_id=F('toka__ongezwa'))
          
            adjst = productChangeRecord.objects.filter(Q(prod__inapacha=False)|Q(prod__idadi__gt=0),prod__Interprise=duka).annotate(duka=F('prod__Interprise'),uhamisho_id=F('prod__uhamisho'),produced_id=F('prod__produced'),manunuzi_id=F('prod__manunuzi'),ongezwa_id=F('prod__ongezwa'),sale=F('prod__Bei_kuuza'),
            mfg=F('adjst__production'),tumika=F('adjst__tumika'),expire=F('adjst__expire'),waste=F('adjst__potea'),damage=F('adjst__haribika'),Ongeza=F('adjst__Ongezwa'),register=F('adjst__registered'),tha=F('prod__Bei_kununua'),bidhaa_id=F('prod__bidhaa'),aina=F('prod__bidhaa__bidhaa_aina'),kundi=F('prod__bidhaa__bidhaa_aina__mahi'),
            service=F('prod__service'),material=F('prod__bidhaa__material'),uwiano=F('prod__bidhaa__idadi_jum'))
          
            pay = PaymentAkaunts.objects.filter(Interprise=duka).annotate(duka=F('Interprise'))

            # sale_color = sales_color.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(duka=F('bidhaa__Interprise'))
            # sale_size = sales_size.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(duka=F('bidhaa__Interprise'))

            adjC = ColorChange.objects.filter(Q(change__prod__inapacha=False)|Q(change__prod__idadi__gt=0),change__prod__Interprise=duka,color__bidhaa__ongezwa__Ongezwa=True).annotate(color_name=F('color__color__color_name'),color_code=F('color__color__color_code'),add=F('color__bidhaa__ongezwa__Ongezwa'),reg=F('color__bidhaa__ongezwa__registered'),uzalishaji=F('change__adjst__production'),bidhaa_id=F('color__bidhaa'),tumika=F('change__adjst__tumika'),Ongeza=F('change__adjst__Ongezwa'),bidhaa_a=F('color__bidhaa__bidhaa'))
            adjS = SizeChange.objects.filter(Q(color__change__prod__inapacha=False)|Q(color__change__prod__idadi__gt=0),color__change__prod__Interprise=duka).annotate(size_name=F('size__sized__size'),uzalishaji=F('color__change__adjst__production'),add=F('color__color__bidhaa__ongezwa__Ongezwa'),reg=F('color__color__bidhaa__ongezwa__registered'),bidhaa_id=F('color__color__bidhaa'),tumika=F('color__change__adjst__tumika'),Ongeza=F('color__change__adjst__Ongezwa'),bidhaa_a=F('color__color__bidhaa__bidhaa'))

            prodcolor = production_color.objects.filter(Q(color__bidhaa__inapacha=False)|Q(color__bidhaa__idadi__gt=0),color__bidhaa__Interprise=duka).annotate(color_name=F('color__color__color_name'),bidhaa_id=F('color__bidhaa'),bidhaa_a=F('color__bidhaa__bidhaa'),color_code=F('color__color__color_code')).values()
            prodSize = production_size.objects.filter(Q(size__bidhaa__inapacha=False)|Q(size__bidhaa__idadi__gt=0),size__bidhaa__Interprise=duka).annotate(size_name=F('size__sized__size'),bidhaa_id=F('size__bidhaa')).values()
          
            pucolor = purchased_color.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(color_name=F('color__color__color_name'),bidhaa_a=F('bidhaa__bidhaa'),color_code=F('color__color__color_code')).values()
            puSize = purchased_size.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(size_name=F('size__sized__size'),bidhaa_a=F('bidhaa__bidhaa')).values()

            # recvcolor = produ_colored.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate().values()
            # recvSize = produ_size.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate().values()

            sto_color = produ_colored.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(color_name=F('color__color_name'),material=F('bidhaa__bidhaa__material'),service=F('bidhaa__service'),bidhaa_a=F('bidhaa__bidhaa'),qty=F('received__qty'),color_code=F('color__color_code'))
            sto_size = produ_size.objects.filter(Q(bidhaa__inapacha=False)|Q(bidhaa__idadi__gt=0),bidhaa__Interprise=duka).annotate(size_name=F('sized__size'),material=F('bidhaa__bidhaa__material'),color_id=F('sized__color'),service=F('bidhaa__service'),bidhaa_a=F('bidhaa__bidhaa'),qty=F('received__qty'))
        

          
            data = {
              'data':list(lst.values()),
            
              'adjst':list(adjst.values()),
            

              'puC':list(pucolor),
              'puS':list(puSize),

              'prodC':list(prodcolor),
              'prodS':list(prodSize),

              'svdDate':[],
              'svdDesc':[],

              'adjstC':list(adjC.values()),
              'adjstS':list(adjS.values()),

              'SVD':0,

              'PRODUXN':duka.produxn,
              'SERVICE':duka.service,
              'SALES':duka.sales,


              'StoC':list(sto_color.values()),
              'StoS':list(sto_size.values()),

              # 'saleC':list(sale_color.values()),
              # 'saleS':list(sale_size.values()),

              'pay':list(pay.values()),
              'success':True
            }
              
            return JsonResponse(data)

      except:
        data = {
          'success':False,
          'data':[],
          'pay':[],
          'mauzo':[],
          'StoC':[],
          'StoS':[],

        }
        return JsonResponse(data)
    else:
      return render(request,'pagenotFound.html',todoFunct(request))   
# EXPIRED ITEMS REPORT................................................//

@login_required(login_url='login')
def VistorsCounter(request):
  todo = todoFunct(request)
  duka = todo['duka']
  if not duka.Interprise:
      return redirect('/userdash')
  else:   
        return render(request,'riportVistors.html',todo)  

@login_required(login_url='login')
def VistorsData(request):
  if request.method == 'POST':
    try:
        todo = todoFunct(request) 

        tf = request.POST.get('tf')
        tt = request.POST.get('tt')
        serv = int(request.POST.get('s',0))
        duka = todo['duka']
        
        br = [duka.id]

       

        for b in todo['matawi']:
          br.append(b.Interprise.id)

        lst=InterpriseVisotrs.objects.filter(Interprise__in=br,date__gte=tf).exclude(date__gt=tt).annotate(duka=F('Interprise'),tarehe=F('date'),Bidhaa=F('ItemPage__bidhaa__bidhaa_jina'),Kampuni=F('BrandPage__kampuni_jina'),Aina=F('CategoryPage__aina'),Kundi=F('GroupPage__mahitaji'))
        


        data = {
          'data':list(lst.values()),
         
          'success':True
        }
    
        return JsonResponse(data)  
    except:
      data = {
        'success':False,
        'data':[],
    

      }
      return JsonResponse(data)
  else:
     return render(request,'pagenotFound.html',todoFunct(request))

@login_required(login_url='login')
def homePageData(request):
    if request.method == 'POST':
      try:
          todo = todoFunct(request) 

          td = request.POST.get('td')
          tdd = request.POST.get('tdd')
          l7 = request.POST.get('last7')
          duka = todo['duka']
          cheo = todo['cheo']
          
          vistors=InterpriseVisotrs.objects.filter(Interprise=duka.id,date__gte=tdd).annotate(tarehe=F('date'),Bidhaa=F('ItemPage__bidhaa__bidhaa_jina'),Kampuni=F('BrandPage__kampuni_jina'),Aina=F('CategoryPage__aina'),Kundi=F('GroupPage__mahitaji'))
          adj =  stokAdjustment.objects.filter(Interprise=duka,date__gte=td)
          transfer = receive.objects.filter(Q(Interprise=duka.id)|Q(transfer__Interprise=duka.id),transfer__tarehe__gte=td).annotate(From=F('Interprise'),to=F('transfer__Interprise'))
          pay = PaymentAkaunts.objects.filter(Q(onesha=True)|Q(Interprise__owner=cheo.user.id),Interprise=duka.id)
          sale = mauzoni.objects.filter(Q(tarehe__gte=td)|Q(amount__gt=F('ilolipwa'))|Q(order=True)|Q(service=True,receved=False),Interprise=duka.id,full_returned=False)
          expend=toaCash.objects.filter(Q(kuhamisha=False)|Q(kuhamishaNje=True),Q(Akaunt__onesha=True)|Q(Akaunt__Interprise__owner=cheo.user.id),Interprise=duka.id,tarehe__gte=l7).order_by('id')
          income = wekaCash.objects.filter(Q(kuhamisha=False)|Q(kuhamishaNje=True),Q(Akaunt__onesha=True)|Q(Akaunt__Interprise__owner=cheo.user.id),Interprise=duka.id,tarehe__gte=l7).order_by('id')
          items = bidhaa_stoku.objects.filter(Q(inapacha=False)|Q(idadi__gt=0),Interprise=duka.id).annotate(material=F('bidhaa__material'),name=F('bidhaa__bidhaa_jina'))
          purchase = mauzoni.objects.filter(Q(receved=False)|Q(bill_kwa__date=date.today()),user_customer__enteprise=duka.id)

          data = {
            'success':True,
            'itms':list(items.values()),
            'adj':list(adj.values()),
            'pay':list(pay.values()),
            'transfer':list(transfer.values()),
            'sale':list(sale.values()),
            'expend':list(expend.values()),
            'income':list(income.values()),
            'vistors':list(vistors.values()),
            'duka':duka.id,
            'service':int(duka.service),
            'prodxn':int(duka.produxn),
            'sales':int(duka.sales),
            'pu':list(purchase.values())
          }

          return JsonResponse(data)


      except:
        data = {
          'success':False,
          'data':[],
      

        }
        return JsonResponse(data)
    else:
      return render(request,'pagenotFound.html',todoFunct(request))            