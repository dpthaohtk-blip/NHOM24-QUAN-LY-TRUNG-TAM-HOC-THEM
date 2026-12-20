from datetime import date

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from catalog.models import CourseClass, Enrollment, Room, StudentProfile, Subject
from .models import Invoice


class InvoiceFilterTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = get_user_model().objects.create_user(username='manager26', is_superuser=True)
        cls.url = reverse('finance:invoice_list')
        c3 = CourseClass.objects.create(
            code='C3', name='Lớp mới', room=Room.objects.create(name='A', capacity=20),
            subject=Subject.objects.create(code='TH', name='Tin học'),
        )
        hv = StudentProfile.objects.create(
            student_code='HV26', full_name='Học viên 26',
            parent_name='Phụ huynh 26', parent_phone='0909000026',
        )
        Enrollment.objects.create(course_class=c3, student=hv, status='active')
        
        for code, name, month, paid in [
            ('A1', 'Toán 10', '01', 400), ('A2', 'Toán 10', '01', 900),
            ('A3', 'Toán 10', '02', 0), ('B1', 'Toán 11', '01', 100),
        ]:
            Invoice.objects.create(
                invoice_code=code, student_name=code, student_code=code, class_name=name,
                billing_month='2030-' + month, tuition_fee=900, discount=100,
                paid_amount=paid, due_date=date(2099, 1, 1),
            )

    def setUp(self):
        self.client.force_login(self.user)

    def test_class_and_reset(self):
        response = self.client.get(self.url, {'class_name': 'Toán 10'})
        self.assertContains(response, 'value="Toán 10" selected')
        self.assertContains(response, 'value="Toán 11"')
        self.assertNotContains(response, '<strong>B1</strong>')
        self.assertEqual(response.context['invoices'].count(), 3)
        self.assertEqual(response.context['summary'], {
            'total_expected': 2400, 'total_collected': 1300, 'total_remaining': 1200,
        })
        self.assertContains(response, 'href="' + self.url + '"')
        self.assertEqual(self.client.get(self.url).context['invoices'].count(), 4)

    def test_combined(self):
        response = self.client.get(self.url, {
            'class_name': 'Toán 10', 'month': '2030-01', 'status': 'PARTIAL',
        })
        self.assertEqual(response.context['invoices'].get().invoice_code, 'A1')
        self.assertEqual(response.context['summary']['total_remaining'], 400)
        self.assertContains(response, 'Một phần')
        response = self.client.get(self.url, {'class_name': 'Toán 10', 'month': '2030-02'})
        self.assertEqual(response.context['invoices'].get().invoice_code, 'A3')

    def test_class_without_invoices(self):
        response = self.client.get(self.url, {'class_name': 'Lớp mới'})
        self.assertContains(response, 'value="Lớp mới" selected')
        self.assertContains(response, 'Không có hóa đơn phù hợp')
        self.assertFalse(any(response.context['summary'].values()))

    def test_payment_and_generation(self):
        invoice = Invoice.objects.get(invoice_code='A3')
        self.client.post(reverse('finance:record_payment', args=[invoice.pk]),
                         {'amount': '800', 'payment_method': 'CASH'})
        invoice.refresh_from_db()
        self.assertEqual(invoice.status, 'PAID')
        self.client.post(reverse('finance:generate_invoices'),
                         {'billing_month': '2030-03', 'due_date': '2030-03-15'})
        self.assertTrue(Invoice.objects.filter(billing_month='2030-03').exists())

    def test_student_denied(self):
        self.client.force_login(get_user_model().objects.create_user(username='student26'))
        self.assertEqual(self.client.get(self.url, {'class_name': 'Toán 10'}).status_code, 403)
