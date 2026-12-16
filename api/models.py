# --- 💎 SURGERY: RESTORING IMPERIAL IMPORTS 💎 ---
from cloudinary_storage.storage import (
    MediaCloudinaryStorage,
    VideoMediaCloudinaryStorage,
)
from .cloudinary_storages import (
    ExploreMediaCloudinaryStorage,
    PrivateMediaCloudinaryStorage,
)
import random
import string
import datetime # 💎 CRITICAL: Needed for the Year in Staff ID
from django.db import models
from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from PIL import Image
import os
from django.contrib.auth.models import AbstractUser
from django.utils import timezone  # <--- THE FIX IS HERE!

# --- 🏛️ SURGERY: TETHERING USERS TO SCHOOLS ---
class User(AbstractUser):
    """Sovereign Identity tethered to a specific Institution"""
    is_staff_member = models.BooleanField(default=False)
    
    # 💎 THE MASTER KEY: Every Admin/Bursar belongs to ONE school
    school = models.ForeignKey(
        'School', 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True,
        help_text="Which school does this administrator manage?"
    )

    objects = UserManager()
    
import os
import random
import string
import django.utils.timezone
from django.db import models
from PIL import Image # 💎 Ensure 'pip install Pillow' is done

import os
import random
import string
import django.utils.timezone
from django.db import models
from PIL import Image

class School(models.Model):
    # 🏛️ SECTOR REGISTRY
    SECTOR_CHOICES = [
        ('PRIMARY', 'Primary Level (PLE System)'),
        ('SECONDARY', 'Secondary Level (UCE/UACE System)'),
        ('VOCATIONAL', 'Vocational/Technical (DIT/BTVET)'),
        ('UNIVERSITY', 'Higher Education (NCHE/CGPA)'),
        ('INTERNATIONAL', 'International (Year 1 - Year 13)'),
    ]

    # 👤 CORE IDENTITY
    name = models.CharField(max_length=255, db_index=True)
    director = models.CharField(max_length=255, blank=True, null=True)
    school_motto = models.CharField(max_length=255, blank=True, null=True)
    sector = models.CharField(max_length=20, choices=SECTOR_CHOICES, default='SECONDARY')
    is_international_music_school = models.BooleanField(
        default=False,
        verbose_name="International music school",
    )
    logo = models.ImageField(
    upload_to='logos/',
    storage=MediaCloudinaryStorage(),
    null=True,
    blank=True
)
    logo_data = models.TextField(null=True, blank=True) 
    keb_logo_data = models.TextField(null=True, blank=True)
    signature_data = models.TextField(null=True, blank=True)
    # 📍 LOCATION & COMMS
    address = models.CharField(max_length=255, blank=True, null=True)
    district = models.CharField(max_length=100, default="Kampala")
    phone2 = models.CharField(max_length=20, blank=True, null=True, verbose_name="Secondary Phone")
    email = models.EmailField(blank=True, null=True, verbose_name="Official Email")
    
    # 🔐 SYSTEM CODES & API
    school_account_id = models.CharField(max_length=100, unique=True, editable=False)
    school_code = models.CharField(max_length=100, blank=True, help_text="Provided by SchoolPay")
    uneb_center_number = models.CharField(max_length=20, default="U0000")
    api_password = models.CharField(max_length=255, blank=True)
    
    # 💰 TREASURY
    total_revenue_collected = models.BigIntegerField(default=0)
    total_commission_earned = models.BigIntegerField(default=0)
    
    # 📈 PRESTIGE
    rating = models.CharField(max_length=30, default="⭐⭐⭐⭐⭐")
    mission = models.TextField(default="To provide high-quality education.")
    vision = models.TextField(default="A lead institution of excellence.")
    core_values = models.TextField(default="Integrity, Excellence, Discipline")
    followers_count = models.IntegerField(default=1500)
    
    # 📅 CALENDAR
    term_end_date = models.CharField(max_length=100, default="05th Dec 2026")
    next_term_start = models.CharField(max_length=100, default="02nd Feb 2027")
    
    # 🛡️ STATUS & RECOVERY (CRITICAL FIX)
    is_verified = models.BooleanField(default=False, verbose_name="National Approval Status")
    created_at = models.DateTimeField(default=django.utils.timezone.now) # 💎 KILLS THE CRASH
    stamp_color = models.CharField(max_length=20, default="#002366")

    # ✍️ AUTHORIZATION
    keb_logo = models.ImageField(
    upload_to='logos/keb/',
    storage=MediaCloudinaryStorage(),
    null=True,
    blank=True
)
    chairman_signature = models.ImageField(upload_to='signatures/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    # 📟 USSD
    ussd_instructions = models.TextField(default="Dial *165#...")

    def save(self, *args, **kwargs):
        if not self.school_account_id:
            self.school_account_id = "SCH" + ''.join(random.choice(string.ascii_uppercase + string.digits) for _ in range(5))
        super(School, self).save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.school_code})"


