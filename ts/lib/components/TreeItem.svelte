<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { createEventDispatcher } from "svelte";

    export let label: string;
    export let depth = 0;
    export let expandable = false;
    export let expanded = false;
    export let active = false;
    export let count: number | string | undefined = undefined;
    let className = "";
    export { className as class };

    const dispatch = createEventDispatcher<{ select: void; toggle: boolean }>();

    function onToggle(): void {
        expanded = !expanded;
        dispatch("toggle", expanded);
    }
</script>

<div
    class="tree-item {className}"
    class:active
    style:--depth={depth}
    role="treeitem"
    aria-selected={active}
    aria-expanded={expandable ? expanded : undefined}
>
    {#if expandable}
        <button
            type="button"
            class="disclosure"
            aria-label={expanded ? "Collapse" : "Expand"}
            on:click|stopPropagation={onToggle}
        >
            <span class="chevron" class:expanded>▸</span>
        </button>
    {:else}
        <span class="disclosure-spacer" aria-hidden="true"></span>
    {/if}

    <button
        type="button"
        class="label-btn"
        on:click={() => dispatch("select")}
    >
        {#if $$slots.icon}
            <span class="icon-slot">
                <slot name="icon" />
            </span>
        {/if}
        <span class="label-text">{label}</span>
    </button>

    {#if count !== undefined}
        <span class="count-pill">{count}</span>
    {/if}

    <slot name="trailing" />
</div>

<style lang="scss">
    .tree-item {
        display: flex;
        align-items: center;
        gap: 0.25rem;
        padding: 0.25rem 0.5rem;
        padding-inline-start: calc(0.35rem + var(--depth, 0) * 1.15rem);
        border-radius: var(--border-radius, 10px);
        color: var(--fg);
        transition: background-color var(--transition, 180ms) ease;

        &:hover {
            background: var(--canvas-inset);
        }

        &.active {
            background: var(--highlight-bg);
            color: var(--highlight-fg);
            font-weight: 600;
        }
    }

    .disclosure {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg-subtle);
        width: 1.5rem;
        height: 1.5rem;
        border-radius: 6px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        cursor: pointer;
        padding: 0;
        flex-shrink: 0;

        &:hover {
            background: var(--border-subtle);
            color: var(--fg);
        }
    }

    .chevron {
        display: inline-block;
        transition: transform 140ms ease;

        &.expanded {
            transform: rotate(90deg);
        }
    }

    .disclosure-spacer {
        width: 1.5rem;
        flex-shrink: 0;
    }

    .label-btn {
        flex: 1;
        min-width: 0;
        appearance: none;
        border: none;
        background: transparent;
        color: inherit;
        font: inherit;
        text-align: start;
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        padding: 0.15rem 0;
        cursor: pointer;
    }

    .icon-slot {
        display: inline-flex;
        align-items: center;
        flex-shrink: 0;
    }

    .label-text {
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
    }

    .count-pill {
        font-size: 0.75rem;
        font-weight: 600;
        font-variant-numeric: tabular-nums;
        color: var(--fg-subtle);
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-large, 9999px);
        padding: 0.05rem 0.45rem;
        flex-shrink: 0;
    }
</style>
