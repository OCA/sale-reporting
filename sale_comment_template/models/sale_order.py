# Copyright 2013-2014 Nicolas Bessi (Camptocamp SA)
# Copyright 2021 Tecnativa - Víctor Martínez
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo import models


class SaleOrder(models.Model):
    _name = "sale.order"
    _inherit = ["sale.order", "comment.template"]  # noqa: RUF012
