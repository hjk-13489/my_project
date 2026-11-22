from decimal import Decimal

from django.test import Client, TestCase
from django.urls import reverse

from accounts.models import User
from listings.models import Product, ProductImage, RejectionNotice

DASHBOARD_PENDING = reverse('dashboard_pending')


def _approve_url(pk):
    return reverse('dashboard_product_approve', args=[pk])


def _reject_url(pk):
    return reverse('dashboard_product_reject', args=[pk])


class DashboardPendingTests(TestCase):
    """5.1 待审核区（通过/驳回）：覆盖冻结 I/O 矩阵每一行。"""

    @classmethod
    def setUpTestData(cls):
        # 按规格：superuser 仅用于取得可用登录身份，role 必须显式设为 admin。
        cls.admin = User.objects.create_superuser(
            student_id='admin001', username='admin', password='adminpass123'
        )
        cls.admin.role = 'admin'
        cls.admin.save(update_fields=['role'])

        cls.student = User.objects.create_user(
            student_id='20260001', username='学生甲', password='studentpass123'
        )
        cls.seller = User.objects.create_user(
            student_id='20260002', username='卖家乙', password='sellerpass123'
        )
        # 隐私回归：卖家联系方式不应在后台列表或普通商品详情页出现。
        cls.seller.qq = '123456789'
        cls.seller.wechat = 'seller_wechat_001'
        cls.seller.save(update_fields=['qq', 'wechat'])

    def _make_product(self, title='待审核商品', status='pending', owner=None):
        return Product.objects.create(
            owner=owner or self.seller,
            title=title,
            description='这是一段用于审核的商品描述',
            price=Decimal('25.00'),
            condition='良好',
            category='教材',
            status=status,
        )

    def _attach_images(self, product, count=2):
        for i in range(count):
            ProductImage.objects.create(
                product=product, image=f'products/dashboard_{product.pk}_{i}.jpg'
            )

    def _login(self, user):
        self.client.force_login(user)

    # ---------- 管理员进入：200，仅 pending 商品且信息齐全 ----------
    def test_admin_sees_only_pending_products_with_full_information(self):
        pending = self._make_product('待审核-甲')
        self._attach_images(pending, count=2)
        self._make_product('已上架-乙', status='approved')
        self._make_product('已驳回-丙', status='rejected')
        self._make_product('已下架-丁', status='offline')

        self._login(self.admin)
        response = self.client.get(DASHBOARD_PENDING)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'dashboard/pending_products.html')
        self.assertContains(response, '待审核-甲')
        self.assertContains(response, '这是一段用于审核的商品描述')
        self.assertContains(response, '25.00')
        self.assertContains(response, '良好')
        self.assertContains(response, '教材')
        self.assertContains(response, '卖家乙')
        self.assertContains(response, '20260002')  # 管理员可见学号
        self.assertContains(response, '提交时间')
        # 两张图片全部渲染（缩略图 URL）。
        self.assertContains(response, f'products/dashboard_{pending.pk}_0.jpg')
        self.assertContains(response, f'products/dashboard_{pending.pk}_1.jpg')
        # 其余三态不出现在待审核区。
        self.assertNotContains(response, '已上架-乙')
        self.assertNotContains(response, '已驳回-丙')
        self.assertNotContains(response, '已下架-丁')
        # 卖家 QQ/微信不展示。
        self.assertNotContains(response, '123456789')
        self.assertNotContains(response, 'seller_wechat_001')

    def test_pending_list_is_readonly_to_methods_other_than_get_head(self):
        self._login(self.admin)
        with self.subTest(method='POST'):
            self.assertEqual(self.client.post(DASHBOARD_PENDING).status_code, 405)

    # ---------- 导航入口：仅管理员可见 ----------
    def test_admin_nav_link_only_for_admin(self):
        with self.subTest(role='admin'):
            self._login(self.admin)
            response = self.client.get(reverse('home'))
            self.assertContains(response, '管理后台')
            self.assertContains(response, DASHBOARD_PENDING)

        with self.subTest(role='student'):
            self._login(self.student)
            response = self.client.get(reverse('home'))
            self.assertNotContains(response, '管理后台')
            self.assertNotContains(response, DASHBOARD_PENDING)

        with self.subTest(role='anonymous'):
            self.client.logout()
            response = self.client.get(reverse('home'))
            self.assertNotContains(response, '管理后台')

    def test_admin_home_redirects_to_pending(self):
        self._login(self.admin)
        response = self.client.get(reverse('dashboard_home'))
        self.assertRedirects(response, DASHBOARD_PENDING)

    # ---------- 通过：状态、可见性、重定向、无通知 ----------
    def test_approve_success(self):
        product = self._make_product('待审核-通过')
        notices_before = RejectionNotice.objects.count()

        self._login(self.admin)
        response = self.client.post(_approve_url(product.pk))

        self.assertRedirects(response, DASHBOARD_PENDING + '?result=approved')
        product.refresh_from_db()
        self.assertEqual(product.status, 'approved')
        self.assertTrue(Product.objects.visible().filter(pk=product.pk).exists())
        self.assertEqual(RejectionNotice.objects.count(), notices_before)

        result_page = self.client.get(DASHBOARD_PENDING + '?result=approved')
        self.assertContains(result_page, '审核通过成功')
        followup = self.client.get(DASHBOARD_PENDING)
        self.assertNotContains(followup, '待审核-通过')

    # ---------- 驳回：状态、通知、卖家「我的消息」可见理由 ----------
    def test_reject_success_and_notice_visible_to_seller(self):
        product = self._make_product('待审核-驳回')
        reason = '图片模糊，请重新上传清晰照片'

        self._login(self.admin)
        response = self.client.post(_reject_url(product.pk), {'reason': reason})

        self.assertRedirects(response, DASHBOARD_PENDING + '?result=rejected')
        product.refresh_from_db()
        self.assertEqual(product.status, 'rejected')

        notice = RejectionNotice.objects.get(product=product)
        self.assertEqual(notice.owner, self.seller)
        self.assertEqual(notice.reason, reason)

        result_page = self.client.get(DASHBOARD_PENDING + '?result=rejected')
        self.assertContains(result_page, '驳回成功')

        self._login(self.seller)
        profile = self.client.get(reverse('profile'))
        self.assertContains(profile, '待审核-驳回')
        self.assertContains(profile, reason)

    def test_reason_is_trimmed_before_storage(self):
        product = self._make_product('待审核-去空白')
        self._login(self.admin)
        self.client.post(_reject_url(product.pk), {'reason': '  排版不清，请重传  '})
        notice = RejectionNotice.objects.get(product=product)
        self.assertEqual(notice.reason, '排版不清，请重传')

    # ---------- 空理由：不写库、不改状态、不生成通知，中文表单错误 ----------
    def test_blank_reason_does_not_write_and_shows_chinese_error(self):
        product = self._make_product('待审核-空理由')
        notices_before = RejectionNotice.objects.count()
        self._login(self.admin)

        cases = [
            ('空字符串', {'reason': ''}),
            ('纯空白', {'reason': '   \t\n  '}),
            ('缺少字段', {}),
        ]
        for label, data in cases:
            with self.subTest(case=label):
                response = self.client.post(_reject_url(product.pk), data)
                self.assertEqual(response.status_code, 200)
                self.assertTemplateUsed(response, 'dashboard/pending_products.html')
                self.assertContains(response, '驳回理由不能为空')
                product.refresh_from_db()
                self.assertEqual(product.status, 'pending')
                self.assertEqual(RejectionNotice.objects.count(), notices_before)

    def test_error_highlighted_only_on_its_own_form(self):
        first = self._make_product('待审核-甲表单')
        second = self._make_product('待审核-乙表单')
        self._login(self.admin)
        response = self.client.post(_reject_url(second.pk), {'reason': '  '})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode().count('驳回理由不能为空'), 1)
        # 合法商品的表单仍是空的普通文本域。
        self.assertContains(response, f'id="reason-{first.pk}"')
        self.assertContains(response, f'id="reason-{second.pk}"')

    # ---------- 学生越权：403，不泄露商品，写操作无效 ----------
    def test_student_is_forbidden_on_list_and_all_write_endpoints(self):
        product = self._make_product('待审核-学生越权')
        notices_before = RejectionNotice.objects.count()
        self._login(self.student)

        with self.subTest('列表 GET'):
            response = self.client.get(DASHBOARD_PENDING)
            self.assertEqual(response.status_code, 403)
            self.assertNotIn('待审核-学生越权', response.content.decode())

        with self.subTest('后台首页 GET'):
            self.assertEqual(self.client.get(reverse('dashboard_home')).status_code, 403)

        with self.subTest('通过 POST'):
            self.assertEqual(self.client.post(_approve_url(product.pk)).status_code, 403)

        with self.subTest('驳回 POST'):
            self.assertEqual(
                self.client.post(_reject_url(product.pk), {'reason': '越权驳回'}).status_code,
                403,
            )

        product.refresh_from_db()
        self.assertEqual(product.status, 'pending')
        self.assertEqual(RejectionNotice.objects.count(), notices_before)

    # ---------- 匿名：302 到登录页并带 next，写操作无效 ----------
    def test_anonymous_redirected_with_next(self):
        product = self._make_product('待审核-匿名')
        notices_before = RejectionNotice.objects.count()

        targets = [
            ('列表 GET', self.client.get(DASHBOARD_PENDING), DASHBOARD_PENDING),
            ('首页 GET', self.client.get(reverse('dashboard_home')), '/dashboard/'),
            ('通过 POST', self.client.post(_approve_url(product.pk)), _approve_url(product.pk)),
            (
                '驳回 POST',
                self.client.post(_reject_url(product.pk), {'reason': '匿名驳回'}),
                _reject_url(product.pk),
            ),
        ]
        for label, response, next_path in targets:
            with self.subTest(case=label):
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith('/login/?next='))
                self.assertIn(next_path, response.url)

        product.refresh_from_db()
        self.assertEqual(product.status, 'pending')
        self.assertEqual(RejectionNotice.objects.count(), notices_before)

    # ---------- 非 pending / 不存在：404，无状态变化与通知 ----------
    def test_non_pending_and_nonexistent_return_404(self):
        approved = self._make_product('已上架-目标', status='approved')
        rejected = self._make_product('已驳回-目标', status='rejected')
        offline = self._make_product('已下架-目标', status='offline')
        notices_before = RejectionNotice.objects.count()
        self._login(self.admin)

        for product in (approved, rejected, offline):
            for target_pk in (product.pk, 999999):
                with self.subTest(pk=target_pk, status=product.status, action='approve'):
                    self.assertEqual(self.client.post(_approve_url(target_pk)).status_code, 404)
                with self.subTest(pk=target_pk, status=product.status, action='reject'):
                    self.assertEqual(
                        self.client.post(
                            _reject_url(target_pk), {'reason': '合法理由'}
                        ).status_code,
                        404,
                    )

        for product in (approved, rejected, offline):
            product.refresh_from_db()
        self.assertEqual(approved.status, 'approved')
        self.assertEqual(rejected.status, 'rejected')
        self.assertEqual(offline.status, 'offline')
        self.assertEqual(RejectionNotice.objects.count(), notices_before)

    # ---------- 重复提交：404，不产生第二条通知 ----------
    def test_duplicate_approve_returns_404(self):
        product = self._make_product('待审核-重复通过')
        self._login(self.admin)
        self.assertEqual(self.client.post(_approve_url(product.pk)).status_code, 302)
        self.assertEqual(self.client.post(_approve_url(product.pk)).status_code, 404)
        self.assertEqual(
            self.client.post(_reject_url(product.pk), {'reason': '合法理由'}).status_code,
            404,
        )
        product.refresh_from_db()
        self.assertEqual(product.status, 'approved')
        self.assertEqual(RejectionNotice.objects.count(), 0)

    def test_duplicate_reject_does_not_create_second_notice(self):
        product = self._make_product('待审核-重复驳回')
        self._login(self.admin)
        self.assertEqual(
            self.client.post(_reject_url(product.pk), {'reason': '第一次理由'}).status_code,
            302,
        )
        self.assertEqual(RejectionNotice.objects.filter(product=product).count(), 1)

        self.assertEqual(
            self.client.post(_reject_url(product.pk), {'reason': '第二次理由'}).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(_approve_url(product.pk)).status_code, 404
        )
        product.refresh_from_db()
        self.assertEqual(product.status, 'rejected')
        self.assertEqual(RejectionNotice.objects.filter(product=product).count(), 1)
        self.assertEqual(
            RejectionNotice.objects.get(product=product).reason, '第一次理由'
        )

    # ---------- 重提后再审：商品回到待审核区，可再次审核 ----------
    def test_resubmitted_product_reappears_and_can_be_reapproved(self):
        product = self._make_product('待审核-重提')
        self._login(self.admin)
        self.client.post(_reject_url(product.pk), {'reason': '请修改后重提'})
        product.refresh_from_db()
        self.assertEqual(product.status, 'rejected')
        self.assertNotContains(self.client.get(DASHBOARD_PENDING), '待审核-重提')

        # 卖家经模型层重新提交（2.3 的唯一流转入口），回到 pending。
        product.refresh_from_db()
        product.resubmit()
        product.refresh_from_db()
        self.assertEqual(product.status, 'pending')
        self.assertContains(self.client.get(DASHBOARD_PENDING), '待审核-重提')

        response = self.client.post(_approve_url(product.pk))
        self.assertRedirects(response, DASHBOARD_PENDING + '?result=approved')
        product.refresh_from_db()
        self.assertEqual(product.status, 'approved')

    # ---------- 写接口仅 POST + CSRF，GET/HEAD 只读 ----------
    def test_write_endpoints_reject_get_and_head(self):
        product = self._make_product('待审核-方法')
        self._login(self.admin)
        with self.subTest('approve GET'):
            self.assertEqual(self.client.get(_approve_url(product.pk)).status_code, 405)
        with self.subTest('approve HEAD'):
            self.assertEqual(self.client.head(_approve_url(product.pk)).status_code, 405)
        with self.subTest('reject GET'):
            self.assertEqual(self.client.get(_reject_url(product.pk)).status_code, 405)
        with self.subTest('reject HEAD'):
            self.assertEqual(self.client.head(_reject_url(product.pk)).status_code, 405)
        product.refresh_from_db()
        self.assertEqual(product.status, 'pending')
        self.assertEqual(RejectionNotice.objects.count(), 0)

    def test_write_endpoints_enforce_csrf(self):
        product = self._make_product('待审核-CSRF')
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.admin)

        with self.subTest('approve'):
            self.assertEqual(
                csrf_client.post(_approve_url(product.pk)).status_code, 403
            )
        with self.subTest('reject'):
            self.assertEqual(
                csrf_client.post(
                    _reject_url(product.pk), {'reason': '合法理由'}
                ).status_code,
                403,
            )
        product.refresh_from_db()
        self.assertEqual(product.status, 'pending')
        self.assertEqual(RejectionNotice.objects.count(), 0)

    # ---------- 隐私：学号仅管理员可见，QQ/微信不出现在普通详情页 ----------
    def test_public_detail_does_not_expose_student_id_or_contacts(self):
        product = self._make_product('已上架-隐私', status='approved')
        response = self.client.get(reverse('product_detail', args=[product.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, '20260002')
        self.assertNotContains(response, '123456789')
        self.assertNotContains(response, 'seller_wechat_001')
