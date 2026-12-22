<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    interface FieldItem {
        name: string;
        sticky: boolean;
        rtl: boolean;
        collapse: boolean;
    }

    export let fields: FieldItem[] = [
        { name: "Front", sticky: false, rtl: false, collapse: false },
        { name: "Back", sticky: false, rtl: false, collapse: false },
    ];
    let selectedIdx = 0;
    $: current = fields[selectedIdx] ?? null;

    function addField(): void {
        fields = [...fields, { name: `Field ${fields.length + 1}`, sticky: false, rtl: false, collapse: false }];
        selectedIdx = fields.length - 1;
    }

    function save(): void {
        bridgeCommand(`fields:save:${JSON.stringify(fields)}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Fields</h1>
        <div class="layout">
            <ul class="list">
                {#each fields as field, i (i)}
                    <li>
                        <button
                            type="button"
                            class="row-btn"
                            class:selected={i === selectedIdx}
                            on:click={() => (selectedIdx = i)}
                        >
                            {field.name}
                        </button>
                    </li>
                {/each}
            </ul>

            {#if current}
                <div class="props">
                    <label class="text-field">
                        <span>Name</span>
                        <input type="text" bind:value={current.name} />
                    </label>
                    <div class="switch-row">
                        <span>Remember last input when adding</span>
                        <Switch id="field-sticky" bind:value={current.sticky} />
                    </div>
                    <div class="switch-row">
                        <span>Reverse text direction (RTL)</span>
                        <Switch id="field-rtl" bind:value={current.rtl} />
                    </div>
                    <div class="switch-row">
                        <span>Collapse by default</span>
                        <Switch id="field-collapse" bind:value={current.collapse} />
                    </div>
                </div>
            {/if}
        </div>

        <footer class="actions">
            <button type="button" class="pill-btn" on:click={addField}>Add</button>
            <button type="button" class="pill-btn primary" on:click={save}>Save</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 680px; margin: 2rem auto; padding: 0 1rem; }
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
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .layout { display: grid; grid-template-columns: 200px 1fr; gap: 1rem; }
    .list {
        list-style: none;
        margin: 0;
        padding: 0.35rem;
        background: var(--canvas-inset);
        border: 1px solid var(--border-subtle);
        border-radius: var(--border-radius, 10px);
    }
    .row-btn {
        width: 100%;
        border: none;
        background: transparent;
        color: var(--fg);
        text-align: start;
        padding: 0.5rem 0.75rem;
        border-radius: 8px;
        cursor: pointer;
        &.selected { background: var(--highlight-bg); color: var(--highlight-fg); font-weight: 600; }
    }
    .props { display: flex; flex-direction: column; gap: 0.75rem; }
    .text-field {
        display: flex;
        flex-direction: column;
        gap: 0.3rem;
        font-weight: 500;
        input {
            padding: 0.45rem 0.75rem;
            border-radius: var(--border-radius, 10px);
            border: 1px solid var(--border-subtle);
            background: var(--canvas-inset);
        }
    }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn {
        border: 1px solid var(--border-subtle);
        background: var(--canvas-inset);
        color: var(--fg);
        font-weight: 500;
        padding: 0.45rem 1.15rem;
        border-radius: var(--border-radius-large, 9999px);
        cursor: pointer;
        &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; }
    }
</style>
