from decimal import Decimal
from hmac import compare_digest

from django.db.models import Q

from api.models import AcademicResult, Attendance, FeesTracker, Parent, SchoolPayLedger, Student
from .models import SchoolConnectUser, StudentFeeQueryLog


PERMISSION_DENIED = "Permission denied: your account is not verified for this student."


def _authenticated(user):
    return bool(user and getattr(user, "is_authenticated", False))


def _find_student(identifier):
    normalized = str(identifier or "").strip()
    if not normalized:
        return None

    student = Student.objects.filter(
        Q(payment_code__iexact=normalized)
        | Q(account_number__iexact=normalized)
        | Q(parent_link__phone_number__iexact=normalized)
    ).select_related("school", "parent_link").first()
    if student:
        return student

    identity = SchoolConnectUser.objects.filter(
        Q(phone_number__iexact=normalized) | Q(student_prn__iexact=normalized)
    ).select_related("student").first()
    if identity and identity.student_id:
        return identity.student

    parent = Parent.objects.filter(phone_number__iexact=normalized).first()
    if parent:
        return Student.objects.filter(parent_link=parent).order_by("-id").first()

    if normalized.isdigit():
        return Student.objects.filter(pk=int(normalized)).first()
    return None


def _audit(user, identifier, decision, student=None, request_ip=None):
    StudentFeeQueryLog.objects.create(
        user=user if _authenticated(user) else None,
        student=student,
        requested_identifier=str(identifier or "")[:120],
        verified=decision == "ALLOWED",
        decision=decision,
        request_ip=request_ip,
    )


def _is_verified_parent(user, student):
    parent = student.parent_link
    if not parent or parent.user_id != user.pk:
        return False

    prn = (student.payment_code or "").strip().upper()
    if not prn:
        return False

    return SchoolConnectUser.objects.filter(
        user=user,
        student=student,
        student_prn=prn,
        is_prn_verified=True,
        is_active=True,
    ).exists()


def process_fee_inquiry(user, student_prn_or_id, request_ip=None):
    """Return fee details only for the authenticated, PRN-verified parent."""
    if not _authenticated(user):
        _audit(None, student_prn_or_id, "DENIED_UNAUTHENTICATED", request_ip=request_ip)
        return PERMISSION_DENIED

    student = _find_student(student_prn_or_id)
    if not student:
        _audit(user, student_prn_or_id, "DENIED_STUDENT_NOT_FOUND", request_ip=request_ip)
        return PERMISSION_DENIED

    if not _is_verified_parent(user, student):
        _audit(user, student_prn_or_id, "DENIED_PARENT_OR_PRN_LINK", student, request_ip)
        return PERMISSION_DENIED

    tracker = FeesTracker.objects.filter(student=student).first()
    due = tracker.total_fees_due if tracker else Decimal("0")
    paid = tracker.total_fees_paid if tracker else Decimal("0")
    balance = due - paid
    due_date = tracker.due_date if tracker else None

    recent_payments = SchoolPayLedger.objects.filter(
        student=student,
        school=student.school,
        is_reversed=False,
    ).order_by("-timestamp")[:5]

    lines = [
        f"Hello! Here is the fee breakdown for {student.full_name}.",
        f"Student PRN: {student.payment_code or 'Not recorded'}",
        f"School: {student.school.name}",
        f"Total fees due: UGX {due:,.0f}",
        f"Total paid to date: UGX {paid:,.0f}",
        f"Remaining balance: UGX {balance:,.0f}",
        f"Next due date: {due_date.strftime('%d %b %Y') if due_date else 'Not recorded'}",
        "Recent payments:",
    ]

    payments = list(recent_payments)
    if payments:
        lines.extend(
            f"- UGX {payment.amount:,.0f} on {payment.timestamp:%d %b %Y} "
            f"(receipt {payment.receipt_number})"
            for payment in payments
        )
    else:
        lines.append("- No recorded payments.")

    lines.append("Please contact your school bursar if you need help reviewing a payment or balance.")

    _audit(user, student_prn_or_id, "ALLOWED", student, request_ip)
    return "\n".join(lines)


