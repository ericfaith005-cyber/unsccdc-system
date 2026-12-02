from pathlib import Path
import shutil, re, subprocess, sys

BACKEND=Path(r'C:\Users\Dell\Desktop\UNSCCDC_BRAIN')
FLUTTER=Path(r'C:\Users\Dell\Desktop\unsccdc_global')
API=BACKEND/'api'; MODELS=API/'models.py'; VIEWS=API/'views.py'; URLS=API/'urls.py'; ADMIN=API/'admin.py'; MAIN=FLUTTER/'lib'/'main.dart'; PUB=FLUTTER/'pubspec.yaml'
for p in [BACKEND,FLUTTER,API,MODELS,VIEWS,URLS,ADMIN,MAIN,PUB]:
    if not p.exists(): raise SystemExit(f'MISSING: {p}')

backup=BACKEND/'one_pass_backups'; backup.mkdir(exist_ok=True)
for p in [MODELS,VIEWS,URLS,ADMIN,MAIN,PUB]: shutil.copy2(p,backup/(p.name+'.bak'))

# ---------- backend API ----------
svc=API/'education_market_api.py'
svc.write_text(r'''import json
from decimal import Decimal
from django.http import JsonResponse
from django.db import transaction
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from .models import EducationUploadAuthorization, EducationVideo, NationalBook, NationalBookOrder

def _body(request):
    try: return json.loads(request.body or '{}')
    except Exception: return {}

def _staff(request):
    u=getattr(request,'user',None)
    return bool(u and u.is_authenticated and (u.is_staff or u.is_superuser))

def _video(request,v):
    return {'id':v.id,'title':v.title,'description':v.description,'video':request.build_absolute_uri(v.video_file.url) if v.video_file else '',
            'thumbnail':request.build_absolute_uri(v.thumbnail.url) if v.thumbnail else '','school':v.school.name,'subject':v.subject,
            'level':v.education_level,'class_name':v.class_name,'topic':v.topic,'teacher':v.teacher_name,'category':v.category,
            'views':v.views_count,'saves':v.saves_count,'featured':v.is_featured}

def education_stream(request):
    qs=EducationVideo.objects.filter(moderation_status='APPROVED').select_related('school').order_by('-is_featured','-approved_at','-created_at')[:100]
    return JsonResponse([_video(request,x) for x in qs],safe=False)

def education_verify_code(request):
    if request.method!='POST': return JsonResponse({'detail':'POST required'},status=405)
    code=str(_body(request).get('code','')).strip().upper()
    try: a=EducationUploadAuthorization.objects.select_related('school').get(code=code)
    except EducationUploadAuthorization.DoesNotExist: return JsonResponse({'valid':False,'detail':'Invalid authorization code'},status=404)
    return JsonResponse({'valid':a.is_valid(),'school':a.school.name,'status':a.status,'expires_at':a.expires_at,'uploads_remaining':max(0,a.max_uploads-a.uploads_used)})

@csrf_exempt
def education_upload(request):
    if request.method!='POST': return JsonResponse({'detail':'POST required'},status=405)
    code=str(request.POST.get('code','')).strip().upper(); title=str(request.POST.get('title','')).strip(); video=request.FILES.get('video')
    if not code or not title or not video: return JsonResponse({'detail':'code, title and video are required'},status=400)
    try:
        with transaction.atomic():
            a=EducationUploadAuthorization.objects.select_for_update().select_related('school').get(code=code)
            if not a.is_valid(): return JsonResponse({'detail':'Authorization expired, suspended, revoked or exhausted'},status=403)
            v=EducationVideo.objects.create(school=a.school,authorization=a,title=title,description=request.POST.get('description',''),video_file=video,
                subject=request.POST.get('subject',''),education_level=request.POST.get('education_level',''),class_name=request.POST.get('class_name',''),
                topic=request.POST.get('topic',''),teacher_name=request.POST.get('teacher_name',''),category=request.POST.get('category','LESSON'))
            a.consume()
        return JsonResponse({'ok':True,'video':_video(request,v)},status=201)
    except EducationUploadAuthorization.DoesNotExist: return JsonResponse({'detail':'Invalid authorization code'},status=403)

def education_view(request,pk):
    try: v=EducationVideo.objects.get(pk=pk,moderation_status='APPROVED')
    except EducationVideo.DoesNotExist: return JsonResponse({'detail':'Video not found'},status=404)
    v.views_count+=1; v.save(update_fields=['views_count']); return JsonResponse({'ok':True,'views':v.views_count})

def education_save(request,pk):
    try: v=EducationVideo.objects.get(pk=pk,moderation_status='APPROVED')
    except EducationVideo.DoesNotExist: return JsonResponse({'detail':'Video not found'},status=404)
    v.saves_count+=1; v.save(update_fields=['saves_count']); return JsonResponse({'ok':True,'saves':v.saves_count})

@csrf_exempt
def education_moderate(request,pk):
    if not _staff(request): return JsonResponse({'detail':'Staff access required'},status=403)
    b=_body(request); status=str(b.get('status','')).upper()
    if status not in {'PENDING','APPROVED','REJECTED','SUSPENDED'}: return JsonResponse({'detail':'Invalid moderation status'},status=400)
    try: v=EducationVideo.objects.get(pk=pk)
    except EducationVideo.DoesNotExist: return JsonResponse({'detail':'Video not found'},status=404)
    v.moderation_status=status; v.moderation_reason=str(b.get('reason',''))
    if status=='APPROVED': v.approved_at=timezone.now(); v.approved_by=request.user
    v.save(); return JsonResponse({'ok':True,'video':_video(request,v)})

def book_market(request):
    qs=NationalBook.objects.filter(is_active=True).order_by('-id')
    out=[]
    for b in qs:
        out.append({'id':b.id,'title':b.title,'author':b.author,'price':float(b.price),'description':b.description,'stock':b.stock_available,
            'cover_image':request.build_absolute_uri(b.cover_image.url) if b.cover_image else '',
            'education_level':getattr(b,'education_level',''),'class_name':getattr(b,'class_name',''),'subject':getattr(b,'subject',''),
            'publisher':getattr(b,'publisher',''),'isbn':getattr(b,'isbn',''),'featured':getattr(b,'is_featured',False)})
    return JsonResponse(out,safe=False)

@csrf_exempt
def book_create_order(request):
    if request.method!='POST': return JsonResponse({'detail':'POST required'},status=405)
    b=_body(request)
    try: book_id=int(b.get('book_id')); qty=max(1,int(b.get('quantity',1)))
    except Exception: return JsonResponse({'detail':'Invalid book_id or quantity'},status=400)
    with transaction.atomic():
        try: book=NationalBook.objects.select_for_update().get(pk=book_id,is_active=True)
        except NationalBook.DoesNotExist: return JsonResponse({'detail':'Book unavailable'},status=404)
        if qty>book.stock_available: return JsonResponse({'detail':'Insufficient stock'},status=409)
        total=(book.price*qty).quantize(Decimal('0.01')); deposit=(total*Decimal('0.10')).quantize(Decimal('0.01')); balance=total-deposit
        order=NationalBookOrder.objects.create(book=book,buyer_name=str(b.get('buyer_name','')).strip(),phone=str(b.get('phone','')).strip(),location=str(b.get('location','')).strip(),quantity=qty,total_cost=total,escrow_fee=deposit)
        book.stock_available-=qty; book.save(update_fields=['stock_available'])
    return JsonResponse({'ok':True,'order_id':order.order_id,'status':order.status,'total':float(total),'deposit_10_percent':float(deposit),'balance':float(balance),'dispatch_locked':order.status!='PAID'},status=201)

@csrf_exempt
def book_deposit_confirm(request):
    if request.method!='POST': return JsonResponse({'detail':'POST required'},status=405)
    b=_body(request); oid=str(b.get('order_id','')).strip(); ref=str(b.get('reference','')).strip()
    if not oid or not ref or str(b.get('status','')).upper() not in {'PAID','SUCCESS','CONFIRMED'}: return JsonResponse({'detail':'Successful payment confirmation required'},status=400)
    try: o=NationalBookOrder.objects.get(order_id=oid)
    except NationalBookOrder.DoesNotExist: return JsonResponse({'detail':'Order not found'},status=404)
    o.status='PAID'; o.save(update_fields=['status'])
    return JsonResponse({'ok':True,'order_id':oid,'status':'PAID','total':float(o.total_cost),'deposit':float(o.escrow_fee),'balance':float(o.total_cost-o.escrow_fee),'dispatch_locked':False})

def book_order_status(request,order_id):
    try:o=NationalBookOrder.objects.get(order_id=order_id)
    except NationalBookOrder.DoesNotExist:return JsonResponse({'detail':'Order not found'},status=404)
    return JsonResponse({'order_id':o.order_id,'status':o.status,'total':float(o.total_cost),'deposit':float(o.escrow_fee),'balance':float(o.total_cost-o.escrow_fee),'dispatch_locked':o.status!='PAID' and o.status!='DISPATCHED' and o.status!='DELIVERED'})

@csrf_exempt
def book_dispatch(request,order_id):
    if not _staff(request): return JsonResponse({'detail':'Staff access required'},status=403)
    try:o=NationalBookOrder.objects.get(order_id=order_id)
    except NationalBookOrder.DoesNotExist:return JsonResponse({'detail':'Order not found'},status=404)
    if o.status!='PAID': return JsonResponse({'detail':'DISPATCH BLOCKED: 10% deposit has not been confirmed'},status=409)
    o.status='DISPATCHED'; o.save(update_fields=['status']); return JsonResponse({'ok':True,'order_id':o.order_id,'status':o.status})
''',encoding='utf-8')

