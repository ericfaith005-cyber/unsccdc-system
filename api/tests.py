import json

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import AcademicResult, EducationUploadAuthorization, EducationVideo, FeesTracker, School, SchoolPost, Staff, Student, Subject, SubjectAssignment, Transaction
from .classroom_models import ClassroomSession


class InternationalMusicSchoolDesignationTests(TestCase):
	def setUp(self):
		self.school = School.objects.create(name='Music School')
		self.director = get_user_model().objects.create_user(
			username='music-school-director',
			password='test-password',
		)
		Staff.objects.create(
			full_name='Music School Director',
			user=self.director,
			role='DIRECTOR',
			school=self.school,
			phone='0700000040',
		)
		token, _ = Token.objects.get_or_create(user=self.director)
		self.api_client = APIClient()
		self.api_client.credentials(
			HTTP_AUTHORIZATION=f'Token {token.key}',
		)

	def test_director_can_save_music_school_designation(self):
		response = self.api_client.patch(
			'/api/school/music-profile/',
			{'is_international_music_school': True},
			format='json',
		)

		self.assertEqual(response.status_code, 200)
		self.school.refresh_from_db()
		self.assertTrue(self.school.is_international_music_school)

	def test_non_director_cannot_change_music_school_designation(self):
		staff = Staff.objects.get(user=self.director)
		staff.role = 'TEACHER'
		staff.save(update_fields=['role'])

		response = self.api_client.patch(
			'/api/school/music-profile/',
			{'is_international_music_school': True},
			format='json',
		)

		self.assertEqual(response.status_code, 403)
		self.school.refresh_from_db()
		self.assertFalse(self.school.is_international_music_school)

	def test_designation_requires_a_boolean(self):
		response = self.api_client.patch(
			'/api/school/music-profile/',
			{'is_international_music_school': 'yes'},
			format='json',
		)

		self.assertEqual(response.status_code, 400)


class PublicListAndReceiptTests(TestCase):
	def setUp(self):
		self.user = get_user_model().objects.create_user(username='receipt-test')
		self.client.force_login(self.user)

	def test_explore_and_books_return_json_lists_when_empty(self):
		for path in ('/api/explore/', '/api/books/'):
			with self.subTest(path=path):
				response = self.client.get(path)
				self.assertEqual(response.status_code, 200)
				self.assertEqual(response.json(), [])

	def test_explore_includes_school_posts_and_only_approved_education_videos(self):
		school = School.objects.create(name='Explore Feed School')
		post = SchoolPost.objects.create(
			name='Explore Feed School',
			school=school,
			title='School science fair',
			media_file=SimpleUploadedFile(
				'science-fair.jpg',
				b'image bytes',
				content_type='image/jpeg',
			),
		)
		authorization = EducationUploadAuthorization.objects.create(
			school=school,
			code='EXPLORE-FEED-1',
			expires_at=timezone.now() + timezone.timedelta(hours=24),
			max_uploads=2,
		)
		approved_video = EducationVideo.objects.create(
			school=school,
			authorization=authorization,
			title='Approved science lesson',
			video_file=SimpleUploadedFile(
				'lesson.mp4',
				b'video bytes',
				content_type='video/mp4',
			),
			moderation_status='APPROVED',
		)
		pending_video = EducationVideo.objects.create(
			school=school,
			authorization=authorization,
			title='Pending science lesson',
			video_file=SimpleUploadedFile(
				'pending.mp4',
				b'video bytes',
				content_type='video/mp4',
			),
		)
		self.addCleanup(lambda: post.media_file.delete(save=False))
		self.addCleanup(lambda: approved_video.video_file.delete(save=False))
		self.addCleanup(lambda: pending_video.video_file.delete(save=False))

		response = self.client.get('/api/explore/')

		self.assertEqual(response.status_code, 200)
		items = response.json()
		by_source = {item['source']: item for item in items}
		self.assertIn('school_post', by_source)
		self.assertEqual(by_source['school_post']['id'], post.id)
		self.assertEqual(by_source['school_post']['media_type'], 'image')
		self.assertEqual(by_source['education_video']['id'], approved_video.id)
		self.assertEqual(by_source['education_video']['media_type'], 'video')
		self.assertNotIn(pending_video.id, [item['id'] for item in items])

	def test_receipt_returns_json_and_pdf_for_payment(self):
		school = School.objects.create(name='Receipt School')
		student = Student.objects.create(
			full_name='Receipt Student',
			current_class='P.7',
			payment_code='PRN-RECEIPT-1',
			school=school,
		)
		FeesTracker.objects.filter(student=student).update(
			total_fees_due='500000',
			total_fees_paid='125000',
		)
		transaction = Transaction.objects.create(
			transaction_id='UNS-TXN-RECEIPT-1',
			school=school,
			student=student,
			amount_paid=25000,
			system_tax=750,
		)

		response = self.client.get(f'/api/fees/receipt/{transaction.transaction_id}/')

		self.assertEqual(response.status_code, 200)
		payload = response.json()
		self.assertEqual(payload['student_name'], 'RECEIPT STUDENT')
		self.assertEqual(payload['prn'], 'PRN-RECEIPT-1')
		self.assertEqual(payload['tax_breakdown']['charges'], '750.00')
		self.assertEqual(payload['remaining_balance'], '375000.00')
		self.assertTrue(payload['digital_signature'])

		pdf_response = self.client.get(
					   f'/api/fees/receipt/{transaction.transaction_id}/?download=pdf',
		)
		self.assertEqual(pdf_response.status_code, 200)
		self.assertEqual(pdf_response['Content-Type'], 'application/pdf')
		self.assertTrue(pdf_response.content.startswith(b'%PDF'))


