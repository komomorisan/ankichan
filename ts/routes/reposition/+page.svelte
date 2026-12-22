<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    import Switch from "#lib/components/Switch.svelte";

    let start = 0;
    let step = 1;
    let randomize = false;
    let shiftExisting = true;

    function apply(): void {
        bridgeCommand(`reposition:${JSON.stringify({ start, step, randomize, shiftExisting })}`);
    }
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <h1>Reposition New Cards</h1>
        <label class="field"><span>Start position</span><input type="number" min="0" bind:value={start} /></label>
        <label class="field"><span>Step</span><input type="number" min="1" bind:value={step} /></label>
        <div class="switch-row"><span>Randomize order</span><Switch id="rep-rand" bind:value={randomize} /></div>
        <div class="switch-row"><span>Shift position of existing cards</span><Switch id="rep-shift" bind:value={shiftExisting} /></div>
        <footer class="actions">
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("close")}>Cancel</button>
            <button type="button" class="pill-btn primary" on:click={apply}>OK</button>
        </footer>
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 440px; margin: 2.5rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; gap: 0.9rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    h1 { margin: 0; font-size: 1.25rem; font-weight: 600; }
    .field { display: flex; justify-content: space-between; align-items: center; font-weight: 500; input { width: 6rem; padding: 0.4rem 0.65rem; border-radius: var(--border-radius, 10px); border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); } }
    .switch-row { display: flex; justify-content: space-between; align-items: center; }
    .actions { display: flex; justify-content: flex-end; gap: 0.5rem; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.45rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; &.primary { background: var(--button-primary-bg); border-color: transparent; color: #fff; } }
</style>
