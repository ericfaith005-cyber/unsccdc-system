import json 
from django.contrib import admin
from datetime import timedelta
from django.db.models import Sum
from django.http import HttpResponse
from django.utils import timezone
from django.utils.safestring import mark_safe
from django.db.models import Sum, Avg, F 
from django.db.models import Sum, Avg, Count
from django.db import connection 
from datetime import timedelta
from .models import *
from .models import SovereignRegistry


def dossier_button(obj):
    # 💎 THE MASTER URL: Points to the Brain's PDF generator
    # We use '/api/' because that is the gateway to the logic
    url = f"/api/staff-dossier/{obj.staff_id}/"
    
    return mark_safe(f'''
        <a href="{url}" 
           target="_blank" 
           style="background-color: #002366; 
                  color: white; 
                  padding: 8px 15px; 
                  border-radius: 8px; 
                  font-weight: bold; 
                  text-decoration: none;
                  border: 1px solid #D4AF37;">
           📂 OPEN DOSSIER
        </a>
    ''')
dossier_button.short_description = 'HR Archive'


from django.contrib import admin
from django.utils.safestring import mark_safe
from .models import Staff

@admin.register(Staff)
class StaffAdmin(admin.ModelAdmin):
    # 💎 1. FIXED: Added quotes and matched method names
    list_display = ('full_name_styled', 'role_badge', 'school', 'display_subjects', 'staff_id', 'secure_pin_box', 'reset_pin_btn', 'dossier_button_link')
    search_fields = ('full_name', 'staff_id', 'tin_number')
    
    # 💎 2. FIXED: Combined into one and used the correct name 'passport_photo'
    readonly_fields = ('staff_id', 'secure_pin', 'logo_preview')
    
    list_filter = ('role', 'school', 'subjects')
    filter_horizontal = ('subjects',) 

    # 💎 3. FIXED: Changed 'designation' to 'role' to use your dropdown choices
    fieldsets = (
        ('👤 CORE IDENTITY', {
            'fields': ('full_name', 'role', 'school', 'staff_id', 'subjects', 'logo_preview')
        }),
        ('📂 OFFICIAL DOCUMENTATION', {
            'description': "Legal bio-metrics and career documents",
            'classes': ('collapse',), 
            'fields': ('passport_photo', 'national_id_copy', 'cv_pdf')
        }),
        ('🏛️ GOVT COMPLIANCE', {
            'description': "URA Tax and NSSF Regulatory info",
            'fields': ('tin_number', 'nssf_number')
        }),
        ('📞 CONTACT & SECURITY', {
            'fields': ('phone', 'momo_number', 'secure_pin', 'next_of_kin', 'next_of_kin_phone')
        }),
    )
    

    def dossier_button_link(self, obj):
        if obj.staff_id:
            return mark_safe(f'<a href="/api/staff-dossier/{obj.staff_id}/" target="_blank" style="background-color: #002366; color: white; padding: 5px 10px; border-radius: 5px; font-weight: bold; text-decoration: none;">Download Dossier</a>')
        return "N/A"
    dossier_button_link.short_description = 'HR Archive'

    def full_name_styled(self, obj):
        return mark_safe(f'<b style="color: #D4AF37;">{obj.full_name.upper() if obj.full_name else "NEW STAFF"}</b>')
    full_name_styled.short_description = "Staff Name"

    def role_badge(self, obj):
        colors = {'TEACHER': '#3498db', 'BURSAR': '#2ecc71', 'HEADTEACHER': '#e74c3c', 'DIRECTOR': '#9b59b6'}
        color = colors.get(obj.role, '#7f8c8d')
        return mark_safe(f'<span style="background:{color}; color:white; padding:3px 10px; border-radius:12px; font-size:10px; font-weight:bold;">{obj.role}</span>')
    role_badge.short_description = "Position"

    def secure_pin_box(self, obj):
        return mark_safe(f'<code style="background:#222; color:#00ff00; padding:5px; border-radius:5px; font-weight:bold;">{obj.secure_pin}</code>')
    secure_pin_box.short_description = "Current PIN"

    def display_subjects(self, obj):
        if obj.pk:
            subs = obj.subjects.all()
            return ", ".join([s.name for s in subs]) if subs.exists() else "None"
        return "Saving..."

    def logo_preview(self, obj):
        # 💎 FIXED: Pointed to the correct field name
        if obj.passport_photo:
            return mark_safe(f'<img src="{obj.passport_photo.url}" width="100" style="border-radius:10px;"/>')
        return "No Photo"

    def reset_pin_btn(self, obj):
        if obj.pk:
            url = f"/api/staff/reset-pin/{obj.id}/"
            return mark_safe(f'<a href="{url}" style="background:#444; color:white; padding:5px 8px; border-radius:5px; text-decoration:none; font-size:10px;">🔄 RESET PIN</a>')
        return "N/A"
    reset_pin_btn.short_description = "Action"

def photo_thumbnail(self, obj):
    if obj.photo:
        return mark_safe(f'<img src="{obj.photo.url}" width="45" height="45" style="border-radius:50%; border: 2px solid #D4AF37;" />')
    
    # 💎 THE Hub Hub Hub Hub Hub FLAG FALLBACK
    return mark_safe('<img src="https://i.giphy.com/media/v1.Y2lkPTc5MGI3NjExM3R6eHh6eHh6eHh6eHh6eHh6eHh6eHh6eHh6eHh6eHh6eHh6JmVwPXYxX2ludGVybmFsX2dpZl9ieV9pZCZjdD1n/3o7TKMGpxx6D8YvE4M/giphy.gif" width="45" height="45" style="border-radius:50%; border: 2px solid #D4AF37;" />')