class StaffAcademicWorkflowTests(TestCase):
	def setUp(self):
		self.school = School.objects.create(name='Marks Test School')
		self.teacher = Staff.objects.create(
			full_name='Assigned Teacher',
			school=self.school,
			phone='0700000002',
	)
		self.subject = Subject.objects.create(name='Mathematics')
		self.assignment = SubjectAssignment.objects.create(
			staff=self.teacher,
			subject=self.subject,
			school=self.school,
			target_class='S.2',
		)
		self.student = Student.objects.create(
			full_name='Assigned Student',
			current_class='S.2',
			school=self.school,
		)
		self.outside_student = Student.objects.create(
			full_name='Other Class Student',
			current_class='S.3',
			school=self.school,
		)
		login = self.client.post(
			'/api/staff-portal-auth/',
			data=json.dumps({'name': self.teacher.full_name, 'pin': self.teacher.secure_pin}),
			content_type='application/json',
		)
		self.assertEqual(login.status_code, 200, login.content.decode())
		self.token = login.json()['token']
		self.auth = {'HTTP_AUTHORIZATION': f'Token {self.token}'}

	def test_staff_token_lists_assigned_roster_and_saves_valid_marks(self):
		roster = self.client.get(
			f'/api/academic/class-roster/?assignment_id={self.assignment.pk}',
			**self.auth,
		)
		self.assertEqual(roster.status_code, 200)
		self.assertEqual([row['id'] for row in roster.json()['students']], [self.student.pk])

		response = self.client.post(
			'/api/academic/bulk-marks/',
			data=json.dumps({
				'assignment_id': self.assignment.pk,
				'subject_id': self.subject.pk,
				'class_name': 'S.2',
				'assessment_type': 'NORMAL_EXAM',
				'assessment_field': 'aoi_1',
				'marks': [{'student_id': self.student.pk, 'score': 8}],
			}),
			content_type='application/json',
			**self.auth,
		)
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.json()['saved'], 1)
		self.assertEqual(
			AcademicResult.objects.get(student=self.student, subject=self.subject).aoi_1,
			8,
		)

	def test_staff_cannot_submit_for_other_class_or_out_of_range_score(self):
		payload = {
			'assignment_id': self.assignment.pk,
			'subject_id': self.subject.pk,
			'class_name': 'S.2',
			'assessment_type': 'NORMAL_EXAM',
			'assessment_field': 'aoi_1',
			'marks': [{'student_id': self.outside_student.pk, 'score': 8}],
		}
		wrong_student = self.client.post(
			'/api/academic/bulk-marks/',
			data=json.dumps(payload),
			content_type='application/json',
			**self.auth,
		)
		self.assertEqual(wrong_student.status_code, 400)
		self.assertFalse(AcademicResult.objects.filter(student=self.outside_student).exists())

		payload['marks'] = [{'student_id': self.student.pk, 'score': 11}]
		bad_score = self.client.post(
			'/api/academic/bulk-marks/',
			data=json.dumps(payload),
			content_type='application/json',
			**self.auth,
		)
		self.assertEqual(bad_score.status_code, 400)
		self.assertFalse(AcademicResult.objects.filter(student=self.student).exists())