class Subject(models.Model):
    LEVEL_CHOICES = [
        ('PLE', 'Primary Level (PLE)'),
        ('UCE', 'Ordinary Level (UCE)'),
        ('UACE', 'Advanced Level (UACE)'),
        ('OTHER', 'Vocational/Other'),
    ]

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, blank=True, null=True) # e.g., 535 for Physics
    level = models.CharField(max_length=10, choices=LEVEL_CHOICES, default='UCE')
    is_primary = models.BooleanField(default=False)
    is_o_level = models.BooleanField(default=True)
    is_a_level = models.BooleanField(default=False)
    # 🧪 FOR A-LEVEL COMBINATIONS (e.g. PCM, PEM)
    combination_tag = models.CharField(max_length=10, blank=True, null=True, help_text="e.g. BCM, HEG")

    is_core = models.BooleanField(default=True, help_text="Is this a compulsory subject?")
    
    # FOR A-LEVEL COMBINATIONS
    combination_category = models.CharField(
        max_length=50, 
        blank=True, 
        null=True, 
        help_text="e.g., Sciences, Humanities, Languages"
    )

    class Meta:
        verbose_name = "NATIONAL SUBJECT REGISTRY"
        ordering = ['level', 'name']

    def __str__(self):
        return f"[{self.level}] {self.name}"

class ReportTemplate(models.Model):
    FORMAT_CHOICES = [('A4', 'A4 Standard'), ('A5', 'A5 Mini (A-One)'), ('A3', 'A3 Poster'), ('LEGAL', 'Legal Size')]
    TARGET_CHOICES = [('REPORT', 'School Report Card'), ('KEB', 'KEB Mock Passlip')]

    school = models.ForeignKey('School', on_delete=models.CASCADE)
    target_type = models.CharField(max_length=20, choices=TARGET_CHOICES, default='REPORT')
    page_format = models.CharField(max_length=10, choices=FORMAT_CHOICES, default='A4')
    
    # 🎨 Color Schemes
    primary_color = models.CharField(max_length=20, default="#002366") # Royal Navy
    secondary_color = models.CharField(max_length=20, default="#D4AF37") # Gold
    
    # 🌌 Watermark Control
    watermark_opacity = models.FloatField(default=0.05)
    use_school_logo_as_watermark = models.BooleanField(default=True)
    
    # 🖼️ Frame Settings
    border_thickness = models.FloatField(default=4.0)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Sovereign Design Vault"

class Student(models.Model):

    full_name = models.CharField(max_length=255, db_index=True) # 💎 Fast Search
    gender = models.CharField(max_length=10, choices=[('M', 'Male'), ('F', 'Female')], default='M')
    age = models.IntegerField(default=15)
    current_class = models.CharField(max_length=50) # e.g., "S.1", "P.7"
    payment_code = models.CharField(max_length=100, unique=True, null=True, blank=True, db_index=True, help_text="Student's SchoolPay PRN")
    school_code = models.CharField(max_length=100, blank=True, help_text="Provided by SchoolPay")
    stream = models.CharField(max_length=50, default="North")
    account_number = models.CharField(max_length=30, unique=True, editable=False)
    school = models.ForeignKey('School', on_delete=models.CASCADE, related_name='students_in_school')
    photo = models.ImageField(upload_to='students/photos/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    photo_data = models.TextField(null=True, blank=True)
    level_category = models.CharField(max_length=20, default='UCE_NEW')

    # OFFICIAL DOCUMENT VAULT
    birth_certificate = models.FileField(upload_to='docs/birth/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    ple_result_slip = models.FileField(upload_to='docs/ple/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    uce_result_slip = models.FileField(upload_to='docs/uce/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    admission_letter = models.FileField(upload_to='docs/admission/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    # INITIAL COMMITMENT
    initial_deposit = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True, verbose_name="Active in Registry")
    
    parent_link = models.ForeignKey('Parent', on_delete=models.SET_NULL, null=True, blank=True, related_name='students')
    def save(self, *args, **kwargs):
    
        if not self.account_number:

            rand = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            self.account_number = f"UNS-{rand}"
        
        # 2. 🧼 CLEAN DATA
        if self.full_name:
            self.full_name = self.full_name.strip().upper()

        # 3. 💾 SAVE THE STUDENT FIRST (The Horse)
        # This gives the student a Primary Key (ID)
        super(Student, self).save(*args, **kwargs)
        
        # 4. 💰 CREATE THE TREASURY RECORD AFTER (The Cart)
        # Now that the student has an ID, we can link the money record!
        from .models import FeesTracker
        FeesTracker.objects.get_or_create(student=self)

    def __str__(self):
        return f"{self.full_name or 'NEW REGISTRATION'}"

    
    @property
    def national_category(self):
        c = str(self.current_class).upper()
        if c.startswith('P'): return 'PRIMARY'
        if c in ['S.1', 'S.2', 'S.3', 'S.4']: return 'O-LEVEL'
        if c in ['S.5', 'S.6']: return 'A-LEVEL'
        return 'OTHER'

    @property
    def fees_balance(self):
        from .models import FeesTracker
        tracker = FeesTracker.objects.filter(student=self).first()
        if tracker:
            bal = tracker.total_fees_due - tracker.total_fees_paid
            return f"UGX {bal:,.0f}"
        return "UGX 0"




# --- 📑 THE IMPERIAL SUBJECT ASSIGNMENT (FIXED) ---
class SubjectAssignment(models.Model):
    staff = models.ForeignKey('Staff', on_delete=models.CASCADE, related_name='assignments')
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE)
    target_class = models.CharField(max_length=50, help_text="e.g., S.1 North")
    school = models.ForeignKey('School', on_delete=models.CASCADE)

    class Meta:
        verbose_name = "Subject Assignment"
        # 💎 THE FIX: Add the missing 'l' to plural
        verbose_name_plural = "Subject Assignments" 

    def __str__(self):
        return f"{self.staff.full_name} - {self.subject.name} ({self.target_class})"

class AcademicResult(models.Model):
    ASSESSMENT_TYPES = [
        ('NORMAL_EXAM', 'Normal Examinations'),
        ('KEB_MOCK', 'KEB Mock'),
    ]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='marks')
    subject = models.ForeignKey(Subject, on_delete=models.CASCADE)
    assessment_type = models.CharField(max_length=20, choices=ASSESSMENT_TYPES, default='NORMAL_EXAM')
    aoi_1 = models.FloatField(default=0)
    aoi_2 = models.FloatField(default=0) # 💎 NEWly added
    aoi_3 = models.FloatField(default=0) # 💎 NEWly added
    aoi_4 = models.FloatField(default=0) # 💎 NEWly added
    mid_term = models.FloatField(default=0)
    eot_score = models.FloatField(default=0)
    project_work = models.FloatField(default=0)

    aoi_1_max = models.IntegerField(default=10)
    aoi_2_max = models.IntegerField(default=10)
    aoi_3_max = models.IntegerField(default=10)
    aoi_4_max = models.IntegerField(default=10)
    mid_max = models.IntegerField(default=100)
    eot_max = models.IntegerField(default=100)
    project_max = models.IntegerField(default=20)

    class Meta:
        unique_together = ('student', 'subject', 'assessment_type')
    
    def __str__(self):
        return f"{self.student.full_name} - {self.subject.name} [{self.assessment_type}]"

    