# urls
u=URLS.read_text(encoding='utf-8')
if 'from .education_market_api import' not in u:
    u='from .education_market_api import education_stream, education_verify_code, education_upload, education_view, education_save, education_moderate, book_market, book_create_order, book_deposit_confirm, book_order_status, book_dispatch\n'+u
if "path('education/stream/'" not in u:
    u += "\nurlpatterns += [\n    path('education/stream/', education_stream),\n    path('education/verify-upload-code/', education_verify_code),\n    path('education/upload/', education_upload),\n    path('education/<int:pk>/view/', education_view),\n    path('education/<int:pk>/save/', education_save),\n    path('education/<int:pk>/moderate/', education_moderate),\n    path('books/market/', book_market),\n    path('books/orders/create/', book_create_order),\n    path('books/orders/<str:order_id>/', book_order_status),\n    path('books/orders/<str:order_id>/dispatch/', book_dispatch),\n    path('books/payments/deposit-confirm/', book_deposit_confirm),\n]\n"
URLS.write_text(u,encoding='utf-8')

# admin registrations if missing
ad=ADMIN.read_text(encoding='utf-8')
if 'EducationUploadAuthorizationAdmin' not in ad:
    ad += "\n@admin.register(EducationUploadAuthorization)\nclass EducationUploadAuthorizationAdmin(admin.ModelAdmin):\n    list_display=('school','code','status','expires_at','uploads_used','max_uploads')\n    list_filter=('status','school')\n    search_fields=('code','school__name')\n\n@admin.register(EducationVideo)\nclass EducationVideoAdmin(admin.ModelAdmin):\n    list_display=('title','school','subject','moderation_status','views_count','saves_count','is_featured')\n    list_filter=('moderation_status','category','education_level','is_featured')\n    search_fields=('title','topic','teacher_name','school__name')\n"
    if 'EducationUploadAuthorization' not in ad:
        m=re.search(r'from \.models import ([^\n]+)',ad)
        if m: ad=ad[:m.start(1)]+m.group(1)+', EducationUploadAuthorization, EducationVideo'+ad[m.end(1):]
