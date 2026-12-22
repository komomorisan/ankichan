<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    const modes = [
        { id: "new", label: "Increase today's new card limit", unit: "cards" },
        { id: "rev", label: "Increase today's review card limit", unit: "cards" },
        { id: "forgot", label: "Review forgotten cards", unit: "days" },
        { id: "ahead", label: "Review ahead", unit: "days" },
        { id: "preview", label: "Preview new cards", unit: "days" },
        { id: "tags", label: "Study by card state or tag", unit: "" },
    ];

    let selectedMode = "new";
    let amount = 20;

    function apply(): void {
        bridgeCommand(`customStudy:${selectedMode}:${amount}`);
    }

    function cancel(): void {
        bridgeCommand("close");
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Custom Study</h1>

        <div class="option-list" role="radiogroup">
            {#each modes as mode (mode.id)}
                <button
                    type="button"
                    class="option-row"
                    class:selected={selectedMode === mode.id}
                    role="radio"
                    aria-checked={selectedMode === mode.id}
                    on:click={() => (selectedMode = mode.id)}
                >
                    <span>{mode.label}</span>
                </button>
            {/each}
        </div>

        {#if selectedMode !== "tags"}
            <label class="field-row">
                <span>Amount</span>
                <input type="number" min="1" bind:value={amount} />
            </label>
        {/if}

        <footer class="actions">
            <button type="button" class="pill-btn" on:click={cancel}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={apply}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page {
        max-width: 500px;
        margin: 2.5rem auto;
        padding: 0 1rem;
    }

    .dialog-card {
        background: var(--canvas-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius-medium, 16px);
        padding: 1.5rem;
        display: flex;
        flex-direction: column;
        gap: 1rem;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08);
    }

    h1 {
        margin: 0;
        font-size: 1.25rem;
        font-weight: 600;
    }

    .option-list {
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
    }

    .option-row {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        text-align: start;
        padding: 0.65rem 0.9rem;
        border-radius: var(--border-radius, 10px);
        cursor: pointer;
        font-weight: 500;

        &.selected {
            border-color: var(--border-focus);
            background: var(--highlight-bg);
            color: var(--highlight-fg);
        }
    }

    .field-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;

        input {
            width: 6rem;
            padding: 0.4rem 0.65rem;
            border-radius: var(--border-radius, 10px);
            border: 1px solid var(--border-subtle);
            background: var(--canvas-inset);
        }
    }

    .actions {
        display: flex;
        justify-content: flex-end;
        gap: 0.5rem;
    }

    .pill-btn {
        appearance: none;
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        padding: 0.45rem 1.1rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;

        &.primary {
            background: var(--button-primary-bg);
            border-color: transparent;
            color: #fff;
        }
    }
</style>
