<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let find = "";
    let replace = "";
    let field = "all";
    let ignoreCase = true;
    let regex = false;
    let selectedOnly = false;

    function runReplace(): void {
        bridgeCommand(
            `findReplace:${JSON.stringify({ find, replace, field, ignoreCase, regex, selectedOnly })}`,
        );
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Find and Replace</h1>
        <label class="field"><span>Find</span><input type="text" bind:value={find} /></label>
        <label class="field"><span>Replace With</span><input type="text" bind:value={replace} /></label>
        <label class="field"><span>In</span><input type="text" bind:value={field} /></label>
        <div class="switch-row"><span>Selected notes only</span><Switch id="fr-sel" bind:value={selectedOnly} /></div>
        <div class="switch-row"><span>Ignore case</span><Switch id="fr-case" bind:value={ignoreCase} /></div>
        <div class="switch-row"><span>Treat input as regular expression</span><Switch id="fr-re" bind:value={regex} /></div>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={runReplace}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 500px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .field { display: flex; flex-direction: column; gap: 0.3rem; font-weight: 500; input { padding: 0.45rem 0.75rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); } }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
