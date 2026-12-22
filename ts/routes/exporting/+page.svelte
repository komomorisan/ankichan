<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let format = "apkg";
    let include = "all";
    let includeScheduling = true;
    let includeMedia = true;
    let includeTags = true;

    function runExport(): void {
        bridgeCommand(
            `export:${JSON.stringify({ format, include, includeScheduling, includeMedia, includeTags })}`,
        );
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Export</h1>
        <label class="field">
            <span>Export format</span>
            <select bind:value={format}>
                <option value="apkg">Anki Deck Package (*.apkg)</option>
                <option value="colpkg">Anki Collection Package (*.colpkg)</option>
                <option value="txt">Notes in Plain Text (*.txt)</option>
                <option value="cards">Cards in Plain Text (*.txt)</option>
            </select>
        </label>
        <label class="field">
            <span>Include</span>
            <select bind:value={include}>
                <option value="all">All Decks</option>
                <option value="selected">Selected Notes</option>
            </select>
        </label>
        <div class="switch-row"><span>Include scheduling information</span><Switch id="exp-sched" bind:value={includeScheduling} /></div>
        <div class="switch-row"><span>Include media</span><Switch id="exp-media" bind:value={includeMedia} /></div>
        <div class="switch-row"><span>Include tags</span><Switch id="exp-tags" bind:value={includeTags} /></div>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={runExport}>Export…</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 500px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .field { display: flex; flex-direction: column; gap: 0.3rem; font-weight: 500; select { padding: 0.45rem 0.75rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); } }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; margin-top: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