class SubjectAdmin(admin.ModelAdmin):
    # 💎 THE VIEW: Clean and Scannable
    list_display = ('name', 'level', 'code', 'is_core')
    list_filter = ('level', 'is_core')
    search_fields = ('name', 'code')
    ordering = ('level', 'name')

    def colored_category(self, obj):
        # 🎨 Advanced UI: Colors for different categories
        colors = {
            'CORE': '#002366', # Navy
            'VOCATIONAL': '#D4AF37', # Gold
            'ELECTIVE': '#008080', # Teal
        }
        color = colors.get(obj.category, '#666')
        return mark_safe(f'<b style="color:{color};">{obj.category}</b>')
    
    colored_category.short_description = "Classification"

    # 🚀 THE MASTER ACTIONS: Populate UNEB/NCDC Curriculum automatically
    actions = ['generate_uce_defaults', 'generate_ple_defaults']

    @admin.action(description="⚡ GENERATE UCE STANDARD (O-Level)")
    def generate_uce_defaults(self, request, queryset):
        core = ['English Language', 'Mathematics', 'Biology', 'Chemistry', 'Physics', 'Geography', 'History']
        for sub in core:
            Subject.objects.get_or_create(name=sub, level='UCE', is_core=True)
        self.message_user(request, "O-Level Registry Synced with National Standards! 📜")

    @admin.action(description="⚡ GENERATE PLE STANDARD (Primary)")
    def generate_ple_defaults(self, request, queryset):
        core = ['English', 'Mathematics', 'Social Studies', 'Integrated Science']
        for sub in core:
            Subject.objects.get_or_create(name=sub, level='PLE', is_core=True)
        self.message_user(request, "Primary Registry Synced with National Standards! 🎓")

class SchoolIsolatedAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        
        # 🛡️ THE Hub Hub Hub Hub Hub USER PROFILE SHIELD
        try:
            return qs.filter(school=request.user.profile.school)
        except:
            return qs.none() # Hide everything if profile is missing
        
admin.site.site_header = "UNSCCDC NATIONAL HUB - COMMAND CENTER"

class ImperialAdminSite(admin.AdminSite):
    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        # We manually set these to zero so the system doesn't look at the database yet
        extra_context['enterprise_stats'] = {
            'enrollment': "0", 'attendance': "0%", 'collection': "0%", 'milestone': "Registry Offline"
        }
        return super().index(request, extra_context)

admin.site = ImperialAdminSite()

# --- 📊 1. ACADEMIC RESULTS --
@admin.register(AcademicResult)
class AcademicResultAdmin(admin.ModelAdmin):
    list_display = ('student_name', 'subject', 'aoi_1', 'mid_term', 'eot_score', 'project_work')
    def student_name(self, obj): return obj.student.full_name

class MarksInline(admin.TabularInline):
    model = AcademicResult
    # 💎 THE POWER GRID: All assessment fields in one horizontal row!
    fields = ('subject', 'aoi_1', 'aoi_2', 'mid_term', 'aoi_3', 'aoi_4', 'project_work', 'eot_score', 'grade')
    extra = 1 # Shows one empty row for new subjects
    classes = ['collapse'] # Keeps it neat

# --- ⚡ 1. THE BULK DOWNLOAD TOOL ---
@admin.action(description='⚡ DOWNLOAD NATIONAL REPORTS (PDF)')
def export_as_pdf(modeladmin, request, queryset):
    from django.shortcuts import redirect
    if queryset.count() == 1:
        student = queryset.first()
        return redirect(f'/api/download-report/{student.account_number}/')
    else:
        from django.contrib import messages
        modeladmin.message_user(request, "Select one student for instant download.", level='ERROR')

def download_button(obj):
    return mark_safe(f'<a href="/api/download-report/{obj.account_number}/" target="_blank" style="background-color: #D4AF37; color: black; padding: 5px 10px; border-radius: 8px; font-weight: bold; text-decoration: none;">Download PDF</a>')

class MarksInline(admin.TabularInline):
    model = AcademicResult
    # 💎 THE MATRIX LOGIC: Shows all 7 assessment fields in a horizontal line
    fields = ('subject', 'aoi_1', 'aoi_2', 'mid_term', 'aoi_3', 'aoi_4', 'project_work', 'eot_score', 'grade')
    extra = 0 # Don't show empty rows by default
    classes = ['collapse'] # Only show when clicking 'Show'



