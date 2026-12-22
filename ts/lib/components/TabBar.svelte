<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { createEventDispatcher } from "svelte";

    export interface TabOption {
        id: string;
        label: string;
        disabled?: boolean;
    }

    export let tabs: TabOption[] = [];
    export let active = "";
    let className = "";
    export { className as class };

    const dispatch = createEventDispatcher<{ change: string }>();

    function select(tab: TabOption): void {
        if (tab.disabled || tab.id === active) return;
        active = tab.id;
        dispatch("change", tab.id);
    }
</script>

<div class="tab-bar {className}" role="tablist">
    {#each tabs as tab (tab.id)}
        <button
            type="button"
            class="tab-pill"
            class:active={active === tab.id}
            role="tab"
            aria-selected={active === tab.id}
            disabled={tab.disabled}
            on:click={() => select(tab)}
        >
            {tab.label}
        </button>
    {/each}
</div>

<style lang="scss">
    .tab-bar {
        display: inline-flex;
        align-items: center;
        gap: 3px;
        padding: 4px;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        max-width: 100%;
        overflow-x: auto;
    }

    .tab-pill {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg-subtle);
        font-size: 0.875rem;
        font-weight: 500;
        padding: 0.35rem 0.95rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        white-space: nowrap;
        transition:
            background-color var(--transition, 180ms) ease,
            color var(--transition, 180ms) ease,
            box-shadow var(--transition, 180ms) ease;

        &:hover:not(:disabled):not(.active) {
            color: var(--fg);
        }

        &.active {
            background: var(--canvas-elevated);
            color: var(--fg);
            font-weight: 600;
            box-shadow: 0 1px 4px rgba(0, 0, 0, 0.1);
        }

        &:disabled {
            opacity: 0.45;
            cursor: not-allowed;
        }
    }
</style>