def process_parent_assistant_request(identifier, parent_pin, question="", request_ip=None):
    """Return live student details and grounded help after PRN and PIN verification."""
    normalized = str(identifier or "").strip()
    supplied_pin = str(parent_pin or "").strip()
    student = Student.objects.filter(
        Q(payment_code__iexact=normalized)
        | Q(account_number__iexact=normalized)
    ).select_related("school", "parent_link").first()

    if not student:
        phone_digits = "".join(character for character in normalized if character.isdigit())
        if len(phone_digits) >= 9:
            parent = Parent.objects.filter(
                Q(phone_number__iexact=normalized)
                | Q(phone_number__endswith=phone_digits[-9:])
            ).first()
            if parent:
                linked_students = Student.objects.filter(parent_link=parent).select_related("school", "parent_link")
                if linked_students.count() == 1:
                    student = linked_students.first()

    if not student:
        _audit(None, normalized, "DENIED_STUDENT_NOT_FOUND", request_ip=request_ip)
        return {"ok": False, "detail": "That PRN or student account was not found."}

    parent = student.parent_link
    expected_pin = str(parent.unique_code or "").strip() if parent else ""
    if not parent or not expected_pin or not compare_digest(
        expected_pin.encode("utf-8"), supplied_pin.encode("utf-8")
    ):
        _audit(None, normalized, "DENIED_PARENT_OR_PRN_LINK", student, request_ip)
        return {"ok": False, "detail": "The parent PIN did not verify for this student."}

    tracker = FeesTracker.objects.filter(student=student).first()
    total_due = tracker.total_fees_due if tracker else Decimal("0")
    total_paid = tracker.total_fees_paid if tracker else Decimal("0")
    balance = total_due - total_paid
    due_date = tracker.due_date if tracker else None
    payments = list(
        SchoolPayLedger.objects.filter(
            student=student,
            school=student.school,
            is_reversed=False,
        ).order_by("-timestamp")[:5]
    )
    marks = list(
        AcademicResult.objects.filter(student=student)
        .select_related("subject")
        .order_by("subject__name", "assessment_type")
    )
    attendance_query = Attendance.objects.filter(student=student)
    attendance_records = list(attendance_query.order_by("-date")[:10])
    mark_rows = [
        {
            "subject": result.subject.name,
            "assessment_type": result.assessment_type,
            "aoi_1": float(result.aoi_1 or 0),
            "aoi_2": float(result.aoi_2 or 0),
            "aoi_3": float(result.aoi_3 or 0),
            "aoi_4": float(result.aoi_4 or 0),
            "mid_term": float(result.mid_term or 0),
            "score": float(result.eot_score or 0),
            "project_work": float(result.project_work or 0),
            "grade": _grade_for_score(float(result.eot_score or 0)),
        }
        for result in marks
    ]
    fees = {
        "total_due": str(total_due),
        "paid": str(total_paid),
        "balance": str(balance),
        "due_date": due_date.isoformat() if due_date else None,
    }
    payment_rows = [
        {
            "receipt": payment.receipt_number or "",
            "amount": str(payment.amount or 0),
            "timestamp": payment.timestamp.isoformat() if payment.timestamp else None,
        }
        for payment in payments
    ]
    attendance = {
        "days_recorded": attendance_query.count(),
        "present": attendance_query.filter(status=True).count(),
        "absent": attendance_query.filter(status=False).count(),
        "recent": [
            {
                "date": record.date.isoformat(),
                "status": "PRESENT" if record.status else "ABSENT",
                "remarks": record.remarks or "",
            }
            for record in attendance_records[:10]
        ],
    }
    answer = _parent_assistant_answer(
        student=student,
        question=str(question or "").strip(),
        fees=fees,
        payments=payment_rows,
        marks=mark_rows,
        attendance=attendance,
    )

    _audit(None, normalized, "ALLOWED", student, request_ip)
    return {
        "ok": True,
        "student": {
            "name": student.full_name,
            "prn": student.payment_code or "",
            "account_number": student.account_number,
            "school": student.school.name if student.school_id else "",
            "class": student.current_class,
            "level": student.level_category,
            "gender": student.gender,
            "age": student.age,
            "stream": student.stream,
            "is_active": student.is_active,
            "school_account_id": student.school.school_account_id if student.school_id else "",
            "school_address": student.school.address if student.school_id else "",
            "school_district": student.school.district if student.school_id else "",
            "school_phone": student.school.phone2 if student.school_id else "",
            "school_email": student.school.email if student.school_id else "",
            "parent": {
                "name": parent.full_name,
                "phone": parent.phone_number,
            },
        },
        "fees": fees,
        "payments": payment_rows,
        "marks": mark_rows,
        "attendance": attendance,
        "answer": answer,
    }


