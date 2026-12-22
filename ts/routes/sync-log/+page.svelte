<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let logText = "";
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Sync Log</h1>
        <pre class="log-box">{logText || "No sync messages."}</pre>
        <footer class="actions">
            <button type="button" class="pill-btn primary" on:click={() => bridgeCommand("close")}>Close</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 680px; margin: 2rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 1rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .log-box { margin: 0; min-height: 220px; max-height: 60vh; overflow: auto; padding: 0.85rem; border-radius: var(--border-radius, 10px); background: var(--canvas-inset); border: 1px solid var(--border-subtle); font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.85rem; white-space: pre-wrap; color: var(--fg-subtle); }
    .actions { display: flex; justify-content: flex-end; }
    .pill-btn { border: none; background: var(--button-primary-bg); color: #fff; font-weight: 600; padding: 0.45rem 1.25rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; }
</style>
