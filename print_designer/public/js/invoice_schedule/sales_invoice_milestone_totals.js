// Let the standard calculator do pricing first, then apply the milestone
// percentage before discounts, taxes, and the document totals are calculated.
(() => {
	const controller = cur_frm.cscript;
	const calculate = controller.calculate_item_values;
	controller.calculate_item_values = function () {
		calculate.call(this);
		const doc = this.frm.doc;
		if (doc.doctype !== "Sales Invoice" || doc.is_consolidated || this.discount_amount_applied) return;

		for (const item of doc.items || []) {
			const portion = flt(item.pd_custom_invoice_portion);
			if (!Number(item.pd_custom_milestone_contract_rate_billing) ||
				!item.sales_order || !item.so_detail || !portion) continue;

			let qty = this.get_billed_qty(item);
			if (!qty && doc.is_return) qty = -1;
			else if (!qty && doc.is_debit_note) qty = 1;

			item.amount = item.net_amount = flt(qty * item.rate * portion / 100, precision("amount", item));
			item.net_rate = flt(item.rate * portion / 100, precision("net_rate", item));
			this.set_in_company_currency(item, ["amount", "net_amount", "net_rate"]);
		}
	};
})();