class EducationUploadCodeTests(TestCase):
	def setUp(self):
		self.school = School.objects.create(name='Video Authorization School')
		self.staff = Staff.objects.create(
			full_name='Video Authorization Teacher',
			school=self.school,
			phone='0700000030',
		)

	def test_code_issuance_requires_authenticated_staff(self):
		response = self.client.post(
			'/api/education/issue-upload-code/',
			data=json.dumps({}),
			content_type='application/json',
		)

		self.assertEqual(response.status_code, 401)
		self.assertEqual(EducationUploadAuthorization.objects.count(), 0)

	def test_staff_receives_persisted_one_upload_code_for_their_school(self):
		login = self.client.post(
			'/api/staff-portal-auth/',
			data=json.dumps({
				'name': self.staff.full_name,
				'pin': self.staff.secure_pin,
			}),
			content_type='application/json',
		)
		self.assertEqual(login.status_code, 200, login.content.decode())
		auth = {'HTTP_AUTHORIZATION': f"Token {login.json()['token']}"}

		response = self.client.post(
			'/api/education/issue-upload-code/',
			data=json.dumps({}),
			content_type='application/json',
			**auth,
		)

		self.assertEqual(response.status_code, 201, response.content.decode())
		payload = response.json()
		authorization = EducationUploadAuthorization.objects.get(
			code=payload['code'],
		)
		self.assertEqual(authorization.school, self.school)
		self.assertEqual(authorization.status, 'ACTIVE')
		self.assertEqual(authorization.max_uploads, 1)

		verification = self.client.post(
			'/api/education/verify-upload-code/',
			data=json.dumps({'code': payload['code']}),
			content_type='application/json',
		)
		self.assertEqual(verification.status_code, 200)
		self.assertTrue(verification.json()['valid'])

	def test_video_upload_consumes_and_expires_one_use_code(self):
		authorization = EducationUploadAuthorization.objects.create(
			school=self.school,
			code='EDU-VIDEO-1234',
			expires_at=timezone.now() + timezone.timedelta(hours=24),
			max_uploads=1,
		)
		response = self.client.post(
			'/api/education/upload/',
			{
				'code': authorization.code,
				'title': 'National science lesson',
				'video': SimpleUploadedFile(
					'lesson.mp4',
					b'test video bytes',
					content_type='video/mp4',
				),
			},
		)

		self.assertEqual(response.status_code, 201, response.content.decode())
		video = EducationVideo.objects.get(authorization=authorization)
		self.addCleanup(lambda: video.video_file.delete(save=False))
		self.assertEqual(video.title, 'National science lesson')
		self.assertTrue(response.json()['video']['system_id'])

		authorization.refresh_from_db()
		self.assertEqual(authorization.uploads_used, 1)
		self.assertEqual(authorization.status, 'EXPIRED')

	def test_admin_reset_replaces_code_and_restores_one_upload(self):
		authorization = EducationUploadAuthorization.objects.create(
			school=self.school,
			code='EDU-RESET-1234',
			status='EXPIRED',
			expires_at=timezone.now(),
			max_uploads=1,
			uploads_used=1,
		)
		admin_user = get_user_model().objects.create_superuser(
			username='upload-code-admin',
			email='upload-code-admin@example.com',
			password='test-password',
		)
		self.client.force_login(admin_user)

		response = self.client.post(
			'/admin/api/educationuploadauthorization/',
			{
				'action': 'reset_selected_upload_codes',
				'_selected_action': [str(authorization.pk)],
			},
		)

		self.assertEqual(response.status_code, 302)
		authorization.refresh_from_db()
		self.assertNotEqual(authorization.code, 'EDU-RESET-1234')
		self.assertEqual(authorization.status, 'ACTIVE')
		self.assertEqual(authorization.uploads_used, 0)
		self.assertEqual(authorization.max_uploads, 1)
		self.assertGreater(authorization.expires_at, timezone.now())


