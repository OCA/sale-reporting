# Copyright 2017 Simone Rubino - Agile Business Group
# Copyright 2018 Tecnativa - Pedro M. Baeza
# Copyright 2021 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).

from odoo import Command
from odoo.tests import Form, TransactionCase
from odoo.tools.safe_eval import safe_eval


class TestAccountInvoiceReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.ref("base.main_company")
        cls.base_comment_model = cls.env["base.comment.template"]
        # Create comment related to sale model
        cls.sale_before_comment = cls._create_comment_sale_template(
            cls, "sale.order", "before_lines"
        )
        cls.sale_after_comment = cls._create_comment_sale_template(
            cls, "sale.order", "after_lines"
        )
        # Create comment related to move model
        cls.move_before_comment = cls._create_comment_sale_template(
            cls, "account.move", "before_lines"
        )
        cls.move_after_comment = cls._create_comment_sale_template(
            cls, "account.move", "after_lines"
        )
        # Create partner
        cls.partner = cls.env["res.partner"].create({"name": "Partner Test"})
        cls.partner.base_comment_template_ids = [
            (4, cls.sale_before_comment.id),
            (4, cls.sale_after_comment.id),
            (4, cls.move_before_comment.id),
            (4, cls.move_after_comment.id),
        ]
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test product",
                "sale_ok": True,
                "type": "service",
                "list_price": 10,
                "invoice_policy": "order",
            }
        )
        cls.sale_order = cls._create_sale_order(cls)
        cls.sale_order.action_confirm()

    def _create_sale_order(self):
        sale_form = Form(self.env["sale.order"])
        sale_form.partner_id = self.partner
        with sale_form.order_line.new() as line_form:
            line_form.product_id = self.product
        return sale_form.save()

    def _create_comment_sale_template(self, models, position):
        return self.base_comment_model.create(
            {
                "name": "Comment " + position,
                "company_id": self.company.id,
                "position": position,
                "text": "Text " + position,
                "models": models,
            }
        )

    def test_comments_in_sale_order_report(self):
        self.sale_order._compute_comment_template_ids()
        res = self.env["ir.actions.report"]._render_qweb_html(
            "sale.report_saleorder", self.sale_order.ids
        )
        self.assertRegex(str(res[0]), self.sale_before_comment.text)
        self.assertRegex(str(res[0]), self.sale_after_comment.text)

    def test_comments_in_generated_invoice(self):
        invoice = self.sale_order._create_invoices()[0]
        self.assertTrue(self.move_before_comment in invoice.comment_template_ids)
        self.assertTrue(self.move_after_comment in invoice.comment_template_ids)
        self.assertFalse(self.sale_before_comment in invoice.comment_template_ids)
        self.assertFalse(self.sale_after_comment in invoice.comment_template_ids)
        res = self.env["ir.actions.report"]._render_qweb_html(
            "account.report_invoice", invoice.ids
        )
        self.assertRegex(str(res[0]), self.move_before_comment.text)
        self.assertRegex(str(res[0]), self.move_after_comment.text)

    def test_comments_in_sale_order(self):
        self.sale_order._compute_comment_template_ids()
        self.assertTrue(self.sale_after_comment in self.sale_order.comment_template_ids)
        self.assertTrue(
            self.sale_before_comment in self.sale_order.comment_template_ids
        )

    def test_menu_comment_template(self):
        menu = self.env.ref("sale_comment_template.menu_base_comment_template_sale")
        action = menu.action
        self.assertEqual(
            action,
            self.env.ref("sale_comment_template.action_sale_order_comment_template"),
        )
        user = self.env["res.users"].create(
            {
                "name": "Sale Comment Manager",
                "login": "sale_comment_manager",
                "company_id": self.company.id,
                "company_ids": [Command.set(self.company.ids)],
                "group_ids": [
                    Command.set(self.env.ref("sales_team.group_sale_manager").ids)
                ],
            }
        )
        self.assertIn(
            menu.id, self.env["ir.ui.menu"].with_user(user)._visible_menu_ids()
        )
        model = (
            self.env[action.res_model]
            .with_user(user)
            .with_context(**safe_eval(action.context or "{}"))
        )
        views = model.get_views(action.views + [(False, "search")])
        self.assertEqual(set(views["views"]), {"list", "form", "search"})
        records = model.search(safe_eval(action.domain or "[]"))
        self.assertIn(self.sale_before_comment, records)
        self.assertIn(self.sale_after_comment, records)
        self.assertNotIn(self.move_before_comment, records)
        self.assertEqual(model.new({}).models, "sale.order")
        salesman = self.env["res.users"].create(
            {
                "name": "Sale Comment User",
                "login": "sale_comment_user",
                "company_id": self.company.id,
                "company_ids": [Command.set(self.company.ids)],
                "group_ids": [
                    Command.set(self.env.ref("sales_team.group_sale_salesman").ids)
                ],
            }
        )
        records = (
            self.env[action.res_model]
            .with_user(salesman)
            .search(safe_eval(action.domain or "[]"))
        )
        self.assertIn(self.sale_before_comment, records)
        records.read(["name", "text"])
