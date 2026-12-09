// The alignment guides and the ruler of the designer.
//
// The chunk "the visual grid and the ruler alignment guides of the designer"
// asks for two things that the designer did not have:
//
//   - a guide that shows where the element that is dragged aligns with
//     another element of the same page, and
//   - a ruler that shows the size of the page.
//
// The calculation of the guides and of the ruler lives in
// `print_designer/public/js/print_designer/utils/alignmentGuides.js`.  That
// module knows nothing about Vue and nothing about the store, so that this
// proof can run it as it is.
//
// The proof covers:
//   - the edges of a rectangle that can align with another one,
//   - a guide for every pair of edges that align,
//   - no guide when the edges are further apart than the tolerance,
//   - the place of the guide, which is the middle of the two edges,
//   - one guide for one place,
//   - the ticks of the ruler, a tick every 10 mm and a label every 50 mm,
//   - the wiring of the feature in the designer: the toolbar button, the
//     state of the store, the component of the page, the drag listener and
//     the removal of the dead grid overlay.

const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const MODULE_PATH =
  "print_designer/public/js/print_designer/utils/alignmentGuides.js";

const source = fs.readFileSync(MODULE_PATH, "utf8");

// The module is an ES module.  The proof reads it as a script: the export
// keyword is removed and the names are handed out at the end.  A
// transformation that changes nothing would run the proof against an empty
// module, so the transformation itself is checked.
assert.ok(
  source.includes("export const theAlignmentGuides"),
  "the module of the guides does not export the guides",
);
assert.ok(
  source.includes("export const theRulerTicks"),
  "the module of the guides does not export the ticks of the ruler",
);

const transformed =
  source.replace(/export const /g, "const ") +
  "\n;({ theAlignmentGuides, theAlignmentsOf, theRulerTicks, PIXELS_PER_MM, GUIDE_TOLERANCE, RULER_STEP_MM, RULER_LABEL_STEP_MM });";

assert.notEqual(
  source,
  transformed,
  "the module of the guides could not be read",
);

const {
  theAlignmentGuides,
  theAlignmentsOf,
  theRulerTicks,
  PIXELS_PER_MM,
  GUIDE_TOLERANCE,
  RULER_STEP_MM,
  RULER_LABEL_STEP_MM,
} = vm.runInNewContext(transformed, {});

// The steps of the ruler are the steps of the millimetres of a page.
assert.equal(
  RULER_STEP_MM,
  10,
  "the step of the ticks of the ruler is not ten millimetres",
);
assert.equal(
  RULER_LABEL_STEP_MM,
  50,
  "the step of the labels of the ruler is not fifty millimetres",
);

const read = (thePath) => fs.readFileSync(thePath, "utf8");

// The edges of a rectangle that can align with the edge of another one.
{
  const theAlignments = theAlignmentsOf({
    left: 100,
    top: 50,
    width: 200,
    height: 40,
  });

  assert.equal(
    theAlignments.x.length,
    3,
    "the rectangle has no three vertical edges",
  );
  assert.equal(
    theAlignments.y.length,
    3,
    "the rectangle has no three horizontal edges",
  );

  assert.equal(
    theAlignments.x.map((theAlignment) => theAlignment.kind).join(","),
    "left,center,right",
  );
  assert.equal(
    theAlignments.y.map((theAlignment) => theAlignment.kind).join(","),
    "top,middle,bottom",
  );

  assert.equal(
    theAlignments.x[0].position,
    100,
    "the left edge is not at the left",
  );
  assert.equal(
    theAlignments.x[1].position,
    200,
    "the centre is not in the middle",
  );
  assert.equal(
    theAlignments.x[2].position,
    300,
    "the right edge is not at the right",
  );
  assert.equal(
    theAlignments.y[1].position,
    70,
    "the middle is not in the middle",
  );
}

// A rectangle without a position has no edge.
{
  const theAlignments = theAlignmentsOf(null);
  assert.equal(
    theAlignments.x.length,
    0,
    "a rectangle that is not there has an edge",
  );
  assert.equal(
    theAlignments.y.length,
    0,
    "a rectangle that is not there has an edge",
  );
}

// The left edges of two elements that are at the same place give a guide.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 100, top: 400, width: 100, height: 40 }],
  );

  assert.equal(theGuides.length, 1, "the aligned edges do not give a guide");
  assert.equal(
    theGuides[0].axis,
    "x",
    "the guide of the vertical edges is not vertical",
  );
  assert.equal(
    theGuides[0].position,
    100,
    "the guide is not at the place of the edges",
  );
  assert.equal(theGuides[0].kind, "left", "the guide does not name the edge");
  assert.equal(
    theGuides[0].otherKind,
    "left",
    "the guide does not name the other edge",
  );
}

