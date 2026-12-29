# Copyright 2026 Akretion (https://www.akretion.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from lxml import html

from odoo import Command

from odoo.addons.base.tests.common import BaseCommon


class TestReport(BaseCommon):
    _test_user_groups = (
        "sales_team.group_sale_manager",
        "sale.group_discount_per_so_line",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.user_no_discount = (
            cls.env["res.users"]
            .sudo()
            .create(
                {
                    "name": "Salesman without discount",
                    "login": "no_discount",
                    "group_ids": [
                        Command.set([cls.env.ref("sales_team.group_sale_salesman").id])
                    ],
                }
            )
        )
        partner = cls.env["res.partner"].create({"name": "Customer"})
        product = cls.env["product.product"].create({"name": "Product"})
        cls.order = cls.env["sale.order"].create(
            {
                "partner_id": partner.id,
                "user_id": cls.user_no_discount.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": product.id,
                            "price_unit": 1000,
                            "discount": 10,
                            "tax_ids": False,
                        }
                    )
                ],
            }
        )

    def _cell(self, name, user=None):
        report = (
            self.env["ir.actions.report"]
            .with_user(user or self.env.user)
            ._render_qweb_html("sale.action_report_saleorder", self.order.ids)[0]
        )
        cells = html.fromstring(report).xpath(f"//td[@name='{name}']")
        return cells and " ".join(cells[0].text_content().split())

    def test_discount_hidden(self):
        self.assertFalse(self._cell("td_product_discount"))
        self.assertIn("900", self._cell("td_product_priceunit"))

    def test_discount_shown(self):
        self.order.show_discount = True
        self.assertIn("10", self._cell("td_product_discount"))
        self.assertIn("1,000", self._cell("td_product_priceunit"))

    def test_discount_user_not_allowed(self):
        self.order.show_discount = True
        self.assertFalse(self._cell("td_product_discount", self.user_no_discount))
        self.assertIn("900", self._cell("td_product_priceunit", self.user_no_discount))