class Transaction(models.Model):
    transaction_id = models.CharField(max_length=100, unique=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='transactions')
    student = models.ForeignKey(Student, on_delete=models.CASCADE, null=True)
    category = models.CharField(max_length=100, default="Tuition")
    amount_paid = models.FloatField(default=0)
    system_tax = models.FloatField(default=0)
    timestamp = models.DateTimeField(auto_now_add=True)

# --- 🛠️ SURGERY: AUTOMATIC STAFF REGISTRY (api/models.py) ---

# --- 🏛️ SURGERY: ADVANCED HR & AUDIT REGISTRY (api/models.py) ---

import random
import string
import datetime
from django.db import models

class Staff(models.Model):
    # CORE IDENTITY
    ROLE_CHOICES = [
        ('TEACHER', 'Class Teacher'),
        ('BURSAR', 'School Bursar'),
        ('HEADTEACHER', 'Head Teacher'),
        ('DIRECTOR', 'School Director'),
        ('SECRETARY', 'Front Desk/Secretary'),
        ('LIBRARIAN', 'Library Manager'),
    ]

    full_name = models.CharField(max_length=255)
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='staff_profile')
    passport_photo = models.ImageField(upload_to='staff/photos/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    national_id_copy = models.ImageField(upload_to='staff/ids/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)
    cv_pdf = models.FileField(upload_to='staff/cvs/', storage=PrivateMediaCloudinaryStorage(), null=True, blank=True)

    # SYSTEM ACCESS
    staff_id = models.CharField(max_length=50, unique=True, editable=False, blank=True)
    secure_pin = models.CharField(max_length=4, editable=False, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='TEACHER')
    subjects = models.ManyToManyField('Subject', blank=True)
    
    
    # HR & AUDIT DATA
    tin_number = models.CharField(max_length=30, blank=True, verbose_name="URA TIN")
    nssf_number = models.CharField(max_length=30, blank=True, verbose_name="NSSF No.")
    next_of_kin = models.CharField(max_length=255, blank=True)
    next_of_kin_phone = models.CharField(max_length=30, blank=True)
    
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name='staff_registry')
    designation = models.CharField(max_length=100, default="Instructor")
    phone = models.CharField(max_length=30)
    momo_number = models.CharField(max_length=30, blank=True, null=True)

    def save(self, *args, **kwargs):
        # 🤖 AUTO-GENERATE STAFF ID
        if not self.staff_id:
            year = datetime.date.today().year
            rand = ''.join(random.choices(string.digits, k=4))
            self.staff_id = f"UNS/STF/{year}/{rand}"

        if not self.secure_pin:
            self.secure_pin = ''.join(random.choices(string.digits, k=4))
            
        super().save(*args, **kwargs)

    def __str__(self):
        # We MUST return the string, and use a fallback if it's empty
        return f"{self.full_name}" if self.full_name else "New Staff Member"


class Parent(models.Model):
    full_name = models.CharField(max_length=255); unique_code = models.CharField(max_length=50, unique=True); phone_number = models.CharField(max_length=15, unique=True) 
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='parent_profile')
    
class BioAndCareer(models.Model):
    student = models.OneToOneField(Student, on_delete=models.CASCADE, related_name='bio'); future_career = models.CharField(max_length=255, default="Leader"); challenges_faced = models.TextField(default="None"); student_inspiration = models.TextField(default="Uganda")

