<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { createEventDispatcher } from "svelte";

    export let value = "";
    export let placeholder = "Search…";
    export let shortcutHint = "";
    export let disabled = false;
    export let id: string | undefined = undefined;
    let className = "";
    export { className as class };

    let inputEl: HTMLInputElement | undefined = undefined;
    const dispatch = createEventDispatcher<{ input: string; submit: string; clear: void }>();

    function handleInput(): void {
        dispatch("input", value);
    }

    function handleKeydown(event: KeyboardEvent): void {
        if (event.key === "Enter") {
            dispatch("submit", value);
        } else if (event.key === "Escape" && value) {
            clear();
        }
    }

    export function clear(): void {
        value = "";
        dispatch("clear");
        dispatch("input", "");
        inputEl?.focus();
    }

    export function focus(): void {
        inputEl?.focus();
    }
</script>

<div class="search-input {className}" class:disabled>
    <span class="search-icon" aria-hidden="true">⌕</span>
    <input
        bind:this={inputEl}
        {id}
        type="search"
        bind:value
        {placeholder}
        {disabled}
        on:input={handleInput}
        on:keydown={handleKeydown}
    />
    {#if value && !disabled}
        <button
            type="button"
            class="clear-btn"
            aria-label="Clear search"
            on:click={clear}
        >
            ×
        </button>
    {:else if shortcutHint}
        <kbd class="shortcut-chip">{shortcutHint}</kbd>
    {/if}
</div>

<style lang="scss">
    .search-input {
        display: flex;
        align-items: center;
        gap: 0.45rem;
        padding: 0 0.75rem;
        height: 2.25rem;
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-large, 9999px);
        transition:
            border-color var(--transition, 180ms) ease,
            box-shadow var(--transition, 180ms) ease,
            background-color var(--transition, 180ms) ease;

        &:hover:not(.disabled) {
            border-color: var(--border);
        }

        &:focus-within {
            border-color: var(--border-focus);
            box-shadow: 0 0 0 3px var(--shadow-focus);
        }

        &.disabled {
            opacity: 0.6;
            cursor: not-allowed;
        }
    }

    .search-icon {
        color: var(--fg-subtle);
        font-size: 0.95rem;
        line-height: 1;
        user-select: none;
    }

    input {
        flex: 1;
        min-width: 0;
        border: none;
        background: transparent;
        color: var(--fg);
        font-size: 0.9rem;
        padding: 0;
        outline: none;

        &::placeholder {
            color: var(--fg-subtle);
        }

        &::-webkit-search-cancel-button {
            display: none;
        }
    }

    .clear-btn {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg-subtle);
        width: 1.35rem;
        height: 1.35rem;
        border-radius: 9999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1rem;
        line-height: 1;
        padding: 0;
        cursor: pointer;
        transition:
            background-color var(--transition, 180ms) ease,
            color var(--transition, 180ms) ease;

        &:hover {
            background: var(--border-subtle);
            color: var(--fg);
        }
    }

    .shortcut-chip {
        font-family: inherit;
        font-size: 0.72rem;
        font-weight: 600;
        color: var(--fg-subtle);
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: 6px;
        padding: 0.1rem 0.4rem;
        line-height: 1.2;
        user-select: none;
    }
</style>
