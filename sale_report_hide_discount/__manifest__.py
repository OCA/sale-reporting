# Copyright 2026 Akretion (https://www.akretion.com)
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
{
    "name": "Sale Order Report Hide Discount",
    "summary": "Show the discount to the customer only when asked on the order",
    "version": "20.0.1.0.0",
    "development_status": "Beta",
    "category": "Sales",
    "website": "https://github.com/OCA/sale-reporting",
    "author": "Akretion, Odoo Community Association (OCA)",
    "license": "AGPL-3",
    "depends": ["sale"],
    "maintainers": ["bealdav"],
    "data": [
        "views/sale_order.xml",
        "views/sale_report.xml",
    ],
}
