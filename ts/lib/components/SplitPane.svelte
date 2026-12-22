<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    export let direction: "horizontal" | "vertical" = "horizontal";
    export let ratio = 0.35;
    export let minRatio = 0.15;
    export let maxRatio = 0.85;
    let className = "";
    export { className as class };

    let container: HTMLDivElement | undefined = undefined;
    let dragging = false;

    function startDrag(event: PointerEvent): void {
        dragging = true;
        (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
    }

    function onDrag(event: PointerEvent): void {
        if (!dragging || !container) return;
        const rect = container.getBoundingClientRect();
        const raw =
            direction === "horizontal"
                ? (event.clientX - rect.left) / Math.max(rect.width, 1)
                : (event.clientY - rect.top) / Math.max(rect.height, 1);
        ratio = Math.min(maxRatio, Math.max(minRatio, raw));
    }

    function stopDrag(): void {
        dragging = false;
    }
</script>

<div
    bind:this={container}
    class="split-pane {direction} {className}"
    class:dragging
    style:--split-ratio={`${(ratio * 100).toFixed(2)}%`}
>
    <div class="pane pane-start">
        <slot name="start" />
    </div>

    <!-- svelte-ignore a11y_no_noninteractive_tabindex -->
    <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
    <div
        class="divider"
        role="separator"
        aria-orientation={direction === "horizontal" ? "vertical" : "horizontal"}
        tabindex="0"
        on:pointerdown={startDrag}
        on:pointermove={onDrag}
        on:pointerup={stopDrag}
        on:pointercancel={stopDrag}
    >
        <span class="handle"></span>
    </div>

    <div class="pane pane-end">
        <slot name="end" />
    </div>
</div>

<style lang="scss">
    .split-pane {
        display: flex;
        width: 100%;
        height: 100%;
        min-height: 0;
        min-width: 0;

        &.horizontal {
            flex-direction: row;

            > .pane-start {
                width: var(--split-ratio);
                min-width: 0;
            }

            > .divider {
                width: 10px;
                cursor: col-resize;

                .handle {
                    width: 4px;
                    height: 2.25rem;
                }
            }
        }

        &.vertical {
            flex-direction: column;

            > .pane-start {
                height: var(--split-ratio);
                min-height: 0;
            }

            > .divider {
                height: 10px;
                cursor: row-resize;

                .handle {
                    height: 4px;
                    width: 2.25rem;
                }
            }
        }

        &.dragging {
            user-select: none;
        }
    }

    .pane {
        min-width: 0;
        min-height: 0;
        overflow: auto;
    }

    .pane-end {
        flex: 1;
    }

    .divider {
        flex-shrink: 0;
        display: flex;
        align-items: center;
        justify-content: center;
        touch-action: none;

        .handle {
            border-radius: 9999px;
            background: var(--border-subtle);
            transition:
                background-color var(--transition, 180ms) ease,
                transform 120ms ease;
        }

        &:hover .handle,
        &:focus-visible .handle {
            background: var(--border-focus);
        }

        &:focus-visible {
            outline: none;
        }
    }
</style>