ADMIN.write_text(ad,encoding='utf-8')

# flutter deps/imports
p=PUB.read_text(encoding='utf-8')
if 'file_picker:' not in p: p=p.replace('dependencies:\n','dependencies:\n  file_picker: ^8.1.7\n',1)
PUB.write_text(p,encoding='utf-8')
m=MAIN.read_text(encoding='utf-8')
if "import 'dart:convert';" not in m:m="import 'dart:convert';\n"+m
if "package:http/http.dart" not in m:m="import 'package:http/http.dart' as http;\n"+m
if "package:file_picker/file_picker.dart" not in m:m="import 'package:file_picker/file_picker.dart';\n"+m

# Replace _libraryTab and _exploreTikTokTab by brace-aware method replacement.
def replace_method(src, pattern, repl):
    x=re.search(pattern,src)
    if not x:return src,False
    start=x.start(); brace=src.find('{',x.end())
    if brace<0:return src,False
    depth=0; quote=None; esc=False
    for i in range(brace,len(src)):
        c=src[i]
        if quote:
            if esc:esc=False
            elif c=='\\':esc=True
            elif c==quote:quote=None
        else:
            if c in "'\"":quote=c
            elif c=='{':depth+=1
            elif c=='}':
                depth-=1
                if depth==0:return src[:start]+repl+src[i+1:],True
    return src,False
m,one=replace_method(m,r'\bWidget\s+_libraryTab\s*\(\s*Map<String,\s*dynamic>\?\s*d\s*\)',"  Widget _libraryTab(Map<String, dynamic>? d) => const UNSCCDCBookMarketplace();\n")
m,two=replace_method(m,r'\bWidget\s+_exploreTikTokTab\s*\(\s*\)',"  Widget _exploreTikTokTab() => const UNSCCDCEducationalStream();\n")
print('library replaced:',one,' explore replaced:',two)