def _grade_for_score(score):
    if score >= 80:
        return "A"
    if score >= 70:
        return "B"
    if score >= 60:
        return "C"
    if score >= 50:
        return "D"
    return "E"


def _parent_assistant_answer(student, question, fees, payments, marks, attendance):
    question_lower = question.lower()
    fee_question = any(
        term in question_lower
        for term in ("fee", "balance", "paid", "payment", "receipt", "due")
    )
    account_question = any(
        term in question_lower
        for term in ("account", "profile", "student details", "school", "class", "guardian", "contact")
    )
    attendance_question = any(
        term in question_lower for term in ("attendance", "absent", "present", "attend")
    )
    result_question = any(
        term in question_lower for term in ("mark", "grade", "result", "subject", "exam")
    )

    if not question:
        parent = student.parent_link
        due_date = fees["due_date"] or "Not recorded"
        lines = [
            f"Certainly. I verified the school account for {student.full_name}.",
            f"Account number: {student.account_number}",
            f"PRN: {student.payment_code or 'Not recorded'}",
            f"School: {student.school.name if student.school_id else 'Not recorded'}",
            f"School contact: {student.school.phone2 or student.school.email or 'Not recorded' if student.school_id else 'Not recorded'}",
            f"School location: {student.school.address or student.school.district or 'Not recorded' if student.school_id else 'Not recorded'}",
            f"Class and stream: {student.current_class}, {student.stream or 'Not recorded'}",
            f"Level: {student.level_category or 'Not recorded'}",
            f"Age and gender: {student.age}, {student.gender or 'Not recorded'}",
            f"Parent/guardian: {parent.full_name} ({parent.phone_number})",
            f"Account status: {'Active' if student.is_active else 'Inactive'}",
            f"Fees due: UGX {Decimal(fees['total_due']):,.0f}",
            f"Fees paid: UGX {Decimal(fees['paid']):,.0f}",
            f"Current balance: UGX {Decimal(fees['balance']):,.0f}",
            f"Next due date: {due_date}",
            f"Attendance: {attendance['present']} present and {attendance['absent']} absent days in the latest {attendance['days_recorded']} recorded days.",
            "Recent payments:",
        ]
        lines.extend(
            f"- UGX {Decimal(payment['amount']):,.0f} on {payment['timestamp'] or 'date unavailable'} (receipt {payment['receipt'] or 'not recorded'})"
            for payment in payments
        )
        if not payments:
            lines.append("- No payments are recorded in the school ledger.")
        lines.append("Latest recorded subject results:")
        if marks:
            lines.extend(
                _result_summary(row)
                for row in marks
            )
        else:
            lines.append("- No subject results are recorded yet.")
        lines.append(_study_guidance(marks))
        lines.append("Please let me know what else I can help you with.")
        return "\n".join(lines)

    if account_question:
        parent = student.parent_link
        return (
            f"Certainly. The verified account belongs to {student.full_name}. "
            f"Account number: {student.account_number}. "
            f"PRN: {student.payment_code or 'Not recorded'}. "
            f"School: {student.school.name if student.school_id else 'Not recorded'}. "
            f"School contact: {student.school.phone2 or student.school.email or 'Not recorded'}. "
            f"School location: {student.school.address or student.school.district or 'Not recorded'}. "
            f"Class: {student.current_class}; stream: {student.stream or 'Not recorded'}; "
            f"level: {student.level_category or 'Not recorded'}. "
            f"Age: {student.age}; gender: {student.gender or 'Not recorded'}. "
            f"Parent/guardian: {parent.full_name}, {parent.phone_number}. "
            f"Account status: {'active' if student.is_active else 'inactive'}."
        )

    if attendance_question:
        if not attendance["days_recorded"]:
            return (
                f"I’m sorry, no attendance has been recorded for {student.full_name} yet. "
                "Please check with the school office or class teacher for the latest update."
            )
        latest = attendance["recent"][0]
        latest_remarks = f" ({latest['remarks']})" if latest["remarks"] else ""
        return (
            f"Certainly. For {student.full_name}, the school has recorded "
            f"{attendance['present']} present days and {attendance['absent']} absent days "
            f"in {attendance['days_recorded']} attendance records. "
            f"The latest record is {latest['status']} on {latest['date']}{latest_remarks}. "
            "Please contact the school if you believe a record needs review."
        )

    if fee_question:
        due_date = fees["due_date"] or "Not recorded"
        lines = [
            f"Certainly. Here are the latest verified fee details for {student.full_name} ({student.current_class}):",
            f"PRN: {student.payment_code or 'Not recorded'}",
            f"School: {student.school.name if student.school_id else 'Not recorded'}",
            f"Total fees: UGX {Decimal(fees['total_due']):,.0f}",
            f"Paid: UGX {Decimal(fees['paid']):,.0f}",
            f"Balance: UGX {Decimal(fees['balance']):,.0f}",
            f"Due date: {due_date}",
            "Recent payments:",
        ]
        lines.extend(
            f"- UGX {Decimal(payment['amount']):,.0f} on {payment['timestamp'] or 'date unavailable'} (receipt {payment['receipt'] or 'not recorded'})"
            for payment in payments
        )
        if not payments:
            lines.append("- No payments are recorded in the school ledger.")
        lines.append("Please contact your school bursar if you would like help reviewing a payment or balance.")
        return "\n".join(lines)

    if result_question:
        if not marks:
            return (
                f"I’m sorry, there are no subject results recorded for {student.full_name} yet. "
                "Please check with the class teacher about when the next results will be available."
            )
        lines = [f"Certainly. Here are the latest recorded results for {student.full_name}:"]
        lines.extend(
            _result_summary(row)
            for row in marks
        )
        lines.append(_study_guidance(marks, question))
        return "\n".join(lines)

    if any(term in question_lower for term in ("improve", "study", "homework", "learn", "revise", "revision")):
        return _study_guidance(marks, question)

    return (
        "I’d be glad to help. You can ask about the verified student account, "
        "school and class details, fees and payment history, attendance, results, "
        "or study and revision planning. I’ll use the school record and let you "
        "know when information has not been recorded."
    )