class AcademicResultsHubAdmin(admin.ModelAdmin):
    # 💎 1. THE VIEW: Match these names EXACTLY with the methods below
    list_display = (
        'full_name', 
        'account_number', 
        'school', 
        'current_class', 
        'national_standing', 
        'download_pdf'  # 👈 This name must match the function below!
    )
    
    inlines = [MarksInline]
    search_fields = ('full_name', 'account_number')
    list_filter = ('school', 'current_class')

    # 💎 2. THE MISSING METHOD: Physically drawing the button
    def download_pdf(self, obj):
        # This points to the National PDF Engine we built in views.py
        url = f"/api/download-report/{obj.account_number}/"
        return mark_safe(f'''
            <a href="{url}" target="_blank" 
               style="background:#D4AF37; color:#000; padding:6px 12px; border-radius:8px; font-weight:900; text-decoration:none; font-size:10px; border: 1px solid #000; display: inline-block;">
               📥 DOWNLOAD REPORT
            </a>
        ''')
    
    download_pdf.short_description = "National Record"

    # Ensure your national_standing method is also inside this class
    def national_standing(self, obj):
        c = str(obj.current_class).upper()
        if 'S.5' in c or 'S.6' in c:
            return mark_safe('<b style="color:#00ff00;">A-LEVEL COMBO</b>')
        return mark_safe(f'<span style="color:#aaa;">{c} Registry</span>')
    
    national_standing.short_description = "Status"

class NationalLedgerAdmin(SchoolIsolatedAdmin):
    # 💎 THE VIEW: Every name in this list MUST be a method or a model field
    list_display = (
        'txn_id_display', 
        'school', 
        'child_name', 
        'category', 
        'amount_paid', 
        'timestamp'
    )
    
    # 🛡️ THE AUDIT LOCK (Makes it uneditable)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    
    # --- 🧮 LIVE ALIGNMENT METHODS ---

    def txn_id_display(self, obj):
        # 💎 THE KEY FIX: We check multiple possible names (transaction_id or receipt_number)
        # to ensure the error never returns!
        val = getattr(obj, 'transaction_id', None) or getattr(obj, 'receipt_number', None) or str(obj.id)
        return mark_safe(f'<b style="color:#D4AF37; font-family:monospace;">{val}</b>')
    txn_id_display.short_description = "Transaction ID"

    def child_name(self, obj):
        # Pulls the student name from the linked student record
        return obj.student.full_name.upper() if obj.student else "National Deposit"
    child_name.short_description = "Student"

    # Ensure this matches your model field (amount_paid)
    def amount_paid_display(self, obj):
        return f"UGX {obj.amount_paid:,.0f}"

@admin.register(CommissionAnalytics)
class CommissionAnalyticsAdmin(SchoolIsolatedAdmin):
    list_display = ('name', 'district', 'total_revenue', 'my_commission')
    def total_revenue(self, obj):
        rev = Transaction.objects.filter(school=obj).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
        return f"UGX {rev:,}"
    def my_commission(self, obj):
        com = Transaction.objects.filter(school=obj).aggregate(Sum('system_tax'))['system_tax__sum'] or 0
        return f"UGX {com:,}"
    def changelist_view(self, request, extra_context=None):
        now = timezone.now(); today = now.date(); all_txns = Transaction.objects.all()
        extra_context = extra_context or {}
        extra_context['daily_comm'] = all_txns.filter(timestamp__date=today).aggregate(Sum('system_tax'))['system_tax__sum'] or 0
        extra_context['annual_comm'] = all_txns.filter(timestamp__date__year=today.year).aggregate(Sum('system_tax'))['system_tax__sum'] or 0
        return super().changelist_view(request, extra_context=extra_context)
    def has_add_permission(self, request): return False
    # --- ⚔️ THE TREASURY LOCKS: NO ONE CAN TOUCH YOUR MONEY ⚔️ ---
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False


@admin.register(AttendanceHub)
class AttendanceHubAdmin(SchoolIsolatedAdmin):
    list_display = ('student', 'get_class', 'get_stream', 'date', 'status', 'remarks')
    list_filter = ('date', 'status', 'student__school', 'student__current_class')
    search_fields = ('student__full_name', 'student__account_number')
    
    # 💎 THE POWER FEATURE: Teachers can mark 'Present/Absent' with one click here!
    list_editable = ('status', 'remarks') 
    
    def get_class(self, obj): return obj.student.current_class
    def get_stream(self, obj): return obj.student.stream
    get_class.short_description = "Class"
    get_stream.short_description = "Stream"


class FeesTrackerAdmin(admin.ModelAdmin):
    # 💎 THE VIEW: Scannable Financial Columns
    # We ensure every name here matches a method defined below
    list_display = (
        'student', 
        'total_invoiced', 
        'total_paid', 
        'remaining_balance', 
        'payment_percentage'
    )
    
    list_filter = ('student__school', 'student__current_class')
    search_fields = ('student__full_name', 'student__account_number')
    
    # 🛡️ THE AUDIT LOCK
    readonly_fields = ('remaining_balance', 'payment_percentage')

    # --- 🧮 LIVE FINANCIAL MATH ENGINES ---

    def total_invoiced(self, obj):
        # Format the Fees Due with UGX and commas
        return f"UGX {obj.total_fees_due:,.0f}"
    total_invoiced.short_description = "Invoiced"

    def total_paid(self, obj):
        # 💎 THE KEY FIX: Physically defining the 'total_paid' column
        # Using 'total_fees_paid' from your model
        return f"UGX {obj.total_fees_paid:,.0f}"
    total_paid.short_description = "Total Paid"

    def remaining_balance(self, obj):
        # Calculates the debt in real-time
        balance = obj.total_fees_due - obj.total_fees_paid
        color = "#D90000" if balance > 0 else "#00ff00"
        return mark_safe(f'<b style="color:{color};">UGX {balance:,.0f}</b>')
    remaining_balance.short_description = "Balance"

    def payment_percentage(self, obj):
        # Calculates the progress of the parent's payment
        if obj.total_fees_due > 0:
            percent = (obj.total_fees_paid / obj.total_fees_due) * 100
            return f"{percent:.1f}%"
        return "0%"
    payment_percentage.short_description = "Progress"