widgets=r'''

class UNSCCDCEducationalStream extends StatefulWidget { const UNSCCDCEducationalStream({super.key}); @override State<UNSCCDCEducationalStream> createState()=>_UNSCCDCEducationalStreamState(); }
class _UNSCCDCEducationalStreamState extends State<UNSCCDCEducationalStream>{
  final String base=const String.fromEnvironment('API_BASE_URL',defaultValue:''); List<dynamic> items=[]; bool loading=true; String error='';
  String api(String p)=>(base.isEmpty?'':base)+p;
  @override void initState(){super.initState();load();}
  Future<void> load() async {try{final r=await http.get(Uri.parse(api('/api/education/stream/'))).timeout(const Duration(seconds:15)); if(r.statusCode==200)setState(()=>items=jsonDecode(r.body) as List);else setState(()=>error='Education stream unavailable');}catch(_){setState(()=>error='Could not connect to education stream');}finally{if(mounted)setState(()=>loading=false);}}
  Future<void> hit(int id,String action)async{try{await http.post(Uri.parse(api('/api/education/$id/$action/')));}catch(_){} }
  @override Widget build(BuildContext c){if(loading)return const Center(child:CircularProgressIndicator(color:Color(0xFFD4AF37)));if(error.isNotEmpty)return Center(child:Text(error,style:const TextStyle(color:Colors.white70)));if(items.isEmpty)return const Center(child:Text('NO APPROVED EDUCATIONAL BROADCASTS',style:TextStyle(color:Colors.white38,fontSize:10)));return PageView.builder(scrollDirection:Axis.vertical,itemCount:items.length,itemBuilder:(c,i){final v=items[i] as Map;final url='${v['video']??''}';return Stack(fit:StackFit.expand,children:[TikTokMediaItem(mediaUrl:url,title:'${v['title']??''}',school:'${v['school']??''}',desc:'${v['description']??''}',likes:(v['saves']??0) is num?(v['saves']??0) as int:0,verified:true),Positioned(left:16,right:70,bottom:22,child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text('${v['subject']??''} • ${v['level']??''}',style:const TextStyle(color:Color(0xFFD4AF37),fontSize:10,fontWeight:FontWeight.bold)),const SizedBox(height:5),Text('${v['title']??''}',maxLines:2,style:const TextStyle(color:Colors.white,fontSize:16,fontWeight:FontWeight.bold)),Text('${v['teacher']??''} • ${v['school']??''}',style:const TextStyle(color:Colors.white70,fontSize:10))])),Positioned(right:8,bottom:125,child:Column(children:[IconButton(onPressed:()=>hit(v['id'] as int,'save'),icon:const Icon(Icons.bookmark_border,color:Colors.white)),IconButton(onPressed:()=>hit(v['id'] as int,'view'),icon:const Icon(Icons.visibility_outlined,color:Colors.white))]))]);});}
}

class UNSCCDCBookMarketplace extends StatefulWidget { const UNSCCDCBookMarketplace({super.key}); @override State<UNSCCDCBookMarketplace> createState()=>_UNSCCDCBookMarketplaceState(); }
class _UNSCCDCBookMarketplaceState extends State<UNSCCDCBookMarketplace>{
  final String base=const String.fromEnvironment('API_BASE_URL',defaultValue:'');List<dynamic> books=[];bool loading=true;String error='';String api(String p)=>(base.isEmpty?'':base)+p;
  @override void initState(){super.initState();load();}
  Future<void> load()async{try{final r=await http.get(Uri.parse(api('/api/books/market/'))).timeout(const Duration(seconds:15));if(r.statusCode==200)setState(()=>books=jsonDecode(r.body) as List);else setState(()=>error='Marketplace unavailable');}catch(_){setState(()=>error='Could not connect to marketplace');}finally{if(mounted)setState(()=>loading=false);}}
  void details(Map b){int q=1;showModalBottomSheet(context:context,isScrollControlled:true,backgroundColor:const Color(0xFF000B29),builder:(c)=>StatefulBuilder(builder:(c,setM)=>Padding(padding:const EdgeInsets.all(22),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[Text('${b['title']}',style:const TextStyle(color:Colors.white,fontSize:20,fontWeight:FontWeight.bold)),Text('${b['author']??''} • ${b['publisher']??''}',style:const TextStyle(color:Colors.white54)),const SizedBox(height:15),Text('${b['description']??''}',style:const TextStyle(color:Colors.white70)),const SizedBox(height:15),Text('PRICE: UGX ${b['price']}',style:const TextStyle(color:Color(0xFFD4AF37),fontWeight:FontWeight.bold)),Text('10% DEPOSIT: UGX ${((b['price'] as num)*.1).round()}',style:const TextStyle(color:Colors.greenAccent)),Row(children:[const Text('QTY',style:TextStyle(color:Colors.white)),IconButton(onPressed:q>1?()=>setM(()=>q--):null,icon:const Icon(Icons.remove,color:Colors.white)),Text('$q',style:const TextStyle(color:Colors.white)),IconButton(onPressed:()=>setM(()=>q++),icon:const Icon(Icons.add,color:Colors.white))]),ElevatedButton(onPressed:()=>place(b,q),style:ElevatedButton.styleFrom(backgroundColor:const Color(0xFFD4AF37),minimumSize:const Size(double.infinity,52)),child:const Text('CREATE ORDER • 10% DEPOSIT',style:TextStyle(color:Colors.black,fontWeight:FontWeight.bold))]))));}
  Future<void> place(Map b,int q)async{Navigator.pop(context);try{final r=await http.post(Uri.parse(api('/api/books/orders/create/')),headers:{'Content-Type':'application/json'},body:jsonEncode({'book_id':b['id'],'quantity':q,'buyer_name':'App Buyer','phone':'','location':''}));final x=jsonDecode(r.body);if(!mounted)return;ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(r.statusCode==201?'ORDER ${x['order_id']} • 10% DEPOSIT UGX ${x['deposit_10_percent']} • BALANCE UGX ${x['balance']}':'${x['detail']??'ORDER FAILED'}')));}catch(_){if(mounted)ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('ORDER CONNECTION FAILED')));}}
  @override Widget build(BuildContext c){if(loading)return const Center(child:CircularProgressIndicator(color:Color(0xFFD4AF37)));if(error.isNotEmpty)return Center(child:Text(error,style:const TextStyle(color:Colors.white70)));return RefreshIndicator(onRefresh:load,child:GridView.builder(padding:const EdgeInsets.all(12),gridDelegate:const SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount:2,crossAxisSpacing:10,mainAxisSpacing:10,childAspectRatio:.68),itemCount:books.length,itemBuilder:(c,i){final b=books[i] as Map;return GestureDetector(onTap:()=>details(b),child:Container(decoration:BoxDecoration(color:const Color(0xFF101A36),borderRadius:BorderRadius.circular(18),border:Border.all(color:Colors.white10)),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Expanded(child:(b['cover_image']??'').toString().isNotEmpty?ClipRRect(borderRadius:const BorderRadius.vertical(top:Radius.circular(18)),child:Image.network(b['cover_image'],fit:BoxFit.cover,width:double.infinity,errorBuilder:(_,__,___)=>const Center(child:Icon(Icons.menu_book,color:Colors.white38,size:50)))):const Expanded(child:Center(child:Icon(Icons.menu_book,color:Colors.white38,size:50)))),Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text('${b['title']}',maxLines:2,style:const TextStyle(color:Colors.white,fontSize:11,fontWeight:FontWeight.bold)),Text('UGX ${b['price']}',style:const TextStyle(color:Color(0xFFD4AF37),fontWeight:FontWeight.bold)),const Text('10% deposit required',style:TextStyle(color:Colors.greenAccent,fontSize:8))]))]));}));}
}
'''
if 'class UNSCCDCEducationalStream extends StatefulWidget' not in m:m+=widgets
MAIN.write_text(m,encoding='utf-8')

# checks
subprocess.run([sys.executable,'manage.py','makemigrations'],cwd=BACKEND,check=True)
subprocess.run([sys.executable,'manage.py','migrate'],cwd=BACKEND,check=True)
subprocess.run([sys.executable,'manage.py','check'],cwd=BACKEND,check=True)
subprocess.run(['flutter','pub','get'],cwd=FLUTTER,check=True)
subprocess.run(['dart','format','lib/main.dart'],cwd=FLUTTER,check=True)
print('\nONE-PASS BUILD COMPLETE')
print('Backups:',backup)
print('Backend:',BACKEND)
print('Flutter:',FLUTTER)
print('NOTE: deposit-confirm is a backend confirmation endpoint; connect your real payment provider/webhook before real-money use.')