class NationalTopPerformer(models.Model):
    name = models.CharField(max_length=255); school_name = models.CharField(max_length=255); score = models.CharField(max_length=50); photo = models.ImageField(
        upload_to='performers/',
        storage=MediaCloudinaryStorage()
    )

class SchoolPost(models.Model):
    TYPES = [('PRIMARY', 'Primary School'), ('SECONDARY', 'Secondary School')]
    name = models.CharField(max_length=255)
    school_type = models.CharField(max_length=10, choices=TYPES, default='SECONDARY') 
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True, null=True) # FOR CLEAR TIKTOK HD
    media_file = models.FileField(
    upload_to='feed/',
    storage=ExploreMediaCloudinaryStorage()
)
    likes_count = models.IntegerField(default=0)
    verified = models.BooleanField(default=True)
    date = models.DateTimeField(auto_now_add=True)

# --- 📝 ADD TO api/models.py ---

class Attendance(models.Model):
    """Real-time Student Presence Registry"""
    STATUS_CHOICES = [('PRESENT', 'Present'), ('ABSENT', 'Absent'), ('LATE', 'Late'), ('SICK', 'Sick')]
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='attendance_records')
    date = models.DateField(auto_now_add=True)
    status = models.BooleanField(default=True)
    remarks = models.CharField(max_length=255, blank=True, help_text="e.g. 'Arrived at 9AM'")

    class Meta:
        unique_together = ('student', 'date') # Prevents double marking on the same day
        verbose_name = "DAILY ATTENDANCE"
        verbose_name_plural = "DAILY ATTENDANCE"

    def __str__(self):
        return f"{self.student.full_name} - {self.date} ({self.status})"

class AttendanceHub(Attendance):
    """Proxy for a dedicated high-speed Attendance Tab"""
    class Meta:
        proxy = True
        verbose_name = "MARK DAILY ATTENDANCE"
        verbose_name_plural = "MARK DAILY ATTENDANCE"

class FeesTracker(models.Model):
    student = models.OneToOneField('Student', on_delete=models.CASCADE, related_name='fees_tracker')
    total_fees_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_fees_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    due_date = models.DateField(null=True, blank=True)

    # 💎 THE Hub Hub Hub Hub Hub AUTOMATIC BALANCE FORMULA
    @property
    def fees_balance(self):
        return self.total_fees_due - self.total_fees_paid

    def __str__(self):
        return f"{self.student.full_name} - Balance: {self.fees_balance}"
    
class StaffPayroll(models.Model):
    staff = models.ForeignKey(Staff, on_delete=models.CASCADE, related_name='payrolls')
    month = models.CharField(max_length=30)
    year = models.IntegerField(default=2026)
    
    # FINANCIALS
    gross_salary = models.DecimalField(max_digits=12, decimal_places=2)
    
    # 💎 THE AUDIT PILLARS (Calculated in Step 2)
    paye_tax = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="PAYE (URA)")
    nssf_deduction = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="NSSF (5%)")
    other_deductions = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    net_pay = models.DecimalField(max_digits=12, decimal_places=2, editable=False)
    payment_date = models.DateField(auto_now_add=True)
    status = models.CharField(max_length=30, choices=[('PAID', 'Paid'), ('PENDING', 'Pending')], default='PENDING')

    def save(self, *args, **kwargs):
        # 🧮 AUTOMATED UGANDAN TAX MATH
        # NSSF 5% Deduction
        self.nssf_deduction = float(self.gross_salary) * 0.05
        
        # Simple PAYE Logic (Over 235k)
        taxable = float(self.gross_salary) - 235000
        if taxable > 0:
            self.paye_tax = taxable * 0.10 # Basic 10% logic
        
        self.net_pay = float(self.gross_salary) - (float(self.paye_tax) + float(self.nssf_deduction) + float(self.other_deductions))
        super().save(*args, **kwargs)

# --- 👑 PROXY MODELS FOR COMMAND CENTER ---
class NationalLedger(Transaction):
    class Meta: proxy = True; verbose_name_plural = "NATIONAL UNEDITABLE LEDGER"
class CommissionAnalytics(School):
    class Meta: proxy = True; verbose_name_plural = "MY COMMISSION TRACKER"
class AcademicResultsCenter(Student):
    class Meta: proxy = True; verbose_name_plural = "ACADEMIC HUB (MASTER GRID)"
class SovereignProfessionalInsights(School):
    class Meta: proxy = True; verbose_name_plural = "SOVEREIGN ANALYTICS (PRO)"

