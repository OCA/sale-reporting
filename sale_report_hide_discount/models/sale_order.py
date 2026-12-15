# Copyright 2026 Akretion (https://www.akretion.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = "sale.order"

    show_discount = fields.Boolean(
        string="Show Discount to Customer",
        help="Checked: discount column on the quotation PDF and the portal. "
        "Otherwise the unit price shown is the discounted one.",
    )

    def _show_discount_in_report(self):
        """Discount shown to the customer: asked on the order, and the internal
        user printing it is allowed to see the discounts"""
        self.ensure_one()
        user = self.env.user
        return self.show_discount and (
            not user._is_internal() or user.has_group("sale.group_discount_per_so_line")
        )
