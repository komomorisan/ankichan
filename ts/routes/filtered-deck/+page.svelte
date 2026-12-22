<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let name = "Filtered Deck";
    let search = "is:due";
    let limit = 100;
    let order = "oldest";
    let reschedule = true;

    function build(): void {
        bridgeCommand(
            `filteredDeck:build:${JSON.stringify({ name, search, limit, order, reschedule })}`,
        );
    }

    function cancel(): void {
        bridgeCommand("close");
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Filtered Deck</h1>

        <label class="field">
            <span>Name</span>
            <input type="text" bind:value={name} />
        </label>

        <label class="field">
            <span>Search</span>
            <input type="text" bind:value={search} />
        </label>

        <div class="field-grid">
            <label class="field">
                <span>Limit</span>
                <input type="number" min="1" bind:value={limit} />
            </label>

            <label class="field">
                <span>Cards selected by</span>
                <select bind:value={order}>
                    <option value="oldest">Oldest seen first</option>
                    <option value="random">Random</option>
                    <option value="increasing">Increasing intervals</option>
                    <option value="decreasing">Decreasing intervals</option>
                    <option value="lapses">Most lapses</option>
                    <option value="added">Order added</option>
                    <option value="due">Order due</option>
                </select>
            </label>
        </div>

        <div class="switch-row">
            <span>Reschedule cards based on my answers</span>
            <Switch id="fd-reschedule" bind:value={reschedule} />
        </div>

        <footer class="actions">
            <button type="button" class="pill-btn" on:click={cancel}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={build}>Build</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page {
        max-width: 540px;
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

    .field {
        display: flex;
        flex-direction: column;
        gap: 0.35rem;
        font-size: 0.9rem;
        font-weight: 500;

        input,
        select {
            padding: 0.45rem 0.75rem;
            border-radius: var(--border-radius, 10px);
            border: 1px solid var(--border-subtle);
            background: var(--canvas-inset);
            color: var(--fg);
        }
    }

    .field-grid {
        display: grid;
        grid-template-columns: 8rem 1fr;
        gap: 0.75rem;
    }

    .switch-row {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding-top: 0.25rem;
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
        padding: 0.45rem 1.15rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;

        &.primary {
            background: var(--button-primary-bg);
            border-color: transparent;
            color: #fff;
        }
    }
</style>