class SchoolPayLedger(models.Model):
    student = models.ForeignKey('Student', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    is_printed = models.BooleanField(default=False) 
    receipt_number = models.CharField(max_length=100, unique=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE)
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    amount = models.FloatField()
    timestamp = models.DateTimeField(auto_now_add=True)

    # 💎 THE FIX: Add this specific line here! 💎
    raw_data = models.JSONField(default=dict, blank=True, null=True)
    is_reversed = models.BooleanField(default=False, verbose_name="Transaction Void")
    reversal_reason = models.TextField(blank=True, null=True, help_text="Why was this reversed?")
    reversed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "NATIONAL TREASURY LEDGER"
        verbose_name_plural = "NATIONAL TREASURY LEDGER"

    class Meta:
        verbose_name = "🛡️ SCHOOLPAY LEDGER"
    
class FinancialCommandCenter(School):
    """Proxy model for the Director's high-level dashboard"""
    class Meta:
        proxy = True
        verbose_name = "NATIONAL FINANCIAL COMMAND"
        verbose_name_plural = "NATIONAL FINANCIAL COMMAND"

# --- 🛰️ SURGERY: NATIONAL HUB INSTANT ALERTS ---
from django.db.models.signals import post_save
from django.dispatch import receiver

@receiver(post_save, sender=SchoolPayLedger)
def notify_king_of_payment(sender, instance, created, **kwargs):
    if created:
        # 💎 This prints to your cloud log immediately
        print(f"💰 NATIONAL HUB ALERT: {instance.student.full_name} paid {instance.amount} to {instance.school.name}")
        # Logic to send you an SMS via Africa's Talking can be added here!

# --- 🏛️ THE Hub Hub PROXY REGISTRY ---
# We make it a PROXY of School so it uses an existing table
class BursarTerminal(School):
    class Meta:
        proxy = True # 💎 THE Hub FIX: No new table needed!
        verbose_name = "NATIONAL BURSAR TERMINAL"
        verbose_name_plural = "NATIONAL BURSAR TERMINAL"

from django.db.models.signals import post_save
from django.dispatch import receiver
from django.db.models import F
from decimal import Decimal

@receiver(post_save, sender=SchoolPayLedger)
def imperial_real_time_settlement(sender, instance, created, **kwargs):
    """
    💎 THE Hub Hub Hub Hub Hub REAL-TIME Hub Hub Hub 💎
    Automated accounting logic for real money movement.
    """
    if created:
        # 1. Update the Student's Fees Tracker
        # This handles the 'Total Amount Completed' and 'Remaining Balance' logic
        tracker, _ = FeesTracker.objects.get_or_create(student=instance.student)
        
        # We use F expressions to prevent 'Race Conditions' (Standard Bank Logic)
        tracker.total_fees_paid = F('total_fees_paid') + Decimal(str(instance.amount))
        tracker.save()
        
        # 2. Update School Total Revenue
        school = instance.school
        school.total_revenue_collected = F('total_revenue_collected') + Decimal(str(instance.amount))
        school.save()

        # 3. Log to the Uneditable National Audit Ledger
        # This ensures the money is tracked even if the original ledger is tampered with
        from .models import NationalLedger
        NationalLedger.objects.create(
            transaction_id=instance.receipt_number,
            school=instance.school,
            student=instance.student,
            category=instance.category if hasattr(instance, 'category') else "General Fees",
            amount_paid=instance.amount,
            system_tax=Decimal(str(instance.amount)) * Decimal('0.01') # 1% Hub Fee
        )
        print(f"--- SETTLEMENT ---")
        print(f"Student: {instance.student.full_name} | Amount: {instance.amount} UGX | SYNCED!")
    
class SovereignRegistry(Student):
    class Meta:
        proxy = True
        # 💎 THE ONE TRUE NAME
        verbose_name = "SOVEREIGN NATIONAL REGISTRY"
        verbose_name_plural = "SOVEREIGN NATIONAL REGISTRY"

class OperationsHub(Student):
    class Meta:
        proxy = True
        verbose_name = "NATIONAL OPERATIONS HUB"
        verbose_name_plural = "NATIONAL OPERATIONS HUB"

class NationalDataBridge(models.Model):
    school = models.ForeignKey('School', on_delete=models.CASCADE)
    source_file = models.FileField(upload_to='national_bridge/files/')
    # 💎 NEW: Stores the 'Ghost Data' for previewing
    preview_data = models.JSONField(null=True, blank=True) 
    is_processed = models.BooleanField(default=False)
    records_count = models.IntegerField(default=0)
    timestamp = models.DateTimeField(default=django.utils.timezone.now)

    class Meta:
        verbose_name = "NATIONAL DATA BRIDGE"
        verbose_name_plural = "NATIONAL DATA BRIDGE"

    def __str__(self):
        return f"Bridge Entry #{self.id} - {self.school.name}"

class Book(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    cover_image = models.ImageField(
    upload_to='books/',
    storage=MediaCloudinaryStorage()
)
    description = models.TextField()
    stock_quantity = models.IntegerField(default=0)

    class Meta:
        verbose_name = "National Book Registry"

class BookOrder(models.Model):
    STATUS = [('PENDING', 'Pending'), ('DISPATCHED', 'Dispatched'), ('DELIVERED', 'Delivered')]
    book = models.ForeignKey(Book, on_delete=models.CASCADE)
    buyer_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=15)
    location = models.CharField(max_length=255)
    quantity = models.IntegerField(default=1)
    is_escrow_paid = models.BooleanField(default=False, help_text="10% commitment fee paid?")
    status = models.CharField(max_length=20, choices=STATUS, default='PENDING')
    timestamp = models.DateTimeField(auto_now_add=True)

class FeesReminder(Student):
    class Meta:
        proxy = True
        verbose_name = "NATIONAL FEES REMINDERS"
        verbose_name_plural = "NATIONAL FEES REMINDERS"

class SovereignParentRegistry(Parent):
    class Meta:
        proxy = True
        verbose_name = "SOVEREIGN PARENT REGISTRY"
        verbose_name_plural = "SOVEREIGN PARENT REGISTRY"

class SystemSettings(models.Model):
    academic_year = models.IntegerField(default=2026)
    current_term = models.CharField(max_length=10, choices=[('1','Term 1'),('2','Term 2'),('3','Term 3')])
    maintenance_mode = models.BooleanField(default=False)
    system_logo = models.ImageField(
    upload_to='logos/',
    storage=MediaCloudinaryStorage(),
    null=True,
    blank=True
)

    class Meta:
        verbose_name = "Global System Settings"

from django.conf import settings # 💎 THE KEY: Accesses the active User model
from django.db import models

# 🛡️ THE Hub Hub Hub Hub Hub USER ATTACHMENT
class UserProfile(models.Model):
    # 💎 FIX: Point to settings.AUTH_USER_MODEL instead of 'User'
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, 
        on_delete=models.CASCADE, 
        related_name='profile'
    )
    school = models.ForeignKey('School', on_delete=models.CASCADE, related_name='user_profiles')
    is_school_admin = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username} @ {self.school.name}"