class ClassroomDiscoveryTests(TestCase):
	def test_student_sees_only_matching_live_class_with_direct_join_link(self):
		school = School.objects.create(name='Classroom Discovery School')
		parent = get_user_model().objects.create_user(username='classroom-parent')
		from .models import Parent
		parent_record = Parent.objects.create(
			full_name='Classroom Parent',
			unique_code='CLASSROOM-PIN',
			phone_number='0700000010',
			user=parent,
		)
		student = Student.objects.create(
			full_name='Classroom Student',
			current_class='S.2',
			school=school,
			parent_link=parent_record,
		)
		host = Staff.objects.create(
			full_name='Classroom Teacher',
			school=school,
			phone='0700000011',
		)
		active = ClassroomSession.objects.create(
			school=school,
			host_staff=host,
			title='Algebra Live Lesson',
			subject_name='Mathematics',
			class_name='S.2',
			session_code='ALG234',
			room_name='algebra-live-room',
		)
		ClassroomSession.objects.create(
			school=school,
			host_staff=host,
			title='Other Class',
			subject_name='Science',
			class_name='S.3',
			session_code='SCI234',
			room_name='science-live-room',
		)

		response = self.client.post(
			'/api/classroom/active/',
			data=json.dumps({'student_id': student.account_number, 'pin': 'CLASSROOM-PIN'}),
			content_type='application/json',
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(len(response.json()['sessions']), 1)
		self.assertEqual(response.json()['sessions'][0]['id'], active.pk)
		self.assertIn('?classroom=ALG234', response.json()['sessions'][0]['join_url'])


class AcademicResultConstraintMigrationTests(TransactionTestCase):
	def test_duplicate_legacy_results_are_merged_before_unique_constraint(self):
		migration_from = ('api', '0008_feestracker_due_date')
		migration_to = ('api', '0009_academicresult_assessment_type_and_more')
		executor = MigrationExecutor(connection)
		executor.migrate([migration_from])
		old_apps = executor.loader.project_state([migration_from]).apps
		school_model = old_apps.get_model('api', 'School')
		student_model = old_apps.get_model('api', 'Student')
		subject_model = old_apps.get_model('api', 'Subject')
		result_model = old_apps.get_model('api', 'AcademicResult')

		school = school_model.objects.create(
			name='Migration Test School',
			school_account_id='MIGRATION-TEST-SCHOOL',
		)
		student = student_model.objects.create(
			full_name='Migration Test Student',
			current_class='S.1',
			account_number='MIGRATION-TEST-STUDENT',
			school_id=school.pk,
		)
		subject = subject_model.objects.create(name='Mathematics')
		result_model.objects.create(
			student_id=student.pk,
			subject_id=subject.pk,
			aoi_1=7,
			mid_term=40,
		)
		result_model.objects.create(
			student_id=student.pk,
			subject_id=subject.pk,
			aoi_2=9,
			eot_score=85,
		)

		try:
			executor = MigrationExecutor(connection)
			executor.migrate([migration_to])
			new_apps = executor.loader.project_state([migration_to]).apps
			migrated_result = new_apps.get_model('api', 'AcademicResult')
			results = migrated_result.objects.filter(
				student_id=student.pk,
				subject_id=subject.pk,
				assessment_type='NORMAL_EXAM',
				)

			self.assertEqual(results.count(), 1)
			merged = results.get()
			self.assertEqual(merged.aoi_1, 7)
			self.assertEqual(merged.aoi_2, 9)
			self.assertEqual(merged.mid_term, 40)
			self.assertEqual(merged.eot_score, 85)
		finally:
			executor = MigrationExecutor(connection)
			executor.migrate(executor.loader.graph.leaf_nodes())
