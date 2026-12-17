# Changelog

## [17.0.1.10.1] - 2026-12-17

### Fixed

- Include allocated internal taxes in the WSFEX item amounts for export invoices. Adjust the unit price and any discount in `_get_line_details` to reconcile the item and invoice totals. [TKT 7971](https://www.aitic.com.ar/web#id=8473&model=helpdesk.ticket&view_type=form)
