<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let restorePosition = true;
    let resetCounts = false;

    function apply(): void {
        bridgeCommand(`forget:${JSON.stringify({ restorePosition, resetCounts })}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Forget Cards</h1>
        <p class="hint">Reset selected cards back to the new queue.</p>
        <div class="switch-row"><span>Restore original position where possible</span><Switch id="fgt-pos" bind:value={restorePosition} /></div>
        <div class="switch-row"><span>Reset repetition and lapse counts</span><Switch id="fgt-cnt" bind:value={resetCounts} /></div>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={apply}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 460px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .hint { margin: 0; color: var(--fg-subtle); font-size: 0.9rem; }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
