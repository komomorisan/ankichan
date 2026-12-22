<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let field = "Front";
    let ignoreCase = true;
    let ignoreTags = true;
    export let duplicates: string[] = [];

    function search(): void {
        bridgeCommand(`findDupes:${JSON.stringify({ field, ignoreCase, ignoreTags })}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Find Duplicates</h1>
        <label class="field">
            <span>Field</span>
            <input type="text" bind:value={field} />
        </label>
        <div class="switch-row"><span>Ignore case</span><Switch id="dupes-case" bind:value={ignoreCase} /></div>
        <div class="switch-row"><span>Ignore HTML tags</span><Switch id="dupes-tags" bind:value={ignoreTags} /></div>
        <div class="results">
            {#if duplicates.length === 0}
                <p class="empty">No duplicate groups shown yet.</p>
            {:else}
                {#each duplicates as item (item)}<div class="result-row">{item}</div>{/each}
            {/if}
        </div>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Close</button>
            <button type="button" class="pill-btn primary" on:click={search}>Search</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 520px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .field { display: flex; flex-direction: column; gap: 0.3rem; font-weight: 500; input { padding: 0.45rem 0.75rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); } }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .results { background: var(--canvas-inset); border: 1px solid var(--border-subtle); border-radius: var(--border-radius, 10px); padding: 0.5rem; min-height: 110px; }
    .result-row { padding: 0.35rem 0.5rem; border-radius: 6px; }
    .empty { color: var(--fg-subtle); text-align: center; margin: 2rem 0; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
