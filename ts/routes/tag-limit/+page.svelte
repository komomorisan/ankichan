<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let tags: string[] = [];
    let requireAll = "";
    let exclude = "";

    function apply(): void {
        bridgeCommand(`tagLimit:${JSON.stringify({ requireAll, exclude })}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Limit to Particular Tags</h1>
        <label class="field"><span>Require one or more of these tags</span><input type="text" bind:value={requireAll} placeholder={tags.slice(0, 2).join(" ")} /></label>
        <label class="field"><span>Exclude cards with these tags</span><input type="text" bind:value={exclude} /></label>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={apply}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 480px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .field { display: flex; flex-direction: column; gap: 0.3rem; font-weight: 500; input { padding: 0.45rem 0.75rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); } }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
