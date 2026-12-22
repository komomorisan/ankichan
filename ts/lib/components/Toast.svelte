<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { createEventDispatcher } from "svelte";

    export let message = "";
    export let variant: "info" | "success" | "warning" | "error" = "info";
    export let dismissible = true;
    export let visible = true;

    const dispatch = createEventDispatcher<{ dismiss: void }>();

    function dismiss(): void {
        visible = false;
        dispatch("dismiss");
    }
</script>

{#if visible && message}
    <div class="toast-pill {variant}" role="status" aria-live="polite">
        <span class="toast-message">{message}</span>
        {#if dismissible}
            <button
                type="button"
                class="dismiss-btn"
                aria-label="Dismiss notification"
                on:click={dismiss}
            >
                ×
            </button>
        {/if}
    </div>
{/if}

<style lang="scss">
    .toast-pill {
        display: inline-flex;
        align-items: center;
        gap: 0.65rem;
        padding: 0.55rem 1rem;
        border-radius: var(--border-radius-large, 9999px);
        background: var(--canvas-elevated);
        color: var(--fg);
        border: 1px solid var(--border-subtle);
        box-shadow:
            0 2px 8px rgba(0, 0, 0, 0.08),
            0 10px 28px rgba(0, 0, 0, 0.14);
        font-size: 0.9rem;
        font-weight: 500;
        max-width: min(92vw, 480px);

        &.success {
            border-color: rgba(46, 125, 50, 0.35);
        }

        &.warning {
            border-color: rgba(178, 106, 0, 0.4);
        }

        &.error {
            border-color: rgba(211, 47, 47, 0.4);
            color: #d32f2f;
        }
    }

    .toast-message {
        line-height: 1.35;
    }

    .dismiss-btn {
        appearance: none;
        border: none;
        background: transparent;
        color: var(--fg-subtle);
        width: 1.4rem;
        height: 1.4rem;
        border-radius: 9999px;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1rem;
        line-height: 1;
        padding: 0;
        cursor: pointer;

        &:hover {
            background: var(--canvas-inset);
            color: var(--fg);
        }
    }
</style>
