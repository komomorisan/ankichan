<!--
Copyright: Anki Software, LLC and contributors
License: GNU AGPL, version 3 or later; http://www.gnu.org/licenses/agpl.html
-->
<script lang="ts">
    import { bridgeCommand } from "@tslib/bridgecommand";

    export let label = "Processing…";
    export let value = 0;
    export let max = 100;
    export let showCancel = false;

    $: pct = max > 0 ? Math.min(100, Math.max(0, (value / max) * 100)) : 0;
</script>

<main class="dialog-page">
    <section class="dialog-card">
        <p class="label">{label}</p>
        <div class="track" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={max}>
            <div class="fill" style:width={`${pct}%`}></div>
        </div>
        {#if showCancel}
            <button type="button" class="pill-btn" on:click={() => bridgeCommand("progress:abort")}>Cancel</button>
        {/if}
    </section>
</main>

<style lang="scss">
    .dialog-page { max-width: 420px; margin: 4rem auto; padding: 0 1rem; }
    .dialog-card { background: var(--canvas-elevated); border: 1px solid var(--border-subtle); border-radius: var(--border-radius-medium, 16px); padding: 1.5rem; display: flex; flex-direction: column; align-items: center; gap: 1rem; box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    .label { margin: 0; font-weight: 500; color: var(--fg); }
    .track { width: 100%; height: 10px; border-radius: 9999px; background: var(--canvas-inset); overflow: hidden; }
    .fill { height: 100%; border-radius: 9999px; background: var(--button-primary-bg); transition: width 180ms ease; }
    .pill-btn { border: 1px solid var(--border-subtle); background: var(--canvas-inset); color: var(--fg); font-weight: 500; padding: 0.4rem 1.15rem; border-radius: var(--border-radius-large, 9999px); cursor: pointer; }
</style>