admin.site.register(FeesTracker, FeesTrackerAdmin)


@admin.register(SchoolPost)
class SchoolPostAdmin(SchoolIsolatedAdmin):
    list_display = ('title', 'school', 'likes_count', 'date')
    search_fields = ('title', 'description', 'school__name')

# --- 🏛️ 5. OTHER REGISTRIES ---
admin.site.register(AcademicResultsCenter, AcademicResultsHubAdmin)
admin.site.register(NationalLedger, NationalLedgerAdmin)
admin.site.register(Staff, StaffAdmin)
admin.site.register(Subject, SubjectAdmin) 

class StudentInline(admin.TabularInline):
    model = Student
    extra = 0  # No empty rows
    fields = ('full_name', 'current_class', 'payment_code')
    readonly_fields = ('full_name', 'current_class', 'payment_code')
    verbose_name = "Linked Student"
    verbose_name_plural = "Registered Children in Registry"

@admin.register(Parent)
class ParentAdmin(admin.ModelAdmin):
    # 📊 THE Hub Hub Hub Hub Hub TABLE COLUMNS
    list_display = ('full_name_styled', 'phone_number', 'secure_pin_styled', 'display_children')
    
    # 💎 THE MAGIC LINK: This pulls the Inline we defined above into the page
    inlines = [StudentInline] 
    
    search_fields = ('full_name', 'phone_number')

    # --- 🎨 PRESTIGE STYLING METHODS ---

    def full_name_styled(self, obj):
        if obj.full_name:
            return mark_safe(f'<b style="color: #D4AF37; font-size: 13px;">{obj.full_name.upper()}</b>')
        return "NO NAME"
    full_name_styled.short_description = "Parent Name"

    def secure_pin_styled(self, obj):
        val = obj.secure_pin if obj.secure_pin else "----"
        return mark_safe(f'<code style="background: #222; color: #00ff00; padding: 3px 8px; border-radius: 5px;">{val}</code>')
    secure_pin_styled.short_description = "Access PIN"

    def display_children(self, obj):
        # 🔗 This reaches through the 'related_name' in models.py
        try:
            # We try 'students' (the related_name we set in the surgery)
            children = obj.students.all()
            if children:
                html = ""
                for s in children:
                    html += f'<span style="background: #002366; color: white; padding: 2px 8px; border-radius: 10px; margin-right: 5px; font-size: 10px;">{s.full_name.upper()}</span>'
                return mark_safe(html)
            return mark_safe('<b style="color:red;">❌ NO LINKED STUDENT</b>')
        except:
            return "Syncing..."
    
    display_children.short_description = "Registered Children"

admin.site.register([ 
    Parent,
    Student, 
    AcademicResult,
    AttendanceHub,
    StaffPayroll,
    SchoolPost, 
    User,
    NationalTopPerformer, 
    BioAndCareer, 
    SovereignProfessionalInsights,
    CommissionAnalytics
    ])

class SchoolAdmin(admin.ModelAdmin):
    list_display = ('name', 'school_code', 'district', 'is_verified_badge')
    list_filter = ('is_verified', 'sector', 'district')
    search_fields = ('name', 'school_code')

    # 💎 THE Hub Hub Hub Hub Hub CONSOLIDATED READONLY LIST
    # This MUST contain every method used in fieldsets below!
    readonly_fields = (
        'logo_preview', 
        'signature_preview', 
        'total_revenue_collected', 
        'total_commission_earned'
    )

    fieldsets = (
        ('🏢 INSTITUTIONAL PROFILE', {
            'fields': (
                'logo',
                'logo_preview',
                'name',
                'director',
                'address',
                'district',
                'school_motto',
                'sector',
                'is_international_music_school',
                'uneb_center_number',
            )
        }),
        ('📟 GATEWAY INSTRUCTIONS', {
            'fields': ('ussd_instructions',)
        }),
        ('🔒 SECURITY API', {
            'fields': ('school_code', 'api_password', 'total_revenue_collected', 'total_commission_earned')
        }),
        ('✍️ NATIONAL AUTHORIZATION', {
            'fields': ('keb_logo', 'chairman_signature', 'signature_preview')
        }),
    )

    def is_verified_badge(self, obj):
        if obj.is_verified:
            return mark_safe('<b style="color: #00ff00; font-size: 10px;">✅ APPROVED</b>')
        return mark_safe('<b style="color: #ff9900; font-size: 10px;">⏳ PENDING</b>')
    is_verified_badge.short_description = "Status"

    def logo_preview(self, obj):
        if obj.logo:
            return mark_safe(f'<img src="{obj.logo.url}" width="80" style="border-radius:10px;"/>')
        return "No Logo"

    def signature_preview(self, obj):
        if obj.chairman_signature:
            return mark_safe(f'<img src="{obj.chairman_signature.url}" width="150" style="background:white; border:1px solid #ccc;"/>')
        return "No Signature"

    actions = ['approve_selected_schools']
    def approve_selected_schools(self, request, queryset):
        queryset.update(is_verified=True)
    approve_selected_schools.short_description = "👍 Approve Selected Schools"
admin.site.register(School, SchoolAdmin)

