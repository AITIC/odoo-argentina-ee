from decimal import Decimal
from unittest.mock import Mock, patch

from odoo import Command, fields
from odoo.addons.l10n_ar.tests.common import TestAr


class TestWsfexInternalTaxes(TestAr):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.export_journal = cls._create_journal(cls, 'wsfex', {
            'l10n_ar_afip_pos_system': 'FEEWS',
            'l10n_ar_afip_pos_number': 7,
        })
        cls.tax_internal.amount = 16.28

    def _create_export(self, lines):
        common_line_values = {
            'product_id': self.product_iva_21.id,
            'account_id': self.company_data['default_account_revenue'].id,
        }
        return self.env['account.move'].create({
            'move_type': 'out_invoice',
            'partner_id': self.res_partner_barcelona_food.id,
            'journal_id': self.export_journal.id,
            'l10n_latam_document_type_id': self.env.ref('l10n_ar.dc_e_f').id,
            'l10n_latam_document_number': '00007-00000440',
            'invoice_date': fields.Date.today(),
            'invoice_line_ids': [Command.create(dict(common_line_values, **line)) for line in lines],
        })

    def _get_request(self, invoice):
        client = Mock()
        client.get_type.return_value = list
        with patch.object(type(invoice), '_get_permissions', return_value=[]):
            request = invoice.wsfex_get_cae_request(1, client)
        self.assertEqual(
            Decimal(request['Imp_total']),
            sum(Decimal(item['Pro_total_item']) for item in request['Items']),
        )
        return request

    def test_internal_tax_is_included_only_in_the_taxed_item(self):
        invoice = self._create_export([
            {'name': 'Beer', 'quantity': 240, 'price_unit': 2084.07,
             'tax_ids': [Command.set((self.tax_iva_exento | self.tax_internal).ids)]},
            {'name': 'Exempt product', 'quantity': 1, 'price_unit': 100,
             'tax_ids': [Command.set(self.tax_iva_exento.ids)]},
        ])
        request = self._get_request(invoice)
        taxed, exempt = request['Items']
        self.assertEqual(request['Imp_total'], '581705.58')
        self.assertEqual(taxed['Pro_total_item'], '581605.58')
        self.assertEqual(taxed['Pro_precio_uni'], '2423.356583')
        self.assertEqual(exempt['Pro_total_item'], '100.00')
        self.assertEqual(exempt['Pro_precio_uni'], 100)
        self.assertAlmostEqual(invoice.amount_tax, 81428.78, places=2)

    def test_internal_tax_included_in_price_with_discount(self):
        self.tax_internal.price_include = True
        invoice = self._create_export([
            {'name': 'Beer', 'quantity': 2, 'price_unit': 116.28, 'discount': 10,
             'tax_ids': [Command.set((self.tax_iva_exento | self.tax_internal).ids)]},
        ])
        item = self._get_request(invoice)['Items'][0]
        self.assertEqual(item['Pro_total_item'], '209.30')
        self.assertEqual(item['Pro_precio_uni'], '116.280000')
        self.assertEqual(item['Pro_bonificacion'], '23.260000')

    def test_globally_rounded_internal_tax_is_allocated_to_items(self):
        self.company_ri.tax_calculation_rounding_method = 'round_globally'
        invoice = self._create_export([
            {'name': name, 'quantity': 1, 'price_unit': 0.03,
             'tax_ids': [Command.set(self.tax_internal.ids)]}
            for name in ('First item', 'Second item')
        ])
        self.assertEqual(self._get_request(invoice)['Imp_total'], '0.07')