class NationalUpdate(models.Model):
    source = models.CharField(max_length=50) # e.g., UNEB, MoES
    title = models.CharField(max_length=500)
    link = models.URLField()
    date_found = models.DateTimeField(default=django.utils.timezone.now)
    is_new = models.BooleanField(default=True)

    class Meta:
        ordering = ['-date_found']
        verbose_name = "NATIONAL LIVE FEED"

class BroadcastLog(models.Model):
    MSG_TYPES = [('SMS', 'SMS Text'), ('WHATSAPP', 'WhatsApp Message')]
    school = models.ForeignKey('School', on_delete=models.CASCADE)
    recipient_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20)
    message_body = models.TextField()
    message_type = models.CharField(max_length=10, choices=MSG_TYPES, default='SMS')
    status = models.CharField(max_length=20, default='SENT')
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "COMMUNICATION LOGS"
        ordering = ['-timestamp']

class StaffSalary(models.Model):
    STATUS_CHOICES = [('PENDING', 'Pending'), ('PROCESSING', 'Processing'), ('PAID', 'Paid/Disbursed')]
    
    staff = models.ForeignKey('Staff', on_delete=models.CASCADE, related_name='salary_records')
    amount_base = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Base Salary")
    allowances = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deductions_tax = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="PAYE/Tax")
    month = models.CharField(max_length=20, choices=[(str(i), datetime.date(2000, i, 1).strftime('%B')) for i in range(1, 13)])
    year = models.IntegerField(default=2026)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    disbursement_date = models.DateField(null=True, blank=True)

    @property
    def net_pay(self):
        return (self.amount_base + self.allowances) - self.deductions_tax

    class Meta:
        verbose_name = "STAFF PAYROLL RECORD"
        verbose_name_plural = "STAFF PAYROLL RECORDS"


class StaffWallet(models.Model):
    STATUS_CHOICES = [('ACTIVE', 'Active'), ('PENDING', 'Pending'), ('LOCKED', 'Locked')]

    staff = models.OneToOneField('Staff', on_delete=models.CASCADE, related_name='wallet')
    total_salary_earned = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    available_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_withdrawn = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    currency = models.CharField(max_length=10, default='UGX')
    transaction_history = models.JSONField(default=list, blank=True)
    last_transaction_at = models.DateTimeField(auto_now=True)

    def add_transaction(self, transaction_type, amount, direction, note=''):
        entry = {
            'type': transaction_type,
            'amount': str(amount),
            'direction': direction,
            'note': note,
            'timestamp': timezone.now().isoformat(),
        }
        history = list(self.transaction_history or [])
        history.append(entry)
        self.transaction_history = history
        self.last_transaction_at = timezone.now()
        self.save(update_fields=['transaction_history', 'last_transaction_at'])
        return entry

    def __str__(self):
        return f"{self.staff.full_name} wallet"


class LessonSession(models.Model):
    teacher = models.ForeignKey('Staff', on_delete=models.CASCADE, related_name='lesson_sessions')
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE)
    class_name = models.CharField(max_length=50)
    unique_lesson_id = models.CharField(max_length=10, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.unique_lesson_id:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            while LessonSession.objects.filter(unique_lesson_id=code).exists():
                code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            self.unique_lesson_id = code
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.teacher.full_name} - {self.subject.name} ({self.unique_lesson_id})"

# 💎 THE PROXY TAB FOR THE SIDEBAR
class PayrollCommand(StaffSalary):
    class Meta:
        proxy = True
        verbose_name = "NATIONAL STAFF PAYROLL"
        verbose_name_plural = "NATIONAL STAFF PAYROLL"

