// The guides of the alignment of the canvas.
//
// The guides show where the element that is dragged aligns with another
// element of the same page.  The calculation itself lives in
// `utils/alignmentGuides.js`, which knows nothing about the store, so that
// it can be proved with node.
//
// The guides are only computed for an element that is a direct child of a
// page.  The position of an element is stored relative to its parent, so an
// element inside a relative container has no position on the page, and a
// guide against such an element would show a wrong line.

import { useMainStore } from "../store/MainStore";
import { theAlignmentGuides } from "../utils/alignmentGuides";

/**
 * The rectangle of an element, relative to its parent.
 *
 * @param {object|null} theElement
 * @returns {{left: number, top: number, width: number, height: number}|null}
 */
const theRectOf = (theElement) => {
	if (!theElement) return null;

	return {
		left: Number.parseFloat(theElement.startX) || 0,
		top: Number.parseFloat(theElement.startY) || 0,
		width: Number.parseFloat(theElement.width) || 0,
		height: Number.parseFloat(theElement.height) || 0,
	};
};

/**
 * The guides of the element that is dragged, and the page they belong to.
 *
 * @param {object|null} theElement the element that is dragged
 */
export function updateTheAlignmentGuides(theElement) {
	const MainStore = useMainStore();

	const thePage = theElement?.parent;
	if (!thePage || thePage.type !== "page") {
		clearTheAlignmentGuides();
		return;
	}

	const theSelected = new Set(
		MainStore.getCurrentElementsValues
			.filter((theCurrent) => !!theCurrent)
			.map((theCurrent) => theCurrent.id),
	);

	const theOthers = [];
	for (const theOther of Object.values(MainStore.currentElements)) {
		if (!theOther || theOther === theElement) continue;
		if (theSelected.has(theOther.id)) continue;
		if (theOther.parent !== thePage) continue;

		const theRect = theRectOf(theOther);
		if (!theRect) continue;
		theOthers.push(theRect);
	}

	const theGuides = theAlignmentGuides(theRectOf(theElement), theOthers);

	MainStore.alignmentGuides = {
		page: thePage,
		guides: theGuides,
	};
}

/**
 * The guides are removed when the drag ends, so that no line stays on the
 * page after the element was dropped.
 */
export function clearTheAlignmentGuides() {
	const MainStore = useMainStore();
	MainStore.alignmentGuides = null;
}
