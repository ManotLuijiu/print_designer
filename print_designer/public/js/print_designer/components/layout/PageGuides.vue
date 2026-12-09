<template>
	<!-- The ruler of the page and the guides of the alignment. -->
	<div v-if="MainStore.areRulersVisible" class="page-ruler-overlay" aria-hidden="true">
		<div class="page-ruler page-ruler-horizontal">
			<div
				v-for="theTick in theHorizontalTicks"
				:key="'horizontal-' + theTick.position"
				class="page-ruler-tick"
				:class="{ 'page-ruler-tick-major': !!theTick.label }"
				:style="{ left: theTick.position + 'px' }"
			>
				<span v-if="theTick.label" class="page-ruler-label">{{ theTick.label }}</span>
			</div>
			<div
				v-if="thePointer"
				class="page-ruler-marker page-ruler-marker-horizontal"
				:style="{ left: thePointer.x + 'px' }"
			></div>
		</div>
		<div class="page-ruler page-ruler-vertical">
			<div
				v-for="theTick in theVerticalTicks"
				:key="'vertical-' + theTick.position"
				class="page-ruler-tick"
				:class="{ 'page-ruler-tick-major': !!theTick.label }"
				:style="{ top: theTick.position + 'px' }"
			>
				<span v-if="theTick.label" class="page-ruler-label">{{ theTick.label }}</span>
			</div>
			<div
				v-if="thePointer"
				class="page-ruler-marker page-ruler-marker-vertical"
				:style="{ top: thePointer.y + 'px' }"
			></div>
		</div>
	</div>

	<!-- The lines that show where the element that is dragged aligns. -->
	<div class="alignment-guides" aria-hidden="true">
		<div
			v-for="(theGuide, theIndex) in theGuides"
			:key="theIndex"
			class="alignment-guide"
			:class="
				theGuide.axis === 'x'
					? 'alignment-guide-vertical'
					: 'alignment-guide-horizontal'
			"
			:style="
				theGuide.axis === 'x'
					? { left: theGuide.position + 'px' }
					: { top: theGuide.position + 'px' }
			"
		></div>
	</div>
</template>

<script setup>
import { computed } from "vue";

import { useMainStore } from "../../store/MainStore";
import { theRulerTicks } from "../../utils/alignmentGuides";

const props = defineProps({
	page: Object,
});

const MainStore = useMainStore();

// The size of the page that is drawn, in the pixels of the screen.  The
// page is measured from the DOM, so the ruler is the page of the screen
// and not the size of the format.
const theSize = computed(() => {
	const theRect = props.page?.DOMRef?.getBoundingClientRect?.();
	if (theRect && theRect.width && theRect.height) {
		return { width: theRect.width, height: theRect.height };
	}

	return {
		width: MainStore.page.width - MainStore.page.marginLeft - MainStore.page.marginRight,
		height: MainStore.page.height - MainStore.page.marginTop - MainStore.page.marginBottom,
	};
});

const theHorizontalTicks = computed(() => theRulerTicks(theSize.value.width));
const theVerticalTicks = computed(() => theRulerTicks(theSize.value.height));

// The guides belong to the page of the element that is dragged.
const theGuides = computed(() => {
	const theAlignmentGuides = MainStore.alignmentGuides;
	if (!theAlignmentGuides) return [];
	if (theAlignmentGuides.page !== props.page) return [];
	return theAlignmentGuides.guides || [];
});

// The marker of the ruler follows the pointer of the page under it.
const thePointer = computed(() => {
	const thePointerPosition = MainStore.pointerPosition;
	if (!thePointerPosition) return null;
	if (thePointerPosition.page !== props.page) return null;
	return thePointerPosition;
});
</script>

<style scoped>
.page-ruler-overlay {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	pointer-events: none;
	z-index: 10000;
}

.page-ruler {
	position: absolute;
	background-color: rgba(127, 127, 127, 0.12);
	border-color: rgba(127, 127, 127, 0.35);
}

.page-ruler-horizontal {
	top: 0;
	left: 0;
	right: 0;
	height: 16px;
	border-bottom: 1px solid rgba(127, 127, 127, 0.35);
}

.page-ruler-vertical {
	top: 0;
	left: 0;
	bottom: 0;
	width: 16px;
	border-right: 1px solid rgba(127, 127, 127, 0.35);
}

.page-ruler-tick {
	position: absolute;
	background-color: rgba(127, 127, 127, 0.55);
}

.page-ruler-horizontal .page-ruler-tick {
	top: 0;
	width: 1px;
	height: 5px;
}

.page-ruler-vertical .page-ruler-tick {
	left: 0;
	height: 1px;
	width: 5px;
}

.page-ruler-horizontal .page-ruler-tick-major {
	height: 9px;
	background-color: rgba(90, 90, 90, 0.75);
}

.page-ruler-vertical .page-ruler-tick-major {
	width: 9px;
	background-color: rgba(90, 90, 90, 0.75);
}

.page-ruler-label {
	position: absolute;
	font-size: 8px;
	line-height: 1;
	color: var(--text-muted, #4a4a4a);
	white-space: nowrap;
}

.page-ruler-horizontal .page-ruler-label {
	top: 6px;
	left: 2px;
}

.page-ruler-vertical .page-ruler-label {
	left: 6px;
	top: 2px;
}

.page-ruler-marker {
	position: absolute;
	background-color: #d63384;
}

.page-ruler-marker-horizontal {
	top: 0;
	width: 1px;
	height: 16px;
}

.page-ruler-marker-vertical {
	left: 0;
	height: 1px;
	width: 16px;
}

.alignment-guides {
	position: absolute;
	top: 0;
	left: 0;
	right: 0;
	bottom: 0;
	pointer-events: none;
	z-index: 10000;
}

.alignment-guide {
	position: absolute;
	background-color: #d63384;
}

.alignment-guide-vertical {
	top: 0;
	bottom: 0;
	width: 1px;
}

.alignment-guide-horizontal {
	left: 0;
	right: 0;
	height: 1px;
}
</style>
