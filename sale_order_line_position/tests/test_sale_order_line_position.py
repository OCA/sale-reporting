# Copyright 2021 Camptocamp SA
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl)
from lxml import html

from odoo import Command
from odoo.tests import TransactionCase


class TestSaleOrderLinePosition(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(context=dict(cls.env.context, tracking_disable=True))
        cls.partner = cls.env["res.partner"].create(
            {
                "name": "Test Partner",
            }
        )
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Product",
                "list_price": 100.0,
            }
        )

    def setUp(self):
        super().setUp()
        self.order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_id": self.product.uom_id.id,
                            "product_uom_qty": 3.0,
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "display_type": "line_section",
                            "name": "Section",
                        },
                    ),
                    (
                        0,
                        0,
                        {
                            "product_id": self.product.id,
                            "product_uom_id": self.product.uom_id.id,
                            "product_uom_qty": 5.0,
                        },
                    ),
                ],
            }
        )

    def test_new_line_position(self):
        """Check that new line created get a new incremental position number."""
        line1 = self.order.order_line[0]
        self.assertEqual(line1.position, 1)
        self.assertEqual(line1.position_formatted, "001")
        line2 = self.order.order_line[1]
        self.assertEqual(line2.position, 0)
        self.assertEqual(line2.position_formatted, "")
        line3 = self.env["sale.order.line"].create(
            [
                {
                    "order_id": self.order.id,
                    "product_id": self.product.id,
                    "product_uom_id": self.product.uom_id.id,
                    "product_uom_qty": 9.0,
                },
            ]
        )
        self.assertEqual(line3.position, 3)
        self.assertEqual(line3.position_formatted, "003")

    def test_unlink_line(self):
        """Check that when line are being removed position are recomputed."""
        self.order.order_line[0].unlink()
        self.assertEqual(len(self.order.order_line), 2)
        self.assertEqual(self.order.order_line[1].position, 1)

    def test_unlink_no_recompute_line(self):
        """Check that when  parameter disable_sale_position_recompute is True
        and line are being removed position are not recomputed."""
        self.order.company_id.disable_sale_position_recompute = True
        self.order.order_line[0].unlink()
        self.assertEqual(len(self.order.order_line), 2)
        self.assertEqual(self.order.order_line[1].position, 2)

    def test_locked_positions(self):
        """Check that when order is sent, position are not recomputed."""
        new_line = self.env["sale.order.line"].create(
            [
                {
                    "order_id": self.order.id,
                    "product_id": self.product.id,
                    "product_uom_id": self.product.uom_id.id,
                    "product_uom_qty": 15.0,
                },
            ]
        )
        self.assertEqual(new_line.position, 3)
        self.order.state = "sent"
        self.order.order_line[0].unlink()
        self.assertEqual(new_line.position, 3)

    def _get_report_rows(self, order):
        """Return the row name and the cells of every row of the lines table."""
        content = self.env["ir.actions.report"]._render_qweb_html(
            "sale.action_report_saleorder", order.ids
        )[0]
        table = html.fromstring(content).xpath("//table[hasclass('o_main_table')]")[0]
        return [(row.get("name"), row.xpath("./th|./td")) for row in table.iter("tr")]

    def _assert_rows_match_header(self, rows):
        width = len(rows[0][1])
        for name, cells in rows[1:]:
            if cells[-1].get("colspan") in ("99", "100"):
                continue  # full width row
            colspan = sum(int(cell.get("colspan", 1)) for cell in cells)
            self.assertEqual(colspan, width, f"Row {name} is not aligned")

    def test_report_section_columns(self):
        """Section totals and collapsed sections stay in the amount column."""
        line_vals = {"product_id": self.product.id, "price_unit": 10.0}
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create({"display_type": "line_section", "name": "Section"}),
                    Command.create(line_vals),
                    Command.create(
                        {"display_type": "line_subsection", "name": "Subsection"}
                    ),
                    Command.create(dict(line_vals, discount=10.0)),
                    Command.create({"display_type": "line_note", "name": "Note"}),
                    Command.create(
                        {
                            "display_type": "line_section",
                            "name": "Collapsed",
                            "collapse_composition": True,
                        }
                    ),
                    Command.create(line_vals),
                ],
            }
        )
        rows = self._get_report_rows(order)
        names = [name for name, _cells in rows]
        self.assertIn("tr_section", names)
        self.assertIn("tr_section_group", names)
        self._assert_rows_match_header(rows)

    def test_report_combo_columns(self):
        """The line of a combo product shows its position."""
        combo = self.env["product.combo"].create(
            {
                "name": "Combo",
                "combo_item_ids": [Command.create({"product_id": self.product.id})],
            }
        )
        combo_product = self.env["product.product"].create(
            {
                "name": "Combo Product",
                "type": "combo",
                "combo_ids": [Command.set(combo.ids)],
            }
        )
        order = self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [Command.create({"product_id": combo_product.id})],
            }
        )
        rows = self._get_report_rows(order)
        self._assert_rows_match_header(rows)
        combo_cells = dict(rows)["tr_combo"]
        self.assertEqual(combo_cells[0].text_content().strip(), "001")