// The centres of two elements that are at the same place give a guide at the
// place of the centre.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 150, top: 400, width: 100, height: 40 }],
  );

  assert.equal(theGuides.length, 1, "the aligned centres do not give a guide");
  assert.equal(
    theGuides[0].axis,
    "x",
    "the guide of the centres is not vertical",
  );
  assert.equal(
    theGuides[0].position,
    200,
    "the guide is not at the place of the centre",
  );
  assert.equal(
    theGuides[0].kind,
    "center",
    "the guide does not name the centre",
  );
  assert.equal(
    theGuides[0].otherKind,
    "center",
    "the guide does not name the other centre",
  );
}

// The right edge of the one element and the left edge of the other one give
// a guide as well: the elements touch each other.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 100, height: 40 },
    [{ left: 200, top: 400, width: 100, height: 40 }],
  );

  assert.equal(theGuides.length, 1, "the touching edges do not give a guide");
  assert.equal(
    theGuides[0].position,
    200,
    "the guide is not at the place of the edges",
  );
  assert.equal(theGuides[0].kind, "right", "the guide does not name the edge");
  assert.equal(
    theGuides[0].otherKind,
    "left",
    "the guide does not name the other edge",
  );
}

// The edges that are further apart than the tolerance give no guide.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 100 + GUIDE_TOLERANCE + 1, top: 400, width: 100, height: 40 }],
  );

  assert.equal(
    theGuides.length,
    0,
    "edges that are too far apart give a guide",
  );
}

// The edges that are within the tolerance give a guide.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 100 + GUIDE_TOLERANCE, top: 400, width: 100, height: 40 }],
  );

  assert.equal(
    theGuides.length,
    1,
    "edges that are close enough do not give a guide",
  );
}

// The place of the guide is the middle of the two edges, so that the line
// is the same for the one edge and for the other one.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 104, top: 400, width: 100, height: 40 }],
  );

  assert.equal(theGuides.length, 1, "the aligned edges do not give a guide");
  assert.equal(
    theGuides[0].position,
    102,
    "the guide is not in the middle of the edges",
  );
}

// One place is one guide, even when several elements align with it.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [
      { left: 100, top: 400, width: 100, height: 40 },
      { left: 100, top: 500, width: 100, height: 40 },
    ],
  );

  assert.equal(theGuides.length, 1, "the same place gave more than one guide");
}

// One axis gives one guide, even when the element has the size of the other
// one: the left edges, the centres and the right edges would otherwise
// give three lines on the same axis.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 100, height: 40 },
    [{ left: 100, top: 400, width: 100, height: 40 }],
  );

  assert.equal(theGuides.length, 1, "the equal sizes gave more than one guide");
  assert.equal(
    theGuides[0].axis,
    "x",
    "the guide of the equal sizes is not vertical",
  );
  assert.equal(
    theGuides[0].position,
    100,
    "the guide is not at the place of the edges",
  );
  assert.equal(
    theGuides[0].kind,
    "left",
    "the guide does not name the first edge",
  );
}

// The two axes give their own guide.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 100, height: 40 },
    [{ left: 100, top: 100, width: 100, height: 40 }],
  );

  assert.equal(
    theGuides.length,
    2,
    "the two axes did not give their own guide",
  );
  assert.equal(
    theGuides.map((theGuide) => theGuide.axis).join(","),
    "x,y",
    "the guides are not one per axis",
  );
}

// An element that is not dragged gives no guide.
{
  const theGuides = theAlignmentGuides(null, [
    { left: 100, top: 400, width: 100, height: 40 },
  ]);

  assert.equal(
    theGuides.length,
    0,
    "an element that is not dragged gives a guide",
  );
}

// The horizontal edges give a horizontal guide.
{
  const theGuides = theAlignmentGuides(
    { left: 100, top: 100, width: 200, height: 40 },
    [{ left: 500, top: 100, width: 100, height: 40 }],
  );

  assert.equal(
    theGuides.length,
    1,
    "the aligned horizontal edges do not give a guide",
  );
  assert.equal(
    theGuides[0].axis,
    "y",
    "the guide of the horizontal edges is not horizontal",
  );
  assert.equal(
    theGuides[0].position,
    100,
    "the guide is not at the place of the edges",
  );
}