from django.utils.safestring import mark_safe

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):

    list_display = ('photo_thumbnail', 'full_name_styled', 'payment_code_styled', 'current_class', 'get_sector', 'status_badge')
    list_filter = ('school__sector', 'current_class', 'is_active')
    search_fields = ('full_name', 'account_number', 'payment_code')
    list_per_page = 25 
    
    # 🛡️ FIXED: Removed 'photo_preview' from here if it's causing issues on ADD
    readonly_fields = ('account_number',) 

    def photo_thumbnail(self, obj):
        if obj.pk and obj.photo: # 💎 The 'obj.pk' check is the LIFE SAVER
            return mark_safe(f'<img src="{obj.photo.url}" width="45" height="45" style="border-radius:50%; border: 2px solid #D4AF37; object-fit: cover;" />')
        return mark_safe('<div style="width:45px; height:45px; border-radius:50%; background:#222; display:flex; align-items:center; justify-content:center; color:#555;"><i class="fas fa-user"></i></div>')
    photo_thumbnail.short_description = "ID"

    def full_name_styled(self, obj):
        return mark_safe(f'<div style="font-weight:bold; color:#fff; font-size:14px;">{obj.full_name.upper()}</div>'
                         f'<div style="color:#555; font-size:10px;">ID: {obj.account_number}</div>')
    full_name_styled.short_description = "Student Identity"

    def payment_code_styled(self, obj):
        return mark_safe(f'<code style="background:#002366; color:#00ff00; padding:4px 10px; border-radius:5px; font-weight:bold;">{obj.payment_code}</code>')
    payment_code_styled.short_description = "National PRN"

    def status_badge(self, obj):
        if obj.is_active:
            return mark_safe('<span style="background:#006400; color:#fff; padding:3px 10px; border-radius:50px; font-size:10px; font-weight:bold;">● ACTIVE</span>')
        return mark_safe('<span style="background:#8b0000; color:#fff; padding:3px 10px; border-radius:50px; font-size:10px; font-weight:bold;">○ INACTIVE</span>')
    status_badge.short_description = "Status"

    def photo_preview(self, obj):
        if obj.photo:
            return mark_safe(f'<img src="{obj.photo.url}" width="50" style="border-radius:50%; border:2px solid #D4AF37;" />')
        return "No Photo"
    photo_preview.short_description = "Identity"

    # 💎 2. THE Hub Hub Hub Hub Hub Hub DOSSIER BUTTON
    def view_dossier_btn(self, obj):
        url = f"/api/download-dossier/{obj.account_number}/"
        return mark_safe(f'''
            <a href="{url}" target="_blank" 
               style="background:#002366; color:white; padding:6px 12px; border-radius:8px; font-weight:900; text-decoration:none; border: 1px solid #D4AF37;">
               📄 PRINT DOSSIER
            </a>
        ''')
    view_dossier_btn.short_description = "National File"

    def get_sector(self, obj):
        return obj.school.get_sector_display()
    get_sector.short_description = "Education Sector"

    def get_sector(self, obj):
        return obj.school.get_sector_display()
    get_sector.short_description = "Sector"

    # 💎 THE Hub Hub Hub Hub FIXED FIELDSETS
    fieldsets = (
        ('👤 STUDENT IDENTITY', {
            'fields': (
                'photo',
                'full_name', 
                'gender',
                'age',
                'school', 
                'current_class', 
                'stream',
                'parent_link' 
            )
        }),
        ('🎓 ACADEMIC & FINANCE', {
            # 🛡️ REMOVED THE GHOST FIELDS: 'enrollment_status' and 'academic_standing'
            'fields': ('payment_code', 'level_category', 'initial_deposit', 'is_active')
        }),
    )


def dossier_button(obj):
    # 💎 FIXED URL: Must start with /api/ to avoid 404
    url = f"/api/staff-dossier/{obj.staff_id}/"
    return mark_safe(f'<a href="{url}" target="_blank" style="background:#002366; color:#fff; padding:5px 12px; border-radius:10px; font-weight:bold; text-decoration:none;">📂 OPEN DOSSIER</a>')
    
def payslip_button(obj):
    url = f"/api/download-payslip/{obj.id}/"
    return mark_safe(f'''
        <a href="{url}" 
           target="_blank" 
           style="background-color: #D4AF37; 
                  color: black; 
                  padding: 6px 12px; 
                  border-radius: 6px; 
                  font-weight: bold; 
                  text-decoration: none;">
           📄 Download Slip
        </a>
    ''')
payslip_button.short_description = 'Finance Action'

# --- 🛰️ 1. THE ASSIGNMENT INLINE ---
class AssignmentInline(admin.TabularInline):
    model = SubjectAssignment
    extra = 1
    verbose_name = "Academic Workload"



@admin.register(StaffPayroll)
class StaffPayrollAdmin(SchoolIsolatedAdmin):
    list_display = ('staff', 'month', 'gross_salary', 'paye_tax', 'nssf_deduction', 'net_pay', 'status')
    list_filter = ('month', 'status', 'staff__school')
    
    # 💎 ADD ACTION TO DOWNLOAD SLIP
    actions = ['download_payslips']

    @admin.action(description='📄 Generate Digital Payslips')
    def download_payslips(self, request, queryset):
        # Logic to trigger PDF payslip generation
        pass


