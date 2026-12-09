// The alignment guides and the ruler of the page.
//
// A guide is the line that shows where the element that is dragged aligns
// with another element of the same page: the left, the centre and the right
// edge of the one element against the left, the centre and the right edge of
// the other one, and the top, the middle and the bottom edge the same way.
//
// The ruler shows the size of the page in millimetres.  The designer draws
// the page in the pixels of the screen (96 dpi), so a millimetre is
// 96 / 25.4 pixels.  The grid of the page is drawn in millimetres too, with
// a cell of 10 mm and a major cell of 50 mm.
//
// The module knows nothing about Vue and nothing about the store, so that
// the behaviour of the guides and of the ruler can be proved with node.

/** The pixels of one millimetre on the screen (96 dpi). */
export const PIXELS_PER_MM = 96 / 25.4;

/** The distance between two ticks of the ruler, in millimetres. */
export const RULER_STEP_MM = 10;

/** The distance between two labels of the ruler, in millimetres. */
export const RULER_LABEL_STEP_MM = 50;

/** The tolerance of a guide, in the pixels of the screen. */
export const GUIDE_TOLERANCE = 4;

/**
 * The edges of a rectangle that can align with the edge of another one.
 *
 * @param {{left: number, top: number, width: number, height: number}|null} theRect
 * @returns {{x: Array<{kind: string, position: number}>, y: Array<{kind: string, position: number}>}}
 */
export const theAlignmentsOf = (theRect) => {
	if (!theRect) return { x: [], y: [] };

	const theLeft = Number(theRect.left) || 0;
	const theTop = Number(theRect.top) || 0;
	const theWidth = Number(theRect.width) || 0;
	const theHeight = Number(theRect.height) || 0;

	return {
		x: [
			{ kind: "left", position: theLeft },
			{ kind: "center", position: theLeft + theWidth / 2 },
			{ kind: "right", position: theLeft + theWidth },
		],
		y: [
			{ kind: "top", position: theTop },
			{ kind: "middle", position: theTop + theHeight / 2 },
			{ kind: "bottom", position: theTop + theHeight },
		],
	};
};

/**
 * The guides of the element that is dragged against the other elements.
 *
 * The guide is drawn at the middle of the two edges that align, so that the
 * line is the same for the edge of the one element and for the edge of the
 * other one.
 *
 * There is one guide per axis: the alignment that is the closest wins.  An
 * element of the same size as the other one would otherwise show three
 * lines on the same axis (the left edges, the centres and the right edges),
 * and the user would see a wall of lines instead of the place where the
 * element lines up.  The first alignment wins when two are equally close,
 * and the order of the edges is the left, the centre and the right edge.
 *
 * @param {{left: number, top: number, width: number, height: number}|null} theDragged
 * @param {Array<{left: number, top: number, width: number, height: number}>} theOthers
 * @param {number} theTolerance
 * @returns {Array<{axis: string, position: number, kind: string, otherKind: string}>}
 */
export const theAlignmentGuides = (
	theDragged,
	theOthers,
	theTolerance = GUIDE_TOLERANCE,
) => {
	const theGuides = [];
	if (!theDragged) return theGuides;

	const theAlignments = theAlignmentsOf(theDragged);

	for (const theAxis of ["x", "y"]) {
		let theBest = null;

		for (const theOther of theOthers || []) {
			if (!theOther) continue;

			const theOtherAlignments = theAlignmentsOf(theOther);

			for (const theAlignment of theAlignments[theAxis]) {
				for (const theOtherAlignment of theOtherAlignments[theAxis]) {
					const theDistance = Math.abs(
						theAlignment.position - theOtherAlignment.position,
					);
					if (theDistance > theTolerance) continue;
					if (theBest && theBest.distance <= theDistance) continue;

					theBest = {
						axis: theAxis,
						position:
							(theAlignment.position +
								theOtherAlignment.position) /
							2,
						kind: theAlignment.kind,
						otherKind: theOtherAlignment.kind,
						distance: theDistance,
					};
				}
			}
		}

		if (theBest) {
			theGuides.push({
				axis: theBest.axis,
				position: theBest.position,
				kind: theBest.kind,
				otherKind: theBest.otherKind,
			});
		}
	}

	return theGuides;
};

/**
 * The ticks of the ruler of a page.
 *
 * A tick every 10 mm, a label every 50 mm.  The position of a tick is the
 * position on the page, in the pixels of the screen.
 *
 * @param {number} theLengthInPixels the length of the ruler, in pixels
 * @returns {Array<{position: number, millimeters: number, label: string|null}>}
 */
export const theRulerTicks = (theLengthInPixels) => {
	const theTicks = [];
	const theLength = Number(theLengthInPixels) || 0;

	for (let theMillimeters = 0; ; theMillimeters += RULER_STEP_MM) {
		const thePosition = theMillimeters * PIXELS_PER_MM;
		if (thePosition > theLength) break;

		const theHasLabel = theMillimeters % RULER_LABEL_STEP_MM === 0;
		theTicks.push({
			position: thePosition,
			millimeters: theMillimeters,
			label: theHasLabel ? String(theMillimeters) : null,
		});
	}

	return theTicks;
};