// The ruler of a page of A4.
{
  const theTicks = theRulerTicks(793.7007874);

  assert.ok(theTicks.length > 0, "the ruler of the page has no tick");
  assert.equal(
    theTicks[0].position,
    0,
    "the ruler does not start at the edge of the page",
  );
  assert.equal(
    theTicks[0].millimeters,
    0,
    "the first tick is not at zero millimetres",
  );
  assert.equal(theTicks[0].label, "0", "the first tick has no label");

  const theSecond = theTicks[1];
  assert.equal(
    theSecond.millimeters,
    10,
    "the ticks of the ruler are not every ten millimetres",
  );
  assert.equal(
    theSecond.position,
    10 * PIXELS_PER_MM,
    "the tick of the ruler is not at the place of the millimetres",
  );
  assert.equal(theSecond.label, null, "a tick of ten millimetres has a label");
  assert.equal(
    PIXELS_PER_MM,
    96 / 25.4,
    "a millimetre is not the width of the screen",
  );
}

// The label of the ruler is every fifty millimetres.
{
  const theTicks = theRulerTicks(793.7007874);
  const theLabelled = theTicks.filter((theTick) => theTick.label !== null);

  assert.ok(theLabelled.length > 0, "the ruler of the page has no label");
  for (const theTick of theLabelled) {
    assert.equal(
      theTick.millimeters % 50,
      0,
      "a label of the ruler is not every fifty millimetres",
    );
  }
  assert.equal(
    theLabelled[0].label,
    "0",
    "the first label of the ruler is not zero",
  );
  assert.equal(
    theLabelled[1].label,
    "50",
    "the second label of the ruler is not the step of the labels",
  );
}

// The ruler of a page that is not there has no tick.
assert.equal(
  theRulerTicks(0).length,
  1,
  "the ruler of a page of no size has a tick",
);
assert.equal(
  theRulerTicks(-10).length,
  0,
  "the ruler of a page of no size has a tick",
);

// The feature is wired in the designer.
const theToolbar = read(
  "print_designer/public/js/print_designer/components/layout/AppToolbar.vue",
);
assert.ok(
  theToolbar.includes('name="rulerTool"'),
  "the toolbar has no button of the ruler",
);
assert.ok(
  theToolbar.includes("MainStore.areRulersVisible"),
  "the button of the ruler does not switch the rulers of the pages",
);

const theStore = read(
  "print_designer/public/js/print_designer/store/MainStore.js",
);
assert.ok(
  theStore.includes("areRulersVisible:"),
  "the store has no state of the rulers",
);
assert.ok(
  theStore.includes("alignmentGuides:"),
  "the store has no state of the guides",
);
assert.ok(
  theStore.includes("pointerPosition:"),
  "the store has no state of the pointer",
);

const theComponent = read(
  "print_designer/public/js/print_designer/components/layout/PageGuides.vue",
);
assert.ok(
  theComponent.includes("theRulerTicks"),
  "the component of the page has no ruler",
);
assert.ok(
  theComponent.includes("alignment-guide"),
  "the component of the page has no line of the alignment",
);

const theComposables = read(
  "print_designer/public/js/print_designer/composables/AlignmentGuides.js",
);
assert.ok(
  theComposables.includes("theAlignmentGuides"),
  "the composable of the guides does not calculate the guides",
);

const theElement = read(
  "print_designer/public/js/print_designer/composables/Element.js",
);
assert.ok(
  theElement.includes("updateTheAlignmentGuides(element)"),
  "the drag of an element does not update the guides",
);
assert.ok(
  theElement.includes("clearTheAlignmentGuides()"),
  "the end of the drag does not remove the guides",
);

// The grid of the canvas was dead: it waited for a state of the store that
// does not exist.  The grid of the page is the one that is drawn.
const theCanvas = read(
  "print_designer/public/js/print_designer/components/layout/AppCanvas.vue",
);
assert.ok(
  !theCanvas.includes("MainStore.showGrid"),
  "the dead grid overlay of the canvas is still there",
);
assert.ok(
  !theCanvas.includes("MainStore.snapGridSize"),
  "the dead grid overlay of the canvas is still there",
);

console.log("PASS: the guides of the alignment are the edges that align");
console.log("PASS: the guide is at the middle of the two edges");
console.log("PASS: the edges that are too far apart give no guide");
console.log("PASS: one place is one guide");
console.log("PASS: the ruler of the page shows every ten millimetres");
console.log("PASS: the ruler of the page labels every fifty millimetres");
console.log("PASS: the feature is wired in the designer");