class SchoolPayLedgerAdmin(admin.ModelAdmin):
    # 💎 THE COLUMNS: Every detail you requested
    list_display = (
        'transaction_id_badge', 
        'student_name', 
        'code_number', 
        'reason_for_payment',
        'amount_paid', 
        'remaining_balance',
        'channel_badge', 
        'timestamp'
    )
    
    list_filter = ('school', 'timestamp')
    search_fields = ('receipt_number', 'student__full_name', 'student__payment_code')
    
    # 🛡️ THE SOVEREIGN LOCKDOWN (HARD-LOCK)
    # This physically removes all "Add", "Delete", and "Save" buttons
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
    
    # All fields become non-clickable "Read-Only" views
    readonly_fields = [f.name for f in SchoolPayLedger._meta.fields]

    # --- 🧮 LIVE CALCULATION METHODS ---

    def transaction_id_badge(self, obj):
        return mark_safe(f'<b style="color:#D4AF37; font-family:monospace;">{obj.receipt_number}</b>')
    transaction_id_badge.short_description = "TXN ID"

    def student_name(self, obj):
        return obj.student.full_name.upper()
    student_name.short_description = "Student Name"

    def code_number(self, obj):
        return mark_safe(f'<span style="color:#aaa;">{obj.student.payment_code}</span>')
    code_number.short_description = "Code (PRN)"

    def reason_for_payment(self, obj):
        # Dynamically extracts the reason from the bank metadata
        reason = obj.raw_data.get('narration', 'Tuition & Functional Fees')
        return reason.upper()
    reason_for_payment.short_description = "Reason"

    def amount_paid(self, obj):
        return mark_safe(f'<span style="color:#00ff00; font-weight:bold;">{obj.amount:,.0f} UGX</span>')
    amount_paid.short_description = "Paid"

    def remaining_balance(self, obj):
        # 💎 THE MATH: Finds the student's debt and subtracts what was paid
        try:
            tracker = obj.student.feestracker_set.first()
            if tracker:
                balance = tracker.total_fees_due - tracker.total_fees_paid
                color = "#D90000" if balance > 0 else "#00ff00"
                return mark_safe(f'<b style="color:{color};">{balance:,.0f} UGX</b>')
        except:
            pass
        return "0 UGX"
    remaining_balance.short_description = "Balance"

    def channel_badge(self, obj):
        channel = obj.raw_data.get('sourceChannel', 'BANK').upper()
        color = "#FCDC04" if "MTN" in channel else "#D90000"
        t_color = "#000" if "MTN" in channel else "#fff"
        return mark_safe(f'<span style="background:{color}; color:{t_color}; padding:2px 10px; border-radius:15px; font-size:9px; font-weight:900;">{channel}</span>')
    channel_badge.short_description = "Method"

    def amount_styled(self, obj):
        color = "red" if obj.is_reversed else "green"
        return mark_safe(f'<b style="color:{color};">UGX {obj.amount:,.0f}</b>')
    amount_styled.short_description = "Amount"

    def reversal_action(self, obj):
        if not obj.is_reversed:
            url = f"/api/reverse-txn/{obj.id}/"
            # 💎 JavaScript prompt to ask for the reason
            return mark_safe(f'''
                <a href="#" onclick="let r = prompt('Enter reason for reversal:'); if(r) window.location.href='{url}?reason=' + r;" 
                   style="background:#ff4444; color:white; padding:5px 10px; border-radius:5px; text-decoration:none; font-size:10px;">
                   ❌ REVERSE
                </a>
            ''')
        return mark_safe('<i style="color:grey;">Voided</i>')
    
    reversal_action.short_description = "Treasury Action"

admin.site.register(SchoolPayLedger, SchoolPayLedgerAdmin)


class FinancialCommandAdmin(admin.ModelAdmin):
    change_list_template = "admin/api/financialcommandcenter/change_list.html"
    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        
        # 🛡️ SOVEREIGN DEFAULT DATA (What to show if DB is empty)
        intel_data = {
            'total': 0, 'm': 0, 'f': 0, 'avg': '0%', 
            'trend': 'INITIALIZING', 'missing': [], 
            'solutions': ["Awaiting National Data Registry..."]
        }
        gender_stats = [0, 0]
        pay_stats = [0, 0, 100] # 100% pending

        try:
            # 💎 1. TABLE CHECK: Only run if Student table physically exists
            if 'api_student' in connection.introspection.table_names():
                txs = SchoolPayLedger.objects.all()
                
                # Safe Sums (using 'or 0' is the secret!)
                extra_context['d_total'] = txs.filter(timestamp__date=timezone.now().date()).aggregate(s=Sum('amount'))['s'] or 0
                
                # Enrollment & Gender (Attribute safe)
                intel_data['total'] = Student.objects.count()
                if hasattr(Student, 'gender'):
                    intel_data['m'] = Student.objects.filter(gender='M').count()
                    intel_data['f'] = Student.objects.filter(gender='F').count()
                    gender_stats = [intel_data['m'], intel_data['f']]

                # Performance (Avoid division by zero)
                avg_res = AcademicResult.objects.aggregate(a=Avg('eot_score'))['a']
                if avg_res:
                    intel_data['avg'] = f"{avg_res:.1f}%"

        except Exception as e:
            print(f"Build-time shield active: {e}")

        # 🚀 Inject safe data into the dashboard
        extra_context['intel'] = intel_data
        extra_context['gender_json'] = json.dumps(gender_stats)
        extra_context['pay_json'] = json.dumps(pay_stats)
        
        return super().changelist_view(request, extra_context=extra_context)