class KEBMockResult(models.Model):
    student = models.ForeignKey('Student', on_delete=models.CASCADE, related_name='keb_results')
    subject = models.ForeignKey('Subject', on_delete=models.CASCADE)
    score = models.FloatField(default=0)
    grade = models.CharField(max_length=5, blank=True) # D1, C3, A, etc.
    points = models.IntegerField(default=0) # For UACE (6, 5, 4...)
    
    class Meta:
        verbose_name = "KEB MOCK RESULT"
        verbose_name_plural = "KEB MOCK RESULTS"

# 💎 THE PROXY TAB FOR THE HUB
class KEBMockPortal(Student):
    class Meta:
        proxy = True
        verbose_name = "KEB MOCKS CENTER"
        verbose_name_plural = "KEB MOCKS CENTER"

class NationalBook(models.Model):
    title = models.CharField(max_length=255)
    author = models.CharField(max_length=255)
    price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Price (UGX)")
    rental_price = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Rental price (UGX)")
    category = models.CharField(max_length=100, blank=True, default="General")
    description = models.TextField(blank=True)
    cover_image = models.ImageField(
    upload_to='books/covers/',
    storage=MediaCloudinaryStorage(),
    null=True,
    blank=True
)
    preview_pdf = models.FileField(upload_to='books/previews/', null=True, blank=True)
    stock_available = models.IntegerField(default=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "National Book Registry"
        verbose_name_plural = "National Book Registry"

    def __str__(self): return self.title

class NationalBookOrder(models.Model):
    STATUS_CHOICES = [('PENDING','Pending Pay'),('PAID','Escrow Confirmed'),('DISPATCHED','In Transit'),('DELIVERED','Delivered')]
    
    order_id = models.CharField(max_length=20, unique=True, editable=False)
    book = models.ForeignKey(NationalBook, on_delete=models.CASCADE)
    buyer_name = models.CharField(max_length=255)
    phone = models.CharField(max_length=20)
    location = models.CharField(max_length=255, help_text="GPS or School Address")
    quantity = models.IntegerField(default=1)
    total_cost = models.DecimalField(max_digits=12, decimal_places=2)
    escrow_fee = models.DecimalField(max_digits=12, decimal_places=2, help_text="10% Deposit")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    timestamp = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        if not self.order_id:
            self.order_id = "ORD-" + "".join(random.choices(string.digits, k=6))
        self.total_cost = self.book.price * self.quantity
        self.escrow_fee = self.total_cost * 0.10 # 💎 10% Law
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Book Order Management"
        verbose_name_plural = "Book Order Management"

# 📊 THE PERFORMANCE INTELLIGENCE PROXY
class PerformanceAnalytics(Student):
    class Meta:
        proxy = True
        verbose_name = "NATIONAL PERFORMANCE ANALYTICS"
        verbose_name_plural = "NATIONAL PERFORMANCE ANALYTICS"

class DataExchangeHub(models.Model):
    EXCHANGE_TYPES = [('IMPORT', 'Import to System'), ('EXPORT', 'Export from Registry')]
    DATA_CATEGORIES = [('STUDENTS', 'Student Bio'), ('MARKS', 'Academic Marks'), ('FEES', 'Financial Ledger')]

    school = models.ForeignKey('School', on_delete=models.CASCADE)
    exchange_file = models.FileField(upload_to='exchange/files/')
    category = models.CharField(max_length=20, choices=DATA_CATEGORIES, default='STUDENTS')
    exchange_type = models.CharField(max_length=10, choices=EXCHANGE_TYPES, default='IMPORT')
    processed = models.BooleanField(default=False)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "National Data Exchange"
        verbose_name_plural = "National Data Exchange"

# 💎 THE PROXY TAB
class DataExchangeProxy(DataExchangeHub):
    class Meta:
        proxy = True
        verbose_name = "Import & Export Center"
        verbose_name_plural = "Import & Export Center"

# 🏆 THE NATIONAL MERIT RANKING PROXY
class NationalMeritList(Student):
    class Meta:
        proxy = True
        verbose_name = "National Merit List"
        verbose_name_plural = "National Merit List"

from django.db import models
from django.conf import settings

class SchoolVerification(models.Model):
    school = models.OneToOneField('School', on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=[
        ('PENDING', 'Pending Verification'),
        ('VERIFIED', 'Verified'),
        ('SUSPENDED', 'Suspended')
    ], default='PENDING')
    verified_at = models.DateTimeField(null=True, blank=True)

class PaymentTransaction(models.Model):
    """Real Financial Ledger"""
    TX_TYPES = [('FEES', 'School Fees'), ('REPORT', 'Imperial Report'), ('SERVICE', 'School Service')]
    STATUS = [('PENDING', 'Pending'), ('SUCCESS', 'Success'), ('FAILED', 'Failed')]
    
    transaction_id = models.CharField(max_length=100, unique=True)
    student = models.ForeignKey('Student', on_delete=models.CASCADE)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    type = models.CharField(max_length=20, choices=TX_TYPES)
    status = models.CharField(max_length=20, choices=STATUS, default='PENDING')
    payment_ref = models.CharField(max_length=255, blank=True) # Provider Ref (Flutterwave/DPO)
    created_at = models.DateTimeField(auto_now_add=True)

class ImperialReportOrder(models.Model):
    """Requirement #5: 500 UGX Payment Lock"""
    student = models.ForeignKey('Student', on_delete=models.CASCADE)
    term = models.CharField(max_length=20)
    year = models.IntegerField()
    is_unlocked = models.BooleanField(default=False)
    transaction = models.OneToOneField(PaymentTransaction, on_delete=models.SET_NULL, null=True)

class EditorialPost(models.Model):
    """Requirement #11: Original Education Feed (Not TikTok)"""
    school = models.ForeignKey('School', on_delete=models.CASCADE)
    title = models.CharField(max_length=255)
    content = models.TextField()
    media_url = models.URLField(blank=True)
    media_type = models.CharField(max_length=10, choices=[('IMAGE', 'Image'), ('VIDEO', 'Video')])
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

from .learning_models import (
    LearningAssignment,
    LearningAssignmentSubmission,
    LearningLesson,
    LearningProgress,
    LearningQuiz,
    LearningQuizAttempt,
    LearningQuizQuestion,
    LearningTopic,
)
# Classroom 2.0 models
from .classroom_models import (
    ClassroomAttendance,
    ClassroomJoinRequest,
    ClassroomRecording,
    ClassroomSession,
)


# ============================================================
# 🎓 UNSCCDC EDUCATION STREAM
# SECURE SCHOOL VIDEO UPLOAD AUTHORIZATION
# ============================================================

import secrets
import string
from django.utils import timezone


class EducationUploadAuthorization(models.Model):
    """
    Secure authorization issued by UNSCCDC to a school.
    A school must possess a valid authorization code before
    it can submit educational videos.
    """

    STATUS_CHOICES = [
        ("ACTIVE", "Active"),
        ("EXPIRED", "Expired"),
        ("REVOKED", "Revoked"),
        ("SUSPENDED", "Suspended"),
    ]

    school = models.ForeignKey(
        "School",
        on_delete=models.CASCADE,
        related_name="education_upload_authorizations",
    )

    code = models.CharField(
        max_length=20,
        unique=True,
        db_index=True,
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ACTIVE",
    )

    expires_at = models.DateTimeField()

    max_uploads = models.PositiveIntegerField(
        default=10
    )

    uploads_used = models.PositiveIntegerField(
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    last_used_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    revoked_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    notes = models.TextField(
        blank=True,
        default="",
    )

    def is_valid(self):
        """
        Server-side authorization check.
        """
        if self.status != "ACTIVE":
            return False

        if self.expires_at <= timezone.now():
            return False

        if self.uploads_used >= self.max_uploads:
            return False

        return True

    def consume(self):
        """
        Consume one authorized upload.
        """
        if not self.is_valid():
            raise ValueError(
                "This school upload authorization is no longer valid."
            )

        self.uploads_used += 1
        self.last_used_at = timezone.now()

        if self.uploads_used >= self.max_uploads:
            self.status = "EXPIRED"

        self.save(
            update_fields=[
                "uploads_used",
                "last_used_at",
                "status",
            ]
        )

    @staticmethod
    def generate_code():
        """
        Generates a code such as:
        EDU-K7P4-92QX
        """

        alphabet = string.ascii_uppercase + string.digits

        part_one = "".join(
            secrets.choice(alphabet)
            for _ in range(4)
        )

        part_two = "".join(
            secrets.choice(alphabet)
            for _ in range(4)
        )

        return f"EDU-{part_one}-{part_two}"

    def __str__(self):
        return (
            f"{self.school.name} | "
            f"{self.code} | "
            f"{self.status}"
        )


class EducationVideo(models.Model):
    """
    Official educational video submitted through the
    secure school authorization system.
    """

    MODERATION_CHOICES = [
        ("PENDING", "Pending Review"),
        ("APPROVED", "Approved"),
        ("REJECTED", "Rejected"),
        ("SUSPENDED", "Suspended"),
    ]

    school = models.ForeignKey(
        "School",
        on_delete=models.CASCADE,
        related_name="education_videos",
    )

    authorization = models.ForeignKey(
        EducationUploadAuthorization,
        on_delete=models.PROTECT,
        related_name="videos",
    )

    title = models.CharField(
        max_length=255
    )

    description = models.TextField(
        blank=True,
        default="",
    )

    video_file = models.FileField(
        upload_to="education/videos/",
        storage=VideoMediaCloudinaryStorage()
    )

    thumbnail = models.ImageField(
        upload_to="education/thumbnails/",
        storage=MediaCloudinaryStorage(),
        null=True,
        blank=True,
    )

    
    subject = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    education_level = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    class_name = models.CharField(
        max_length=100,
        blank=True,
        default="",
    )

    topic = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    teacher_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
    )

    category = models.CharField(
        max_length=100,
        blank=True,
        default="LESSON",
    )

    moderation_status = models.CharField(
        max_length=20,
        choices=MODERATION_CHOICES,
        default="PENDING",
    )

    moderation_reason = models.TextField(
        blank=True,
        default="",
    )

    views_count = models.PositiveIntegerField(
        default=0
    )

    saves_count = models.PositiveIntegerField(
        default=0
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    approved_at = models.DateTimeField(
        null=True,
        blank=True,
    )

    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_education_videos",
    )

    is_featured = models.BooleanField(
        default=False
    )

    def __str__(self):
        return (
            f"{self.school.name} | "
            f"{self.title}"
        )