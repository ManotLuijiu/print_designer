// Keep the milestone share and contract rate in this Sales Invoice's Items grid.
const pdMilestonePortion = "pd_custom_invoice_portion";

async function pdLoadMilestoneContractRates(frm, grid) {
	const invoice = frm.doc;
	const orders = new Set(
		(invoice.items || [])
			.filter((item) => !Number(item.pd_custom_milestone_contract_rate_billing) &&
				Number(item[pdMilestonePortion]) > 0 && item.so_detail && item.sales_order)
			.map((item) => item.sales_order),
	);
	const rates = new Map();
	grid.pd_milestone_contract_rates = rates;

	await Promise.all(Array.from(orders, async (order) => {
		const query = new URLSearchParams({ doctype: "Sales Order", name: order });
		try {
			const response = await fetch("/api/method/frappe.client.get?" + query);
			if (!response.ok) return;
			const { message } = await response.json();
			for (const item of message?.items || []) {
				if (item.rate != null) rates.set(item.name, { order, itemCode: item.item_code, rate: item.rate });
			}
		} catch {
			// Keep the billing rate visible when the order cannot be read.
		}
	}));
	if (frm.doc !== invoice || grid.pd_milestone_contract_rates !== rates) return;

	const rate = grid.docfields.find((df) => df.fieldname === "rate");
	for (const row of grid.grid_rows) pdRenderMilestoneRate(row, rate);
}

function pdRenderMilestoneRate(row, rate) {
	if (row.doc && rate) {
		row.columns.rate?.static_area.html(row._format_static_value(row.doc.rate, rate, row.doc));
	}
}

console.log("[PD Milestone Grid] registering Items layout");
frappe.ui.form.on("Sales Invoice", {
	refresh(frm) {
		const grid = frm.fields_dict.items?.grid;
		const portion = pdMilestonePortion;
		console.log("[PD Milestone Grid] refresh", { grid: !!grid, fields: grid?.docfields?.length });
		if (!grid?.docfields?.some((df) => df.fieldname === portion)) return;
		if (grid.pd_milestone_columns) return pdLoadMilestoneContractRates(frm, grid);

		$(frm.wrapper).on("grid-row-render.pd_milestone_rate", (_event, row) => {
			if (row.grid !== grid || !row.doc || row.pd_milestone_rate_formatter) return;
			const column = row.columns.rate;
			if (!column) return;

			const format = row._format_static_value;
			row._format_static_value = function (value, df, doc) {
				const item = this.doc;
				if (df?.fieldname === "rate" && Number(item?.[portion]) > 0 &&
					!Number(item.pd_custom_milestone_contract_rate_billing)) {
					const source = grid.pd_milestone_contract_rates?.get(item.so_detail);
					if (source && source.order === item.sales_order && source.itemCode === item.item_code) {
						value = source.rate;
					}
				}
				return format.call(this, value, df, doc);
			};
			row.pd_milestone_rate_formatter = true;
			pdRenderMilestoneRate(row, grid.docfields.find((df) => df.fieldname === "rate"));
		});

		const original = grid.setup_user_defined_columns;
		grid.setup_user_defined_columns = function () {
			original.call(this);
			const saved = this.user_defined_columns || [];
			const defaults = [
				["item_code", 4], ["qty", 1], ["rate", 2], ["amount", 2],
			];
			let columns = saved.length
				? saved.map((df) => ({ ...df }))
				: defaults.map(([fieldname, width]) => {
					const df = this.docfields.find((field) => field.fieldname === fieldname);
					return df && { ...df, in_list_view: 1, columns: width };
				}).filter(Boolean);
			const rate = columns.findIndex((df) => df.fieldname === "rate");
			if (rate < 0) return; // A deliberate layout without Rate stays intact.

			const existing = columns.find((df) => df.fieldname === portion);
			const definition = this.docfields.find((df) => df.fieldname === portion);
			columns = columns.filter((df) => df.fieldname !== portion);
			columns.splice(columns.findIndex((df) => df.fieldname === "rate") + 1, 0, {
				...(existing || definition), in_list_view: 1, columns: 1,
			});

			// Reserve one grid unit for the row number. Reduce wide columns only
			// as needed; do not discard saved columns or persist over preferences.
			for (const df of columns) df.columns = Number(df.columns) || 2;
			let overflow = columns.reduce((sum, df) => sum + df.columns, 0) - 10;
			while (overflow > 0) {
				const widest = columns.reduce((best, df) => df.columns > best.columns ? df : best);
				if (widest.columns <= 1) break;
				widest.columns -= 1;
				overflow -= 1;
			}
			this.user_defined_columns = columns;
		};
		grid.pd_milestone_columns = true;
		grid.reset_grid();
		return pdLoadMilestoneContractRates(frm, grid);
	},
});