admin.site.register(FinancialCommandCenter, FinancialCommandAdmin)

# =============================================================
# 🖨️ THE NATIONAL BURSAR Hub TERMINAL (LONDON BANK STANDARD)
# =============================================================
class BursarTerminalAdmin(admin.ModelAdmin):
    change_list_template = "admin/api/bursarterminal/change_list.html"

    def changelist_view(self, request, extra_context=None):
        school = request.user.school 
        if not school: school = School.objects.first() # God-mode fallback

        today = timezone.now().date()
        # 🕵️ CRITICAL: Get only TODAY'S transactions that are NOT YET PRINTED
        txs = SchoolPayLedger.objects.filter(school=school, timestamp__date=today).order_by('-timestamp')
        
        # 🧮 Hub Hub BANK MATH
        total_today = txs.aggregate(Sum('amount'))['amount__sum'] or 0
        pending_count = txs.filter(is_printed=False).count()
        
        # 🎓 Level-Aware Class List
        if school.school_type == 'SECONDARY':
            classes = ['S.1', 'S.2', 'S.3', 'S.4', 'S.5', 'S.6']
        else:
            classes = ['P.1', 'P.2', 'P.3', 'P.4', 'P.5', 'P.6', 'P.7']

        # Count per class
        class_stats = {cls: txs.filter(student__current_class=cls).count() for cls in classes}

        extra_context = extra_context or {}
        extra_context.update({
            'title': "NATIONAL Hub TERMINAL",
            'school': school,
            'txs': txs,
            'classes': classes,
            'stats': class_stats,
            'total_today': f"{total_today:,.0f}",
            'pending_count': pending_count,
            'today_date': today.strftime("%d %B %Y"),
        })
        return super().changelist_view(request, extra_context=extra_context)

admin.site.register(BursarTerminal, BursarTerminalAdmin)

import json
from django.contrib import admin
from django.db.models import Sum, Avg, Count, F
from django.utils import timezone
from datetime import timedelta
from .models import FinancialCommandCenter, Student, Staff, SchoolPayLedger, AcademicResult

# =============================================================
# 📊 THE Hub NATIONAL WAR-ROOM (COMMAND INTELLIGENCE)
# =============================================================

@admin.register(FinancialCommandCenter)
class FinancialWarRoomAdmin(admin.ModelAdmin):
    # 💎 THE MASTER Hub LINK
    # This tells Django: "Don't show a boring table, show my High-End Dashboard!"
    change_list_template = "admin/api/financialcommandcenter/change_list.html"

    def changelist_view(self, request, extra_context=None):
        # 🛡️ 1. IDENTITY Hub
        school = getattr(request.user, 'school', None)
        today = timezone.now().date()
        yesterday = today - timedelta(days=1)
        
        extra_context = extra_context or {}

        # 💰 2. FINANCE Hub Hub (REAL-TIME CALCULATIONS)
        # Today's Cash Intake
        rev_today = SchoolPayLedger.objects.filter(timestamp__date=today).aggregate(s=Sum('amount'))['s'] or 0
        rev_yesterday = SchoolPayLedger.objects.filter(timestamp__date=yesterday).aggregate(s=Sum('amount'))['s'] or 0
        
        # Growth Logic for the Arrows ▲▼
        growth = 0
        if rev_yesterday > 0:
            growth = ((rev_today - rev_yesterday) / rev_yesterday) * 100

        # 👨‍🎓 3. ENROLLMENT Hub Hub (GENDER & CLASS)
        males = Student.objects.filter(gender='M').count()
        females = Student.objects.filter(gender='F').count()
        
        # Class Breakdown for the Bar Chart
        class_data = Student.objects.values('current_class').annotate(total=Count('id')).order_by('current_class')
        class_labels = [item['current_class'] for item in class_data]
        class_values = [item['total'] for item in class_data]

        # 🎓 4. ACADEMIC Hub Hub Hub (PERFORMANCE INDEX)
        avg_perf = AcademicResult.objects.aggregate(a=Avg('eot_score'))['a'] or 0

        # 📦 5. THE JSON DATA Hub (FOR APEXCHARTS)
        # We package this for the template to read instantly
        extra_context.update({
            'title': "NATIONAL WAR-ROOM",
            'revenue_today': f"UGX {rev_today:,.0f}",
            'revenue_growth': round(growth, 1),
            'total_students': Student.objects.count(),
            'total_staff': Staff.objects.count(),
            'avg_performance': f"{avg_perf:.1f}%",
            
            # Chart Data (Converted to JSON for JS)
            'gender_json': json.dumps([males, females]),
            'class_labels_json': json.dumps(class_labels),
            'class_values_json': json.dumps(class_values),
            'performance_trend_json': json.dumps([65, 72, 68, 74, 80, avg_perf]), # Simulating trend
        })

        return super().changelist_view(request, extra_context=extra_context)

from django.shortcuts import redirect

from .models import SovereignRegistry # 💎 Make sure you import it!

class SovereignRegistryAdmin(admin.ModelAdmin):
    # This is the "Magic Trick"
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/registry/') # 💎 Make sure this matches your URL name!

    # 🛡️ Give it a dummy field so Django doesn't complain
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False