def _result_summary(row):
    return (
        f"- {row['subject']} ({row['assessment_type']}): "
        f"AOI 1 {row['aoi_1']:g}, AOI 2 {row['aoi_2']:g}, "
        f"mid-term {row['mid_term']:g}, AOI 3 {row['aoi_3']:g}, "
        f"AOI 4 {row['aoi_4']:g}, EOT {row['score']:g}%, "
        f"project {row['project_work']:g}, grade {row['grade']}"
    )


def _study_guidance(marks, question=""):
    if not marks:
        return (
            "Learning advice: no marks are available in the registry yet. "
            "Ask the class teacher when the latest assessment will be uploaded. "
            "Meanwhile, use short daily revision sessions and practise questions "
            "from the current topic."
        )

    question_lower = question.lower()
    requested = next(
        (row for row in marks if row["subject"].lower() in question_lower),
        None,
    )
    lowest = sorted(marks, key=lambda row: row["score"])
    focus = requested or lowest[0]
    if focus["score"] < 50:
        action = "Review one small topic at a time, practise worked examples, then try similar questions without looking at the solution."
    elif focus["score"] < 70:
        action = "Build consistency with 20-30 minutes of practice on most days, and keep a list of mistakes to review each week."
    else:
        action = "Keep the strong result steady by explaining concepts from memory and practising unfamiliar, higher-challenge questions."

    return (
        f"Learning advice for {focus['subject']}: the latest recorded EOT score is "
        f"{focus['score']:g}% ({focus['grade']}). {action} Ask the learner to "
        "explain their method aloud; this helps reveal gaps before the next assessment."
    )