admin.site.register(SovereignRegistry, SovereignRegistryAdmin)

from .models import OperationsHub # 💎 IMPORT IT
from django.shortcuts import redirect


class OperationsHubAdmin(admin.ModelAdmin):
    # 🎯 THE MAGIC REDIRECT
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/ops-hub/') # 💎 This opens the 12 tabs!

    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False

admin.site.register(OperationsHub, OperationsHubAdmin)

from .models import NationalDataBridge # 💎 IMPORT IT

from django.contrib import admin
from django.utils.safestring import mark_safe # 💎 CRITICAL IMPORT
from django.shortcuts import redirect


class NationalDataBridgeAdmin(admin.ModelAdmin):
    # 💎 THE Hub Hub Hub Hub Hub TYPO FIX: Separated into two real fields
    list_display = ('school', 'timestamp', 'is_processed', 'open_bridge')
    list_filter = ('is_processed', 'school')

    def open_bridge(self, obj):
        # 🔗 Opens the high-definition preview we built
        return mark_safe(f'<a href="/api/bridge-preview/{obj.id}/" style="background:#D4AF37; color:black; padding:5px 10px; border-radius:8px; font-weight:900; text-decoration:none;">⚡ VIEW & SYNC</a>')
    open_bridge.short_description = "National Action"
    
admin.site.register(NationalDataBridge, NationalDataBridgeAdmin)

from .models import FeesReminder

class FeesReminderAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'current_class', 'get_balance', 'print_reminder_btn')
    list_filter = ('current_class', 'school')
    search_fields = ('full_name', 'payment_code')

    def get_balance(self, obj):
        return f"UGX {obj.fees_tracker.fees_balance:,.0f}"
    get_balance.short_description = "Outstanding Balance"

    def print_reminder_btn(self, obj):
        url = f"/api/print-fees-reminder/{obj.account_number}/"
        return mark_safe(f'<a href="{url}" style="background:#002366; color:white; padding:5px 10px; border-radius:5px; text-decoration:none;">🖨️ PRINT REMINDER</a>')
    print_reminder_btn.short_description = "Action"

admin.site.register(FeesReminder, FeesReminderAdmin)


class SovereignParentRegistryAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/parents/')

admin.site.register(SovereignParentRegistry, SovereignParentRegistryAdmin)

from .models import PayrollCommand

@admin.register(PayrollCommand)
class PayrollCommandAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/payroll-hub/')

@admin.register(KEBMockResult)
class KEBMockAdmin(admin.ModelAdmin):
    list_display = ('student', 'subject', 'grade', 'points')
    list_filter = ('student__school', 'subject')

@admin.register(KEBMockPortal)
class KEBMockPortalAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/registry/') # Use the registry explorer to pick students

@admin.register(NationalBook)
class NationalBookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'price', 'stock_available', 'is_active')
    search_fields = ('title', 'author')

@admin.register(NationalBookOrder)
class NationalBookOrderAdmin(admin.ModelAdmin):
    list_display = ('order_id', 'book', 'buyer_name', 'phone', 'total_cost', 'status_badge')
    list_filter = ('status', 'timestamp')
    
    def status_badge(self, obj):
        colors = {'PENDING': 'red', 'PAID': 'orange', 'DELIVERED': 'green'}
        return mark_safe(f'<b style="color:{colors.get(obj.status, "white")};">{obj.status}</b>')
    status_badge.short_description = "Delivery Status"

@admin.register(DataExchangeProxy)
class DataExchangeProxyAdmin(admin.ModelAdmin):
    def changelist_view(self, request, extra_context=None):
        return redirect('/api/exchange-center/')
# Classroom 2.0 admin registrations
from . import classroom_admin

@admin.register(EducationUploadAuthorization)
class EducationUploadAuthorizationAdmin(admin.ModelAdmin):
    list_display = ('school', 'code', 'status', 'expires_at', 'uploads_used', 'max_uploads', 'created_at', 'last_used_at')
    list_filter = ('status', 'school')
    search_fields = ('code', 'school__name', 'notes')
    actions = ('reset_selected_upload_codes',)

    @admin.action(description='Reset selected codes (replace code and restore one upload)')
    def reset_selected_upload_codes(self, request, queryset):
        for authorization in queryset:
            code = EducationUploadAuthorization.generate_code()
            while EducationUploadAuthorization.objects.filter(code=code).exclude(pk=authorization.pk).exists():
                code = EducationUploadAuthorization.generate_code()

            authorization.code = code
            authorization.status = 'ACTIVE'
            authorization.expires_at = timezone.now() + timedelta(hours=24)
            authorization.max_uploads = 1
            authorization.uploads_used = 0
            authorization.last_used_at = None
            authorization.revoked_at = None
            authorization.save(update_fields=(
                'code', 'status', 'expires_at', 'max_uploads', 'uploads_used',
                'last_used_at', 'revoked_at',
            ))

admin.site.register(EducationUploadAuthorization, EducationUploadAuthorizationAdmin)

@admin.register(EducationVideo)
class EducationVideoAdmin(admin.ModelAdmin):
    list_display=('title','school','subject','moderation_status','views_count','saves_count','is_featured')
    list_filter=('moderation_status','category','education_level','is_featured')
    search_fields=('title','topic','teacher_name','school__name')

admin.site.register(EducationVideo, EducationVideoAdmin)
